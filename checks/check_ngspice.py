#!/usr/bin/env python3
"""Run the exported subcircuits in ngspice and compare their S-parameters with the model and, where given, with EM.

  python checks/check_ngspice.py models/sg13g2.json data/holdout.csv data/composed.csv

One .ac run per driven port: every port has a 50 ohm source resistor. EM ports are added to the ngspice result by the
same small L-C as in the model, so that the EM rows are compared as they are."""
import json, os, subprocess, sys, tempfile
import numpy as np
from rlgc import common as K, predict as P, spice

def ng_s(text, name, n, f):
    """S-parameters of a subcircuit from ngspice at frequencies f (GHz)."""
    S = np.zeros((len(f), n, n), complex); td = tempfile.mkdtemp()
    for j in range(n):
        c = ['* s-parameters', text, 'X1 '+' '.join(f'n{i+1}' for i in range(n))+f' 0 {name}']
        c += [f"V{i+1} s{i+1} 0 dc 0 ac {2 if i == j else 0}\nRS{i+1} s{i+1} n{i+1} 50" for i in range(n)]
        c += ['.control', 'set wr_singlescale', 'set wr_vecnames', 'option numdgt=12']
        for k, x in enumerate(f): c += [f'ac lin 1 {x:g}g {x:g}g', f'wrdata {td}/o{k} '+' '.join(f'v(n{i+1})' for i in range(n))]
        c += ['quit', '.endc', '.end']; open(f'{td}/t.cir', 'w').write('\n'.join(c))
        r = subprocess.run(['ngspice', '-b', f'{td}/t.cir'], capture_output=True, text=True)
        for k in range(len(f)):
            try: v = np.loadtxt(f'{td}/o{k}', skiprows=1).ravel()[1:]
            except OSError: raise SystemExit(r.stdout[-1500:]+r.stderr[-1500:])
            for i in range(n): S[k, i, j] = v[2*i]+1j*v[2*i+1]-(i == j)
    return S

def main():
    m = json.load(open(sys.argv[1])); d = K.read_csv(sys.argv[2:]); F = K.freqs_of(d); a = []; b = []
    print('largest |dS| over the frequencies    ngspice - model   ngspice - EM')
    for r in d.to_dict('records'):
        f = K.row_freqs(r, F); lay, w, l, st = r['layer'], r['width_um'], r['length_um'], r['stub_um']; st = None if st != st else st
        t, name = spice.subckt(m, r['kind'], lay, w, l, st); n = 3 if r['kind'] == 'T' else 2; N = ng_s(t, name, n, f)
        e1 = np.abs(N-P.predict_s(m, r['kind'], lay, w, l, f, st)).max()
        q = K.terminate(N, [K.port_abcd(P.port_of(m, lay, w), f)]*n); e2 = np.abs(q-K.s_of(r, f)).max(); a.append(e1); b.append(e2)
        print(f"{r['kind']:4s} {lay:10s} w={w:<5g} l={l:<5g}{'' if st is None else f' stub={st:g}':10s}  {e1:12.4f} {e2:15.4f}")
    print(f'worst: {max(a):.4f} against the model, {max(b):.4f} against EM')

if __name__ == '__main__': main()
