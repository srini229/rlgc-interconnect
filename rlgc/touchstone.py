"""Add one Touchstone file (.s2p, .s3p) as a row to a training CSV, for data that come from another EM tool.

  python -m rlgc touchstone out.csv line.s2p --kind line --layer M9 --width 4 --length 120 [--freqs 1,20,40,80,100,120]

The file must have a real reference impedance; the row is written for the reference Z0 of common.py."""
import argparse, os, re
import numpy as np, pandas as pd
from . import common as K

def read(path):
    """Frequencies in GHz, S[f, i, j] and the reference impedance of a Touchstone 1 file."""
    n = int(re.search(r'\.s(\d+)p$', path.lower())[1]); unit, fmt, z = 1., 'MA', 50.; v = []
    for t in open(path):
        t = t.split('!')[0].strip()
        if t.startswith('#'):
            q = t[1:].upper().split(); unit = {'HZ': 1e-9, 'KHZ': 1e-6, 'MHZ': 1e-3, 'GHZ': 1.}[next((x for x in q if x.endswith('HZ')), 'GHZ')]
            fmt = next((x for x in q if x in ('MA', 'DB', 'RI')), 'MA'); z = float(q[q.index('R')+1]) if 'R' in q else 50.
        elif t.startswith('['): raise SystemExit('Touchstone 2 files are not supported')
        else: v += [float(x) for x in t.split()]
    v = np.array(v).reshape(-1, 1+2*n*n); a, b = v[:, 1::2], v[:, 2::2]
    s = a+1j*b if fmt == 'RI' else (10**(a/20) if fmt == 'DB' else a)*np.exp(1j*np.radians(b))
    s = s.reshape(-1, n, n)
    return v[:, 0]*unit, s.swapaxes(1, 2) if n == 2 else s, z          # two-ports are stored as S11 S21 S12 S22

def main(argv=None):
    a = argparse.ArgumentParser(prog='rlgc touchstone', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('csv'); a.add_argument('file'); a.add_argument('--kind', default='line', choices=['line', 'L', 'T']); a.add_argument('--layer', required=True)
    a.add_argument('--width', type=float, required=True); a.add_argument('--length', type=float, required=True); a.add_argument('--stub', type=float); a.add_argument('--freqs')
    a = a.parse_args(argv); f, S, z = read(a.file); S = K.z2s(K.s2z(S, z))
    r = dict(kind=a.kind, layer=a.layer, width_um=a.width, length_um=a.length)
    if a.stub: r['stub_um'] = a.stub
    for x in ([float(q) for q in a.freqs.split(',')] if a.freqs else f):
        k = int(np.argmin(abs(f-x)))
        if abs(f[k]-x) > 1e-6*max(x, 1): raise SystemExit(f'{x:g} GHz is not in {a.file}')
        for i in range(S.shape[1]):
            for j in range(S.shape[1]): r[f'S{i+1}{j+1}_re_{x:g}GHz'], r[f'S{i+1}{j+1}_im_{x:g}GHz'] = S[k, i, j].real, S[k, i, j].imag
    d = pd.DataFrame([r])
    if os.path.exists(a.csv): d = pd.concat([pd.read_csv(a.csv), d], ignore_index=True)
    d.to_csv(a.csv, index=False)
