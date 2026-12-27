"""Builds the Jason Bee base character from code. See README.md.

blender -b --factory-startup --python-exit-code 1 -P bee_build.py -- [--out FILE.blend]
"""
import bpy, bmesh, sys, os, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import bee_traces as T

DIST, CAMH, YH = T.DIST, T.CAMH, T.Y0 - 100 * T.CAMH

# ------------------------------------------------------------------ helpers
def nrm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def cam(view):
    """camera position, right vector, direction towards the camera"""
    y = math.radians(T.VIEWS[view]['yaw']); r = np.array([math.cos(y), math.sin(y), 0.]); c = np.array([math.sin(y), -math.cos(y), 0.])
    return c * DIST + [0, 0, CAMH], r, c

def rays(view, px, py):
    o, r, c = cam(view); px = np.atleast_1d(np.asarray(px, float)); py = np.atleast_1d(np.asarray(py, float))
    q = r * ((px - T.VIEWS[view]['cx']) / 100)[..., None] + np.array([0, 0, 1.]) * ((T.Y0 - py) / 100)[..., None]
    return o, nrm(q - o)

def project(view, p):
    o, r, c = cam(view); q = np.asarray(p) - o; k = DIST / -(q @ c)
    return np.stack([T.VIEWS[view]['cx'] + 100 * k * (q @ r), YH - 100 * k * q[..., 2]], -1)

def pyz(py, d=0.0):
    """world z of sheet row py for a point `d` units nearer to the camera than the axis"""
    return CAMH - (py - YH) / 100 * (DIST - d) / DIST
def pxs(off, d=0.0): return off / 100 * (DIST - d) / DIST

def spline(P, step, closed=False):
    """centripetal Catmull-Rom through P (n,k), resampled at about `step`"""
    P = np.asarray(P, float)
    if len(P) == 2:
        n = max(2, int(np.linalg.norm(P[1] - P[0]) / step) + 1)
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    A = np.vstack([P[-1], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(len(A) - 3):
        p0, p1, p2, p3 = A[i:i + 4]
        t0 = 0; t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-9) ** .5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-9) ** .5; t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-9) ** .5
        t = np.linspace(t1, t2, 24, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(A[-2 if not closed else 1][None]); C = np.vstack(out)
    return resample(C, step)

def resample(C, step=None, n=None):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    if n is None: n = max(2, int(round(s[-1] / step)) + 1)
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, C[:, k]) for k in range(C.shape[1])], -1)

MATS = {}
def make_obj(name, V, F, mats, fmat=None, smooth=True, attrs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in np.asarray(V, float)], [], [tuple(int(i) for i in f) for f in F])
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(MATS[m])
    if fmat is not None: me.polygons.foreach_set('material_index', np.asarray(fmat, np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(F), smooth))
    for k, a in (attrs or {}).items():
        me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
    me.validate()
    if not name.startswith(('Eye', 'Glasses.lens')):      # closed shells: make every face point outwards
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

def grid_faces(nu, nv, closed_u=False, off=0, flip=False):
    F = []
    for i in range(nu if closed_u else nu - 1):
        j = (i + 1) % nu
        for k in range(nv - 1):
            f = (off + i * nv + k, off + j * nv + k, off + j * nv + k + 1, off + i * nv + k + 1)
            F.append(f[::-1] if flip else f)
    return F

def sweep(P, R, N=None, seg=16, flat=1.0, cap=True):
    """tube along P with radii R; N = surface normals, `flat` squashes the tube along N; round ends"""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)).copy()
    t = nrm(np.gradient(P, axis=0))
    if N is None:
        N = np.zeros_like(P); n = np.cross(t[0], [0.13, .37, .9]); n /= np.linalg.norm(n)
        for i in range(len(P)): n = n - t[i] * (n @ t[i]); n /= np.linalg.norm(n); N[i] = n
    N = nrm(N - t * (N * t).sum(-1, keepdims=True)); B = np.cross(t, N)
    if cap:
        a = np.linspace(0, math.pi / 2, 6)[:-1]
        P = np.vstack([P[0] - t[0] * R[0] * np.cos(a)[:, None], P, P[-1] + t[-1] * R[-1] * np.cos(a[::-1])[:, None]])
        R = np.r_[R[0] * np.sin(a) + 1e-4, R, R[-1] * np.sin(a[::-1]) + 1e-4]
        N = np.vstack([np.repeat(N[:1], 5, 0), N, np.repeat(N[-1:], 5, 0)])
        B = np.vstack([np.repeat(B[:1], 5, 0), B, np.repeat(B[-1:], 5, 0)])
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    V = P[:, None] + R[:, None, None] * (np.cos(a)[None, :, None] * B[:, None] + flat * np.sin(a)[None, :, None] * N[:, None])
    V = V.reshape(-1, 3); n = len(P); F = []
    for i in range(n - 1):
        for k in range(seg):
            l = (k + 1) % seg; F.append((i * seg + k, i * seg + l, (i + 1) * seg + l, (i + 1) * seg + k))
    F.append(tuple(range(seg))[::-1]); F.append(tuple((n - 1) * seg + k for k in range(seg)))
    return V, F

def join(parts):
    V, F, o = [], [], 0
    for v, f in parts: V.append(v); F += [tuple(i + o for i in q) for q in f]; o += len(v)
    return np.vstack(V), F

def mirror(V, F): return np.asarray(V) * [-1, 1, 1], [f[::-1] for f in F]

def cubesphere(n):
    a = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4); V, F, idx = [], [], {}
    def vid(p):
        k = tuple(np.round(p, 6))
        if k not in idx: idx[k] = len(V); V.append(p)
        return idx[k]
    for ax in range(3):
        for s in (-1, 1):
            g = [[None] * (n + 1) for _ in range(n + 1)]
            for i in range(n + 1):
                for j in range(n + 1):
                    p = np.zeros(3); p[ax] = s; p[(ax + 1) % 3] = a[i]; p[(ax + 2) % 3] = a[j]; g[i][j] = vid(p)
            for i in range(n):
                for j in range(n):
                    f = (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]); F.append(f if s > 0 else f[::-1])
    return nrm(np.array(V)), F

# ------------------------------------------------------------------ skull
HC = np.array([0, -.035, pyz(343)]); HA, HB, C_UP, C_LO = 1.485, 1.245, 1.445, 1.115
def skull(n):
    """unit direction -> point on the bare head"""
    n = np.asarray(n); w = sstep(n[..., 2], -.45, .45); c = C_LO + (C_UP - C_LO) * w
    y = HB * n[..., 1] - .13 * np.maximum(-n[..., 2], 0) ** 1.5 - .07 * np.maximum(n[..., 2], 0) ** 1.5
    return HC + np.stack([HA * n[..., 0], y, c * n[..., 2]], -1)
def skull_dir(p):
    q = np.asarray(p, float) - HC; nz = np.sign(q[..., 2]) * .5
    for _ in range(30): nz = .5 * nz + .5 * np.clip(q[..., 2] / (C_LO + (C_UP - C_LO) * sstep(nz, -.45, .45)), -1, 1)
    y = (q[..., 1] + .13 * np.maximum(-nz, 0) ** 1.5 + .07 * np.maximum(nz, 0) ** 1.5) / HB
    return nrm(np.stack([q[..., 0] / HA, y, nz], -1))
def skull_nrm(n):
    e = 1e-3; n = np.asarray(n); h = np.where(np.abs(n[..., 2:]) < .9, [0., 0, 1], [1., 0, 0])
    a = nrm(np.cross(n, h)); b = np.cross(n, a)
    m = nrm(np.cross(skull(nrm(n + e * a)) - skull(nrm(n - e * a)), skull(nrm(n + e * b)) - skull(nrm(n - e * b))))
    return m * np.sign((m * n).sum(-1, keepdims=True))

BVH = {}
def cast(view, px, py, which='head', off=0.0):
    """sheet pixels -> points on a surface; pixels just outside its outline slide in to the outline"""
    o, D = rays(view, px, py); P = []; aim = nrm(HC - o)
    for d in D:
        for k in range(40):
            h = BVH[which].ray_cast(Vector(o), Vector(d))
            if h[0] is not None: break
            d = nrm(d + (aim - d) * .012)
        P.append(h[0])
    P = np.array(P, float)
    return P + skull_nrm(skull_dir(P)) * np.asarray(off)[..., None]

def build_head():
    n, F = cubesphere(56); P = skull(n); N = skull_nrm(n); d = np.zeros(len(n))
    base = BVHTree.FromPolygons([tuple(p) for p in P], F); BVH['skull'] = base
    BVH['shell'] = BVHTree.FromPolygons([tuple(p) for p in P + N * .07], F)
    for s in (-1, 1):   # soft eyelid / eyeball swelling
        c = cast('front', T.VIEWS['front']['cx'] + s * 66, 329, 'skull')[0]
        q = P - c; r = np.sqrt((q[:, 0] / .42) ** 2 + (q[:, 2] / .30) ** 2 + (q[:, 1] / .9) ** 2)
        d += .030 * np.exp(-r ** 2 * 1.3)
    P = P + N * d[:, None]
    BVH['head'] = BVHTree.FromPolygons([tuple(p) for p in P], F)
    a = 0       # soft cheek colour, painted on the skin so that it cannot clip or slide
    for s in (-1, 1): q = P - cast('front', T.VIEWS['front']['cx'] + s * T.BLUSH['c'][0], T.BLUSH['c'][1])[0]; a = a + np.exp(-1.5 * ((q[:, 0] ** 2 + q[:, 1] ** 2) / (T.BLUSH['r'][0] / 100) ** 2 + (q[:, 2] / (T.BLUSH['r'][1] / 100)) ** 2) ** 1.3)
    return make_obj('Head', P, F, 'yellow', attrs={'blush': a})

# ------------------------------------------------------------------ hair
def hairline_dirs():
    half = []   # list of (dir, corner)
    for view, pts in T.HAIRLINE:
        for p in pts:
            if view == 'left': p = (p[0] - 18 * (1 - sstep(p[0], 832, 905)), p[1] - 4 - 2 * (p[0] < 840)) + p[2:]      # front and three-quarter put the temple tufts further forward than the profile
            w = cast(view, p[0], p[1], 'skull', 0)[0] if view == 'front' else cast(view, p[0], p[1], 'shell', -.07)[0]
            if view == 'front': w[0] = abs(w[0])
            half.append((skull_dir(w), len(p) > 2))
            if len(p) > 2: print('INFO corner', view, p[:2], 'front', project('front', w).round(1), 'tq mirrored', project('tq', w * [-1, 1, 1]).round(1))
    for d in (half[0][0], half[-1][0]): d[0] = 0; d /= np.linalg.norm(d)
    full = half + [(d * [-1, 1, 1], c) for d, c in half[-2:0:-1]]
    cuts = [i for i, (_, c) in enumerate(full) if c]; n = len(full); C = []
    for a, b in zip(cuts, cuts[1:] + [cuts[0] + n]):
        C.append(spline(np.array([full[i % n][0] for i in range(a, b + 1)]), .004)[:-1])
    return nrm(np.vstack(C))

def crease_field(P):
    """0..1 depth of the traced creases at skull points P; also returns distance based puffiness"""
    keep = np.ones(len(P)); az = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - HC[1])))
    def polar(p): d = skull_dir(p); return np.degrees(np.arctan2(d[:, 0], -d[:, 1])), np.degrees(np.arcsin(d[:, 2]))
    def unpolar(a, e): a, e = np.radians(a), np.radians(e); return skull(np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], -1))
    for view, pts, depth, f0, f1 in T.CREASES:
        q = spline(np.array(pts, float), 1.5); C = cast(view, q[:, 0], q[:, 1], 'shell', -.07)
        if view in ('left', 'tq'):
            # Side locks reach the outline of their view and leave the sheet. Carry them on round the head,
            # bending down into the back locks, so the side reads as one combed sweep.
            a, e = polar(C); sg = np.sign(np.median(a)); a = a * sg; k = a < (104 if view == 'left' else 84)
            if (~k).any() or a[-1] > 76:
                a, e = a[k], e[k]; n = max(1, len(a) // 6); sl = np.clip((e[-1] - e[-n]) / max(a[-1] - a[-n], 1), -.5 if view == 'left' else -.12, .15); da = np.arange(1.5, 142 - a[-1], 1.5)
                a, e = np.r_[a, a[-1] + da], np.r_[e, e[-1] + sl * da - 15 * (da / 34) ** 2]; f1 = .30
                C = resample(unpolar(a * sg, e), .02)
        A, D = C[:-1], np.diff(C, axis=0); L = np.maximum((D ** 2).sum(1), 1e-12)
        near = np.where(np.linalg.norm(P - C.mean(0), axis=1) < np.linalg.norm(C - C.mean(0), axis=1).max() + .5)[0]
        best = np.full(len(near), 9.); par = np.zeros(len(near))
        for i in range(len(A)):
            w = P[near] - A[i]; t = np.clip(w @ D[i] / L[i], 0, 1); d = np.linalg.norm(w - t[:, None] * D[i], axis=1)
            m = d < best; best[m] = d[m]; par[m] = (i + t[m]) / len(A)
        fade = sstep(par, -.001, f0) * (1 - sstep(par, 1 - f1, 1.001))
        a = az[near]
        # each view owns the azimuth range it sees best; near the crown the back view owns everything
        win = {'front': (-52, 46), 'left': (36, 150), 'back': (124, 236), 'tq': (-150, -44)}[view]
        if view == 'back': a = a % 360
        w = sstep(a, win[0] - 9, win[0] + 9) * (1 - sstep(a, win[1] - 9, win[1] + 9))
        if view == 'back': w = np.maximum(w, 1 - sstep(np.hypot(P[near, 0], P[near, 1] - .15), .45, .75))
        else: w = w * sstep(np.hypot(P[near, 0], P[near, 1] - .15), .30, .70)
        side = np.abs(polar(P[near])[0]); fade *= w * (.75 if view == 'back' else 1 - .40 * sstep(side, 55, 80) * (1 - sstep(side, 105, 130)))
        best = np.sqrt(best ** 2 + .016 ** 2) - .016      # round the bottom of the groove
        wide = {'front': .060, 'left': .056, 'tq': .060, 'back': .070}[view]     # about half the lock width: locks read as pillows
        g = .32 * np.exp(-best / .020) + .68 * np.exp(-(best / wide) ** 1.25)
        keep[near] *= 1 - np.clip(depth * fade, 0, 1) * g * .96
    return 1 - keep

def build_hair():
    H = hairline_dirs(); c = skull_dir(cast(T.CROWN[0], *T.CROWN[1], 'shell', -.07)[0]); c[0] = 0; c = nrm(c)
    H = resample(np.vstack([skull(H), skull(H[:1])]), n=721)[:-1]; H = skull_dir(H); nu = len(H)
    ang = np.arccos(np.clip(H @ c, -1, 1)); L = np.linalg.norm(skull(H) - skull(c), axis=1) * 1.08
    lip, thick = .036, .082
    # t runs crown -> just before the lip, then a dense rounded lip that tucks into the head
    body = np.linspace(.006, 1, 190); lipa = np.linspace(0, 1, 13)[1:]
    P, NN, HT = [], [], []
    def at(t):
        s = np.sin(ang)[:, None]; tt = np.asarray(t)[:, None]
        return nrm(np.sin((1 - tt) * ang[:, None]) / s * c + np.sin(tt * ang[:, None]) / s * H)
    tl = 1 - lip / L
    for t in body: P.append(at(t * tl)); HT.append(np.full(nu, 1.0))
    for a in lipa:
        th = a * math.pi / 2; P.append(at(tl + (1 - tl) * math.sin(th))); HT.append(np.full(nu, math.cos(th)))
    D = np.stack(P, 1); HT = np.stack(HT, 1); nv = D.shape[1]     # nu, nv, 3
    S = skull(D); N = skull_nrm(D); t0 = time.time()
    cr = crease_field(S.reshape(-1, 3)).reshape(nu, nv); w = sstep(np.linalg.norm(S - skull(c), axis=-1), .02, .22); cr = .35 * (1 - w) + cr * w
    for _ in range(2):      # take the knife edge off the grooves
        cr = .25 * np.roll(cr, 1, 0) + .5 * cr + .25 * np.roll(cr, -1, 0); cr[:, 1:-1] = .25 * cr[:, :-2] + .5 * cr[:, 1:-1] + .25 * cr[:, 2:]
    print('creases %.1fs' % (time.time() - t0))
    rng = np.random.default_rng(3); lump = np.zeros((nu, nv))
    for _ in range(9):
        k = nrm(rng.normal(size=3)) * rng.uniform(2, 4.5); lump += np.sin(D @ k * 2 + rng.uniform(0, 6))
    # thin at the hairline, flush at the temples, fuller on top
    tt = np.r_[body, 1 + 0 * lipa]; near = sstep((1 - tt)[None] * L[:, None], .0, .30)
    T_ = thick * (.66 + .34 * near) * (.72 + .42 * sstep(D[..., 2], .15, .65)); h = T_ + .0025 * lump - .080 * cr * T_ / thick
    h = .014 + .5 * (h - .014 + np.sqrt((h - .014) ** 2 + 1e-4))      # never cut through to the scalp
    h = h * HT ** .9 - .03 * (1 - HT) ** 3
    V = (S + N * h[..., None]).reshape(-1, 3)
    top = skull(c) + skull_nrm(c) * (h[:, 0].mean()); V = np.vstack([V, top]); F = grid_faces(nu, nv, True, flip=False)
    F += [((i + 1) % nu * nv, i * nv, len(V) - 1) for i in range(nu)]
    o = make_obj('Hair', V, F, 'hair', attrs={'crease': np.r_[cr.ravel(), .3]})
    BVH['hair'] = BVHTree.FromPolygons([tuple(v) for v in V], F)
    return o

# ------------------------------------------------------------------ face
CXF = T.VIEWS['front']['cx']
def face_pt(x, y, off): return cast('front', CXF + np.asarray(x), np.asarray(y), 'head', off)

def disc(nr, na):
    """polar disc: ring radius and angle of every vertex (the centre comes last), and its faces"""
    R, A = np.meshgrid(np.linspace(0, 1, nr + 1)[1:], np.linspace(0, 2 * math.pi, na, endpoint=False))
    return np.r_[R.ravel(), 0], np.r_[A.ravel(), 0], grid_faces(na, nr, True) + [(na * nr, (i + 1) % na * nr, i * nr) for i in range(na)]

def build_eye(shift=(0, 0), size=1., lid=0.):
    """one eye (+X side): part -> (open, faces, closed, halfway) and the pupil's attributes.
    shift moves the iris in sheet pixels (outwards, down), size scales it, lid lowers the upper lid; the faces never change, so any gaze can be a shape key"""
    E = T.EYE; (cx, cy), w, lean = E['c'], E['w'], E['lean']; half = lambda up: np.where(up, E['up'] - lid, E['dn'])
    def edge(a, r=1., grow=0.): x, y = np.cos(a) * r, np.sin(a) * r; return cx + (w + grow) * x - lean * y, cy - (half(y > 0) + grow) * y
    def inside(X, Y):       # keeps the iris between the lids
        y = -(Y - cy); y = y / half(y > 0); x = (X - cx + lean * y) / w; k = np.minimum(1, .985 / np.maximum(np.hypot(x, y), 1e-6)); x, y = x * k, y * k; return cx + w * x - lean * y, cy - half(y > 0) * y
    def shut(X, Y): x = np.clip((X - cx) / w, -1, 1); return cy + E['dn'] * (.18 + .42 * np.sqrt(1 - .9 * x * x)) + (Y - cy) * .03       # everything folds onto one smiling line
    def states(X, Y, off, closed): Z = shut(X, Y); return [face_pt(X, y, o) for y, o in ((Y, off), (Z, closed), ((Y + Z) / 2, (off + closed) / 2 + .002))]
    P = {}; R, A, F = disc(24, 96); X, Y = edge(A, R); o, c, m = states(X, Y, -.003 + .013 * (1 - R ** 14), -.004 + 0 * R); P['white'] = (o, F, c, m)
    R, A, F = disc(48, 128); ix, iy, rx, ry = E['iris']; rx, ry = rx * size, ry * size; dx, dy = R * np.cos(A), R * np.sin(A)
    X, Y = inside(ix + shift[0] + rx * dx + lean * dy * ry / E['up'], iy + shift[1] + ry * dy); o, c, m = states(X, Y, .006 + .030 * np.sqrt(1 - R ** 2.6), -.008 + 0 * R); P['pupil'] = (o, F, c, m)
    gx, gy, gr = E['glint']; gl = {s: np.exp(-.55 * (((dx * s - gx) * rx / ry) ** 2 + (dy - gy) ** 2) / gr ** 2) for s in (1, -1)}       # same side of the picture in both eyes
    a = np.radians(np.linspace(*E['lash'], 60)); rad = np.interp(np.linspace(0, 1, 60), [0, .5, 1], E['lr']) / 100; rad = np.convolve(np.pad(rad, 6, 'edge'), np.ones(13) / 13, 'valid')
    X, Y = edge(a, 1., rad * 60); L = [sweep(p, rad, skull_nrm(skull_dir(p)), 16, .8) for p in states(X, Y, .008 + 0 * a, .008 + 0 * a)]; P['lash'] = (L[0][0], L[0][1], L[1][0], L[2][0])
    return P, R, gl

def add_blink(o, V, closed, mid):
    """'blink' moves straight to the closed shape, which would cut through the round face, so 'blink arc' lifts the lids over it; a driver sets it from 'blink'"""
    o.shape_key_add(name='Basis')
    for n, C in (('blink', closed), ('blink arc', V + mid - (V + closed) / 2)): k = o.shape_key_add(name=n, from_mix=False); k.value = 0; k.data.foreach_set('co', np.asarray(C, np.float32).ravel())
    d = o.data.shape_keys.driver_add('key_blocks["blink arc"].value').driver; v = d.variables.new(); v.name = 'b'; v.targets[0].id_type = 'KEY'; v.targets[0].id = o.data.shape_keys; v.targets[0].data_path = 'key_blocks["blink"].value'; d.expression = '4*b*(1-b)'

def build_face():
    obs = []
    eye, R, gl = build_eye()
    for s, side in ((1, 'L'), (-1, 'R')):
        for part, mat in (('white', 'eyewhite'), ('pupil', 'pupil'), ('lash', 'ink')):
            V, F, C, H = eye[part]; m = np.array([s, 1, 1])
            o = make_obj(f'Eye.{part}.{side}', V * m, F if s > 0 else [f[::-1] for f in F], mat, attrs={'rad': R, 'glint': gl[s]} if part == 'pupil' else None)
            add_blink(o, V * m, C * m, H * m); obs.append(o)
        b = np.array(T.BROW, float); q = spline(b, 1.5); P = face_pt(s * q[:, 0], q[:, 1], .004)
        V, F = sweep(P, q[:, 2] / 100, skull_nrm(skull_dir(P)), 20, .62); obs.append(make_obj(f'Brow.{side}', V, F, 'ink'))
    q = spline(np.array(T.MOUTH, float), 1.5); P = face_pt(q[:, 0], q[:, 1], .002)
    V, F = sweep(P, .0265, skull_nrm(skull_dir(P)), 16, .7); obs.append(make_obj('Mouth', V, F, 'ink'))
    n, F = cubesphere(14); c = face_pt([0], [T.NOSE['c'][1]], .03)[0]
    obs.append(make_obj('Nose', c + n * np.array(T.NOSE['r']) / 100, F, 'nose'))
    return obs

def build_glasses():
    rims, metal, glass = [], [], []; L = T.LENS; w = math.radians(L['wrap']); zc = pyz(L['c'][1], L['depth'])
    a = np.linspace(0, 2 * math.pi, 73)[:-1]
    for s in (1, -1):
        ctr = np.array([s * pxs(L['c'][0], L['depth']), -L['depth'], zc]); ux = np.array([math.cos(w), s * math.sin(w), 0]); uz = np.array([0, .03, 1.])
        rx, rz = pxs(L['r'][0], L['depth']) / math.cos(w) * .995, pxs(L['r'][1], L['depth'])
        ring = ctr + np.cos(a)[:, None] * ux * rx + np.sin(a)[:, None] * uz * rz
        N = np.cross(ux, uz); seg = 12; b = np.linspace(0, 2 * math.pi, seg, endpoint=False); out = nrm(ring - ctr)
        V = (ring[:, None] + .0172 * (np.cos(b)[None, :, None] * out[:, None] + np.sin(b)[None, :, None] * N)).reshape(-1, 3)
        F = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) % 72 * seg + (k + 1) % seg, (i + 1) % 72 * seg + k) for i in range(72) for k in range(seg)]
        rims.append((V, F))
        r = np.linspace(.01, .985, 6); dome = .02 * (1 - r ** 2)
        G = ctr + (np.cos(a)[:, None, None] * ux * rx + np.sin(a)[:, None, None] * uz * rz) * r[None, :, None] + dome[None, :, None] * np.array([0, -1, 0])
        glass.append((G.reshape(-1, 3), grid_faces(72, 6, True) + [tuple(i * 6 for i in range(72))]))
        # hinge barrel + temple arm to the ear
        h = ctr + ux * s * rx * .985 + uz * rz * .36; out2 = np.array([s, 0, 0])
        e = skull(skull_dir(np.array([s * 1.6, .02, pyz(324, .6)]))) + out2 * .03
        k = h + np.array([s * .075, .055, .012]); d = nrm(e - k)
        side = [k, k + (e - k) * .5 + out2 * .075, e]
        metal.append(sweep(spline(np.array([h, h + np.array([s * .05, .012, .006]), k + d * .03]), .01), .022, None, 12))
        metal.append(sweep(np.array([k - d * .055, k - d * .03, k + d * .05, k + d * .11, k + d * .14]), [.026, .034, .034, .034, .022], None, 14))
        metal.append(sweep(spline(np.array(side), .03), .0125, None, 10))
        metal.append(sweep(np.array([e - d * .10, e - d * .06, e]), [.022, .022, .02], None, 12))
        # nose pad
        pd = ctr - ux * s * rx * .93 - uz * rz * .22
        metal.append(sweep(spline(np.array([pd, pd + [-s * .01, .05, -.02], pd + [-s * .0, .08, -.05]]), .01), .008, None, 8))
    xi = pxs(20.5, 1.33); zb = pyz(323, 1.33)
    br = spline(np.array([(-xi - .02, -1.345, zb - .035), (-.16, -1.362, zb + .02), (-.08, -1.375, zb + .058), (0, -1.38, zb + .07), (.08, -1.375, zb + .058), (.16, -1.362, zb + .02), (xi + .02, -1.345, zb - .035)]), .015)
    metal.append(sweep(br, .0135, None, 12))
    return [make_obj('Glasses.rims', *join(rims), 'rim'), make_obj('Glasses.metal', *join(metal), 'bronze'), make_obj('Glasses.lens', *join(glass), 'lens')]

ANT = {}
def build_antennae():
    obs = []
    px = np.array([(36, 211), (38, 203), (43, 193.5), (52, 181), (64.5, 168.5), (79, 160), (93, 155.5), (106, 153)], float)
    yy = np.interp(np.arange(8), [0, 7], [-.05, -.33])
    P = np.stack([px[:, 0] / 100 * 1.015, yy, [pyz(b, -y) for b, y in zip(px[:, 1], yy)]], -1); P[0, 2] -= .1
    ball = np.array([1.155, -.34, pyz(151, .34)])
    q = spline(P, .03); r = np.interp(np.linspace(0, 1, len(q)), [0, .3, 1], [.092, .084, .076]); n, Fb = cubesphere(20)
    for s, side in ((1, 'L'), (-1, 'R')):
        V, F = join([sweep(q, r, None, 24), (ball + n * .273, Fb)])
        if s < 0: V, F = mirror(V, F)
        obs.append(make_obj(f'Antenna.{side}', V, F, 'black')); ANT[side] = (P[0] * [s, 1, 1], ball * [s, 1, 1])
    return obs

# ------------------------------------------------------------------ body
zside = pyz
BY, BR = .05, .868
def build_body():
    prof = np.array([(440, 0.50), (447, .525), (452, .56), (458, .615), (466, .69), (480, .79), (494, .90), (508, .957), (522, .978), (536, .972),
                     (550, .935), (564, .88), (578, .795), (590, .675), (600, .52), (606, .38), (610, .22), (611.5, .10), (612, .0)], float)
    z = zside(prof[:, 0]); c = spline(np.stack([prof[:, 1], z], -1), .004); bands = [1.905, 1.625, 1.31, .965, .755]
    names = ['yellow', 'black', 'yellow', 'black', 'yellow', 'black']
    zs = []; edges = [c[0, 1]] + bands + [c[-1, 1]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; sb = [np.interp(-e, -c[:, 1], s) for e in edges]
    rows, seg = [], []
    for i in range(6):
        k = max(3, int((sb[i + 1] - sb[i]) / .035)); a = np.linspace(sb[i], sb[i + 1], k + 1)
        g = .008; a[1] = a[0] + g if i else a[1]; a[-2] = a[-1] - g if i < 5 else a[-2]
        rows += list(a[:-1]); seg += [i] * k
    rows.append(s[-1] - 1e-3); rows = np.array(rows); r = np.interp(rows, s, c[:, 0]); zz = np.interp(rows, s, c[:, 1])
    for e in sb[1:-1]: r = r - .004 * np.exp(-((rows - e) / .006) ** 2)     # hairline groove between bands
    nu = 128; a = np.linspace(0, 2 * math.pi, nu, endpoint=False); nv = len(rows)
    V = np.stack([np.cos(a)[:, None] * r, BY + BR * np.sin(a)[:, None] * r, np.broadcast_to(zz, (nu, nv))], -1).reshape(-1, 3)
    F = grid_faces(nu, nv, True, flip=True); fm = [seg[k] % 2 for _ in range(nu) for k in range(nv - 1)]
    F += [tuple(i * nv for i in range(nu)), tuple(i * nv + nv - 1 for i in range(nu))[::-1]]; fm += [0, 1]
    o = make_obj('Body', V, F, ['yellow', 'black'], fm); BVH['body'] = BVHTree.FromPolygons([tuple(v) for v in V], F)
    # collar
    a = np.linspace(0, 2 * math.pi, 97)[:-1]; zc = zside(450.5); R = .545; ring = np.stack([R * np.cos(a), BY + R * BR * np.sin(a), np.full(96, zc)], -1)
    b = np.linspace(0, 2 * math.pi, 12, endpoint=False); outw = nrm(ring - [0, BY, zc])
    V = (ring[:, None] + .026 * (np.cos(b)[None, :, None] * outw[:, None] + np.sin(b)[None, :, None] * np.array([0, 0, 1.]))).reshape(-1, 3)
    F = [(i * 12 + k, i * 12 + (k + 1) % 12, (i + 1) % 96 * 12 + (k + 1) % 12, (i + 1) % 96 * 12 + k) for i in range(96) for k in range(12)]
    col = make_obj('Collar', V, F, 'ink')
    # stinger
    st = np.array([0, BY + BR * .80, 1.05]); q = np.stack([np.zeros(9), np.linspace(st[1], 1.17, 9), 1.08 - .16 * np.linspace(0, 1, 9) ** 1.2], -1)
    V, F = sweep(q, np.linspace(.18, .012, 9), None, 24); return [o, col, make_obj('Stinger', V, F, 'black')]

# ------------------------------------------------------------------ SDF meshing
def rcone(P, a, b, ra, rb):
    ba = b - a; h = np.clip((P - a) @ ba / (ba @ ba), 0, 1)
    return np.linalg.norm(P - a - h[:, None] * ba, axis=1) - (ra + (rb - ra) * h)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def sdf_mesh(fn, lo, hi, vox):
    import openvdb as vdb
    lo = np.array(lo); n = np.ceil((np.array(hi) - lo) / vox).astype(int) + 1
    G = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) * vox + lo
    d = fn(G).reshape(n).astype(np.float32); g = vdb.FloatGrid(4 * vox); g.copyFromArray(np.clip(d, -4 * vox, 4 * vox)); g.gridClass = vdb.GridClass.LEVEL_SET
    p, q = g.convertToQuads(0.0); return p * vox + lo, [tuple(int(i) for i in f[::-1]) for f in q]

AS = .00246   # units per pixel of the arm detail drawing
ARM_Y, ARM_Z = .02, zside(465.5)
def A(X, Yo, Yf): return np.array([.51 + (X - 1224) * AS, ARM_Y - (Yo - 993) * AS, ARM_Z - (Yf - 1003) * AS])
SH, EL, WR = A(1289, 990, 1001), A(1490, 990, 1004), A(1690, 1007, 1006)
FING = {   # joints: knuckle, middle, tip centre; radii (detail pixels)
    'pinky': ([(1722, 976, 999), (1800, 928, 986), (1846, 909, 984), (1886, 895, 991)], [31, 32, 23, 18.5]),
    'ring':  ([(1722, 995, 999), (1822, 960, 981), (1874, 947, 980), (1918, 939, 989)], [34, 33, 25.5, 21.5]),
    'middle':([(1722, 1008, 999), (1830, 996, 980), (1886, 996, 979), (1933, 996, 989)], [34, 33.5, 26.5, 22.5]),
    'index': ([(1722, 1022, 999), (1822, 1033, 981), (1874, 1046, 980), (1920, 1055, 989)], [34, 34, 27, 23.5]),
    'thumb': ([(1712, 1030, 1010), (1752, 1068, 1003), (1796, 1098, 991), (1834, 1128, 982)], [38, 35.5, 29.5, 24.5]),
}
def build_arms():
    chain = [(A(1289, 990, 1001), 63), (A(1400, 985, 1003), 60.5), (A(1500, 990, 1004), 56), (A(1600, 998, 1005), 52), (A(1690, 1007, 1006), 48.5), (A(1716, 1008, 1004), 44)]
    dense = spline(np.array([[*p, r] for p, r in chain]) * [1, 1, 1, .01], .06) * [1, 1, 1, 100]
    fd = {n: spline(np.array([[*A(*j), r * .01] for j, r in zip(J, R)]), .05) * [1, 1, 1, 100] for n, (J, R) in FING.items()}
    def fn(P):
        d = np.full(len(P), 9.)
        for a, b in zip(dense, dense[1:]): d = np.minimum(d, rcone(P, a[:3], b[:3], a[3] * AS, b[3] * AS))
        xk = sstep(P[:, 0], A(1790, 0, 0)[0], A(1872, 0, 0)[0]); k = (26 * (1 - xk) + 5 * xk) * AS
        h = np.full(len(P), 9.)
        for q in fd.values():
            f = np.full(len(P), 9.)
            for a, b in zip(q, q[1:]): f = np.minimum(f, rcone(P, a[:3], b[:3], a[3] * AS, b[3] * AS))
            h = smin(h, f, k)
        return smin(d, h, 34 * AS)
    V, F = sdf_mesh(fn, (.40, -.52, 1.90), (2.45, .42, 2.45), .0095); obs = []
    for s, side in ((1, 'L'), (-1, 'R')):
        v, f = (V, F) if s > 0 else mirror(V, F); o = make_obj(f'Arm.{side}', v, f, 'black')
        m = o.modifiers.new('Smooth', 'SMOOTH'); m.factor = .5; m.iterations = 4; obs.append(o)
    return obs

# ------------------------------------------------------------------ legs, shoes
LX = .435; SHOE = np.array([LX + .18, -.21, -.085]); TOE = math.radians(21)
def build_legs():
    obs = []; n, Fs = cubesphere(24)
    zz = np.linspace(.10, 1.05, 22)
    for s, side in ((1, 'L'), (-1, 'R')):
        V, F = sweep(np.stack([np.full(22, LX), np.zeros(22), zz], -1), np.interp(zz, [.2, .45, .9, 1.05], [.172, .162, .160, .165]), None, 32)
        e = np.where(n[:, 2] < 0, 5.0, 2.0); q = n.copy()
        lo = n[:, 2] < 0
        # flat sole with a rounded edge, dome above
        k = (np.abs(n[:, 2]) ** e + np.hypot(n[:, 0], n[:, 1]) ** e) ** (-1 / e); q = n * k[:, None]
        pl = np.hypot(q[:, 0], q[:, 1]) / np.maximum((np.abs(q[:, 0]) ** 2.4 + np.abs(q[:, 1]) ** 2.4) ** (1 / 2.4), 1e-9)      # squarer footprint
        X = np.stack([.385 * q[:, 0] * pl, .575 * q[:, 1] * pl, .165 + np.where(lo, .165 * q[:, 2], .275 * q[:, 2])], -1)
        c, t = math.cos(TOE), math.sin(TOE); X = np.stack([c * X[:, 0] - t * X[:, 1], t * X[:, 0] + c * X[:, 1], X[:, 2]], -1) + SHOE
        if s < 0: V, F = mirror(V, F); X, Fq = mirror(X, Fs)
        else: Fq = Fs
        obs += [make_obj(f'Leg.{side}', V, F, 'black'), make_obj(f'Shoe.{side}', X, Fq, 'black')]
    return obs

# ------------------------------------------------------------------ wings
WINGS = {}
def build_wings():
    obs = []
    for nm, tr, root, hi in (('WingUp', T.WING_UP, T.WING_UP_ROOT, 1), ('WingLo', T.WING_LO, T.WING_LO_ROOT, 0)):
        c = resample(spline(np.array(tr, float), 1., closed=True), n=145)[:-1]; m = np.array(root, float)
        ctr = c.mean(0); n = len(c); r = np.r_[np.linspace(.0005, .80, 14), [.87, .925, .965, .99, 1.0]]
        X = ctr + (c - ctr)[:, None] * r[None, :, None]
        ax = nrm(ctr - m); perp = np.array([-ax[1], ax[0]]);  # tip direction
        if perp[1] > 0: perp = -perp                          # towards the leading (upper) edge
        q = (X - m); L = ((c - m) @ ax).max(); u = q @ ax / L; w = q @ perp / np.abs((c - m) @ perp).max()
        th = (.085 if hi else .07) * np.sqrt(np.clip(1 - r ** 2, 0, 1))[None] * np.clip(.35 + u, .3, 1) + .008
        def place(X, off):
            x = (T.VIEWS['back']['cx'] - X[..., 0]) / 100; y = (.56 if hi else .58) + .50 * (x - .3); z = zside(X[..., 1]) + (.05 + .04 * (x - .3) if hi else .07)
            N = nrm(np.array([-.50, 1, 0.])); return np.stack([x, y, z], -1) + N * off[..., None]
        # painted highlight: soft sliver near the leading edge, as on the sheet
        hl = np.exp(-(((u - .74) / .17) ** 6 + ((w - (.56 - .35 * (u - .74))) / .12) ** 6))
        at = {'edge': np.r_[np.broadcast_to(r, u.shape).ravel()] * 1.0, 'hl': hl.ravel(), 'u': u.ravel()}
        nv = len(r); A_, B_ = place(X, th), place(X, -th)
        V = np.vstack([A_.reshape(-1, 3), B_.reshape(-1, 3)]); o2 = n * nv
        F = grid_faces(n, nv, True) + grid_faces(n, nv, True, o2, True) + [tuple(i * nv for i in range(n)), tuple(o2 + i * nv for i in range(n))[::-1]]
        F += [(i * nv + nv - 1, (i + 1) % n * nv + nv - 1, o2 + (i + 1) % n * nv + nv - 1, o2 + i * nv + nv - 1)[::-1] for i in range(n)]
        at = {k: np.r_[a, a] for k, a in at.items()}
        Rw = place(m[None], np.zeros(1))[0]; Tw = place((m + ax * L)[None], np.zeros(1))[0]
        for s, side in ((1, 'L'), (-1, 'R')):
            v, f = (V, F) if s > 0 else mirror(V, F); o = make_obj(f'{nm}.{side}', v, f, 'wing', attrs=at); obs.append(o)
            WINGS[f'{nm}.{side}'] = (Rw * [s, 1, 1], Tw * [s, 1, 1])
    return obs

# ------------------------------------------------------------------ materials
def srgb(r, g, b): return tuple((c / 255 / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4) for c in (r, g, b)) + (1.0,)
def pbsdf(name, col, rough, spec=.5, **kw):
    m = bpy.data.materials.new('Bee ' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; MATS[name] = m
    b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    m.diffuse_color = col; return m, m.node_tree, b
def build_mats():
    m, nt, b = pbsdf('yellow', srgb(253, 192, 64), .48, .40, Subsurface_Weight=.12, Subsurface_Radius=(.25, .12, .03), Subsurface_Scale=.5)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'blush'; k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = .62; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'     # only the head carries 'blush'
    nt.links.new(at.outputs['Fac'], k.inputs[0]); nt.links.new(k.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = srgb(253, 192, 64); mx.inputs['B'].default_value = srgb(255, 127, 98); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    pbsdf('nose', srgb(255, 176, 66), .5, .4, Subsurface_Weight=.12, Subsurface_Scale=.3)
    m, nt, b = pbsdf('black', srgb(43, 37, 35), .42, .42)
    m, nt, b = pbsdf('hair', srgb(43, 36, 33), .42, .42)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'crease'; r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements     # darker in the grooves
    e[0].position = .10; e[0].color = srgb(58, 47, 43); e[1].position = .85; e[1].color = srgb(11, 8, 7)
    nt.links.new(at.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color'])
    pbsdf('ink', srgb(22, 21, 21), .38, .3); pbsdf('rim', srgb(10, 12, 14), .28, .28)
    pbsdf('bronze', srgb(214, 150, 74), .25, .5, Metallic=1.0); pbsdf('eyewhite', srgb(252, 238, 228), .35, .4)
    m, nt, b = pbsdf('pupil', srgb(34, 31, 31), .16, .3)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rad'; r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = .80; r.color_ramp.elements[1].position = .93
    r.color_ramp.elements[0].color = srgb(34, 31, 31); r.color_ramp.elements[1].color = srgb(6, 6, 6)
    nt.links.new(at.outputs['Fac'], r.inputs[0])
    g = nt.nodes.new('ShaderNodeAttribute'); g.attribute_name = 'glint'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'     # small bright catch-light with a soft edge
    q = nt.nodes.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs['From Min'].default_value, q.inputs['From Max'].default_value = .58, .86; nt.links.new(g.outputs['Fac'], q.inputs['Value']); nt.links.new(q.outputs[0], mx.inputs['Factor']); nt.links.new(r.outputs[0], mx.inputs['A']); mx.inputs['B'].default_value = srgb(244, 241, 238); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    # lens: clear with a faint warm tint
    m = bpy.data.materials.new('Bee lens'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); MATS['lens'] = m
    N = nt.nodes.new; o = N('ShaderNodeOutputMaterial'); t = N('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (1, .975, .94, 1)
    nt.links.new(t.outputs[0], o.inputs[0])
    # wings: tinted transparent film, bluer and denser towards the rim
    m = bpy.data.materials.new('Bee wing'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); MATS['wing'] = m
    N = nt.nodes.new; K = nt.links.new; o = N('ShaderNodeOutputMaterial'); e = N('ShaderNodeAttribute'); e.attribute_name = 'edge'; h = N('ShaderNodeAttribute'); h.attribute_name = 'hl'
    ramp = N('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.elements[0].position = .45; cr.elements[0].color = srgb(218, 235, 250); cr.elements[1].position = 1; cr.elements[1].color = srgb(120, 176, 230)
    x = cr.elements.new(.90); x.color = srgb(188, 218, 245); K(e.outputs['Fac'], ramp.inputs[0])
    op = N('ShaderNodeValToRGB'); cr = op.color_ramp; cr.elements[0].position = .5; cr.elements[0].color = (.46,) * 3 + (1,); cr.elements[1].position = 1; cr.elements[1].color = (.80,) * 3 + (1,); K(e.outputs['Fac'], op.inputs[0])
    p = N('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = .12; p.inputs['Specular IOR Level'].default_value = .6
    mc = N('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.inputs['B'].default_value = (1, 1, 1, 1); K(h.outputs['Fac'], mc.inputs['Factor']); K(ramp.outputs[0], mc.inputs['A']); K(mc.outputs['Result'], p.inputs['Base Color'])
    K(mc.outputs['Result'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = .14
    mo = N('ShaderNodeMath'); mo.operation = 'MAXIMUM'; K(op.outputs[0], mo.inputs[0]); hm = N('ShaderNodeMath'); hm.operation = 'MULTIPLY'; hm.inputs[1].default_value = .85; K(h.outputs['Fac'], hm.inputs[0]); K(hm.outputs[0], mo.inputs[1])
    t = N('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = srgb(226, 240, 253); mx = N('ShaderNodeMixShader'); K(mo.outputs[0], mx.inputs[0]); K(t.outputs[0], mx.inputs[1]); K(p.outputs[0], mx.inputs[2]); K(mx.outputs[0], o.inputs[0])

# ------------------------------------------------------------------ scene
def area(name, loc, target, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'DISK'; l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o); return o
def build_scene():
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    # soft box studio: white overhead, warm paper below
    w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs[1].default_value = .66
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1; nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements; e[0].position = .30; e[0].color = (.80, .74, .66, 1); e[1].position = .85; e[1].color = (1, .99, .98, 1)
    rig = bpy.data.objects.new('Studio lights', None); sc.collection.objects.link(rig)
    # lights hang on an empty that turns with the camera, like a turntable
    for o in (area('Key', (-3.2, -7, 9.5), (0, 0, 3), 4.5, 650, (1, .985, .96)), area('Fill', (5, -9, 2.6), (0, 0, 2.4), 7, 290), area('Rim', (2, 6.5, 8), (0, 0, 3), 5, 200)): o.parent = rig; o.visible_glossy = o.name != 'Fill'
    me = bpy.data.meshes.new('Floor'); me.from_pydata([(-30, -30, -.085), (30, -30, -.085), (30, 30, -.085), (-30, 30, -.085)], [], [(0, 1, 2, 3)]); f = bpy.data.objects.new('Floor (shadow catcher)', me)
    sc.collection.objects.link(f); f.is_shadow_catcher = True; f.hide_select = True
    c = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); sc.collection.objects.link(c); sc.camera = c
    c.location = (0, -DIST, CAMH); c.rotation_euler = (math.radians(90), 0, 0); c.data.lens = 36 * DIST / 6.04; c.data.shift_y = (2.6 - CAMH) / 6.04; sc.render.resolution_x, sc.render.resolution_y = 1200, 1200
    sc.render.film_transparent = True; sc.cycles.samples = 128; sc.cycles.use_denoising = True

def group():
    """'Bee' holds the rig and every character mesh (append or link this one); 'Studio' holds camera, lights and floor"""
    root = bpy.context.scene.collection; ro = bpy.data.objects.get('BeeRig'); studio = {'Camera', 'Key', 'Fill', 'Rim', 'Studio lights', 'Floor (shadow catcher)'}
    C = {n: bpy.data.collections.new(n) for n in ('Bee', 'Studio')}
    for c in C.values(): root.children.link(c)
    for o in list(root.objects): C['Studio' if o.name in studio else 'Bee'].objects.link(o); root.objects.unlink(o)

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'bee-base.blend')
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    build_mats(); build_scene(); parts = [build_head(), build_hair()]
    parts += build_face() + build_glasses() + build_antennae() + build_body() + build_arms() + build_legs() + build_wings()
    if '--no-rig' not in argv:
        import bee_rig; bee_rig.rig(sys.modules[__name__], parts)
    group(); print('verts', sum(len(o.data.vertices) for o in parts)); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('built %.1fs -> %s' % (time.time() - t0, out))
if __name__ == '__main__': main()
