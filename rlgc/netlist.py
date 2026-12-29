"""Just enough SPICE parsing to find the terminals of every net and to rename them in place.

A Card is one logical line (with its + lines) and keeps its text; changing a node touches only that node's characters.
Read: R C L V I D Q M J E G F H B S T N X cards, .subckt/.ends, .include/.lib (only to learn pin names and .model names).
Everything between .control and .endc is left alone."""
import os, re

PINS = {**{k: [('p', '+', 'plus'), ('m', 'n', '-', 'minus')] for k in 'rclvi'}, 'd': [('a', 'p'), ('c', 'k', 'n', 'm')],
        'q': [('c',), ('b',), ('e',), ('s', 'bn')], 'm': [('d',), ('g',), ('s',), ('b',)], 'j': [('d',), ('g',), ('s',)]}
COUNT = dict(r=2, c=2, l=2, v=2, i=2, d=2, b=2, f=2, h=2, m=4, j=3, e=4, g=4, s=4, t=4)

def norm(net):
    """Nets are the same whatever their case; gnd is 0."""
    n = net.lower(); return '0' if n == 'gnd' else n

class Card:
    def __init__(s, text, scope): s.text = text; s.scope = scope; s.name = s.model = ''; s.nodes = []; s.edits = {}; s.kind = ''; s.removed = False
    def flat(s): return re.sub(r'\n[ \t]*\+', lambda m: ' '*len(m[0]), s.text)          # same length, so positions stay valid
    def render(s):
        t = s.text
        for i in sorted(s.edits, reverse=True): _, a, b = s.nodes[i]; t = t[:a]+s.edits[i]+t[b:]
        return t
    def params(s):
        return {k.lower(): v.strip('\'"{}') for k, v in re.findall(r'([^\s=]+)\s*=\s*(\'[^\']*\'|"[^"]*"|\{[^}]*\}|\S+)', s.flat())}

def positional(flat):
    """(text, start, end) of the words before the first parameter or end-of-line comment."""
    cut = re.search(r'\s(\$|;)', flat); flat = flat[:cut.start()] if cut else flat
    cut = re.search(r'\S+\s*=|\bparams:', flat, re.I); flat = flat[:cut.start()] if cut else flat
    return [(m[0], m.start(), m.end()) for m in re.finditer(r'\S+', flat)]

def number(t): return re.match(r'[-+]?(\d+\.?\d*|\.\d+)', t) is not None

def parse_element(c, models):
    w = positional(c.flat())
    if not w: return
    c.name = w[0][0]; k = c.kind = c.name[0].lower(); a = w[1:]
    if k in 'xn':
        if len(a) >= 1: c.model = a[-1][0]; c.nodes = a[:-1]
    elif k == 'q':
        n = next((i for i, t in enumerate(a) if i >= 3 and t[0].lower() in models), None)
        if n is None: n = 3 if len(a) <= 4 or number(a[4][0]) else 4      # c b e model [area]  or  c b e s model
        c.nodes = a[:n]
    elif k in COUNT:
        n = COUNT[k]
        if k in 'eg' and (len(a) < 4 or a[2][0].lower().startswith(('poly', 'vol', 'value', 'table', 'cur', 'laplace'))): n = 2
        c.nodes = a[:n]

def library(files, base, incdirs=()):
    """Pin names of every .subckt and the names of every .model in the included files, followed all the way down."""
    subs, models, seen, todo, missing = {}, set(), set(), [(f, base) for f in files], []
    while todo:
        f, d = todo.pop(); f = os.path.expandvars(os.path.expanduser(f)); p = next((q for q in [os.path.join(x, f) for x in (d, *incdirs)] if os.path.isfile(q)), None)
        if p is None: missing.append(f); continue
        p = os.path.realpath(p)
        if p in seen: continue
        seen.add(p); t = re.sub(r'\n[ \t]*\+', ' ', open(p, errors='replace').read())
        definitions(t, subs, models); todo += [(q, os.path.dirname(p)) for q in includes(t)]
    return subs, models, missing

def definitions(t, subs, models):
    for m in re.finditer(r'^[ \t]*\.subckt[ \t]+(\S+)([^\n]*)', t, re.I | re.M): subs.setdefault(m[1].lower(), [w[0].lower() for w in positional(m[2])])
    models.update(m[1].lower() for m in re.finditer(r'^[ \t]*\.model[ \t]+(\S+)', t, re.I | re.M))

def includes(t):
    o = [m[1] or m[2] for m in re.finditer(r'^[ \t]*\.inc(?:lude)?[ \t]+(?:["\']([^"\'\n]+)["\']|(\S+))', t, re.I | re.M)]
    return o+[m[1] or m[2] for m in re.finditer(r'^[ \t]*\.lib[ \t]+(?:["\']([^"\'\n]+)["\']|(\S+))[ \t]+[^\s*$;]', t, re.I | re.M)]

class Netlist:
    """cards in file order; subs: pin names by subcircuit; ports: nets on the .subckt line, by scope ('' is the top)."""
    def __init__(s, text, base='.', incdirs=()):
        raw = text.split('\n'); cards = []; ctl = False
        for i, l in enumerate(raw):
            if l.lstrip().startswith('+') and cards and not ctl: cards[-1] += '\n'+l; continue
            cards.append(l); w = l.split()[:1]; w = w[0].lower() if w else ''
            ctl = w == '.control' or (ctl and w != '.endc')
        joined = re.sub(r'\n[ \t]*\+', ' ', text); s.subs, s.models, s.missing = library(includes(joined), base, incdirs); definitions(joined, s.subs, s.models)
        s.cards = []; s.ports = {'': set()}; scope = ['']; ctl = False
        for i, t in enumerate(cards):
            c = Card(t, scope[-1]); s.cards.append(c); h = t.lstrip(); w = h.split()[:1]; w = w[0].lower() if w else ''
            if i == 0 and not w.startswith(('.', '*')): continue                   # the first line is the title
            if w == '.control': ctl = True
            if ctl: ctl = w != '.endc'; continue
            if w == '.subckt':
                q = positional(c.flat())[1:]; scope.append(q[0][0].lower()); c.scope = scope[-1]; s.ports[scope[-1]] = {norm(x[0]) for x in q[1:]}
            elif w == '.ends' and len(scope) > 1: scope.pop()
            elif h[:1].isalpha(): parse_element(c, s.models)
    def pin(s, c, p):
        """Index of terminal p (a number from 1, or a name) of an element, or None."""
        if p.isdigit(): return int(p)-1 if 0 < int(p) <= len(c.nodes) else None
        names = [(x,) for x in s.subs.get(c.model.lower(), [])] if c.kind in 'xn' else PINS.get(c.kind, [])
        return next((i for i, q in enumerate(names) if p.lower() in q and i < len(c.nodes)), None)
    def pin_names(s, c):
        names = s.subs.get(c.model.lower(), []) if c.kind in 'xn' else [q[0] for q in PINS.get(c.kind, [])]
        return [names[i] if i < len(names) else str(i+1) for i in range(len(c.nodes))]
