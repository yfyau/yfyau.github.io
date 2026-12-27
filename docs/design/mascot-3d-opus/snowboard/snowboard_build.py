"""Builds snowboard.blend: the base bee carving on a snowboard. A still for now, but posed on the rig so it can move later.

blender -b --factory-startup --python-exit-code 1 -P snowboard_build.py -- [--out FILE.blend] [--draft]

The clothes are modelled round the riding pose and then moved back to the rest pose through their own weights
(`dress`), so the pose shows them exactly as modelled and every later pose bends them with the bones.
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE); sys.path[:0] = [os.path.join(BASE, 'barista'), BASE]; sys.dont_write_bytecode = True
import bee_build as bb, bee_rig, barista_build as ba      # read only: helpers, arm solver and lights are shared with the barista scene
from bee_build import rcone, smin, nrm
from barista_build import ss, rotm, ap, m4, srgb

DRAFT = '--draft' in sys.argv; VOX = 1.9 if DRAFT else 1.0
def smax(a, b, k): return -smin(-a, -b, k)

# ------------------------------------------------------------------ pose. Rider space: deck top at z = 0, the bee faces -Y, his left is +X
ROLL, TIP = 13.5, 9.         # the slope: clockwise lean seen by the viewer, and how far the deck tips towards him, degrees
YAW = -5.                    # the nose of the board points a little at the viewer
STANCE = .94                 # half the distance between the feet
TOES = {'L': 12., 'R': -12.} # duck stance, binding angles from straight across the board: front foot (his left) towards the nose, back foot towards the tail
HIPS, HIP_TURN = np.array([-.04, .16, .62]), (9., 0., YAW)          # how far the hips move from the base pose; turns about x, y, z. Hips and shoulders stay in line with the board
THIGH, SHIN = .80, .70       # longer than the base legs, which are too short to bend
BOOT = 1.28                  # size of boots and bindings
ANKLE = .44 * BOOT
ARM = 1.34                   # arms longer than the base too, to reach out past the thick jacket
WRIST = {'R': (-.93, -.20, -.22), 'L': (.92, -.26, -.20)}           # from the shoulder: out over tail and nose, about chest height
HAND = {'R': (-.92, -.30, -.20), 'L': (.92, -.34, -.10)}            # where the fingers point
ARM_BEND, THUMB_UP = .90, 50.                                       # reach (1 is a straight arm), and how far the palms roll so that the thumbs come up
U = rotm((0, 0, 1), YAW) @ np.array([1., 0, 0]); ACROSS = np.cross([0, 0, 1], U)       # along the board, and away from the viewer
def feet():
    r = {}
    for sd, s in (('L', 1), ('R', -1)): R = rotm((0, 0, 1), YAW + TOES[sd]); r[sd] = m4(R, U * STANCE * s + R @ np.array([0, .27 * BOOT, 0]))      # origin under the ankle, toes along local -Y
    return r

# ------------------------------------------------------------------ meshing and skinning
def mesh(fn, lo, hi, vox):
    """level set -> quads; only the cells near the surface are evaluated finely. fn must not change faster than about 1.5 per unit"""
    import openvdb as vdb
    vox *= VOX; lo = np.array(lo, float); B = 6; m = np.ceil((np.array(hi) - lo) / (vox * B)).astype(int) + 1
    G = np.stack(np.meshgrid(*[np.arange(k) for k in m], indexing='ij'), -1).reshape(-1, 3); c = fn(G * vox * B + (B - 1) / 2 * vox + lo).reshape(m)
    d = np.repeat(np.repeat(np.repeat(np.sign(c), B, 0), B, 1), B, 2).astype(np.float32) * 9; near = np.argwhere(np.abs(c) < vox * B * 1.45)
    L = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3)
    for i in range(0, len(near), 4000): I = (near[i:i + 4000, None] * B + L).reshape(-1, 3); d[I[:, 0], I[:, 1], I[:, 2]] = fn(I * vox + lo)
    g = vdb.FloatGrid(4 * vox); g.copyFromArray(np.clip(d, -4 * vox, 4 * vox)); g.gridClass = vdb.GridClass.LEVEL_SET; p, q = g.convertToQuads(0.0); p = p * vox + lo
    # two shrink-free smoothing passes take the voxel steps off
    e = np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]).astype(int); n = np.bincount(e.ravel(), minlength=len(p))[:, None]
    for k in (.6, -.62, .6, -.62):
        s = np.stack([np.bincount(e[:, 0], p[e[:, 1], j], len(p)) + np.bincount(e[:, 1], p[e[:, 0], j], len(p)) for j in range(3)], -1); p = p + k * (s / n - p)
    return p, [tuple(int(i) for i in f[::-1]) for f in q]
def bone_m(b): P = RIG.pose.bones[b]; return np.array(P.matrix @ P.bone.matrix_local.inverted())
def posed(b, p): return ap(bone_m(b), p)
def dress(name, V, F, m, W, coll=None):
    """an object modelled in the riding pose: weights, then the inverse of its own skinning"""
    V = np.asarray(V, float); n = len(V); W = {b: np.round(np.broadcast_to(np.asarray(w, float), (n,)), 3) for b, w in W.items()}; tot = sum(W.values()); assert tot.min() > 0, name
    M = sum((w / tot)[:, None, None] * bone_m(b)[None] for b, w in W.items()); R = np.linalg.solve(M[:, :3, :3], (V - M[:, :3, 3])[..., None])[..., 0]
    o = ba.recalc(ba.obj(name, R, F, bb.MATS[m] if isinstance(m, str) else m)); PROPS.objects.unlink(o); BEE.objects.link(o)
    for b, w in W.items():
        g = o.vertex_groups.new(name=b); w = w / tot
        for v in np.unique(w[w > .001]): g.add(np.where(w == v)[0].tolist(), float(v), 'REPLACE')
    o.parent = RIG; md = o.modifiers.new('BeeRig', 'ARMATURE'); md.object = RIG; return o
def tree(V, F): return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F])
def shoot(t, o, d, off=0.):
    """rays onto a mesh: points lifted by off, and normals facing the ray"""
    P, N = [], []
    for a, b in zip(np.atleast_2d(o), np.broadcast_to(d, np.atleast_2d(o).shape)):
        h = t.ray_cast(Vector(a), Vector(b)); assert h[0] is not None, ('a trim ray missed', a, b); n = np.array(h[1]); n = -n if n @ b > 0 else n; P.append(np.array(h[0]) + n * off); N.append(n)
    return np.array(P), np.array(N)
def smooth(N, k=2):
    for _ in range(k): N = np.vstack([N[:1], (N[:-2] + 2 * N[1:-1] + N[2:]) / 4, N[-1:]])
    return N
def box(P, c, h, r):
    q = np.abs(P - c) - (np.asarray(h) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def ell(P, c, r): q = (P - c) / r; k = np.linalg.norm(q, axis=-1); return (k - 1) * k / np.maximum(np.linalg.norm(q / r, axis=-1), 1e-6)
def lumps(P, f, seed):
    """smooth pseudo noise in about -1..1"""
    r = np.random.default_rng(seed); return sum(np.sin(P @ (nrm(r.normal(size=3)) * f * r.uniform(.7, 1.4)) + r.uniform(0, 6)) for _ in range(5)) / 2.6

# ------------------------------------------------------------------ rig and pose
def limbs_longer():
    """only in this scene: longer thigh and shin bones, straight down from the hip, and longer arms. The base limbs are not used"""
    el, wr = bb.SH + (bb.EL - bb.SH) * ARM, bb.SH + (bb.EL - bb.SH) * ARM + (bb.WR - bb.EL) * ARM; hand = wr - bb.WR
    bpy.context.view_layer.objects.active = RIG; bpy.ops.object.mode_set(mode='EDIT'); E = RIG.data.edit_bones
    for sd, s in (('L', 1), ('R', -1)):
        p = np.array([s * .40, bb.BY, 1.02]); q = p - [0, 0, THIGH]; r = q - [0, 0, SHIN]; t, h, f = (E[n + sd] for n in ('thigh.', 'shin.', 'foot.')); f.use_connect = h.use_connect = False
        t.head, t.tail, h.head, h.tail, f.head, f.tail = p, q, q, r, r, r + [0, -.5, -.15]
        for b in (t, h): b.align_roll(Vector((0, -1, 0)))
        f.use_connect = h.use_connect = True; m = np.array([s, 1, 1]); U_, L_ = E['upperarm.' + sd], E['forearm.' + sd]
        for b in [E['hand.' + sd]] + list(E['hand.' + sd].children_recursive):
            if not b.use_connect: b.head = np.array(b.head) + hand * m
            b.tail = np.array(b.tail) + hand * m
        U_.tail = el * m; L_.tail = wr * m
    bpy.ops.object.mode_set(mode='OBJECT'); bb.EL, bb.WR = el, wr       # the arm solver reads these
def leg_ik(sd, F):
    """hip to ankle; F is the foot frame from feet()"""
    P = RIG.pose.bones; hip = np.array(P['thigh.' + sd].head); an = ap(F, [0, 0, ANKLE]); d = an - hip; D = np.linalg.norm(d); reach = D / (THIGH + SHIN); assert reach < .99, 'a leg is too short'
    u = d / D; c = (THIGH ** 2 + D * D - SHIN ** 2) / (2 * THIGH * D); toe = F[:3, :3] @ np.array([0, -1., 0]); p = nrm(toe - u * (toe @ u)); q = np.cross(u, p)
    # the knee can swing round the line from hip to ankle: take the place where, seen from above, it stands over the toes
    a = np.radians(np.linspace(-80, 80, 321))[:, None]; K = hip + THIGH * (u * c + (np.cos(a) * p + np.sin(a) * q) * math.sqrt(1 - c * c)); h = nrm((K - an)[:, :2]); kn = K[np.argmax(h @ toe[:2])]
    down = np.array([0, 0, -1.]); ba.set_world(P['thigh.' + sd], ba.swing(down, nrm(kn - hip)), hip); ba.set_world(P['shin.' + sd], ba.swing(down, nrm(an - kn)), kn); ba.set_world(P['foot.' + sd], F[:3, :3], an); return reach
# all four wings leave the jacket close together, high in the middle of the back: root positions in chest rest space, for his left side
ROOT = {'WingUp.': (.10, .852, 1.88), 'WingLo.': (.10, .85, 1.78)}
def pose():
    P = RIG.pose.bones; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); T = bee_rig.turn
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); M = P['hips'].matrix.copy(); M.translation += Vector(HIPS); P['hips'].matrix = M; bpy.context.view_layer.update()
    for ax, a in zip((X, Y, Z), HIP_TURN): T('hips', ax, a)
    T('chest', X, 4); T('chest', Y, -1); T('chest', Z, 0); T('head', X, -17); T('head', Y, -1.5); T('head', Z, 16)
    for sd, s in (('L', 1), ('R', -1)):
        T('antenna1.' + sd, Y, -4); T('antenna2.' + sd, Y, -7); T('antenna2.' + sd, X, 6)       # trailing a little behind the turn
        T('WingUp.' + sd, Z, 5); T('WingUp.' + sd, Y, s * (25 if s < 0 else 17)); T('WingLo.' + sd, Z, 16 if s < 0 else -14); T('WingLo.' + sd, Y, s * (9 if s < 0 else 3))      # swung out sideways, to show past the sleeves
        for n, k in (('WingUp.', (1, 1.34, 1.35)), ('WingLo.', (1, 1.55, 1.45))): M = P[n + sd].matrix.copy(); M.translation = Vector(posed('chest', np.array(ROOT[n]) * [s, 1, 1])); P[n + sd].matrix = M; P[n + sd].scale = k      # out through the jacket; rounder than in the base, as in the artwork
    log = {}
    for sd, F in feet().items(): log['leg ' + sd] = round(float(leg_ik(sd, F)), 2)
    for sd, s in (('L', 1), ('R', -1)):
        sh = np.array(P['upperarm.' + sd].head); L = np.linalg.norm(bb.EL - bb.SH) + np.linalg.norm(bb.WR - bb.EL); wr = sh + np.array(WRIST[sd]) / np.linalg.norm(WRIST[sd]) * L * ARM_BEND
        R = ba.swing((s, 0, 0), nrm(np.array(HAND[sd], float))) @ rotm((1, 0, 0), -THUMB_UP); r = ba.arm_ik(sd, R, wr - R @ (bb.WR * [s, 1, 1]), (.1, .35, -.95)); log['arm ' + sd] = round(r['reach'], 2); assert r['err'] < 1e-3
    print('REACH', log)

# ------------------------------------------------------------------ clothes
def sleeve_param(P, sd):
    """distance along the arm (elbow = 0) and share of the forearm"""
    J = RIG.pose.bones; a, e, w = (np.array(J[n + sd].head) for n in ('upperarm.', 'forearm.', 'hand.')); ax = nrm(nrm(e - a) + nrm(w - e)); s = (P - e) @ ax; return s, ss(s, -.20, .20)
def arm_sdf(P, sd):
    J = RIG.pose.bones; a, e, w = (np.array(J[n + sd].head) for n in ('upperarm.', 'forearm.', 'hand.')); w = w + nrm(w - e) * .02
    d = smin(rcone(P, a, e, .345, .330), rcone(P, e, w, .330, .300), .10); s, _ = sleeve_param(P, sd); f = nrm(w - e); end = (P - w) @ f
    d = d - .030 * (1 - 2 * np.abs(np.sin(s * 10 + .9 * lumps(P, 3, 5))) ** .8) * np.exp(-(s / .30) ** 2) - .013 * lumps(P, 6, 7)
    d = d - .022 * ss(end, -.15, -.12) + .013 * np.exp(-((end + .135) / .012) ** 2)      # cuff
    d = smax(d, end, .07); q = P - w; hole = np.linalg.norm(q - (q @ f)[:, None] * f, axis=1) - .245; return smax(d, -np.maximum(hole, -.10 - end), .05)
def torso_sdf(P):
    Q = ap(np.linalg.inv(bone_m('chest')), P); y = (Q[:, 1] - bb.BY) / bb.BR; r = np.hypot(Q[:, 0], y); z = Q[:, 2]; a = np.arctan2(Q[:, 0], -y)
    zs, rs = [.8, 1.0, 1.12, 1.35, 1.6, 1.85, 2.05, 2.25, 2.5], [1.07, 1.09, 1.09, 1.05, .98, .87, .74, .60, .5]; R = np.interp(z, zs, rs); R = (R + np.interp(z - .07, zs, rs) + np.interp(z + .07, zs, rs)) / 3
    low = .98 - .05 * np.cos(a)      # hem, a little longer behind
    d = (r - R) * .90 - .026 * lumps(Q * [1, 1, .55], 5, 3) * ss(z, 1.0, 1.3) - .022 * np.sin(z * 17 + 2.2 * np.sin(a * 2 + .7)) * ss(z, 1.05, 1.2) * (1 - ss(z, 1.45, 1.75))
    d = d - .018 * (1 - ss(z - low, .12, .15)) + .012 * np.exp(-((z - low - .135) / .012) ** 2); d = smax(smax(d, low - z, .07), z - 2.30, .1)
    front = Q[:, 1] < bb.BY; x = np.abs(Q[:, 0]); d = d + .013 * np.exp(-((z - 1.78 - .10 * x) / .013) ** 2) * ss(x, .10, .16)      # yoke
    d = d - .012 * ss(.145 - x, 0, .02) * front + .010 * np.exp(-((x - .150) / .011) ** 2) * front      # flap beside the zip
    # sharp gathers above the hem
    d = d + .016 * np.exp(-(np.abs(np.sin(a * 6.5 + .8 * np.sin(z * 5))) / .16) ** 1.4) * ss(z - low, .14, .19) * (1 - ss(z - low, .26, .42))
    return smax(d, -np.maximum((r - R + .09) * .9, z - low - .30), .05), Q      # hollow at the hem
def hood_sdf(Q):
    """the hood lying round the neck: a fat roll behind, thinner collar ends that meet at the zip"""
    q = Q - [0, bb.BY, 0]; a = np.arctan2(q[:, 0], -q[:, 1]); b = ss(np.abs(a), .25, 2.2); r = np.hypot(q[:, 0], q[:, 1] / np.where(q[:, 1] > 0, .78, .92)); R = .62 + .40 * b; z0 = 2.17 + .10 * b; h = .17 + .03 * b; w = .10 + .17 * b
    k = np.hypot((r - R) / w, (Q[:, 2] - z0 - .25 * (r - R) * b) / h); d = (k - 1) * np.minimum(w, h) * .95; d = d - .022 * np.sin(a * 6 + 1.8 * np.sin(Q[:, 2] * 9)) * b; return d + .014 * np.exp(-((Q[:, 2] - z0 - .02) / .014) ** 2) * (r > R) * ss(b, .05, .2)       # seam along the roll
def head_off(P):
    """height over the bare skull, for points in head rest space; and the direction it belongs to"""
    n = bb.skull_dir(P); return ((P - bb.skull(n)) * bb.skull_nrm(n)).sum(-1), n
def build_jacket():
    MH = np.linalg.inv(bone_m('head'))
    def body(P, arms=False):
        t, Q = torso_sdf(P); hd = hood_sdf(Q); t = smin(smin(t, arm_sdf(P, 'L'), .16), arm_sdf(P, 'R'), .16) if arms else t; d = smin(t + .030 * np.exp(-(hd / .035) ** 2), hd, .012); H = ap(MH, P); e = np.full(len(P), 9.); near = (Q[:, 2] > 1.7) & (d < .3); near[near] &= np.linalg.norm(H[near] - bb.HC, axis=1) < 2.2
        if near.any(): e[near] = head_off(H[near])[0] - .03 - .17 * ss(np.abs(np.arctan2(H[near][:, 0], -(H[near][:, 1] - bb.HC[1]))), .95, 1.15) * ss(H[near][:, 2], 2.42, 2.58)
        return smax(d, -e, .04), Q       # the hood makes room for the chin and the helmet
    fn = lambda P: body(P, True)[0]
    c = posed('chest', [0, bb.BY, 1.7]); V, F = mesh(fn, c - [2.1, 1.3, 1.6], c + [2.1, 1.5, 1.3], .0125); d, Q = body(V); W = {}; left = np.ones(len(V))
    for sd in 'LR':
        s, k = sleeve_param(V, sd); w = ss(d - arm_sdf(V, sd), -.16, .22) * ss(np.abs(Q[:, 0]), .45, .80); W['upperarm.' + sd] = w * (1 - k); W['forearm.' + sd] = w * k; left = left - w
    t = ss(Q[:, 2], .95, 1.75); W['hips'] = left * (1 - t); W['chest'] = left * t; dress('Jacket', V, F, 'coral', W)
    # trims lie on the finished jacket
    bvh = tree(V, F); fwd = bone_m('chest')[:3, :3] @ np.array([0, 1., 0]); hips = lambda q: dict(hips=1 - ss(q[:, 2], .95, 1.75), chest=ss(q[:, 2], .95, 1.75)); back = np.linalg.inv(bone_m('chest'))
    def lay(q, off): return shoot(bvh, posed('chest', q), fwd, off)
    z = np.linspace(2.27, .955, 90); line = np.stack([0 * z, 0 * z - 2.2, z], -1); p, n = lay(line, .004); n = nrm(smooth(n, 6)); p = smooth(p, 3)
    tape, teeth = bb.sweep(p, .052, n, 12, .28), []; q = bb.resample(p + n * .017, .030); m = nrm(np.stack([np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(n)), n[:, i]) for i in range(3)], -1)); t = nrm(np.gradient(q, axis=0)); sd = np.cross(m, t)
    sph, fs = bb.cubesphere(4); teeth = [(a + (sph[:, :1] * .019 * u + sph[:, 1:2] * .010 * v + sph[:, 2:] * .010 * w), fs) for a, u, v, w in zip(q, sd, t, m)]
    pull = q[4] + m[4] * .03; tag = bb.sweep(np.stack([pull + t[4] * x + m[4] * .012 for x in np.linspace(.03, .17, 6)]), [.020, .026, .028, .030, .030, .026], np.repeat(m[4:5], 6, 0), 14, .4); slide = (pull + (sph[:, :1] * .038 * sd[4] + sph[:, 1:2] * .045 * t[4] + sph[:, 2:] * .024 * m[4]), fs)
    for name, parts, mt in (('Zip tape', [tape], 'trim'), ('Zip teeth', teeth, 'gun'), ('Zip pull', [tag, slide], 'gun')): v, f = bb.join(parts); dress(name, v, f, mt, hips(ap(back, v)))
    parts = []; welts = []
    for s in (-1, 1):
        k = np.linspace(0, 1, 24); q = np.stack([s * (.44 + .23 * k), 0 * k - 2.2, 1.56 - .30 * k], -1); p, n = lay(q, .006); n = nrm(smooth(n, 6)); p = smooth(p, 4); welts.append(bb.sweep(p, .060, n, 14, .30)); parts.append(bb.sweep(p + n * .012, .034, n, 12, .40))
    v, f = bb.join(welts); dress('Pocket welts', v, f, 'coral', hips(ap(back, v))); v, f = bb.join(parts); dress('Pocket zips', v, f, 'trim', hips(ap(back, v)))
    # neck gaiter, dark behind the collar
    zz = np.linspace(1.7, 2.32, 14); v, f = bb.sweep(np.stack([0 * zz, 0 * zz + bb.BY - .02, zz], -1), np.interp(zz, [1.7, 2.32], [.50, .50]), None, 48); dress('Neck gaiter', posed('chest', v), f, 'cloth', dict(chest=1.))
def build_trousers():
    J = RIG.pose.bones; pts = {sd: [np.array(J[n + sd].head) for n in ('thigh.', 'shin.', 'foot.')] for sd in 'LR'}; MP = np.linalg.inv(bone_m('hips'))
    def leg(P, sd):
        h, k, a = pts[sd]; low = a + (k - a) * .42; d = smin(rcone(P, h, k, .46, .415), rcone(P, k, low, .415, .385), .12); ax = nrm(nrm(k - h) + nrm(a - k)); s = (P - k) @ ax; u = nrm(k - a); e = (P - low) @ u
        d = d - .024 * np.sin(s * 15 + 2.6 * lumps(P, 2.6, 11)) * np.exp(-(s / .36) ** 2) * (.5 + .5 * np.tanh(2 * lumps(P, 2.2, 19))) - .022 * np.sin(e * 22 + 2.4 * lumps(P, 2.6, 13)) * np.exp(-((e - .12) / .15) ** 2) - .020 * lumps(P, 4.5, 17) + .012 * np.exp(-((e - .075) / .012) ** 2)
        return smax(d, -e, .08), s
    def pel(P): return ell(ap(MP, P), np.array([0, bb.BY + .02, 1.10]), np.array([.90, .80, .46]))
    def fn(P): return smin(smin(leg(P, 'L')[0], leg(P, 'R')[0], .07), pel(P), .14)
    A = np.vstack([np.vstack(v) for v in pts.values()]); V, F = mesh(fn, A.min(0) - [.7, .75, .15], A.max(0) + [.7, .8, .45], .0125); p = pel(V); W = {}; tot = 0; D = {sd: leg(V, sd) for sd in 'LR'}
    for sd in 'LR':
        o = D['R' if sd == 'L' else 'L'][0]; w = ss(p - D[sd][0], -.12, .30) * ss(o - D[sd][0], -.10, .10); k = ss(D[sd][1], -.20, .20); W['thigh.' + sd] = w * (1 - k); W['shin.' + sd] = w * k; tot = tot + w
    W['hips'] = np.clip(1 - tot, 0, 1); dress('Trousers', V, F, 'cloth', W)
def build_mitts():
    w = bb.WR
    def fn(P):
        Q = P - w; d = smin(ell(Q, np.array([.25, 0, -.01]), np.array([.30, .30, .22])), ell(Q, np.array([.48, .02, -.09]), np.array([.28, .28, .185])), .12)
        for y in (-.075, .045, .160): d = d + .020 * np.exp(-((Q[:, 1] - y - .03 * Q[:, 0]) / .017) ** 2) * ss(Q[:, 0], .30, .46)      # finger seams
        th = smin(rcone(Q, np.array([.12, -.12, -.03]), np.array([.27, -.36, -.06]), .130, .122), rcone(Q, np.array([.27, -.36, -.06]), np.array([.45, -.52, -.12]), .122, .100), .04); d = smin(d, th, .05)
        return smin(d, rcone(Q, np.array([-.07, 0, 0]), np.array([.05, 0, 0]), .185, .200), .07)
    V, F = mesh(fn, w - [.45, .70, .40], w + [.90, .42, .35], .0095)
    for sd, s in (('L', 1), ('R', -1)): v, f = (V, F) if s > 0 else bb.mirror(V, F); dress('Mitt.' + sd, posed('hand.' + sd, w * [s, 1, 1] + (v - w * [s, 1, 1]) * 1.08), f, 'glove', {'hand.' + sd: 1.})

# ------------------------------------------------------------------ helmet and goggles, in head rest space
XW = 1.62                    # azimuth to width at the goggles
def face(P):
    e, n = head_off(P); return e, XW * np.arctan2(P[..., 0], -(P[..., 1] - bb.HC[1])), P[..., 2]
def rbox2(x, y, w, h, r): a, b = np.abs(x) - w + r, np.abs(y) - h + r; return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r
G_W, G_LO, G_HI = 1.40, 2.98, 4.22
def goggle2(X, z):
    """outline of the goggles in face coordinates: a dip above the nose, an arch over it, narrower at the temples"""
    hi = G_HI - .12 * np.exp(-(X / .26) ** 2) - .06 * ss(np.abs(X), .8, 1.4); lo = G_LO + .47 * np.exp(-(X / .29) ** 2) + .05 * ss(np.abs(X), .9, 1.4); H = (G_HI - G_LO) / 2; m, h = (hi + lo) / 2, (hi - lo) / 2; return rbox2(X, (z - m) * (.35 + .65 * H / h), G_W, H, .32)
HOLE = None
def antenna_axis():
    """where each antenna leaves the helmet, on his left side"""
    V = bee_rig.co(bpy.data.objects['Antenna.L']); a0, a1 = np.array([.40, -.085, 4.70]), np.array([.545, -.13, 4.98]); near = V[np.abs(V[:, 2] - 4.80) < .03]; near = near[near[:, 0] < .8]; c = near.mean(0); near = V[np.abs(V[:, 2] - 4.62) < .03]; b = near.mean(0); return c, nrm(c - b)
def build_helmet():
    c, ax = antenna_axis(); lo, hi = bb.HC - [1.85, 1.75, 1.10], bb.HC + [1.85, 1.75, 1.80]
    def fn(P):
        e, X, z = face(P); d = np.abs(e - .130) - .050; Q = P * np.where(P[:, :1] < 0, -1, 1) ** np.array([1, 0, 0]); q = Q - c; h = q @ ax; r = np.linalg.norm(q - h[:, None] * ax, axis=1); r = np.where(h > -.45, r, 9.)
        d = d - .022 * np.exp(-((r - .250) / .032) ** 2) * (e > .1) + .010 * np.exp(-((r - .312) / .014) ** 2) * (e > .1)       # raised ring round each hole
        op = rbox2(X, z - 2.2, 1.66 - .10 * ss(z, 3.0, 2.2), 2.10, .62); d = smax(d, -op, .055); d = smax(d, (2.66 - .10 * ss(np.abs(X), 3.2, 4.8)) - z, .055)       # face opening, lower edge
        d = d + .010 * np.exp(-((op - .10) / .012) ** 2) * (e > .1); return smax(d, .195 - r, .04)
    V, F = mesh(fn, lo, hi, .0135); dress('Helmet', posed('head', V), F, 'shell', dict(head=1.))
    # dark foam seat inside the holes
    parts = []
    for s in (1, -1): m = [s, 1, 1]; parts.append(bb.sweep(np.stack([(c + ax * h) * m for h in np.linspace(-.40, -.17, 5)]), .215, None, 32))
    v, f = bb.join(parts); dress('Helmet seats', posed('head', v), f, 'ink', dict(head=1.))
def build_goggles():
    def frame(P):
        e, X, z = face(P); g = goggle2(X, z); k = np.where(e > .19, .0, .018); d = smax(np.abs(g + .068) - .068 + k, np.abs(e - .155) - .115, .05); return d + .010 * np.exp(-((e - .19) / .010) ** 2)
    V, F = mesh(frame, bb.HC - [1.75, 1.75, .6], bb.HC + [1.75, .10, 1.35], .0115); dress('Goggles frame', posed('head', V), F, 'frame', dict(head=1.))
    def strap(P): e, X, z = face(P); d = smax(smax(np.abs(e - .218) - .026, np.abs(z - 3.60) - .165, .03), 1.50 - np.abs(X), .03); return d + .007 * np.exp(-((np.abs(z - 3.60) - .115) / .010) ** 2)
    def clip(P): e, X, z = face(P); q = np.stack([np.abs(X), z, e], -1); return smin(box(q, np.array([1.50, 3.58, .200]), np.array([.17, .245, .080]), .05), box(q, np.array([1.70, 3.59, .250]), np.array([.055, .215, .045]), .035), .02)
    V, F = mesh(strap, bb.HC - [1.85, 1.75, .3], bb.HC + [1.85, 1.75, .9], .0135); dress('Goggles strap', posed('head', V), F, 'cloth', dict(head=1.))
    V, F = mesh(clip, bb.HC - [1.85, 1.75, .3], bb.HC + [1.85, .6, .9], .0115); dress('Goggles clips', posed('head', V), F, 'frame', dict(head=1.))
    # one curved clear lens; its rim runs inside the frame
    a = np.linspace(-1, 1, 121); X = a * (G_W - .05); zz = np.linspace(-1, 1, 49); P = np.zeros((121, 49, 3)); U_ = np.zeros((121, 49))
    top = np.array([max(z for z in np.linspace(2.8, 4.4, 321) if goggle2(np.array(x), np.array(z)) < -.05) for x in X]); bot = np.array([min(z for z in np.linspace(2.8, 4.4, 321) if goggle2(np.array(x), np.array(z)) < -.05) for x in X])
    z = bot[:, None] + (top - bot)[:, None] * (zz + 1) / 2; az = np.broadcast_to((X / XW)[:, None], z.shape); D = np.stack([np.sin(az), -np.cos(az), 0 * az], -1); lo, hi = 0 * z + .5, 0 * z + 2.4
    for _ in range(30): m = (lo + hi) / 2; q = np.stack([D[..., 0] * m, bb.HC[1] + D[..., 1] * m, z], -1); e = head_off(q.reshape(-1, 3))[0].reshape(m.shape); lo, hi = np.where(e < .195, m, lo), np.where(e < .195, hi, m)
    o = dress('Goggles lens', posed('head', q.reshape(-1, 3)), bb.grid_faces(121, 49), 'visor', dict(head=1.)); g = goggle2(np.broadcast_to(X[:, None], z.shape), z)
    o.visible_shadow = False
    for k, v in (('rim', ss(-g, .10, .34)), ('x', np.broadcast_to(X[:, None], z.shape)), ('z', z)): o.data.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32).ravel())

# ------------------------------------------------------------------ boots, bindings, board
def build_boots():
    def boot(P):
        d = smin(rcone(P, np.array([0, .02, .25]), np.array([0, -.50, .215]), .265, .285), rcone(P, np.array([0, .03, .25]), np.array([0, .055, .80]), .275, .315), .20); d = smax(d, .10 - P[:, 2], .05); d = smax(d, P[:, 2] - .80, .10)
        s = P[:, 1] - .9 * P[:, 2]; d = d + .014 * sum(np.exp(-((s - c) / .013) ** 2) for c in (-.42, -.60)) * ss(-P[:, 1], .0, .12) + .012 * np.exp(-((P[:, 2] - .62) / .014) ** 2)       # quilting lines
        x = P[:, 0]; y = P[:, 1] + .245; sole = np.maximum(rbox2(x, y, .315 - .03 * ss(y, .1, .5), .575, .27), np.abs(P[:, 2] - .095) - .055); return smin(d, sole - .012, .025)
    V, F = mesh(boot, (-.45, -.95, 0), (.45, .50, .95), .0105); bvh = tree(V, F)
    def band(c, d, a0, a1, wide, off=.018, thick=.24):
        """strap round the boot: rays from c in the plane across it; d is the direction the strap leans"""
        a = np.radians(np.linspace(a0, a1, 40)); D = np.sin(a)[:, None] * np.array([1., 0, 0]) + np.cos(a)[:, None] * nrm(np.array(d, float)); p, n = [], []
        for q in D:
            h = bvh.ray_cast(Vector(np.array(c) + q * .9), Vector(-q)); p.append(np.array(h[0]) + q * off); n.append(q)
        p = smooth(np.array(p), 3); return bb.sweep(p, wide, np.array(n), 16, thick), p, np.array(n)
    toe, ankle = band((0, -.50, .17), (0, -.45, 1), -108, 108, .115), band((0, -.10, .34), (0, -.80, 1), -112, 112, .115); parts, steel = [toe[0], ankle[0]], []
    for (_, p, n), i in ((ankle, 21), (toe, 23)):
        t = nrm(p[i + 1] - p[i - 1]); u = np.cross(n[i], t); s, fs = bb.cubesphere(6); s = np.sign(s) * np.abs(s) ** .45; k = 1. if i == 21 else .8
        steel.append((p[i] + n[i] * .034 + s[:, :1] * t * .085 * k + s[:, 1:2] * u * .060 * k + s[:, 2:] * n[i] * .018, fs)); parts += [bb.sweep(np.stack([p[i] + n[i] * .055 + t * x for x in np.linspace(-.05, .15, 6)]), .040 * k, np.repeat(n[i:i + 1], 6, 0), 12, .35)]
    def binding(P):
        x, y, z = P.T; plate = np.maximum(rbox2(x, y + .20, .375, .53, .16), np.abs(z - .022) - .022) - .012
        rail = np.maximum(np.maximum(np.abs(np.abs(x) - .372) - .016, np.abs(y + .13) - .40), np.abs(z - .10) - (.10 + .05 * ss(y, -.2, .2))) - .016
        r = np.hypot(x, (y - .03) * 1.0); back = np.maximum(np.abs(r - .385) - .014, np.maximum(.10 - y - .05 * z, np.abs(z - .36) - .34)) - .018; back = smax(back, np.hypot(x / .30, (z - .42) / .34) * .3 - .36, .05); win = np.hypot(np.maximum(np.abs(x) - .06, 0), (z - .46) / 1.4) - .070
        return smin(smin(plate, rail, .03), smax(back, -win, .03), .03)
    Vb, Fb = mesh(binding, (-.50, -.85, -.03), (.50, .52, 1.02), .0105)
    for sd, M in feet().items():
        side = np.array([1 if sd == 'L' else -1, 1, 1]); fl = (lambda f: f) if sd == 'L' else (lambda f: [q[::-1] for q in f]); at = lambda v: ap(M, np.asarray(v) * side * BOOT)
        dress('Boot.' + sd, at(V), fl(F), 'boot', {'foot.' + sd: 1.}); v, f = bb.join(parts); s, g = bb.join(steel)
        for n, a, b, m in (('Binding straps.', v, f, 'strap'), ('Binding buckles.', s, g, 'gun'), ('Binding.', Vb, Fb, 'frame')): o = ba.recalc(ba.obj(n + sd, at(a), fl(b), bb.MATS[m])); o.parent = RIDER
LONG, HALF, THICK = 2.92, .635, .085
def lift(s): return .40 * (np.clip(np.abs(s) - 1.75, 0, None) / (LONG - 1.75)) ** 1.8       # nose and tail
def board_pt(s, t, z=0.):
    """along, across (minus = near edge), height -> rider space"""
    s, t, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float), np.asarray(z, float)); return s[..., None] * U + t[..., None] * ACROSS + np.stack([0 * s, 0 * s, z + lift(s)], -1)
def build_board():
    a = np.linspace(0, 2 * math.pi, 241)[:-1]; e = 2.0; x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / e); y = np.sin(a); end = LONG - .72; s = np.where(np.abs(x) > 0, np.sign(x) * (end + .72 * np.abs(x)), 0)
    # outline: straight sides with a slight waist, round ends
    q = np.r_[[(k, 1) for k in np.linspace(end, -end, 70)], [(-end - .72 * math.sin(b), math.cos(b)) for b in np.linspace(0, math.pi, 44)[1:-1]], [(k, -1) for k in np.linspace(-end, end, 70)], [(end + .72 * math.sin(b), -math.cos(b)) for b in np.linspace(0, math.pi, 44)[1:-1]]]
    o = np.stack([q[:, 0], q[:, 1] * (HALF - .035 * (1 - np.minimum(1, np.abs(q[:, 0]) / end) ** 2))], -1); n = len(o)
    def ring(d, z): k = np.array([1 - d / LONG, 1 - d / HALF]); p = o * k; return board_pt(p[:, 0], p[:, 1], z)
    R = [(HALF * k, 0) for k in np.linspace(.999, .13, 14)] + [(.072, 0), (.068, .004), (.018, .004), (.004, -.004), (0, -.02), (0, -THICK + .02), (.006, -THICK + .005), (.02, -THICK)] + [(HALF * k, -THICK) for k in (.2, .5, .8, .999)]
    V = np.vstack([ring(*r) for r in R]); F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(R) - 1) for k in range(n)]; m = [0 if i < 14 else 1 for i in range(len(R) - 1) for k in range(n)]
    ob = ba.recalc(ba.obj('Board', V, F, bb.MATS['deck'])); ob.data.materials.append(bb.MATS['edge']); ob.data.polygons.foreach_set('material_index', m); ob.parent = RIDER

# ------------------------------------------------------------------ snow, in world space: he rides through it
def balls(C, R, vox, pad=.10, rough=0., seed=1):
    """many spheres fused into one mesh"""
    import openvdb as vdb
    vox *= VOX; lo = (C - R[:, None]).min(0) - pad; m = np.ceil(((C + R[:, None]).max(0) + pad - lo) / vox).astype(int) + 1; D = np.full(m, 9., np.float32)
    for c, r in zip(C, R):
        w = r + 4 * vox; a = np.maximum(np.floor((c - w - lo) / vox).astype(int), 0); b = np.minimum(np.ceil((c + w - lo) / vox).astype(int) + 1, m); g = np.stack(np.meshgrid(*[np.arange(i, j) for i, j in zip(a, b)], indexing='ij'), -1) * vox + lo; s = tuple(slice(i, j) for i, j in zip(a, b)); D[s] = np.minimum(D[s], np.linalg.norm(g - c, axis=-1) - r)
    if rough:
        k = np.argwhere(np.abs(D) < 5 * vox); P = k * vox + lo; D[tuple(k.T)] -= (rough * (lumps(P, 34, seed) + .7 * lumps(P, 75, seed + 1))).astype(np.float32)
    g = vdb.FloatGrid(4 * vox); g.copyFromArray(np.clip(D, -4 * vox, 4 * vox)); g.gridClass = vdb.GridClass.LEVEL_SET; p, q = g.convertToQuads(0.); return p * vox + lo, [tuple(int(i) for i in f[::-1]) for f in q]
def build_snow():
    r = np.random.default_rng(11); W = np.array(RIDER.matrix_world); edge = lambda s, t=-HALF, z=-THICK: ap(W, board_pt(s, t, z)); link = lambda n, V, F, m='snow': ba.obj(n, V, F, bb.MATS[m])
    # powder ploughed up along the near edge, thickest under the tail
    n = 5200; s = -2.75 + 4.9 * r.beta(1.05, 1.5, n); k = 1 - ss(s, -2.4, 2.2); fall = r.random(n) ** 1.4; P = edge(s) + np.stack([-.10 * fall + r.normal(0, .06, n), -.30 * r.random(n) + .12, .02 - fall * (.10 + .62 * k)], -1); R = (.018 + .050 * r.random(n) ** 3) * (.70 + .45 * k); V, F = balls(P, R, .009, rough=.013); link('Snow bank', V, F)
    # plume thrown up behind the tail, breaking into loose lumps
    n = 3800; a = r.random(n) ** .8; P = edge(np.full(n, -2.35), r.uniform(-.75, .1, n)) + np.stack([-.80 * a + r.normal(0, .10, n), r.normal(0, .16, n), -.34 + 1.25 * a * r.random(n) + r.normal(0, .08, n)], -1); keep = r.random(n) > a * .72; R = (.010 + .038 * r.random(n) ** 4) * (1.1 - .3 * a); V, F = balls(P[keep], R[keep], .008, rough=.008, seed=5); link('Snow plume', V, F)
    # round lumps and grains in the air
    sp, fs = bb.cubesphere(8); parts = []
    for i in range(700):
        a = r.random(); far = i < 200; c = edge(-2.3 if far else r.uniform(-2.7, 2.6), r.uniform(-.9, .2) if far else -HALF - .1) + ([-.20 - .75 * a, r.normal(0, .25), .10 + 1.45 * a * r.random()] if far else [r.normal(0, .1), -.30 * r.random(), .12 - .42 * r.random() ** 1.3]); q = (.010 + .045 * r.random() ** 3) if far else .010 + .026 * r.random() ** 2; parts.append((c + sp * q * (1 + .06 * lumps(sp, 5, i)[:, None]), fs))
    link('Snow lumps', *bb.join(parts))
    # powder dust: thousands of tiny grains that soften the outline of bank and plume
    sp, fs = bb.cubesphere(1); n = 26000; a = r.random(n); far = r.random(n) < .45; s = np.where(far, -2.35, -2.75 + 4.9 * r.beta(1.05, 1.4, n)); k = 1 - ss(s, -2.4, 2.2); spread = r.random(n) ** 1.6
    c = edge(s, np.where(far, r.uniform(-.8, .15, n), -HALF)) + np.where(far[:, None], np.stack([.05 - .95 * a + r.normal(0, .10, n), r.normal(0, .2, n), -.42 + 1.55 * a * r.random(n) + r.normal(0, .09, n)], -1), np.stack([r.normal(0, .07, n), .05 - .40 * r.random(n), .14 - spread * (.22 + .66 * k)], -1))
    q = .0035 + .008 * r.random(n) ** 2; link('Snow dust', (c[:, None] + sp[None] * q[:, None, None]).reshape(-1, 3), (np.array(fs)[None] + np.arange(n)[:, None, None] * len(sp)).reshape(-1, 4))
    # crumbs on the deck and boots move with the board
    parts = []; sp, fs = bb.cubesphere(4)
    for i in range(330):
        s_, t_ = r.uniform(-2.75, 2.75), HALF * (1 - 1.85 * r.random() ** 1.7) * -1; c = board_pt(s_, np.clip(t_, -HALF * .93, HALF * .9) * (1 - .5 * ss(abs(s_), 2.4, 2.9)), .004); q = .007 + .024 * r.random() ** 3; parts.append((c + sp * q * r.uniform(.6, 1.3, 3) * [1, 1, .7], fs))
    o = link('Deck crumbs', *bb.join(parts)); o.parent = RIDER

# ------------------------------------------------------------------ materials
def fabric(name, col, rough, bump, scale):
    """matte cloth: a faint weave and slightly uneven colour"""
    m = ba.mat(name, col, rough, .25, Sheen_Weight=.25, Sheen_Roughness=.5); m.name = 'Snowboard ' + name; nt = m.node_tree; b = nt.nodes['Principled BSDF']; K = nt.links.new; M, mix = ba.nodes(nt); tc = nt.nodes.new('ShaderNodeTexCoord'); n1, n2 = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeTexNoise')
    for n, s, d in ((n1, scale, 2), (n2, 3.5, 3)): n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; K(tc.outputs['Object'], n.inputs['Vector'])
    c = np.array(srgb(col)); K(mix(n2.outputs[0], tuple(np.r_[c[:3] * .90, 1]), tuple(np.r_[np.minimum(c[:3] * 1.08, 1), 1])), b.inputs['Base Color']); bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .006; K(n1.outputs[0], bu.inputs['Height']); K(bu.outputs[0], b.inputs['Normal'])
def materials():
    bb.MATS.update({n: bpy.data.materials['Bee ' + n] for n in ('black', 'yellow', 'ink')}); fabric('coral', 'E95C47', .72, .22, 130); fabric('cloth', '3A3637', .80, .30, 120)
    for n, c, ro, sp, kw in (('shell', '2B2829', .50, .40, {}), ('frame', '1E1C1D', .42, .40, {}), ('trim', '1A1819', .60, .3, {}), ('glove', '2A2627', .58, .35, {}), ('boot', '383435', .55, .42, {}), ('strap', '1A1819', .30, .6, {}), ('gun', '9A9A9E', .32, .5, dict(Metallic=1.)), ('edge', 'E95A45', .40, .45, {}),
                             ('snow', 'E0E6F3', .75, .25, dict(Subsurface_Weight=.6, Subsurface_Radius=(.5, .7, 1.0), Subsurface_Scale=.12, Emission_Color=srgb('C9D6FA'), Emission_Strength=.10))): m = ba.mat(n, c, ro, sp, **kw); m.name = 'Snowboard ' + n
    # deck: black grip with fine light grains
    m = ba.mat('deck', '242223', .62, .35); m.name = 'Snowboard deck'; nt = m.node_tree; M, mix = ba.nodes(nt); tc, no = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 70; nt.links.new(tc.outputs['Object'], no.inputs['Vector']); b = nt.nodes['Principled BSDF']
    nt.links.new(mix(M('GREATER_THAN', no.outputs[0], .70), srgb('242223'), srgb('6E6C6E')), b.inputs['Base Color']); bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .35; bu.inputs['Distance'].default_value = .008; nt.links.new(no.outputs[0], bu.inputs['Height']); nt.links.new(bu.outputs[0], b.inputs['Normal'])
    # lens: clear, a pale veil at the rim and two soft diagonal streaks. It adds light only, so the eyes stay sharp
    m = bpy.data.materials.new('Snowboard visor'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); bb.MATS['visor'] = m; K = nt.links.new; M, mix = ba.nodes(nt); at = {}
    for n in ('rim', 'x', 'z'): at[n] = nt.nodes.new('ShaderNodeAttribute'); at[n].attribute_name = n; at[n] = at[n].outputs['Fac']
    def streak(c, w): d = M('ABSOLUTE', M('SUBTRACT', M('ADD', at['x'], M('MULTIPLY', at['z'], -.55)), c)); s = nt.nodes.new('ShaderNodeMapRange'); s.interpolation_type = 'SMOOTHSTEP'; s.inputs['From Min'].default_value, s.inputs['From Max'].default_value = w, w * .55; K(d, s.inputs['Value']); return s.outputs[0]
    veil = M('ADD', M('MULTIPLY', M('SUBTRACT', 1, at['rim']), .30), M('ADD', M('MULTIPLY', streak(-3.02, .13), .20), M('MULTIPLY', streak(-.72, .10), .20)))
    t, e, g, a, s, o = (nt.nodes.new('ShaderNode' + n) for n in ('BsdfTransparent', 'Emission', 'BsdfGlossy', 'MixShader', 'MixShader', 'OutputMaterial')); t.inputs[0].default_value = (1, .99, .975, 1); e.inputs[0].default_value = srgb('FFF6E8'); g.inputs['Roughness'].default_value = .12
    K(veil, a.inputs[0]); K(t.outputs[0], a.inputs[1]); K(e.outputs[0], a.inputs[2]); s.inputs[0].default_value = .035; K(a.outputs[0], s.inputs[1]); K(g.outputs[0], s.inputs[2]); K(s.outputs[0], o.inputs[0])

def scene(sc):
    ba.lights(); bpy.data.objects['Fill'].data.energy = 360; bpy.data.objects['Rim'].data.energy = 420; f = bb.area('Face light', (.4, -9, 4.2), (.5, 0, 3.6), 3.5, 150, (1, .97, .92)); f.visible_glossy = False; m = bpy.data.materials.new('Snowboard backdrop'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, o_ = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs[0]); e.inputs[0].default_value = (1, 1, 1, 1); e.inputs[1].default_value = 1.05
    o = ba.obj('Backdrop', [(-30, 14, -20), (30, 14, -20), (30, 14, 24), (-30, 14, 24)], [(0, 1, 2, 3)], m)       # white, seen by the camera only
    for a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(o, a, False)
    c = sc.camera = bpy.data.objects['Camera']; c.data.shift_x = c.data.shift_y = 0; c.data.lens = 71; ba.aim(c, (0, -15.2, 6.1), (0, 0, 2.36))
    sc.render.resolution_x = sc.render.resolution_y = 1600; sc.render.engine = 'CYCLES'; sc.cycles.seed = 7; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 16; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'

def main():
    global PROPS, BEE, RIG, RIDER
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'snowboard.blend'); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(os.path.join(BASE, 'bee-base.blend')) as (a, b): b.collections = ['Bee', 'Studio']; b.worlds = ['Studio']
    sc = bpy.context.scene; BEE, st = bpy.data.collections['Bee'], bpy.data.collections['Studio']; sc.collection.children.link(BEE); sc.collection.children.link(st); sc.world = bpy.data.worlds['Studio']; RIG = bpy.data.objects['BeeRig']; PROPS = bpy.data.collections.new('Snowboard'); sc.collection.children.link(PROPS); ba.PROPS, ba.BEE, ba.RIG = PROPS, BEE, RIG
    for o in list(bpy.data.objects):      # covered by the clothes, or swapped for boots and goggles
        if o.name.split('.')[0] in ('Arm', 'Leg', 'Shoe', 'Body', 'Collar', 'Stinger', 'Glasses', 'Floor (shadow catcher)'): bpy.data.objects.remove(o)
    RIDER = bpy.data.objects.new('Rider', None); PROPS.objects.link(RIDER); RIDER.empty_display_size = 1.5; RIG.parent = RIDER       # the carve: turn or move this one, and rig and board follow
    skins = [m for o in BEE.objects if o.type == 'MESH' for m in o.modifiers]
    for m in skins: m.show_viewport = False
    limbs_longer(); pose(); materials()
    for f in (build_jacket, build_trousers, build_mitts, build_helmet, build_goggles, build_boots, build_board): t = time.time(); f(); print('%s %.1fs' % (f.__name__, time.time() - t), flush=True)
    for m in skins: m.show_viewport = True
    RIDER.rotation_euler = Matrix(rotm((0, 1, 0), ROLL) @ rotm((1, 0, 0), TIP)).to_euler(); bpy.context.view_layer.update(); build_snow(); scene(sc)
    sc.frame_start = sc.frame_end = 0; sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('built %.1fs -> %s' % (time.time() - t0, out))
if __name__ == '__main__': main()
