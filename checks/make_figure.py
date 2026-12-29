#!/usr/bin/env python3
"""Figure: predicted and EM S-parameters over length, held-out lines, and the model comparison.
python checks/make_figure.py models/sg13g2.json data/lines.csv data/holdout.csv model_comparison.csv figure.png"""
import json, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from rlgc import common as K, predict as P
m = json.load(open(sys.argv[1])); tr, te = K.read_csv(sys.argv[2]), K.read_csv(sys.argv[3]); mc = pd.read_csv(sys.argv[4], index_col=0)
plt.rcParams.update({'font.size': 10, 'axes.titlesize': 11, 'axes.labelsize': 10, 'legend.fontsize': 9, 'xtick.labelsize': 9, 'ytick.labelsize': 9,
                     'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'axes.titlelocation': 'left'})
fig, ax = plt.subplots(1, 3, figsize=(13, 4.2), layout='constrained', gridspec_kw=dict(width_ratios=[1.1, 1, 1]))
F = K.freqs_of(tr); lay, w = 'TopMetal2', 8; g = tr[(tr.layer == lay) & (tr.width_um == w)].sort_values('length_um'); x = np.linspace(2, 300, 100)
for f, c, mk in ((40, '#0072B2', 'o'), (80, '#D55E00', 's'), (100, '#555555', '^')):
    y = [20*np.log10(abs(P.predict_s(m, 'line', lay, w, l, [f], ports=True)[0, 1, 0])) for l in x]
    i = list(F).index(f); s = [20*np.log10(abs(K.s_of(r, F)[i, 1, 0])) for r in g.to_dict('records')]
    ax[0].plot(x, y, color=c, lw=1.5); ax[0].plot(g.length_um, s, mk, color=c, ms=5.5, mfc='white', mew=1.4, label=f'{f} GHz')
ax[0].set(xlabel='Line length (µm)', ylabel='Transmission |S21| (dB)', title=f'{lay}, {w} µm wide: model (lines), EM (markers)'); ax[0].legend(); ax[0].grid(alpha=.25)
S, Q = [], []
for r in te.to_dict('records'):
    s = K.s_of(r, F); p = P.predict_s(m, 'line', r['layer'], r['width_um'], r['length_um'], F, ports=True); S.append(s); Q.append(p)
S, Q = np.array(S), np.array(Q)
for (i, j), c, mk in (((0, 0), '#0072B2', 'o'), ((1, 0), '#D55E00', '^')):
    ax[1].plot(abs(S[:, :, i, j]).ravel(), abs(Q[:, :, i, j]).ravel(), mk, color=c, ms=5, mfc='none', label=f'|S{i+1}{j+1}|')
ax[1].plot([0, 1], [0, 1], color='#888888', lw=1, zorder=0); ax[1].set(xlabel='EM', ylabel='Predicted', title=f'{len(te)} lines not used in training, {len(F)} frequencies'); ax[1].legend(); ax[1].grid(alpha=.25)
mc = mc.sort_values('median', ascending=False); y = np.arange(len(mc)); foc = ['RLGC' in k for k in mc.index]
ax[2].hlines(y, mc['median'], mc['worst'], color='#BBBBBB', lw=2, zorder=0)
ax[2].scatter(mc['median'], y, c=['#D55E00' if q else '#555555' for q in foc], s=40, label='median'); ax[2].scatter(mc['worst'], y, marker='D', facecolors='white', edgecolors=['#D55E00' if q else '#555555' for q in foc], s=36, label='worst')
ax[2].set_yticks(y, [k.replace(' (train.py)', '') for k in mc.index]); ax[2].set_xscale('log'); ax[2].set(xlabel='Error on those lines, largest |ΔS| (lower = better)', title='Model types compared'); ax[2].grid(alpha=.25, axis='x')
ax[2].margins(y=.12); ax[2].legend(loc='upper left', bbox_to_anchor=(0, .3))
fig.savefig(sys.argv[5], dpi=170)
