#!/usr/bin/env python3
"""Which model predicts best? All candidates get the same training CSV and are judged on the same held-out EM rows.

  python checks/ml_compare.py data/lines.csv data/holdout.csv

Candidates that learn the raw S-parameters directly from (layer, log width, length): linear interpolation, Gaussian
process, random forest, small neural net. Against: rlgc train, which knows that a line is a line."""
import sys, warnings, json, subprocess, os, tempfile
import numpy as np, pandas as pd
from rlgc import common as K, predict as P
warnings.filterwarnings('ignore')

def main():
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, WhiteKernel, ConstantKernel
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.neural_network import MLPRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.compose import TransformedTargetRegressor
    from scipy.interpolate import RegularGridInterpolator
    tr, te = K.read_csv(sys.argv[1]), K.read_csv(sys.argv[2]); f = K.freqs_of(tr)
    tr, te = tr[tr.kind == 'line'], te[te.kind == 'line']; layers = list(tr.layer.unique())
    X = lambda d: np.column_stack([np.log(d.width_um), d.length_um/100., np.log(d.length_um)])
    def Y(d):
        S = np.array([K.s_of(r, f) for r in d.to_dict('records')]); return np.stack([S[:, :, 0, 0].real, S[:, :, 0, 0].imag, S[:, :, 1, 0].real, S[:, :, 1, 0].imag], 1).reshape(len(d), -1)
    def err(p, d):
        e = (p-Y(d)).reshape(len(d), 4, len(f)); return np.maximum(np.hypot(e[:, 0], e[:, 1]), np.hypot(e[:, 2], e[:, 3]))
    mk = {'Gaussian process': lambda: make_pipeline(StandardScaler(), TransformedTargetRegressor(GaussianProcessRegressor(ConstantKernel(1.)*RBF([1.]*3, (.05, 1e3))+WhiteKernel(1e-6, (1e-10, 1e-2)), n_restarts_optimizer=2, random_state=0), transformer=StandardScaler())),
          'random forest': lambda: RandomForestRegressor(400, random_state=0),
          'neural net': lambda: make_pipeline(StandardScaler(), TransformedTargetRegressor(MLPRegressor(hidden_layer_sizes=(32, 32), solver='lbfgs', alpha=1e-4, max_iter=5000, random_state=0), transformer=StandardScaler()))}
    out = {}
    def per_layer(fun):
        E = np.full((len(te), len(f)), np.nan)
        for l in layers:
            a, b = tr[tr.layer == l], te[(te.layer == l).values]
            if len(b): E[(te.layer == l).values] = err(fun(a, b), b)
        return E
    for k, g in mk.items(): out[k] = per_layer(lambda a, b: g().fit(X(a), Y(a)).predict(X(b)))
    def grid(a, b):
        W, L = np.sort(a.width_um.unique()), np.sort(a.length_um.unique()); a = a.sort_values(['width_um', 'length_um'])
        return RegularGridInterpolator((np.log(W), L), Y(a).reshape(len(W), len(L), -1), bounds_error=False, fill_value=None)(np.column_stack([np.log(b.width_um), b.length_um]))
    out['linear interpolation of S'] = per_layer(grid)
    t = tempfile.mktemp(suffix='.json'); subprocess.run([sys.executable, '-m', 'rlgc', 'train', sys.argv[1], '--out', t], check=True, stdout=subprocess.DEVNULL)
    m = json.load(open(t)); out['RLGC line model (rlgc train)'] = np.array([e for _, e in P.evaluate(m, te, quiet=True)[1]])
    print(f'{len(tr)} training rows, {len(te)} held-out rows. Error = largest |S_predicted - S_EM| of S11, S21 per row and frequency.')
    print(f"{'model':30s} {'median':>8s} {'worst':>8s}   worst per frequency {f.tolist()}")
    for k, e in sorted(out.items(), key=lambda q: np.median(q[1])): print(f'{k:30s} {np.median(e):8.4f} {e.max():8.4f}   {np.round(e.max(0), 4).tolist()}')
    pd.DataFrame({k: [np.median(e), e.max()] for k, e in out.items()}, index=['median', 'worst']).T.to_csv('checks/model_comparison.csv')

if __name__ == '__main__': main()
