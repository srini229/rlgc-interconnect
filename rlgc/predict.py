"""Predict the RLGC equivalent, S-parameters and a SPICE subcircuit of an interconnect piece.

  python -m rlgc predict model.json --kind line --layer TopMetal2 --width 6 --length 110 --freq 40,80,100
  python -m rlgc predict model.json --kind T --layer Metal5 --width 4 --freq 80 --spice t.sp
  python -m rlgc predict model.json --csv data/holdout.csv          compare with EM rows (same CSV format)

Only model.json is needed (written by rlgc train).
"""
import argparse, json
import numpy as np
from . import common as K

def interp(x, y, q):
    """Shape-preserving interpolation through the points; straight continuation outside."""
    from scipy.interpolate import PchipInterpolator
    x, y, q = np.asarray(x, float), np.asarray(y, float), np.asarray(q, float)
    if len(x) == 1: return np.broadcast_to(y[0], q.shape+y.shape[1:]).copy()
    if len(x) == 2: return y[0]+(q-x[0]).reshape(q.shape+(1,)*(y.ndim-1))*(y[1]-y[0])/(x[1]-x[0])
    p = PchipInterpolator(x, y, axis=0); c = np.clip(q, x[0], x[-1])
    return p(c)+p(c, 1)*(q-c).reshape(q.shape+(1,)*(y.ndim-1))

def layer_of(m, layer):
    if layer not in m['layers']: raise SystemExit(f"layer {layer!r} is not in the model: {', '.join(m['layers'])}")
    return m['layers'][layer]

def line_rlgc(m, layer, w, f):
    """R, L, G, C per um at frequencies f (GHz)."""
    e = layer_of(m, layer); lw = np.log(e['width_um']); f = np.atleast_1d(np.asarray(f, float)); fm = np.sqrt(m['freqs_GHz']); o = {}
    for k in 'RLC': o[k] = np.exp(interp(fm, interp(lw, np.log(e[k]), np.log(w)), np.sqrt(f)))
    o['G'] = interp(fm, interp(lw, e['G'], np.log(w)), np.sqrt(f)); return o

def port_of(m, layer, w):
    e = layer_of(m, layer); lw = np.log(e['width_um'])
    return tuple(float(v) for v in interp(lw, e['port'], np.log(w)))

def junction(m, kind, layer, w, f):
    """Star network of an L or T: R[arm], L[arm] in series, C and G at the centre, at frequencies f."""
    J = sorted([j for j in m['junctions'] if j['kind'] == kind and j['layer'] == layer], key=lambda j: j['width_um'])
    if not J: raise SystemExit(f'no {kind} for layer {layer} in the model')
    f = np.atleast_1d(np.asarray(f, float)); W = [j['width_um'] for j in J]
    p = line_rlgc(m, layer, w, f); a = m['arm_um']; n = len(J[0]['dL'])
    def g(k):                       # excess at each trained width, brought to f, then across width
        v = np.array([interp(np.sqrt(j['freqs_GHz']), np.moveaxis(np.array(j[k]), -1, 0), np.sqrt(np.clip(f, j['freqs_GHz'][0], j['freqs_GHz'][-1]))) for j in J])
        return np.moveaxis(interp(W, v, w), 0, -1)
    return dict(C=p['C']*(n*a+g('dC')), G=p['G']*n*a, R=p['R']*(a+g('dR')), L=p['L']*(a+g('dL')), arm_um=a)

def junction_s(j, f):
    om = 2e9*np.pi*np.asarray(f, float); zc = 1/(j['G']+1j*om*j['C']); n = len(j['R'])
    Z = np.repeat(np.repeat(zc[:, None, None], n, 1), n, 2)
    for i in range(n): Z[:, i, i] += j['R'][i]+1j*om*j['L'][i]
    return K.z2s(Z)

def predict_s(m, kind, layer, w, length, f, stub=None, ports=False):
    """S-parameters. L, T: `length` is the arm; longer arms than the block are extended with predicted line.
    ports=True adds the EM ports, to compare with raw EM data."""
    f = np.atleast_1d(np.asarray(f, float)); p = line_rlgc(m, layer, w, f); ln = lambda l: K.line_abcd(p['R'], p['L'], p['G'], p['C'], f, l)
    P = [K.port_abcd(port_of(m, layer, w), f, r) for r in (False, True)] if ports else [np.eye(2), np.eye(2)]
    if kind == 'line': return K.abcd2s(P[0]@ln(length)@P[1])
    j = junction(m, kind, layer, w, f); n = len(j['R']); a = [length]*n
    if stub is not None and stub == stub and n == 3: a[2] = stub
    return K.terminate(junction_s(j, f), [P[0]@ln(x-j['arm_um']) for x in a])

def in_range(m, kind, layer, w, length, f):
    e = layer_of(m, layer); o = []
    if not e['width_um'][0] <= w <= e['width_um'][-1]: o.append(f"width {w:g} um is outside the trained {e['width_um'][0]:g} to {e['width_um'][-1]:g} um")
    if kind == 'line' and not e['length_um'][0] <= length <= e['length_um'][1]: o.append(f"length {length:g} um is outside the trained {e['length_um'][0]:g} to {e['length_um'][1]:g} um")
    if kind != 'line':
        J = [j['width_um'] for j in m['junctions'] if j['kind'] == kind and j['layer'] == layer]
        if J and not min(J) <= w <= max(J): o.append(f'the {kind} was trained from {min(J):g} to {max(J):g} um width; its corner correction is extrapolated')
        if m['arm_um'] <= w/2: o.append(f"the {m['arm_um']:g} um arm ends inside the junction of a {w:g} um line; use a longer --arm")
    F = m['freqs_GHz']
    if min(f) < F[0] or max(f) > F[-1]: o.append(f'frequency outside the trained {F[0]:g} to {F[-1]:g} GHz')
    return o

def evaluate(m, d, quiet=False):
    """Compare with EM rows. Ports are added to the prediction, so the EM data stay untouched."""
    f = K.freqs_of(d); F = f; rows = []
    for r in d.to_dict('records'):
        f = K.row_freqs(r, F); S = K.s_of(r, f); P = predict_s(m, r['kind'], r['layer'], r['width_um'], r['length_um'], f, r['stub_um'], ports=True)
        e = np.abs(P-S).reshape(len(f), -1).max(1); rows.append((r, e))
        if not quiet: print(f"{r['kind']:4s} {r['layer']:10s} w={r['width_um']:<5g} l={r['length_um']:<5g} max |dS|: "+'  '.join(f'{x:g}GHz {v:.4f}' for x, v in zip(f, e)))
    if not quiet:
        E = np.concatenate([e for _, e in rows]); print(f'over all rows and frequencies: median {np.median(E):.4f}, worst {E.max():.4f}')
    return F, rows

def main(argv=None):
    a = argparse.ArgumentParser(prog='rlgc predict', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('model'); a.add_argument('--kind', default='line', choices=['line', 'L', 'T']); a.add_argument('--layer')
    a.add_argument('--width', type=float); a.add_argument('--length', type=float, help='um; for L and T the arm (default: the block itself)')
    a.add_argument('--arm', type=float, help='arm length of the L or T block itself, um (default: from training)')
    a.add_argument('--stub', type=float); a.add_argument('--freq', default='40,80,100'); a.add_argument('--csv', nargs='+')
    a.add_argument('--spice', help='write a SPICE subcircuit to this file'); a.add_argument('--name', help='subcircuit name')
    a.add_argument('--rlgc', help='lines: write R, L, G, C per um over the whole trained band to this CSV')
    a = a.parse_args(argv); m = json.load(open(a.model))
    if a.arm: m['arm_um'] = a.arm
    if a.csv: evaluate(m, K.read_csv(a.csv)); return
    if a.layer is None and len(m['layers']) == 1: a.layer = next(iter(m['layers']))
    if a.layer is None or a.width is None or (a.kind == 'line' and a.length is None): raise SystemExit('need --layer, --width and, for a line, --length')
    f = np.array([float(x) for x in a.freq.split(',')]); arm = m['arm_um']
    if a.kind != 'line' and a.length is None: a.length = arm
    for t in in_range(m, a.kind, a.layer, a.width, a.length, f): print('WARNING:', t)
    if a.kind == 'line':
        p = line_rlgc(m, a.layer, a.width, f)
        print('freq_GHz  R_ohm     L_pH      G_uS      C_fF      Zc_ohm  (totals for this length)')
        for i, x in enumerate(f): print(f"{x:<8g}  {p['R'][i]*a.length:<8.4g}  {p['L'][i]*a.length*1e12:<8.4g}  {p['G'][i]*a.length*1e6:<8.3g}  {p['C'][i]*a.length*1e15:<8.4g}  {np.sqrt(p['L'][i]/p['C'][i]):<.4g}")
    else:
        j = junction(m, a.kind, a.layer, a.width, f)
        print(f"{a.kind} block, arm {j['arm_um']:g} um: series R, L in each arm, C at the centre")
        for i, x in enumerate(f): print(f"{x:g} GHz: C={j['C'][i]*1e15:.4g} fF  "+'  '.join(f"arm{n+1} R={j['R'][n][i]:.4g} ohm L={j['L'][n][i]*1e12:.4g} pH" for n in range(len(j['R']))))
    S = predict_s(m, a.kind, a.layer, a.width, a.length, f, a.stub)
    for i, x in enumerate(f): print(f'S at {x:g} GHz:', '  '.join(f'S{p+1}{q+1}={S[i, p, q].real:+.4f}{S[i, p, q].imag:+.4f}j' for p in range(S.shape[1]) for q in range(p, S.shape[1])))
    if a.rlgc:
        from . import spice; spice.write_rlgc(a.rlgc, m, a.layer, a.width); print('wrote', a.rlgc)
    if a.spice:
        from . import spice; spice.write(a.spice, m, a.kind, a.layer, a.width, a.length, a.stub, a.name); print('wrote', a.spice)
