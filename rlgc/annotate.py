"""Put predicted interconnect into a SPICE netlist or an xschem schematic.

  python -m rlgc annotate models/sg13g2.json amp.sp  -o amp_wires.sp
  python -m rlgc annotate models/sg13g2.json amp.sch -o amp_wires.sp [--rcfile xschemrc]
  python -m rlgc annotate models/sg13g2.json amp.sch -o amp_ideal.sp --ideal      same circuit, perfect wires

The wires are named in the design itself, either with comment lines in the netlist (or in a text block of the schematic)

  *rlgc default layer=TopMetal2 width=4
  *rlgc line net=out length=120                          the net has two terminals: the line goes between them
  *rlgc T name=J1                                        junction; ports 1 and 2 are the through line, 3 is the branch
  *rlgc line from=C1.2 to=J1.1 length=40
  *rlgc line replace=L2 length=150                       this ideal inductor of the schematic becomes a line

or with the symbols rlgc_line, rlgc_l and rlgc_t in xschem. Lengths are in um, from junction centre to junction centre
or terminal. docs/ANNOTATE.md has the full description. The output is one self-contained netlist.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from . import predict as P, spice, XSCHEM_DIR
from .netlist import Netlist, norm

KEYS = dict(default={'layer', 'width', 'arm'}, line={'name', 'net', 'from', 'to', 'replace', 'layer', 'width', 'length', 'bends', 'arm', 'keep'},
            T={'name', 'net', '1', '2', '3', 'layer', 'width', 'arm', 'keep'}, L={'name', 'net', '1', '2', 'layer', 'width', 'arm', 'keep'})
SYMBOLS = dict(rlgc_line='line', rlgc_l='L', rlgc_t='T'); NPORT = dict(line=2, L=2, T=3)

class Problem(SystemExit):
    pass

def um(v, what):
    """A length in um. 120, 120u and 120um are the same."""
    m = re.fullmatch(r'([-+]?[\d.]+(?:e[-+]?\d+)?)(u|um)?', v.strip(), re.I)
    try: x = float(m[1])
    except (TypeError, ValueError): raise Problem(f'{what}: {v!r} is not a number in um')
    if x < 0 or 0 < x < 1e-2: raise Problem(f'{what}: {v} um cannot be right; lengths are in um')
    return x

class Piece:
    """One line, L or T of the annotation. port[i] is a point (see Scope)."""
    def __init__(s, kind, name, a, where, spans=False):
        s.kind, s.name, s.where, s.spans = kind, name, where, spans; s.layer, s.width, s.length = a.get('layer'), a.get('width'), a.get('length')
        s.arm = um(a['arm'], where) if a.get('arm') else None; b = a.get('bends') or '0'
        if not b.isdigit(): raise Problem(f'{where}: bends must be a whole number')
        s.bends = int(b); s.width = um(s.width, where) if s.width else None
        if kind == 'line' and not s.length: raise Problem(f'{where}: a line needs length=')
        s.length = um(s.length, where) if s.length else None
        s.port = [('piece', name.lower(), i) for i in range(NPORT[kind])]; s.node = []; s.card = None

class Scope:
    """The top level or one .subckt. Points are ('t', card, terminal), ('piece', name, port), ('net', net) and ('open', n)."""
    def __init__(s, nl, name, notes): s.nl, s.name, s.notes = nl, name, notes; s.cards = [c for c in nl.cards if c.scope == name]; s.pieces = {}; s.up = {}; s.first = []; s.keep = {}; s.dflt = {}; s.asked = set()
    def find(s, p):
        s.up.setdefault(p, p)
        while s.up[p] != p: p = s.up[p]
        return p
    def join(s, a, b): s.up[s.find(b)] = s.find(a)
    def element(s, n, where):
        e = {c.name.lower(): c for c in s.cards if c.name}; c = e.get(n.lower()) or e.get('x'+n.lower())
        if c is None: raise Problem(f"{where}: no element {n} {'in '+s.name if s.name else 'at the top level'}")
        return c
    def net_of(s, p): return norm(p[1].nodes[p[2]][0]) if p[0] == 't' else p[1] if p[0] == 'net' else None
    def points(s, txt, where):
        """The points named in from=, to=, 1=, ...: a comma list of ELEMENT.PIN, PIECE.PORT, port:NET, net:NET or open."""
        o = []
        for t in txt.split(','):
            if t.lower() == 'open': o.append(('open', len(s.up))); s.find(o[-1]); continue
            if re.match(r'(net|port):', t, re.I):
                n = norm(t.split(':', 1)[1])
                if t[0] in 'pP' and n not in s.nl.ports[s.name]: raise Problem(f'{where}: {n} is not a port of {s.name or "the top level"}')
                if n != '0' and n not in s.nl.ports[s.name] and not any(norm(x[0]) == n for c in s.cards for x in c.nodes): raise Problem(f'{where}: there is no net {n}')
                o.append(('net', n)); s.asked |= {n} if t[0] in 'nN' else set(); continue
            if '.' not in t: raise Problem(f'{where}: {t!r} should be ELEMENT.PIN, such as Q1.b or C3.2')
            n, p = t.rsplit('.', 1)
            if n.lower() in s.pieces:
                q = s.pieces[n.lower()]
                if not p.isdigit() or not 1 <= int(p) <= len(q.port): raise Problem(f'{where}: {q.name} has ports 1 to {len(q.port)}, not {p}')
                o.append(q.port[int(p)-1]); continue
            c = s.element(n, where); i = s.nl.pin(c, p)
            if i is None: raise Problem(f"{where}: {c.name} has no pin {p}; it has {', '.join(s.nl.pin_names(c))}")
            o.append(('t', c, i))
        return o

    def read(s):
        """Collect the pieces, then connect their ports."""
        ann = []
        for c in s.cards:
            h = c.text.strip()
            if re.match(r'\*rlgc\s', h, re.I):
                w = h.split(); k = {'t': 'T', 'l': 'L'}.get(w[1].lower(), w[1].lower()); a = {}; where = f'"{h}"'
                if k not in KEYS: raise Problem(f'{where}: unknown {w[1]!r}; use default, line, T or L')
                for x in w[2:]:
                    if '=' not in x: raise Problem(f'{where}: {x!r} should be key=value')
                    q, v = x.split('=', 1); a[q.lower()] = v
                bad = set(a)-KEYS[k]
                if bad: raise Problem(f"{where}: {k} does not take {', '.join(sorted(bad))}")
                if k == 'default': s.dflt.update(a); ann.append((c, k, a, where, None)); continue
                a = {**{q: v for q, v in s.dflt.items()}, **a}
                if k == 'line' and 'replace' in a:
                    e = s.element(a['replace'], where)
                    if {'net', 'from', 'to'} & set(a): raise Problem(f'{where}: replace= already says where the line goes')
                    if len(e.nodes) != 2: raise Problem(f'{where}: {e.name} does not have two terminals')
                    if e.removed: raise Problem(f'{where}: {e.name} is already replaced')
                    p = Piece(k, a.get('name', e.name), a, where, spans=True); e.removed = True; p.port = [('t', e, 0), ('t', e, 1)]
                else: p = Piece(k, a.get('name') or f"{re.sub(r'[^A-Za-z0-9_]', '_', a.get('net', 'w')).strip('_')}_{len(s.pieces)+1}", a, where)
                p.card = c; s.add(p, where); ann.append((c, k, a, where, p))
            elif c.kind == 'x' and c.model.lower() in SYMBOLS:
                k = SYMBOLS[c.model.lower()]; q = c.params(); where = c.name
                if len(c.nodes) != NPORT[k]+1: raise Problem(f'{where}: {c.model} needs {NPORT[k]} pins and the ground')
                a = {**s.dflt, **{x: v for x, v in dict(layer=q.get('layer'), width=q.get('w'), length=q.get('l'), bends=q.get('bends'), arm=q.get('arm')).items() if v and v.lower() != 'default'}}
                p = Piece(k, c.name, a, where, spans=True); p.ground = c.nodes[-1][0]; p.port = [('t', c, i) for i in range(NPORT[k])]; c.removed = True; p.card = c; s.add(p, where)
        for c, k, a, where, p in ann:
            if p is None: continue
            if 'keep' in a: s.keep[where] = a['keep']
            if k == 'line' and 'replace' not in a:
                if 'from' in a or 'to' in a:
                    if not ('from' in a and 'to' in a): raise Problem(f'{where}: give both from= and to=, or only net=')
                    ends = [a['from'], a['to']]
                else:
                    if 'net' not in a: raise Problem(f'{where}: say where the line goes: net=, or from= and to=, or replace=')
                    n = norm(a['net']); t = s.terminals(n)
                    if not t: raise Problem(f"{where}: there is no net {a['net']}")
                    if len(t) != 2: raise Problem(f"{where}: net {a['net']} has {len(t)} terminals ({', '.join(map(s.show, t))}); say which two with from= and to=")
                    ends = t
                for i, e in enumerate(ends): s.wire(p, i, [e] if isinstance(e, tuple) else s.points(e, where), a, where)
            elif k in 'TL':
                for i in range(len(p.port)):
                    if str(i+1) in a: s.wire(p, i, s.points(a[str(i+1)], where), a, where)
    def add(s, p, where):
        if p.name.lower() in s.pieces: raise Problem(f'{where}: the name {p.name} is used twice')
        s.pieces[p.name.lower()] = p; [s.find(x) for x in p.port]
    def wire(s, p, i, pts, a, where):
        for q in pts:
            n = s.net_of(q)
            if a.get('net') and q[0] == 't' and n != norm(a['net']): raise Problem(f"{where}: {s.show(q)} is on net {n}, not {a['net']}")
            s.join(q, p.port[i])
            if n is not None: s.first.append((n, q))
    def terminals(s, n):
        t = [('t', c, i) for c in s.cards for i, x in enumerate(c.nodes) if norm(x[0]) == n]
        return t+([('net', n)] if n in s.nl.ports[s.name] else [])
    def show(s, p): return f'{p[1].name}.{s.nl.pin_names(p[1])[p[2]]}' if p[0] == 't' else f'port:{p[1]}' if p[0] == 'net' else f'{p[1]}.{p[2]+1}'

    def connect(s):
        """Give every point its net. A net is split where a line was put in; one part keeps the old name."""
        name = {}; used = {norm(x[0]) for c in s.cards for x in c.nodes} | s.nl.ports[s.name]; nets = list(dict.fromkeys(n for n, _ in s.first)); adj = {}
        for p in s.pieces.values():
            if not p.spans:
                r = [s.find(x) for x in p.port]
                for x in r[1:]: adj.setdefault(r[0], []).append(x); adj.setdefault(x, []).append(r[0])
        for n in nets:
            t = s.terminals(n); named = {q for m, q in s.first if m == n}; rest = [q for q in t if q not in named]
            if n == '0' or ('net', n) in named: [s.join(('net', n), q) for q in rest]        # net:NAME stands for all that is not listed
            elif rest: raise Problem(f"net {n}: {', '.join(map(s.show, rest))} {'is' if len(rest) == 1 else 'are'} not on the wire; name every terminal, or use net:{n} for the rest")
            roots = list(dict.fromkeys(s.find(q) for q in [*t, *named])); keep = None
            for where, k in s.keep.items():
                q = s.points(k, where)[0]
                if s.net_of(q) == n: keep = s.find(q)
            if keep is None: keep = s.find(('net', n)) if ('net', n) in s.up and s.find(('net', n)) in roots else s.find(next(q for m, q in s.first if m == n))
            seen, todo = {keep: 1}, [keep]          # a dict keeps the order, so names do not change from run to run
            while todo:
                for y in adj.get(todo.pop(), ()):
                    if y not in seen: seen[y] = 1; todo.append(y)
            lost = [q for q in t if s.find(q) not in seen]
            if lost: raise Problem(f"net {n}: the wire does not reach {', '.join(map(s.show, lost))}")
            if keep in name and name[keep] != n: raise Problem(f'the annotation shorts net {name[keep]} to net {n}')
            for r in [keep]+[x for x in seen if x != keep]:
                if r == keep: name[r] = n; continue
                other = {s.net_of(q) for q in s.up if s.find(q) == r}-{None}
                if other-{n}:
                    if any(s.find(('net', x)) in seen for x in s.asked): continue       # a wire that ends on net:NAME, on purpose
                    raise Problem(f"the wire joins net {n} to net {', '.join(sorted(other-{n}))}")
                if r in name: continue
                b = re.sub(r'[^a-z0-9_]', '_', n).strip('_') or 'n'; i = 1
                while f'{b}_w{i}' in used: i += 1
                name[r] = f'{b}_w{i}'; used.add(name[r])
        orig = {}
        for q in list(s.up):
            if q[0] == 't' and s.find(q) not in name: orig.setdefault(s.find(q), q[1].nodes[q[2]][0])
        def node(q):
            r = s.find(q)
            if r in name: return name[r]
            if r in orig: return orig[r]
            i = 1
            while f'rlgc_w{i}' in used: i += 1
            name[r] = f'rlgc_w{i}'; used.add(name[r]); return name[r]
        for q in [q for q in s.up if q[0] == 't']:
            new = node(q); old = q[1].nodes[q[2]][0]
            if norm(old) != norm(new): q[1].edits[q[2]] = new
        for p in s.pieces.values(): p.node = [q[1].edits.get(q[2], q[1].nodes[q[2]][0]) if q[0] == 't' else node(q) for q in p.port]

    def measure(s, m):
        """Fill in layer and width of the junctions from their lines, and take the arms of the junctions off the lines."""
        at = {}
        for p in s.pieces.values():
            for i, n in enumerate(p.node): at.setdefault(norm(n), []).append((p, i))
        layers = {k.lower(): k for k in m['layers']}
        for p in sorted(s.pieces.values(), key=lambda q: q.kind != 'line'):
            if p.kind != 'line' and not (p.layer and p.width):
                q = next((q for n in p.node for q, _ in at[norm(n)] if q.kind == 'line'), None)
                if q: p.layer, p.width = p.layer or q.layer, p.width or q.width
            if not p.layer or not p.width: raise Problem(f'{p.where}: needs a layer and a width')
            if p.layer.lower() not in layers: raise Problem(f"{p.where}: layer {p.layer} is not in the model ({', '.join(m['layers'])})")
            p.layer = layers[p.layer.lower()]; p.arm = p.arm or m['arm_um']
        for p in s.pieces.values():
            if p.kind != 'line': continue
            p.metal = p.length-2*p.arm*p.bends
            for n in p.node:
                j = [q for q, _ in at[norm(n)] if q.kind != 'line']
                if len(j) > 1: raise Problem(f"{p.where}: ends where {' and '.join(q.name for q in j)} already meet")
                if len([1 for q, _ in at[norm(n)] if q.kind == 'line']) > 2 or (j and len(at[norm(n)]) > 2): s.notes.append(f'{p.name}: several lines meet at {n} without a T; the junction is taken as perfect')
                for q in j:
                    p.metal -= q.arm
                    if (q.layer, q.width) != (p.layer, p.width): s.notes.append(f'{p.name} and {q.name}: {p.layer} {p.width:g} um meets {q.layer} {q.width:g} um; the step or via is not modelled')
            if p.metal < -1e-9: raise Problem(f'{p.where}: {p.length:g} um is shorter than the junction arms and bends on it ({p.length-p.metal:g} um); use a smaller arm= on the junction (more than half the width)')

    def emit(s, m, lib, ideal):
        """SPICE lines for each piece, keyed by the card they go to. Subcircuits are collected in lib."""
        out = {}
        for p in s.pieces.values():
            g = getattr(p, 'ground', '0'); n = p.node; tag = re.sub(r'[^A-Za-z0-9_]', '_', p.name); o = out.setdefault(id(p.card), [])
            if ideal: o += [f'Rrlgc_{tag}_{i} {n[0]} {x} 1e-6' for i, x in enumerate(n[1:])]; continue
            def sub(kind, l=None):
                k = (kind, p.layer, p.width, None if l is None else round(l, 4), None if kind == 'line' else p.arm)
                if k not in lib:
                    nm = f'rlgc_{kind.lower()}_{p.layer}_w{p.width:g}_'.lower()+(f'l{k[3]:g}' if kind == 'line' else f'a{p.arm:g}'); nm = nm.replace('.', 'p').replace('-', 'm')
                    lib[k] = (spice.subckt(dict(m, arm_um=p.arm), kind, p.layer, p.width, k[3], name=nm)[0], nm)
                    s.notes += [f'{p.name}: {t}' for t in P.in_range(dict(m, arm_um=p.arm), kind, p.layer, p.width, k[3], [m['freqs_GHz'][0], m['freqs_GHz'][-1]])]
                return lib[k][1]
            def line(name, a, b, l): return f'R{name} {a} {b} 1e-6' if l < .01 else f"X{name} {a} {b} {g} {sub('line', l)}"
            if p.kind != 'line': o.append(f"Xrlgc_{tag} {' '.join(n)} {g} {sub(p.kind)}"); continue
            l = p.metal/(p.bends+1); a = n[0]
            for i in range(p.bends):
                x, y = f'rlgc_{tag}_{2*i+1}'.lower(), f'rlgc_{tag}_{2*i+2}'.lower()
                o += [line(f'rlgc_{tag}_{i}', a, x, l), f"Xrlgc_{tag}_b{i} {x} {y} {g} {sub('L')}"]; a = y
            o.append(line(f'rlgc_{tag}_{p.bends}' if p.bends else f'rlgc_{tag}', a, n[1], l))
        return out

def annotate(text, m, base='.', incdirs=(), ideal=False):
    """Netlist text in, (netlist text, pieces, notes) out. ideal=True keeps every wire perfect: the comment lines are not used
    and the symbols become shorts."""
    nl = Netlist(text, base, incdirs); notes = [f'could not open {f}; pins of its subcircuits must be given by number' for f in nl.missing]; lib = {}; out = {}; pieces = []
    if ideal:
        for c in nl.cards:
            if re.match(r'\s*\*rlgc\s', c.text, re.I): c.text = re.sub(r'\*rlgc', '*rlgc-unused', c.text, count=1, flags=re.I)
    for n in nl.ports:
        s = Scope(nl, n, notes); s.read()
        if not s.pieces: continue
        s.connect()
        if not ideal: s.measure(m)
        out.update(s.emit(m, lib, ideal)); pieces += [(n, p) for p in s.pieces.values()]
    o = []; end = None
    for c in nl.cards:
        t = c.render() if not c.removed else '\n'.join('* replaced: '+l for l in c.text.split('\n'))
        if t.strip().lower() == '.end': end = len(o)
        if re.match(r'\s*\*rlgc\s', t, re.I): t = re.sub(r'\*rlgc', '*rlgc-done', t, count=1, flags=re.I)
        o.append(t); o += out.get(id(c), [])
    if lib:
        d = ['', '* interconnect written by rlgc annotate', *(t for t, _ in lib.values())]
        if end is None: o += d
        else: o[end:end] = d
    return '\n'.join(o), pieces, list(dict.fromkeys(notes))

def table(pieces, m, f):
    """One line of text per piece: what it is, where it goes and its R, L, C at f GHz."""
    o = [f"{'piece':14s} {'kind':5s} {'layer':10s} {'width':>6s} {'length':>7s} {'line':>7s}  {'R ohm':>7s} {'L pH':>7s} {'C fF':>7s}  nodes      (um; R, L, C at {f:g} GHz)"]
    for n, p in pieces:
        if p.kind == 'line':
            q = P.line_rlgc(m, p.layer, p.width, f); l = p.metal; v = [q['R'][0]*l, q['L'][0]*l*1e12, q['C'][0]*l*1e15]; a, b = f'{p.length:.4g}', f'{l:.4g}'
        else:
            q = P.junction(dict(m, arm_um=p.arm), p.kind, p.layer, p.width, f); v = [q['R'][0][0]+q['R'][1][0], (q['L'][0][0]+q['L'][1][0])*1e12, q['C'][0]*1e15]; a, b = '', ''
        o.append(f"{(n+'/' if n else '')+p.name:14s} {p.kind:5s} {p.layer:10s} {p.width:6g} {a:>7s} {b:>7s}  {v[0]:7.3g} {v[1]:7.4g} {v[2]:7.4g}  {' '.join(p.node)}"+(f'  {p.bends} bends' if p.bends else ''))
    return '\n'.join(o)

def netlist_of(sch, rcfile=None):
    """Netlist of an xschem schematic. The rlgc symbols are put on xschem's search path."""
    if not shutil.which('xschem'): raise Problem('xschem is not on the PATH; write the netlist from its Netlist button and pass that file')
    rcfile = rcfile or next((r for r in ([os.path.expandvars('$PDK_ROOT/$PDK/libs.tech/xschem/xschemrc')] if {'PDK_ROOT', 'PDK'} <= set(os.environ) else [])+[os.path.join(os.path.dirname(os.path.abspath(sch)), 'xschemrc')] if os.path.isfile(r)), None)
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(['xschem', '-n', '-s', '-q', '-x', '-r', '-o', d, '-N', 'out.spice', *(['--rcfile', rcfile] if rcfile else []), '--tcl', f'append XSCHEM_LIBRARY_PATH :{XSCHEM_DIR}', os.path.abspath(sch)],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        p = os.path.join(d, 'out.spice')
        if not os.path.isfile(p): raise Problem(f'xschem wrote no netlist for {sch}:\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
        t = open(p).read()
    bad = re.findall(r'^.*IS MISSING.*$', t, re.M | re.I)
    if bad: raise Problem('xschem did not find a symbol:\n'+'\n'.join(bad))
    return t

def main(argv=None):
    a = argparse.ArgumentParser(prog='rlgc annotate', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('model'); a.add_argument('design', help='SPICE netlist, or .sch of xschem'); a.add_argument('-o', '--out', required=True)
    a.add_argument('--ideal', action='store_true', help='leave all wires perfect, for a comparison'); a.add_argument('--freq', type=float, default=80., help='GHz, for the printed table only')
    a.add_argument('-I', '--incdir', action='append', default=[], help='where to look for .include and .lib files; the ngspice models of $PDK_ROOT/$PDK are always looked at'); a.add_argument('--rcfile', help='xschemrc to use; default: the one of $PDK_ROOT/$PDK, then one beside the schematic')
    a = a.parse_args(argv); m = json.load(open(a.model))
    if {'PDK_ROOT', 'PDK'} <= set(os.environ): a.incdir.append(os.path.expandvars('$PDK_ROOT/$PDK/libs.tech/ngspice/models'))
    if os.path.abspath(a.out) == os.path.abspath(a.design): raise Problem('the output would overwrite the design')
    t = netlist_of(a.design, a.rcfile) if a.design.endswith('.sch') else open(a.design).read()
    t, pieces, notes = annotate(t, m, os.path.dirname(os.path.abspath(a.design)), a.incdir, a.ideal)
    if not pieces and not a.ideal: raise Problem(f'{a.design}: found no *rlgc line and no rlgc symbol')
    if not a.ideal: print(table(pieces, m, a.freq))
    for n in notes: print('NOTE:', n, file=sys.stderr)
    open(a.out, 'w').write(t); print('wrote', a.out)
