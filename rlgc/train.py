"""Fit the RLGC interconnect model from S-parameters in CSV files.

  python -m rlgc train data/lines.csv [data/stubs.csv ...] --out model.json [--test data/holdout.csv]

Works on any technology or EM tool: only the CSV is read (format: common.py).
For each layer and width it needs lines of at least two lengths, better three or more.

What is fitted
 1. Lines. All lengths of one layer and width share one line (R, L, G, C per um at each frequency) and one EM
    port (series R and L, shunt C), found together by least squares on the S-parameters. The port
    belongs to the EM setup, so it is removed from the result.
 2. Across width: log-log interpolation of R, L, C (and of the port) per layer.
 3. L and T: port and extra arm removed, then the excess R, L, C of the corner or junction over plain line.
"""
import argparse, json
import numpy as np
from scipy.optimize import least_squares
from . import common as K

def fit_group(rows, f, lmin):
    """Lines of one layer and width -> dict of R,L,G,C per um (per frequency), port, residual."""
    use = [r for r in rows if r['length_um'] >= lmin]
    if len({r['length_um'] for r in use}) < 2: use = rows
    if len({r['length_um'] for r in use}) < 2: raise SystemExit(f"{rows[0]['layer']} w={rows[0]['width_um']}: need two lengths")
    S = [K.s_of(r, f) for r in use]; ln = [r['length_um'] for r in use]; n = len(f)
    # start: difference of two lengths, in Z/Y of the short line approximation
    a, b = int(np.argmin(ln)), int(np.argmax(ln)); T = np.linalg.solve(K.s2abcd(S[a]), K.s2abcd(S[b]))
    ev = np.linalg.eigvals(T); g = np.abs(np.log(ev[:, 0]).imag)/(ln[b]-ln[a]); w = 2e9*np.pi*f
    v = np.median(w/np.maximum(g, 1e-12)); L0, C0 = 50/v, 1/(50*v)
    unit = np.array([1e-2, 1e-12, 1e-15, 1e-15])             # ohm/um, H/um, S/um, F/um
    x0 = np.concatenate([np.full(n, np.log(.5)), np.full(n, np.log(L0/unit[1])), np.zeros(n), np.full(n, np.log(C0/unit[3])), [0.1, 1., 1.]])
    def unpack(x):
        q = np.clip(x[:4*n].reshape(4, n), -12, 12)
        return np.exp(q[0])*unit[0], np.exp(q[1])*unit[1], q[2]*unit[2]*f, np.exp(q[3])*unit[3], (x[-3], x[-2]*1e-12, x[-1]*1e-15)
    def model(x, l):
        R, L, G, C, port = unpack(x)
        return K.abcd2s(K.port_abcd(port, f)@K.line_abcd(R, L, G, C, f, l)@K.port_abcd(port, f, True))
    # below 20 GHz the line is a small perturbation of a through: weight it up so that R and L are still seen
    wt = np.sqrt(np.maximum(1, 20/f))[:, None]
    def res(x):
        o = []
        for s, l in zip(S, ln):
            e = model(x, l)-s
            o += [(wt*e[:, 0, :]).ravel()]
        o = np.concatenate(o); return np.concatenate([o.real, o.imag])
    r = least_squares(res, x0, x_scale='jac', max_nfev=400, ftol=1e-12, xtol=1e-12, gtol=1e-14)
    R, L, G, C, port = unpack(r.x)
    err = {f"{q['length_um']:g}": float(np.abs(model(r.x, q['length_um'])-K.s_of(q, f)).max()) for q in rows}
    return dict(R=R, L=L, G=G, C=C, port=port, fit_error=err)

def fit_junction(row, f, model, arm):
    """L or T. The EM ports and all of each arm beyond `arm` are removed, the rest is read as a star: R, L in each arm,
    C at the centre. Stored is what the star has more (or less) than plain line of the same arms, as um of
    line: dR, dL per arm and dC. These lengths change about linearly with width, so few EM runs are enough."""
    f = K.row_freqs(row, f)
    from .predict import line_rlgc, port_of
    S = K.s_of(row, f); n = S.shape[-1]; lay, w = row['layer'], row['width_um']
    p = line_rlgc(model, lay, w, f); port = port_of(model, lay, w)
    a = [row['length_um']]*n
    if n == 3 and row['stub_um'] == row['stub_um']: a[2] = row['stub_um']
    inv = [np.linalg.inv(K.port_abcd(port, f)@K.line_abcd(p['R'], p['L'], p['G'], p['C'], f, x-arm)) for x in a]
    Z = K.s2z(K.terminate(S, inv)); om = 2e9*np.pi*f
    # series arms from the differences that matter for currents that flow through the junction (mutual inductance between
    # arms is absorbed there), then the centre from the current that all ports together send to ground
    if n == 3: zs = np.stack([Z[:, i, i]+Z[:, j, k]-Z[:, i, j]-Z[:, i, k] for i, j, k in ((0, 1, 2), (1, 0, 2), (2, 0, 1))], 1)
    else: zs = np.stack([Z[:, 0, 0]-Z[:, 0, 1], Z[:, 1, 1]-Z[:, 0, 1]], 1)
    y = 1/(1/np.linalg.inv(Z).sum((1, 2))-1/(1/zs).sum(1))
    ex = lambda v, k, m: ((v/p[k]-m*arm)).tolist()
    return dict(kind=row['kind'], layer=lay, width_um=w, em_arm_um=row['length_um'], freqs_GHz=f.tolist(), dC=ex(y.imag/om, 'C', n),
                dR=[ex(zs[:, i].real, 'R', 1) for i in range(n)], dL=[ex(zs[:, i].imag/om, 'L', 1) for i in range(n)])

def main(argv=None):
    a = argparse.ArgumentParser(prog='rlgc train', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('csv', nargs='+'); a.add_argument('--out', default='model.json'); a.add_argument('--test', nargs='*', default=[])
    a.add_argument('--arm', type=float, default=10., help='arm length of the L and T blocks, um (can also be changed later, with predict --arm)')
    a.add_argument('--min-length', type=float, default=20., help='lines shorter than this are not used in the fit, um '
                   '(their two EM ports couple directly); they are still reported')
    a = a.parse_args(argv)
    d = K.read_csv(a.csv); f = K.freqs_of(d); ln = d[d.kind == 'line']
    m = dict(format='rlgc-1', freqs_GHz=f.tolist(), units='R ohm/um, L H/um, G S/um, C F/um, port [ohm, H, F]', layers={}, junctions=[],
             source=a.csv, arm_um=a.arm)
    for lay, g in ln.groupby('layer', sort=False):
        W = sorted(float(w) for w in g.width_um.unique()); e = dict(width_um=W, length_um=[float(g.length_um.min()), float(g.length_um.max())])
        fits = [fit_group(g[g.width_um == w].to_dict('records'), f, a.min_length) for w in W]
        for k in ('R', 'L', 'G', 'C'): e[k] = [x[k].tolist() for x in fits]
        e['port'] = [[float(v) for v in x['port']] for x in fits]
        e['fit_error'] = [x['fit_error'] for x in fits]; m['layers'][lay] = e
        for w, x in zip(W, fits):
            i = int(np.argmin(abs(f-80)))
            print(f"{lay:10s} w={w:<5g} at {f[i]:g} GHz: R={x['R'][i]*1e3:.1f} mohm/um  L={x['L'][i]*1e12:.3f} pH/um  C={x['C'][i]*1e15:.3f} fF/um  "
                  f"Zc={np.sqrt(x['L'][i]/x['C'][i]):.1f} ohm | port {x['port'][0]:.2f} ohm {x['port'][1]*1e12:.2f} pH {x['port'][2]*1e15:.2f} fF | max |dS| by length "
                  + ' '.join(f'{k}:{v:.4f}' for k, v in x['fit_error'].items()))
    for r in d[d.kind != 'line'].to_dict('records'): m['junctions'].append(fit_junction(r, f, m, a.arm))
    json.dump(m, open(a.out, 'w'), indent=1, default=float); print('wrote', a.out)
    if a.test:
        from .predict import evaluate
        evaluate(m, K.read_csv(a.test))
