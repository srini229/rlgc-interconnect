"""Shared pieces: the CSV format, S <-> ABCD <-> Z, and the transmission-line model.

CSV: one row per structure. Columns
  kind        line, L or T
  layer       metal layer name (any text)
  width_um    line width
  length_um   line length; for L and T the arm length, junction centre to port plane
  stub_um     T only, optional: length of the third arm if it differs
  S<i><j>_re_<f>GHz, S<i><j>_im_<f>GHz    50 ohm S-parameters, for every frequency f
T ports: 1 and 2 are the through line, 3 is the stub.
"""
import re
import numpy as np
Z0 = 50.0

def read_csv(files):
    import pandas as pd
    d = pd.concat([pd.read_csv(f) for f in ([files] if isinstance(files, str) else files)], ignore_index=True)
    if 'kind' not in d: d['kind'] = 'line'
    if 'layer' not in d: d['layer'] = 'metal'
    if 'width_um' not in d: d['width_um'] = 1.0
    if 'stub_um' not in d: d['stub_um'] = np.nan
    return d

def freqs_of(d):
    return np.array(sorted({float(m[1]) for c in d.columns if (m := re.match(r'S\d\d_re_([\d.eE+-]+)GHz$', c))}))

def row_freqs(row, freqs):
    """The frequencies this row has data for (empty cells are allowed)."""
    return np.array([f for f in freqs if row[f'S11_re_{f:g}GHz'] == row[f'S11_re_{f:g}GHz']])

def s_of(row, freqs):
    n = 3 if row['kind'] == 'T' else 2
    return np.array([[[row[f'S{i+1}{j+1}_re_{f:g}GHz']+1j*row[f'S{i+1}{j+1}_im_{f:g}GHz'] for j in range(n)]
                      for i in range(n)] for f in freqs])

def s2abcd(S, z=Z0):
    a, b, c, d = S[..., 0, 0], S[..., 0, 1], S[..., 1, 0], S[..., 1, 1]
    M = np.array([[(1+a)*(1-d)+b*c, z*((1+a)*(1+d)-b*c)], [((1-a)*(1-d)-b*c)/z, (1-a)*(1+d)+b*c]])/(2*c)
    return np.moveaxis(M, (0, 1), (-2, -1))

def abcd2s(M, z=Z0):
    A, B, C, D = M[..., 0, 0], M[..., 0, 1], M[..., 1, 0], M[..., 1, 1]
    q = A+B/z+C*z+D
    S = np.array([[A+B/z-C*z-D, 2*(A*D-B*C)], [2+0*A, -A+B/z-C*z+D]])/q
    return np.moveaxis(S, (0, 1), (-2, -1))

def z2s(Z, z=Z0):
    I = np.eye(Z.shape[-1]); return np.linalg.solve(Z+z*I, Z-z*I)

def s2z(S, z=Z0):
    I = np.eye(S.shape[-1]); return z*np.linalg.solve(I-S, I+S)

def mat(a, b, c, d):
    a, b, c, d = np.broadcast_arrays(a, b, c, d)
    return np.moveaxis(np.array([[a, b], [c, d]], complex), (0, 1), (-2, -1))

def line_abcd(R, L, G, C, f, length):
    """Exact line. R ohm/um, L H/um, G S/um, C F/um, f in GHz, length in um."""
    w = 2e9*np.pi*np.asarray(f, float); zs, yp = R+1j*w*L, G+1j*w*C
    g = np.sqrt(zs*yp); g = np.where(g.real < 0, -g, g); zc = np.sqrt(zs/yp); t = g*length
    return mat(np.cosh(t), zc*np.sinh(t), np.sinh(t)/zc, np.cosh(t))

def port_abcd(port, f, rev=False):
    """EM port (Rp, Lp, Cp): series Rp (ohm, current spreading in the ground at the port) and Lp (H), then shunt Cp (F)
    on the line side. rev=True: seen from the line."""
    Rp, Lp, Cp = port
    w = 2e9*np.pi*np.asarray(f, float); z, y = Rp+1j*w*Lp, 1j*w*Cp
    s, p = mat(1+0*z, z, 0*z, 1+0*z), mat(1+0*z, 0*z, y, 1+0*z)
    return p@s if rev else s@p

def terminate(S, nets):
    """Cascade a 2-port onto every port of an n-port. nets[i] = ABCD with its side 1 facing outwards."""
    Z = s2z(S); n = S.shape[-1]; I = np.eye(n)
    A, B, C, D = [np.stack([m[..., i, j] for m in nets], -1)[..., None]*I for i, j in ((0, 0), (0, 1), (1, 0), (1, 1))]
    # V_out = A v + B i,  I_out = C v + D i with v = Z i (i flows into the inner n-port)
    return z2s(np.linalg.solve(np.swapaxes(C@Z+D, -1, -2), np.swapaxes(A@Z+B, -1, -2)).swapaxes(-1, -2))
