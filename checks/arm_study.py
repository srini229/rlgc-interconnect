#!/usr/bin/env python3
"""How long must the arms of the L/T be?  python checks/arm_study.py models/sg13g2.json data/armstudy.csv
A: T blocks taken from EM runs with short to long arms; each block (10 um arms) is extended with predicted line and compared
   with the EM run that has the longest arms.
B: arm length of the lumped block itself, taken from the longest EM run."""
import json, sys
import numpy as np
from rlgc import common as K, predict as P
from rlgc.train import fit_junction
m = json.load(open(sys.argv[1])); d = K.read_csv(sys.argv[2]); F = K.freqs_of(d)
for (lay, w), g in d.groupby(['layer', 'width_um'], sort=False):
    g = g.sort_values('length_um').to_dict('records'); ref = g[-1]; f = K.row_freqs(ref, F); S = K.s_of(ref, f)
    def err(row, arm):
        q = dict(m, arm_um=arm); q['junctions'] = [fit_junction(row, f, q, arm)]
        j = q['junctions'][0]; return np.abs(P.predict_s(q, 'T', lay, w, ref['length_um'], f, ports=True)-S).max(), j
    print(f"{lay} w={w:g} um at {f.tolist()} GHz, compared with EM of a T with {ref['length_um']:g} um arms")
    for r in g:
        e, j = err(r, 10.); print(f"  A: EM arm {r['length_um']:4g} um: max |dS| {e:.4f}   excess in um of line: C {j['dC'][0]:+.2f}  L through {j['dL'][0][0]:+.2f}  L stub {j['dL'][2][0]:+.2f}")
    for a in (5, 10, 15, 20, 30, 40, 60): print(f"  B: lumped block with {a:3g} um arms: max |dS| {err(ref, float(a))[0]:.4f}")
