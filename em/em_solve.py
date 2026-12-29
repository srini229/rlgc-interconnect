"""Full-wave EM of one Manhattan structure over a ground plane, solved with AWS Palace (FEM, order 2).

The mesh is a graded rectangular grid of hexahedra, so every structure with the same layer and width has the
same cross-section mesh and results change smoothly with length.
 - signal metal: meshed inside, with thin cells at every face for the skin effect
 - ground plane: the bottom of the box, `plane` x `plane` um, one-sided surface impedance of the real metal
 - ports: vertical 50 ohm sheets from the ground plane to the conductor end, as wide as the conductor
 - sides and top: absorbing boundary
"""
import os, re, json, subprocess, time
import numpy as np

def structure(kind, w, a, a2=None):
    """Rectangles and ports in um. line: a = length. L, T: a = arm length, junction centre to port."""
    h = w / 2
    if kind == 'line':
        return [(-a/2, -h, a/2, h)], [(-a/2, -h, -a/2, h), (a/2, -h, a/2, h)]
    if kind == 'L':                       # port 1 at -x, port 2 at +y
        a2 = a2 or a
        return [(-a, -h, h, h), (-h, -h, h, a2)], [(-a, -h, -a, h), (-h, a2, h, a2)]
    if kind == 'T':                       # ports 1 and 2 on the through line, port 3 on the stub (+y)
        a2 = a2 or a
        return ([(-a, -h, a, h), (-h, -h, h, a2)],
                [(-a, -h, -a, h), (a, -h, a, h), (-h, a2, h, a2)])
    raise ValueError(kind)

def grade(a, b, da, db, ratio, dmax):
    """Points from a to b, first step about da, last about db, growing by `ratio`, capped at dmax."""
    L = b - a
    if L <= 0: return [a]
    left, right, x, y, p, q = [], [], 0., 0., da, db
    while x + y < L:
        if p <= q: left.append(p); x += p; p = min(p*ratio, dmax)
        else: right.append(q); y += q; q = min(q*ratio, dmax)
    s = np.array(left + right[::-1]); s *= L / s.sum()
    return list(a + np.concatenate([[0], np.cumsum(s)]))

def merge(points):
    p = np.sort(np.array(points)); keep = [p[0]]
    for v in p[1:]:
        if v - keep[-1] > 1e-6: keep.append(v)
    return np.array(keep)

def axis(breaks, lo, hi, d, ratio, dmax, far):
    """Grid along x or y: `breaks` = conductor edges. d = cell at an edge."""
    b = sorted(set(np.round(breaks, 6))); out = []
    out += [-v for v in grade(-b[0], -lo, d*2, 1e9, *far)]
    for u, v in zip(b[:-1], b[1:]): out += grade(u, v, d, d, ratio, dmax)
    out += grade(b[-1], hi, d*2, 1e9, *far)
    return merge(out)

def solve(name, rects, ports, layer, tech, plane, freqs, workdir, excite=None, sym='', d=None,
          ratio=3.5, dmax=40., order=2, np_=1, air=300., solver='MUMPS', timeout=3000, keep=False, lin_extra=None, sol_extra=None, dry=False, far=(4.375, 400)):
    """Returns S[f, i, j] at `freqs` (GHz), 50 ohm; only the columns j in `excite` (1-based) are filled.
    sym='y' solves the y>0 half (magnetic wall at y=0): only for structures symmetric in y.
    sym='x+' / 'x-' solve the x>0 half with a magnetic / electric wall at x=0 (even / odd mode); see solve_T."""
    T = json.load(open(tech)) if isinstance(tech, str) else tech
    M, G = T['metals'][layer], T['metals'][T['ground']]
    wd = os.path.join(workdir, name); os.makedirs(wd, exist_ok=True)
    res = os.path.join(wd, 'S.npz')
    if os.path.exists(res):
        z = np.load(res)
        if np.allclose(z['f'], freqs): return z['S']
    n = len(ports); excite = excite or list(range(1, n+1)); t0 = time.time()
    skin = 503.3*np.sqrt(1/(M['sigma']*max(freqs)*1e9))*1e6            # um
    t = M['zmax']-M['zmin']; d = d or min(skin*1.8, t/2); dxy = max(d, skin*1.8)
    # ---- grids
    ex = [v for r in rects+ports for v in (r[0], r[2])]; ey = [v for r in rects+ports for v in (r[1], r[3])]
    cx, cy = (min(ex)+max(ex))/2, (min(ey)+max(ey))/2
    if sym[:1] == 'x': ex = [-v for v in ex if v < 0] + [v for v in ex if v > 0] + [0]; cx = 0
    X = axis(ex, cx-plane/2, cx+plane/2, dxy, ratio, dmax, far)
    if sym[:1] == 'x': X = merge([v for v in X if v > -1e-9]+[0])
    if sym == 'y': ey = [-v for v in ey if v < 0] + [v for v in ey if v > 0] + [0]; cy = 0
    Y = axis(ey, cy-plane/2, cy+plane/2, dxy, ratio, dmax, far)
    if sym == 'y': Y = merge([v for v in Y if v > -1e-9]+[0])
    z0 = G['zmax']; h = M['zmin']-z0
    Z = grade(z0, M['zmin'], min(h/2.5, 1.5), min(h/2.5, 2*d), ratio, h/2) + grade(M['zmin'], M['zmax'], d, d, ratio, 9)
    prev, step = M['zmax'], 2*d
    for q in T['dielectrics']:
        if q['zmax'] <= prev+1e-6: continue
        top = q['zmax'] if q is not T['dielectrics'][-1] else prev+air
        g = grade(prev, top, step, 1e9, ratio, 120); Z += g; step = max(step, g[-1]-g[-2]); prev = top
    Z = merge(Z); nx, ny, nz = len(X), len(Y), len(Z)
    mx, my, mz = (X[1:]+X[:-1])/2, (Y[1:]+Y[:-1])/2, (Z[1:]+Z[:-1])/2
    if dry: return nx, ny, nz
    # ---- attributes
    A = np.zeros((nx-1, ny-1, nz-1), int); mats = []
    for k, q in enumerate(T['dielectrics']):
        A[:, :, (mz > q['zmin']) & (mz < q['zmax'])] = k+1
    A[:, :, mz > T['dielectrics'][-1]['zmin']] = len(T['dielectrics'])
    cond = len(T['dielectrics'])+1; inm = (mz > M['zmin']) & (mz < M['zmax'])
    for r in rects:
        A[np.ix_((mx > r[0]) & (mx < r[2]), (my > r[1]) & (my < r[3]), inm)] = cond
    used = sorted(set(A.ravel()))
    nid = lambda i, j, k: 1+i+nx*(j+ny*k)
    I, J, K = np.meshgrid(np.arange(nx-1), np.arange(ny-1), np.arange(nz-1), indexing='ij')
    I, J, K = I.ravel(), J.ravel(), K.ravel()
    hexes = np.stack([nid(I, J, K), nid(I+1, J, K), nid(I+1, J+1, K), nid(I, J+1, K),
                      nid(I, J, K+1), nid(I+1, J, K+1), nid(I+1, J+1, K+1), nid(I, J+1, K+1)], 1)
    quads, qa = [], []
    def face(ax, c, sel_u, sel_v, attr):
        u, v = np.meshgrid(sel_u, sel_v, indexing='ij'); u, v = u.ravel(), v.ravel()
        f = {0: lambda a, b: nid(c, u+a, v+b), 1: lambda a, b: nid(u+a, c, v+b), 2: lambda a, b: nid(u+a, v+b, c)}[ax]
        quads.append(np.stack([f(0, 0), f(1, 0), f(1, 1), f(0, 1)], 1)); qa.append(np.full(len(u), attr))
    rx, ry, rz = np.arange(nx-1), np.arange(ny-1), np.arange(nz-1)
    GND, ABC, PEC = 101, 102, 103
    face(2, 0, rx, ry, GND); face(2, nz-1, rx, ry, ABC); face(0, nx-1, ry, rz, ABC)
    face(1, ny-1, rx, rz, ABC)
    if sym != 'y': face(1, 0, rx, rz, ABC)
    if sym[:1] != 'x': face(0, 0, ry, rz, ABC)
    if sym == 'x-': face(0, 0, ry, rz, PEC)
    below = rz[mz < M['zmin']]; P = []
    for i, p in enumerate(ports):
        if abs(p[0]-p[2]) < 1e-9: face(0, int(np.argmin(abs(X-p[0]))), ry[(my > p[1]) & (my < p[3])], below, 201+i)
        else: face(1, int(np.argmin(abs(Y-p[1]))), rx[(mx > p[0]) & (mx < p[2])], below, 201+i)
        cut = sym == 'y' or (sym[:1] == 'x' and abs(p[0]-p[2]) > 1e-9 and min(p[0], p[2]) < 1e-9)   # port halved by the wall
        P.append(dict(Index=i+1, R=100. if cut else 50., Direction='+Z', Attributes=[201+i], **({'Excitation': i+1} if i+1 in excite else {})))
    quads, qa = np.concatenate(quads), np.concatenate(qa)
    with open(os.path.join(wd, 'm.msh'), 'w') as f:
        f.write('$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$Nodes\n%d\n' % (nx*ny*nz))
        kk, jj, ii = np.meshgrid(np.arange(nz), np.arange(ny), np.arange(nx), indexing='ij')
        np.savetxt(f, np.column_stack([np.arange(1, nx*ny*nz+1), X[ii.ravel()], Y[jj.ravel()], Z[kk.ravel()]]), fmt='%d %.7g %.7g %.7g')
        f.write('$EndNodes\n$Elements\n%d\n' % (len(quads)+len(hexes))); nq = len(quads)
        np.savetxt(f, np.column_stack([np.arange(1, nq+1), np.full(nq, 3), np.full(nq, 2), qa, qa, quads]), fmt='%d')
        nh = len(hexes); a = A.ravel()
        np.savetxt(f, np.column_stack([np.arange(nq+1, nq+nh+1), np.full(nh, 5), np.full(nh, 2), a, a, hexes]), fmt='%d')
        f.write('$EndElements\n')
    for k, q in enumerate(T['dielectrics']):
        if k+1 in used: mats.append(dict(Attributes=[k+1], Permeability=1.0, Permittivity=q['eps'], LossTan=q['tand']))
    mats.append(dict(Attributes=[cond], Permeability=1.0, Permittivity=1.0, Conductivity=M['sigma']))
    lin = dict(Type=solver, KSPType='GMRES', Tol=1e-8, MaxIts=200, ComplexCoarseSolve=True)
    if solver == 'MUMPS': lin['MGMaxLevels'] = 1
    lin.update(lin_extra or {})
    cfg = dict(Problem=dict(Type='Driven', Verbose=2, Output='out'),
               Model=dict(Mesh='m.msh', L0=1e-6, Refinement={}),
               Domains=dict(Materials=mats),
               Boundaries=dict(Conductivity=[dict(Attributes=[GND], Conductivity=G['sigma'], Permeability=1.0,
                                                  Thickness=G['zmax']-G['zmin'], External=True)],
                               Absorbing=dict(Attributes=[ABC], Order=1), LumpedPort=P),
               Solver=dict(Order=order, Device='CPU', Driven=dict(Samples=[dict(Type='Point', Freq=list(map(float, freqs)))]),
                           Linear=lin))
    if sym == 'x-': cfg['Boundaries']['PEC'] = dict(Attributes=[PEC])
    cfg['Solver'].update(sol_extra or {})
    json.dump(cfg, open(os.path.join(wd, 'c.json'), 'w'), indent=1)
    with open(os.path.join(wd, 'palace.log'), 'w') as f:
        subprocess.run([os.environ.get('RUN_PALACE', 'palace'), '--np', str(np_), 'c.json'], cwd=wd, stdout=f, stderr=f,
                       env=dict(os.environ, OMP_NUM_THREADS='1'), check=True, timeout=timeout)
    S = np.full((len(freqs), n, n), np.nan, complex)
    fn = os.path.join(wd, 'out', 'port-S.csv')
    hdr = open(fn).readline().split(','); D = np.genfromtxt(fn, delimiter=',', skip_header=1).reshape(-1, len(hdr))
    assert np.allclose(D[:, 0], freqs), D[:, 0]
    for k, c in enumerate(hdr):
        m = re.search(r'\|S\[(\d+)\]\[(\d+)\]\|', c)
        if m: S[:, int(m[1])-1, int(m[2])-1] = 10**(D[:, k]/20)*np.exp(1j*np.radians(D[:, k+1]))
    np.savez(res, f=freqs, S=S, grid=[nx, ny, nz], seconds=time.time()-t0)
    if not keep: os.remove(os.path.join(wd, 'm.msh'))
    return S

def solve_line(name, w, length, layer, tech, plane, freqs, workdir, **kw):
    """Symmetric 2-port: half the width is solved, one port is driven, the rest follows from symmetry."""
    r, p = structure('line', w, length)
    S = solve(name, r, p, layer, tech, plane, freqs, workdir, excite=[1], sym='y', **kw)
    S = S.copy(); S[:, 1, 1] = S[:, 0, 0]; S[:, 0, 1] = S[:, 1, 0]; return S

def solve_L(name, w, arm, layer, tech, plane, freqs, workdir, **kw):
    """Equal arms: symmetric about the diagonal, so one port is driven."""
    r, p = structure('L', w, arm)
    S = solve(name, r, p, layer, tech, plane, freqs, workdir, excite=[1], **kw)
    S = S.copy(); S[:, 1, 1] = S[:, 0, 0]; S[:, 0, 1] = S[:, 1, 0]; return S

def solve_T(name, w, arm, layer, tech, plane, freqs, workdir, stub=None, **kw):
    """Symmetric T from its even and odd half. Ports: 1, 2 through line, 3 stub."""
    r, p = structure('T', w, arm, stub)
    half = [p[1], (0, p[2][1], w/2, p[2][3])]
    e = solve(name+'_even', r, half, layer, tech, plane, freqs, workdir, sym='x+', **kw)
    o = solve(name+'_odd', r, half, layer, tech, plane, freqs, workdir, sym='x-', excite=[1], **kw)
    S = np.zeros((len(freqs), 3, 3), complex)
    S[:, 0, 0] = S[:, 1, 1] = (e[:, 0, 0]+o[:, 0, 0])/2
    S[:, 0, 1] = S[:, 1, 0] = (e[:, 0, 0]-o[:, 0, 0])/2
    for i in (0, 1): S[:, i, 2] = S[:, 2, i] = (e[:, 0, 1]+e[:, 1, 0])/2/np.sqrt(2)
    S[:, 2, 2] = e[:, 1, 1]
    return S
