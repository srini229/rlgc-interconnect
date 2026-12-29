#!/usr/bin/env python3
"""The demo from end to end: annotate the amplifier three ways, simulate each in ngspice, compare, plot.

  export PDK_ROOT=/path/to/IHP-Open-PDK PDK=ihp-sg13g2
  python examples/ihp_sg13g2/run_demo.py

ideal     amp.sp as drawn: ideal inductors, perfect wires
wires     amp.sp with its *rlgc lines carried out
symbols   amp_symbols.sch, the same circuit drawn with the interconnect symbols (only if xschem is installed)
Writes results/: the annotated netlists, sparam.csv and sparam.png."""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import rlgc
from rlgc.annotate import annotate, netlist_of, table
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results'); MODEL = os.path.join(HERE, '..', '..', 'models', 'sg13g2.json')

def simulate(text, models):
    """S-parameters written by the .control block of the netlist: f in GHz and S[f, i, j]."""
    with tempfile.TemporaryDirectory() as d:
        open(d+'/.spiceinit', 'w').write(f'setcs sourcepath = ( {models} )\n'); open(d+'/n.sp', 'w').write(text)
        r = subprocess.run(['ngspice', '-b', 'n.sp'], cwd=d, capture_output=True, text=True)
        if not os.path.exists(d+'/sparam.txt'): raise SystemExit('ngspice failed:\n'+r.stdout[-2000:]+r.stderr[-2000:])
        a = np.loadtxt(d+'/sparam.txt')
    s = [a[:, 3*k+1]+1j*a[:, 3*k+2] for k in range(4)]                          # columns: f re im, for S11 S21 S12 S22
    return a[:, 0]/1e9, np.array([[s[0], s[2]], [s[1], s[3]]]).transpose(2, 0, 1)

def mu(S):
    d = np.linalg.det(S); return (1-abs(S[:, 0, 0])**2)/(abs(S[:, 1, 1]-d*S[:, 0, 0].conj())+abs(S[:, 0, 1]*S[:, 1, 0]))

def main():
    if not os.environ.get('PDK_ROOT'): raise SystemExit('set PDK_ROOT to the folder that holds ihp-sg13g2')
    os.environ.setdefault('PDK', 'ihp-sg13g2'); models = os.path.join(os.environ['PDK_ROOT'], os.environ['PDK'], 'libs.tech/ngspice/models')
    m = rlgc.load(MODEL); os.makedirs(OUT, exist_ok=True); amp = open(HERE+'/amp.sp').read(); T = {}
    T['ideal'] = annotate(amp, m, HERE, [models], ideal=True)[0]
    T['wires'], pieces, notes = annotate(amp, m, HERE, [models]); print(table(pieces, m, 80.)); [print('NOTE:', n) for n in notes]
    if shutil.which('xschem'): T['symbols'] = annotate(netlist_of(HERE+'/amp_symbols.sch').replace(HERE+'/', ''), m, HERE, [models])[0]
    else: print('xschem not found: the schematic version is skipped')
    for k, t in T.items(): open(f'{OUT}/amp_{k}.sp', 'w').write(t)
    with ThreadPoolExecutor(3) as ex: R = dict(zip(T, ex.map(lambda t: simulate(t, models), T.values())))
    db = lambda x: 20*np.log10(abs(x)); f = R['ideal'][0]; print(f"\n{'':8s} {'S21 at 80 GHz':>14s} {'S11':>7s} {'S22':>7s} {'peak S21':>9s} {'at GHz':>7s} {'least mu':>9s}")
    for k, (f, S) in R.items():
        i = int(np.argmin(abs(f-80))); g = db(S[:, 1, 0]); p = int(np.argmax(g)); print(f'{k:8s} {g[i]:14.2f} {db(S[i, 0, 0]):7.1f} {db(S[i, 1, 1]):7.1f} {g[p]:9.2f} {f[p]:7.1f} {min(mu(S).min(), mu(S.transpose(0, 2, 1)).min()):9.2f}')
    if 'symbols' in R:
        e = abs(R['symbols'][1]-R['wires'][1]).max(); print(f'comment lines against symbols: largest |dS| {e:.1e}')
        if e > 1e-4: raise SystemExit('the two versions of the annotated circuit differ')
    np.savetxt(OUT+'/sparam.csv', np.column_stack([f]+[db(R[k][1][:, i, j]) for k in ('ideal', 'wires') for i, j in ((1, 0), (0, 0), (1, 1))]), delimiter=',', fmt='%.4f', comments='',
               header='freq_GHz,'+','.join(f'{s}_dB_{k}' for k in ('ideal', 'wires') for s in ('S21', 'S11', 'S22')))
    try: import matplotlib
    except ImportError: print('matplotlib not found: no figure'); return
    matplotlib.use('Agg'); import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.titlelocation': 'left'})
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.8), layout='constrained')
    for a, (i, j), t in zip(ax, ((1, 0), (0, 0), (1, 1)), ('Gain |S21|', 'Input match |S11|', 'Output match |S22|')):
        for k, c, s, n in (('ideal', '#555555', '--', 'as drawn, ideal'), ('wires', '#D55E00', '-', 'with predicted wires')): a.plot(f, db(R[k][1][:, i, j]), color=c, ls=s, lw=1.8, label=n)
        a.set(title=t, xlabel='Frequency (GHz)', ylabel='dB', xlim=(f[0], f[-1])); a.grid(alpha=.25)
    ax[0].legend(frameon=False, loc='lower center'); fig.savefig(OUT+'/sparam.png', dpi=150)

if __name__ == '__main__': main()
