#!/usr/bin/env python3
"""Prints the numbers of docs/extraction/README.md, from the EM rows in data/.   python docs/extraction/example.py

One line, TopMetal2, 8 um wide, at 100 GHz, in two lengths (60 and 150 um); then the T junction, 12 um wide, at 40 GHz.
Written out step by step on purpose. rlgc/train.py does the same for all lengths and frequencies together."""
import os
import numpy as np
from rlgc import common as K, load, predict as P
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); Z0 = 50.
D = K.read_csv([ROOT+'/data/lines.csv', ROOT+'/data/stubs.csv', ROOT+'/data/holdout.csv']); M = load(ROOT+'/models/sg13g2.json')
c = lambda z, n=4: f'{z.real:+.{n}f}{z.imag:+.{n}f}j'

def s_row(kind, layer, width, length, f):
    r = D[(D.kind == kind) & (D.layer == layer) & (D.width_um == width) & (D.length_um == length)].to_dict('records')[0]; return K.s_of(r, [f])[0]

def abcd(S):
    s11, s12, s21, s22 = S.ravel()
    return np.array([[(1+s11)*(1-s22)+s12*s21, Z0*((1+s11)*(1+s22)-s12*s21)], [((1-s11)*(1-s22)-s12*s21)/Z0, (1-s11)*(1+s22)+s12*s21]])/(2*s21)

def rlgc(g, zc, w):
    a, b = g*zc, g/zc; return a.real*1e3, a.imag/w*1e12, b.real*1e6, b.imag/w*1e15          # mohm, pH, uS, fF per um
show = lambda q: 'R = {:.2f} mohm/um   L = {:.4f} pH/um   G = {:.3f} uS/um   C = {:.4f} fF/um'.format(*q)

def line():
    lay, W, f = 'TopMetal2', 8, 100.; w = 2e9*np.pi*f; l1, l2 = 60, 150; S1, S2 = s_row('line', lay, W, l1, f), s_row('line', lay, W, l2, f)
    print(f'LINE {lay}, {W} um, {f:g} GHz, w = {w:.4e} rad/s\n1. S from the CSV')
    for l, S in ((l1, S1), (l2, S2)): print(f'   {l:3d} um: S11 = {c(S[0, 0])}   S21 = {c(S[1, 0])}')
    A1, A2 = abcd(S1), abcd(S2); print('2. ABCD')
    for l, A in ((l1, A1), (l2, A2)): print(f'   {l:3d} um: A = {c(A[0, 0])}   B = {c(A[0, 1], 3)} ohm   C = {c(A[1, 0]*1e3, 3)} mS   D = {c(A[1, 1])}')
    g = np.arccosh((A1[0, 0]+A1[1, 1])/2)/l1; z = np.sqrt(A1[0, 1]/A1[1, 0]); g = g if g.real > 0 else -g
    print(f'   the 60 um line taken as a plain line: gamma = {g.real*1e6:.1f} + {g.imag*1e6:.1f}j 1/m   Zc = {c(z, 2)}\n   {show(rlgc(g, z, w))}')
    Q = A2@np.linalg.inv(A1); t = np.trace(Q)/2; g = np.arccosh(t); g = (g if g.real > 0 else -g)/(l2-l1)
    print(f'3. gamma: half the trace of A2 inv(A1) = {c(t, 5)}, over {l2-l1} um: gamma = {g.real*1e6:.1f} + {g.imag*1e6:.1f}j 1/m, {g.real*8.686e3:.3f} dB/mm, wavelength {2*np.pi/g.imag:.0f} um')
    print('4. gamma from step 3, Zc = sqrt(B/C)')
    for l, A in ((l1, A1), (l2, A2)): z = np.sqrt(A[0, 1]/A[1, 0]); print(f'   {l:3d} um: Zc = {c(z, 2)}   {show(rlgc(g, z, w))}')
    i = M['layers'][lay]['width_um'].index(W); port = Rp, Lp, Cp = M['layers'][lay]['port'][i]; zp, yp = Rp+1j*w*Lp, 1j*w*Cp
    print(f'5. port from the fit: Rp = {Rp:.3f} ohm, Lp = {Lp*1e12:.2f} pH, Cp = {Cp*1e15:.2f} fF: zp = {c(zp, 3)} ohm, yp = {c(yp*1e3, 3)} mS')
    P1 = np.array([[1+zp*yp, zp], [yp, 1]]); P2 = np.array([[1, zp], [yp, 1+zp*yp]])
    for l, A in ((l1, A1), (l2, A2)):
        T = np.linalg.inv(P1)@A@np.linalg.inv(P2); z = np.sqrt(T[0, 1]/T[1, 0]); gl = np.arccosh((T[0, 0]+T[1, 1])/2); gl = (gl if gl.real > 0 else -gl)/l
        print(f'   {l:3d} um: Zc = {c(z, 2)}   gamma = {gl.real*1e6:.1f} + {gl.imag*1e6:.1f}j   {show(rlgc(gl, z, w))}')
    q = P.line_rlgc(M, lay, W, f); print('6. least squares over 20 to 300 um:', show([q['R'][0]*1e3, q['L'][0]*1e12, q['G'][0]*1e6, q['C'][0]*1e15]))
    S = s_row('line', lay, W, 35, f); X = P.predict_s(M, 'line', lay, W, 35, [f], ports=True)[0]
    print(f'   check, 35 um, not in the training data: S11 = {c(X[0, 0])}, EM {c(S[0, 0])};  S21 = {c(X[1, 0])}, EM {c(S[1, 0])};  largest |dS| {abs(X-S).max():.4f}')
    return q

def width(f=100.):
    a, b, q = [P.line_rlgc(M, 'TopMetal2', x, f) for x in (4, 8, 6)]; print('7. width 6 um from 4 and 8 um, at 100 GHz')
    x = np.log(6/4)/np.log(8/4)
    for k, u, n in (('R', 1e3, 'mohm/um'), ('L', 1e12, 'pH/um'), ('C', 1e15, 'fF/um')): print(f'   {k}: {a[k][0]*u:.4f} at 4, {b[k][0]*u:.4f} at 8; straight log-log line {np.exp((1-x)*np.log(a[k][0])+x*np.log(b[k][0]))*u:.4f}; model (4 widths) {q[k][0]*u:.4f} {n}')

def tee():
    lay, W, f, arm = 'TopMetal2', 12, 40., M['arm_um']; w = 2e9*np.pi*f; r = D[(D.kind == 'T') & (D.layer == lay) & (D.width_um == W)].to_dict('records')[0]; S = K.s_of(r, [f]); l = r['length_um']
    p = P.line_rlgc(M, lay, W, f); X = np.linalg.inv(K.port_abcd(P.port_of(M, lay, W), [f])@K.line_abcd(p['R'], p['L'], p['G'], p['C'], [f], l-arm)); Z = K.s2z(K.terminate(S, [X]*3))[0]
    print(f'T {lay}, {W} um, {f:g} GHz, EM arms {l:g} um, block arms {arm:g} um\n8. Z of the block, ohm:'); [print('   ', '  '.join(c(z, 3) for z in q)) for q in Z]
    z = [Z[i, i]+Z[j, k]-Z[i, j]-Z[i, k] for i, j, k in ((0, 1, 2), (1, 0, 2), (2, 0, 1))]; y = 1/(1/np.linalg.inv(Z).sum()-1/sum(1/x for x in z)); C = y.imag/w
    for i, x in enumerate(z): print(f'   arm {i+1}: z = {c(x, 4)} ohm: R = {x.real*1e3:.1f} mohm, L = {x.imag/w*1e12:.3f} pH; plain line of {arm:g} um: {p["R"][0]*arm*1e3:.1f} mohm, {p["L"][0]*arm*1e12:.3f} pH; excess {x.real/p["R"][0]-arm:+.2f} um in R, {x.imag/w/p["L"][0]-arm:+.2f} um in L')
    print(f'   centre: C = {C*1e15:.3f} fF; plain line of {3*arm:g} um: {p["C"][0]*3*arm*1e15:.3f} fF; excess {C/p["C"][0]-3*arm:+.2f} um in C')

if __name__ == '__main__': line(); width(); tee()
