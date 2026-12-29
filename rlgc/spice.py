"""SPICE subcircuits of the predicted interconnect, plain R, L, C only (ngspice, Spectre in spice mode, HSPICE, ...).

Line: a chain of equal sections. The resistance rises with frequency (skin effect), so each section's series branch is
R0 + jwL0 plus R-L pairs in parallel, fitted to R(f) and L(f) over the whole trained band; the netlist is then valid
from DC-like frequencies to the top trained frequency, in .ac and .tran alike.
L, T: one such branch per arm and the junction capacitance at the centre node.
Every subcircuit has the ground reference as its last pin.
"""
import numpy as np
from scipy.optimize import nnls, minimize
from . import predict as P

def branch(R, L, f, npair=3):
    """R(f), L(f) -> R0, L0, [(Rk, Lk)] with Z = R0 + jwL0 + sum jwLk Rk/(Rk + jwLk). All values >= 0."""
    w = 2e9*np.pi*np.asarray(f, float); R = np.maximum(np.asarray(R, float), 0); Zt = R+1j*w*np.asarray(L, float); wt = 1/np.abs(Zt)
    wr = 3/np.maximum(R, 1e-3*np.abs(Zt))                       # loss matters: weight the real part on its own
    lo, hi = np.log(max(w[0], w[-1]/200)), np.log(w[-1]*2)     # corner frequencies stay inside this range
    def fit(lp):
        p = np.exp(np.clip(lp, lo, hi)); B = np.stack([1+0j*w, 1j*w]+[1j*w/(1+1j*w/q) for q in p], 1); s = np.linalg.norm(np.vstack([B.real*wr[:, None], B.imag*wt[:, None]]), axis=0)
        A = np.vstack([B.real*wr[:, None], B.imag*wt[:, None]])/s; x, r = nnls(A, np.concatenate([Zt.real*wr, Zt.imag*wt])); return x/s, r, p
    best = None
    for sh in (0.2, .5, .8):
        x0 = lo+(hi-lo)*(np.arange(npair)+sh)/npair
        o = minimize(lambda q: fit(q)[1], x0, method='Nelder-Mead', options=dict(maxiter=600, xatol=1e-3, fatol=1e-9))
        if best is None or o.fun < best.fun: best = o
    x, _, p = fit(best.x)
    return x[0], x[1], [(k*q, k) for k, q in zip(x[2:], p) if k > 1e-6*x[1]]

def z_branch(b, f):
    w = 2e9*np.pi*np.asarray(f, float); return b[0]+1j*w*b[1]+sum(1j*w*l*r/(r+1j*w*l) for r, l in b[2])

def emit(b, a, z, tag):
    """Text lines of one series branch between nodes a and z."""
    o = []; n = a; k = 0; parts = [('R', b[0])] if b[0] > 0 else []; parts += [('L', b[1])] if b[1] > 0 or not (b[0] or b[2]) else []
    chain = parts+[('P', q) for q in b[2]]
    for i, (t, v) in enumerate(chain):
        m = z if i == len(chain)-1 else f'{tag}_{i+1}'
        if t == 'P': o += [f'R{tag}p{i} {n} {m} {v[0]:.6g}', f'L{tag}p{i} {n} {m} {v[1]:.6g}']
        else: o += [f'{t}{tag}s{i} {n} {m} {v:.6g}']
        n = m
    return o

def rlgc_body(f, p, length, a, z, tag):
    """Chain of sections between nodes a and z from R, L, G, C per um at the frequencies f (GHz). Each section is at most
    1/50 of a wavelength long at the top frequency."""
    fm = f[-1]; lam = 1/(fm*1e9*np.sqrt(p['L'][-1]*p['C'][-1])); n = max(1, int(np.ceil(length/(lam/50)))); d = length/n
    b = branch(p['R']*d, p['L']*d, f); C = float(np.interp(fm/2, f, p['C']))*d; o = []
    # dielectric loss grows with frequency; the shunt resistor holds its value at half the top frequency
    G = float(np.interp(fm/2, f, p['G'])); w0 = np.pi*fm*1e9
    for i in range(n):          # pi sections
        x, y = a if i == 0 else f'{tag}{i}', z if i == n-1 else f'{tag}{i+1}'
        o += [f'C{tag}a{i} {x} gnd {C/2:.6g}']+emit(b, x, y, f'{tag}{i}')+[f'C{tag}b{i} {y} gnd {C/2:.6g}']
        if G > 2e-3*w0*C/d: o += [f'R{tag}ga{i} {x} gnd {2/(G*d):.6g}', f'R{tag}gb{i} {y} gnd {2/(G*d):.6g}']
    return o

def line_body(m, layer, w, length, a, z, tag):
    f = np.array(m['freqs_GHz'], float); return rlgc_body(f, P.line_rlgc(m, layer, w, f), length, a, z, tag)

def subckt(m, kind, layer, w, length=None, stub=None, name=None):
    f = np.array(m['freqs_GHz']); arm = m['arm_um']; length = arm if length is None else length
    name = name or f'{kind}_{layer}_w{w:g}_l{length:g}'.replace('.', 'p')
    pins = ['p1', 'p2']+(['p3'] if kind == 'T' else [])
    o = [f'* {kind} on {layer}, width {w:g} um, '+(f'length {length:g} um' if kind == 'line' else f'arm {length:g} um'+(f', stub {stub:g} um' if stub else '')+' (junction centre to pin)'),
         f'* valid from {f[0]:g} to {f[-1]:g} GHz; isolated line over a solid ground plane; gnd = that plane']
    o += ['* WARNING: '+t for t in P.in_range(m, kind, layer, w, length, [f[0], f[-1]])]
    o += [f".subckt {name} {' '.join(pins)} gnd"]
    if kind == 'line': o += line_body(m, layer, w, length, 'p1', 'p2', 'n')
    else:
        j = P.junction(m, kind, layer, w, f)
        for i, pin in enumerate(pins):
            x = (stub if (i == 2 and stub) else length)-arm; q = pin
            if x < -1e-9: raise SystemExit(f'the arm must be at least {arm:g} um, the arm of the trained block')
            if x > 1e-9: q = f'a{i+1}'; o += line_body(m, layer, w, x, pin, q, f'x{i+1}')
            o += emit(branch(j['R'][i], j['L'][i], f), q, 'c', f'j{i+1}')
        o += [f"Cj c gnd {np.interp(f[-1]/2, f, j['C']):.6g}"]
    return '\n'.join(o+[f'.ends {name}', '']), name

def write(path, m, kind, layer, w, length=None, stub=None, name=None):
    t, _ = subckt(m, kind, layer, w, length, stub, name); open(path, 'w').write(t)

RLGC_COLS = ['freq_GHz', 'R_ohm_per_um', 'L_H_per_um', 'G_S_per_um', 'C_F_per_um']

def write_rlgc(path, m, layer, w):
    """R, L, G, C per um of one line over the trained band, as CSV."""
    import pandas as pd
    f = np.array(m['freqs_GHz'], float); p = P.line_rlgc(m, layer, w, f)
    pd.DataFrame(dict(zip(RLGC_COLS, [f, p['R'], p['L'], p['G'], p['C']]))).to_csv(path, index=False)

def subckt_from_rlgc(path, length, name=None):
    """Line subcircuit straight from an RLGC table (CSV with RLGC_COLS), from this model or from any other tool."""
    import pandas as pd
    d = pd.read_csv(path).sort_values('freq_GHz'); miss = [c for c in RLGC_COLS if c not in d]
    if miss: raise SystemExit(f"{path}: missing column {', '.join(miss)}")
    if len(d) < 3 or d.freq_GHz.iloc[0] <= 0: raise SystemExit(f'{path}: need three or more frequencies, all above 0')
    f, *v = [d[c].to_numpy(float) for c in RLGC_COLS]; name = name or f'line_l{length:g}'.replace('.', 'p')
    return '\n'.join([f'* line from {path}, length {length:g} um', f'* valid from {f[0]:g} to {f[-1]:g} GHz', f'.subckt {name} p1 p2 gnd']
                     + rlgc_body(f, dict(zip('RLGC', v)), length, 'p1', 'p2', 'n')+[f'.ends {name}', '']), name

def main(argv=None):
    import argparse, json
    a = argparse.ArgumentParser(prog='rlgc spice', formatter_class=argparse.RawDescriptionHelpFormatter, description="""Write a library of SPICE subcircuits.

  python -m rlgc spice models/sg13g2.json --pieces pieces.csv -o wires.sp
  python -m rlgc spice --rlgc line.csv --length 110 -o line.sp

pieces.csv has one row per piece: kind (line, L, T), layer, width_um, length_um (for L and T the arm, junction centre to
pin; empty for the block itself), and optionally stub_um and name. The job lists in data/ have the same columns.""")
    a.add_argument('model', nargs='?'); a.add_argument('--pieces'); a.add_argument('--rlgc', help='CSV with '+', '.join(RLGC_COLS))
    a.add_argument('--length', type=float, help='um, with --rlgc'); a.add_argument('--name', help='subcircuit name, with --rlgc'); a.add_argument('-o', '--out', required=True)
    a = a.parse_args(argv); o = []
    if a.rlgc:
        if not a.length: raise SystemExit('--rlgc needs --length')
        o = [subckt_from_rlgc(a.rlgc, a.length, a.name)]
    elif a.model and a.pieces:
        import pandas as pd
        m = json.load(open(a.model)); get = lambda r, k: r[k] if k in r and r[k] == r[k] else None
        for r in pd.read_csv(a.pieces).to_dict('records'):
            o.append(subckt(m, get(r, 'kind') or 'line', r['layer'], r['width_um'], get(r, 'length_um'), get(r, 'stub_um'), get(r, 'name')))
        n = [x[1].lower() for x in o]; twice = {x for x in n if n.count(x) > 1}
        if twice: raise SystemExit(f"two pieces have the same name: {', '.join(sorted(twice))}")
    else: raise SystemExit('need a model and --pieces, or --rlgc and --length')
    open(a.out, 'w').write('\n'.join(t for t, _ in o)); print(f'wrote {a.out}:', ', '.join(n for _, n in o))
