"""Builds carve.blend: the snowboard bee in a deep toe-side carve. A still.

blender -b --factory-startup --python-exit-code 1 -P carve_build.py -- [--out FILE.blend] [--draft] [--pose-only] [--set name=value,...]

Shapes, materials and the skinning method come from ../snowboard_build.py, which is only read. The clothes are modelled
again round this pose. World axes: +X is picture right, -Y is towards the camera, z = 0 is the snow. `Rider` tips the board on edge.
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector, Matrix
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); SNOW = os.path.dirname(HERE); BASE = os.path.dirname(SNOW); sys.path[:0] = [SNOW]
import snowboard_build as sb
from snowboard_build import bb, bee_rig, ba, rcone, smin, smax, nrm, ss, rotm, ap, m4, srgb, posed, bone_m, lumps, mesh, dress, tree
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

# ------------------------------------------------------------------ pose
P_ = dict(
    arm=1.48,                       # arm length against the base bee (1.34 in the riding scene): the inside hand has to reach the snow well clear of the legs
    edge=58.,                       # board against the snow, degrees; toe edge down
    az=30.,                         # travel turned from picture right towards the viewer
    bury=.09,                       # depth of the toe edge in the snow
    hx=.0, hy=.12, hz=.38,          # hips, moved from the base pose
    hip_f=2., hip_t=5.,             # hips: forward fold, turn to the nose
    ch_f=-13., ch_t=20., ch_s=-13.,    # chest on top of that; ch_s leans it sideways, + towards the nose
    tilt=-26., look=30., chin=8., neck=.10, gaze=4.2,   # head in the picture: lean, turn towards the travel, chin up
    rx=-1.0, ry=-.55, dip=.03,   # inside (right) hand: direction from the shoulder on the snow plane, and how deep the fingertips go
    rreach=.96,
    lx=1.0, ly=.10, lz=.50, lreach=.98, lroll=30.,      # outside (left) arm
    wx=50., wz=10., wy=20., lz_=8., ury=.94, urz=1.60, lry=.95,       # wings: upper pair swept back, out and up; roots. The helmet comes down low behind when he looks up
    wall=9.2, back=2.85,            # spray: launch speed, and how fast it falls behind
    el=12., roll=4., dist=10.5, margin=.055)
if '--set' in ARGV: P_.update({k: float(v) for k, v in (q.split('=') for q in ARGV[ARGV.index('--set') + 1].split(','))})
C = type('C', (), P_)
sb.ARM = C.arm; sb.YAW = 0.; sb.U = np.array([1., 0, 0]); sb.ACROSS = np.array([0, 1., 0])
def lift(s): a = np.abs(s); return .46 * (np.clip(a - 1.75, 0, None) / (sb.LONG - 1.75)) ** 1.8 + .07 * (np.clip(a - 1.45, 0, None) / (sb.LONG - 1.45)) ** 1.5       # the board bends a little more than when it lies flat
sb.lift = lift
TURN = rotm((0, 0, 1), -C.az)                                   # track frame (x along the travel, y to the outside of the turn) -> world
RW = TURN @ rotm((1, 0, 0), C.edge)                             # rider space -> world, without the offset
_e = rotm((1, 0, 0), C.edge) @ np.array([0, -sb.HALF, -sb.THICK]); RP = TURN @ np.array([0, -_e[1], -_e[2] - C.bury])
def world(p): return np.asarray(p) @ RW.T + RP

ROOT = {'WingUp.': (.10, C.ury, C.urz), 'WingLo.': (.10, C.lry, C.urz - .10)}       # a little lower than in the riding pose, where the head is not tipped back against the hood

def pose():
    RIG = sb.RIG; P = RIG.pose.bones; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); T = bee_rig.turn
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); M = P['hips'].matrix.copy(); M.translation += Vector((C.hx, C.hy, C.hz)); P['hips'].matrix = M; bpy.context.view_layer.update()
    T('hips', X, C.hip_f); T('hips', Z, C.hip_t); T('chest', X, C.ch_f); T('chest', Y, C.ch_s); T('chest', Z, C.ch_t)
    # the head is set in the picture: upright enough for the face to read, turned towards the travel
    R = RW.T @ rotm(Y, C.tilt) @ rotm(Z, C.look) @ rotm(X, -C.chin); ba.set_world(P['head'], R, np.array(P['head'].head) + bone_m('chest')[:3, 2] * C.neck)
    for sd, s in (('L', 1), ('R', -1)):
        D = RW.T @ rotm(Y, C.tilt)         # the antennae trail behind
        T('antenna1.' + sd, D @ [0, 1, 0], -5); T('antenna2.' + sd, D @ [0, 1, 0], -20); T('antenna2.' + sd, D @ [1, 0, 0], -10)
        q = bone_m('chest')[:3, :3]
        T('WingUp.' + sd, q @ [1, 0, 0], -C.wx); T('WingUp.' + sd, q @ [0, 0, 1], C.wz * s); T('WingUp.' + sd, q @ [0, 1, 0], s * C.wy); T('WingLo.' + sd, q @ [0, 0, 1], C.lz_ * s); T('WingLo.' + sd, q @ [0, 1, 0], s * 6)
        for n, k in (('WingUp.', (1, 1.34, 1.35)), ('WingLo.', (1, 1.55, 1.45))): M = P[n + sd].matrix.copy(); M.translation = Vector(posed('chest', np.array(ROOT[n]) * [s, 1, 1])); P[n + sd].matrix = M; P[n + sd].scale = k
    log = {}
    for sd, F in sb.feet().items(): log['leg ' + sd] = round(float(sb.leg_ik(sd, F)), 2)
    L = np.linalg.norm(bb.EL - bb.SH) + np.linalg.norm(bb.WR - bb.EL)
    # inside hand: fingers trail along the snow, palm down
    sh = np.array(P['upperarm.R'].head); g = nrm(np.array([C.rx, C.ry, 0])); f = nrm(g + [0, 0, -.62]); z = nrm(np.array([0, 0, 1.]) - f * f[2]); H = RW.T @ np.stack([-f, np.cross(z, -f), z], 1)
    tip = lambda wr: (world(wr) + f * .84 - z * .12)[2]; best = None
    for a in np.linspace(0, 90, 361):       # the steepness of the arm that puts the fingertips in the snow
        wr = sh + RW.T @ (g * math.cos(math.radians(a)) - [0, 0, math.sin(math.radians(a))]) * L * C.rreach; e = abs(tip(wr) + C.dip); best = min(best or (9, 0, 0), (e, a, tuple(wr)))
    print('arm R: %.0f deg below level, fingertips off by %.3f' % (best[1], best[0])); wr = np.array(best[2])
    r = ba.arm_ik('R', H, wr - H @ (bb.WR * [-1, 1, 1]), (RW.T @ np.array([-.8, .1, .7])) * [-1, 1, 1]); log['arm R'] = {k: round(float(r[k]), 2) for k in ('reach', 'err', 'elbow', 'wrist', 'twist')}
    # outside arm: thrown up and out for balance
    sh = np.array(P['upperarm.L'].head); f = nrm(np.array([C.lx, C.ly, C.lz])); wr = sh + RW.T @ f * L * C.lreach; f = nrm(f + [0, -.12, .10]); z = nrm(np.array([0, .25, 1.]) - f * (f @ [0, .25, 1.])); H = RW.T @ np.stack([f, np.cross(z, f), z], 1) @ rotm(X, -C.lroll)
    r = ba.arm_ik('L', H, wr - H @ bb.WR, RW.T @ np.array([.2, .2, -1.])); log['arm L'] = {k: round(float(r[k]), 2) for k in ('reach', 'err', 'elbow', 'wrist', 'twist')}
    print('REACH', log); h = lambda b: world(np.array(P[b].head)).round(2)
    for sd in 'LR':
        a, b, c = (np.array(P[n + sd].head) for n in ('thigh.', 'shin.', 'foot.')); v, w = nrm(a - b), nrm(c - b); print('knee %s bent %.0f, at' % (sd, 180 - np.degrees(np.arccos(v @ w))), h('shin.' + sd), 'mitt centre', world(posed('hand.' + sd, (bb.WR + [.42, 0, -.05]) * [1 if sd == 'L' else -1, 1, 1])).round(2))
    up = lambda b: RW @ bone_m(b)[:3, :3] @ np.array([0, 0, 1.]); ang = lambda v: round(float(np.degrees(np.arccos(v[2]))), 1); rel = Matrix((bone_m('chest')[:3, :3].T @ bone_m('head')[:3, :3])).to_quaternion()
    print('hips', h('hips'), 'neck', h('head'), 'head centre', world(posed('head', bb.HC)).round(2), '| lean from vertical: hips %s chest %s head %s | head against chest %.0f deg' % (ang(up('hips')), ang(up('chest')), ang(up('head')), math.degrees(rel.angle)))

# ------------------------------------------------------------------ jacket, modelled again for this pose
def torso_sdf(P):
    """the riding jacket's torso, but it follows the hips at the hem and the chest above, as its weights do"""
    A, B = np.linalg.inv(bone_m('chest')), np.linalg.inv(bone_m('hips')); Q = ap(A, P); t = ss(Q[:, 2], .95, 1.75)[:, None]; Q = Q * t + ap(B, P) * (1 - t); keep = sb.ap
    try: sb.ap = lambda M, p: Q; return sb.torso_sdf(P)       # same shape, evaluated at the blended position
    finally: sb.ap = keep
def arm_sdf(P, sd):
    """the riding sleeve with rounder, shallower folds: its sharp ones stand out as spikes on an arm this long"""
    J = sb.RIG.pose.bones; a, e, w = (np.array(J[n + sd].head) for n in ('upperarm.', 'forearm.', 'hand.')); w = w + nrm(w - e) * .02
    d = smin(rcone(P, a, e, .345, .330), rcone(P, e, w, .330, .300), .10); s, _ = sb.sleeve_param(P, sd); f = nrm(w - e); end = (P - w) @ f
    d = d - .020 * np.sin(s * 17 + 1.6 * lumps(P, 3, 5)) * np.exp(-(s / .34) ** 2) - .013 * lumps(P, 5, 7) - .022 * ss(end, -.15, -.12) + .013 * np.exp(-((end + .135) / .012) ** 2)
    d = smax(d, end, .07); q = P - w; hole = np.linalg.norm(q - (q @ f)[:, None] * f, axis=1) - .245; return smax(d, -np.maximum(hole, -.10 - end), .05)
CUFF = .52        # how far up the shin the cuffs end; .42 in the riding scene
def leg_dist(P, grow=0.):
    J = sb.RIG.pose.bones; d = np.full(len(P), 9.)
    for sd in 'LR': h, k, a = (np.array(J[n + sd].head) for n in ('thigh.', 'shin.', 'foot.')); d = np.minimum(d, smin(rcone(P, h, k, .46 + grow, .415 + grow), rcone(P, k, a + (k - a) * CUFF, .415 + grow, .385 + grow), .12))
    return d
def build_jacket():
    MH = np.linalg.inv(bone_m('head')); arm = arm_sdf
    def body(P, arms=False):
        t, Q = torso_sdf(P); hd = sb.hood_sdf(Q)
        g = leg_dist(P); lap = smax(smax(g - .105, t - .13, .04), .012 - g, .02); t = smin(smax(t, .035 - g, .05), lap, .12)      # the hem laps over the thighs instead of cutting through them
        t = smin(smin(t, arm(P, 'L'), .16), arm(P, 'R'), .16) if arms else t; d = smin(t + .030 * np.exp(-(hd / .035) ** 2), hd, .012); H = ap(MH, P); e = np.full(len(P), 9.); near = (Q[:, 2] > 1.5) & (d < .3); near[near] &= np.linalg.norm(H[near] - bb.HC, axis=1) < 2.2
        if near.any(): e[near] = sb.head_off(H[near])[0] - .03 - .17 * ss(np.abs(np.arctan2(H[near][:, 0], -(H[near][:, 1] - bb.HC[1]))), .95, 1.15) * ss(H[near][:, 2], 2.42, 2.58)
        return smax(d, -e, .04), Q
    J = sb.RIG.pose.bones; E = np.array([J[n + s].head for n in ('upperarm.', 'forearm.', 'hand.') for s in 'LR']); c = posed('chest', [0, bb.BY, 1.7])
    V, F = mesh(lambda P: body(P, True)[0], np.minimum(c - [1.4, 1.4, 1.6], E.min(0) - .5), np.maximum(c + [1.4, 1.5, 1.3], E.max(0) + .5), .0125); d, Q = body(V); W = {}; left = np.ones(len(V))
    for sd in 'LR':
        s, k = sb.sleeve_param(V, sd); w = ss(d - arm(V, sd), -.16, .22) * ss(np.abs(Q[:, 0]), .45, .80); W['upperarm.' + sd] = w * (1 - k); W['forearm.' + sd] = w * k; left = left - w
    W['hips'] = left * (1 - ss(Q[:, 2], .95, 1.75)); W['chest'] = left * ss(Q[:, 2], .95, 1.75); left = sum(W.values()); assert left.min() > .5; dress('Jacket', V, F, 'coral', W)
    # trims lie on the finished jacket; they are laid on it without its sleeves, so a sleeve in front simply covers them
    bvh = tree(*mesh(lambda P: body(P)[0], c - [1.4, 1.4, 1.6], c + [1.4, 1.5, 1.3], .0125)); back = np.linalg.inv(bone_m('chest')); hips = lambda q: dict(hips=1 - ss(q[:, 2], .95, 1.75), chest=ss(q[:, 2], .95, 1.75))
    def lay(q, off): t = ss(q[:, 2:3], .95, 1.75); o = posed('chest', q) * t + posed('hips', q) * (1 - t); d = nrm(np.outer(t[:, 0], bone_m('chest')[:3, 1]) + np.outer(1 - t[:, 0], bone_m('hips')[:3, 1])); return sb.shoot(bvh, o, d, off)
    smooth = sb.smooth; z = np.linspace(2.27, .965, 90); line = np.stack([0 * z, 0 * z - 1.15, z], -1); p, n = lay(line, .004); n = nrm(smooth(n, 10)); p = smooth(p, 8)
    tape = bb.sweep(p, .052, n, 12, .28); q = bb.resample(p + n * .017, .030); m = nrm(np.stack([np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(n)), n[:, i]) for i in range(3)], -1)); t = nrm(np.gradient(q, axis=0)); sd = np.cross(m, t)
    sph, fs = bb.cubesphere(4); teeth = [(a + (sph[:, :1] * .019 * u + sph[:, 1:2] * .010 * v + sph[:, 2:] * .010 * w), fs) for a, u, v, w in zip(q, sd, t, m)]
    pull = q[4] + m[4] * .03; tag = bb.sweep(np.stack([pull + t[4] * x + m[4] * .012 for x in np.linspace(.03, .17, 6)]), [.020, .026, .028, .030, .030, .026], np.repeat(m[4:5], 6, 0), 14, .4); slide = (pull + (sph[:, :1] * .038 * sd[4] + sph[:, 1:2] * .045 * t[4] + sph[:, 2:] * .024 * m[4]), fs)
    for name, parts, mt in (('Zip tape', [tape], 'trim'), ('Zip teeth', teeth, 'gun'), ('Zip pull', [tag, slide], 'gun')): v, f = bb.join(parts); dress(name, v, f, mt, hips(ap(back, v)))
    parts = []; welts = []
    for s in (-1, 1): k = np.linspace(0, 1, 24); q = np.stack([s * (.40 + (.23 if s > 0 else .17) * k), 0 * k - 1.15, (1.62 if s > 0 else 1.72) - .26 * k], -1); p, n = lay(q, .006); n = nrm(smooth(n, 6)); p = smooth(p, 4); welts.append(bb.sweep(p, .060, n, 14, .30)); parts.append(bb.sweep(p + n * .012, .034, n, 12, .40))
    v, f = bb.join(welts); dress('Pocket welts', v, f, 'coral', hips(ap(back, v))); v, f = bb.join(parts); dress('Pocket zips', v, f, 'trim', hips(ap(back, v)))
    zz = np.linspace(1.7, 2.32, 14); v, f = bb.sweep(np.stack([0 * zz, 0 * zz + bb.BY - .02, zz], -1), np.interp(zz, [1.7, 2.32], [.50, .50]), None, 48); dress('Neck gaiter', posed('chest', v), f, 'cloth', dict(chest=1.))

def build_trousers():
    """the riding trousers with the cuffs cut higher: the shins lean further here and would push them over the ankle straps"""
    J = sb.RIG.pose.bones; pts = {sd: [np.array(J[n + sd].head) for n in ('thigh.', 'shin.', 'foot.')] for sd in 'LR'}; MP = np.linalg.inv(bone_m('hips'))
    def leg(P, sd):
        h, k, a = pts[sd]; low = a + (k - a) * CUFF; d = smin(rcone(P, h, k, .46, .415), rcone(P, k, low, .415, .385), .12); ax = nrm(nrm(k - h) + nrm(a - k)); s = (P - k) @ ax; u = nrm(k - a); e = (P - low) @ u
        d = d - .024 * np.sin(s * 15 + 2.6 * lumps(P, 2.6, 11)) * np.exp(-(s / .36) ** 2) * (.5 + .5 * np.tanh(2 * lumps(P, 2.2, 19))) - .022 * np.sin(e * 22 + 2.4 * lumps(P, 2.6, 13)) * np.exp(-((e - .12) / .15) ** 2) - .020 * lumps(P, 4.5, 17) + .012 * np.exp(-((e - .075) / .012) ** 2)
        return smax(d, -e, .08), s
    def pel(P): return sb.ell(ap(MP, P), np.array([0, bb.BY + .02, 1.10]), np.array([.90, .80, .46]))
    def fn(P): return smin(smin(leg(P, 'L')[0], leg(P, 'R')[0], .07), pel(P), .14)
    A = np.vstack([np.vstack(v) for v in pts.values()]); V, F = mesh(fn, A.min(0) - [.7, .75, .15], A.max(0) + [.7, .8, .45], .0125); p = pel(V); W = {}; tot = 0; D = {sd: leg(V, sd) for sd in 'LR'}
    for sd in 'LR':
        o = D['R' if sd == 'L' else 'L'][0]; w = ss(p - D[sd][0], -.12, .30) * ss(o - D[sd][0], -.10, .10); k = ss(D[sd][1], -.20, .20); W['thigh.' + sd] = w * (1 - k); W['shin.' + sd] = w * k; tot = tot + w
    W['hips'] = np.clip(1 - tot, 0, 1); dress('Trousers', V, F, 'cloth', W)

# ------------------------------------------------------------------ expression
def face():
    """a confident open grin, a little higher on one side, and brows that dip towards the nose"""
    h = bb.build_head(); me = h.data; bpy.data.objects.remove(h); bpy.data.meshes.remove(me); D = bpy.data.objects
    for n in ('Mouth', 'Brow.L', 'Brow.R'): bpy.data.objects.remove(D[n])
    head = lambda n, V, F, m: dress(n, posed('head', V), F, m, dict(head=1.))
    x = np.linspace(-1, 1, 61); X = 1 + 23 * x; corner = 388.5 - 3.2 * x; up = corner + 7.0 * (1 - x ** 2); lo = corner + 25.0 * (1 - np.abs(x) ** 2.3) ** .72; v = np.linspace(0, 1, 25)
    def patch(a, b, off, i=slice(None)): x_, a_, b_ = X[i], a[i], b[i]; Y = a_[:, None] + (b_ - a_)[:, None] * v; return bb.face_pt(np.repeat(x_, 25), Y.ravel(), off), bb.grid_faces(len(x_), 25)
    m = ba.mat('mouth', '6B2320', .6, .2); t = ba.mat('teeth', 'FFFDF8', .35, .4); g = ba.mat('tongue', 'F0705E', .5, .3); head('Mouth', *patch(up, lo, .003), m)
    head('Teeth', *patch(up, np.minimum(up + 7.2, lo), .008), t); q = np.abs(X - 3) < 13; tg = lo - 7.5 * np.sqrt(np.clip(1 - ((X - 3) / 13.5) ** 2, 0, 1)); head('Tongue', *patch(np.maximum(tg, up + 7.2), lo, .006, q), g)
    ring = np.vstack([np.stack([X, up], -1), np.stack([X, lo], -1)[::-1][1:-1]]); ring = np.vstack([ring, ring[:1]]); p = bb.resample(bb.face_pt(ring[:, 0], ring[:, 1], .006), .012); head('Mouth line', *bb.sweep(p, .0215, bb.skull_nrm(bb.skull_dir(p)), 14, .7), bb.MATS['ink'])
    for sd, s, dy in (('L', 1, -3.), ('R', -1, 0.)):
        b = np.array(bb.T.BROW, float); b[:, 1] += np.interp(b[:, 0], [45, 84], [8., -1.5]) + dy; q = bb.spline(b, 1.5); p = bb.face_pt(s * q[:, 0], q[:, 1], .004); head('Brow.' + sd, *bb.sweep(p, q[:, 2] / 100 * 1.08, bb.skull_nrm(bb.skull_dir(p)), 20, .62), bb.MATS['ink'])
    E0 = bb.build_eye()[0]
    for sd, s in (('L', 1), ('R', -1)):
        E1 = bb.build_eye(shift=(s * C.gaze, .8), size=.97, lid=3.5)[0]       # the eyes go ahead of the head, as in the riding loop
        for p in E0: o = D[f'Eye.{p}.{sd}']; assert np.abs(bee_rig.co(o) - E0[p][0] * [s, 1, 1]).max() < 1e-4; k = o.shape_key_add(name='keen', from_mix=False); k.data.foreach_set('co', (E1[p][0] * [s, 1, 1]).astype(np.float32).ravel()); k.value = 1.

# ------------------------------------------------------------------ snow, in the track frame
ARC, TAIL = 4.0, -2.3       # radius of the turn; the arc starts under the tail
def path(s):
    """point on the carved line and the outward normal"""
    s = np.asarray(s, float); a = np.clip(TAIL - s, 0, None) / ARC; x = np.where(s > TAIL, s, TAIL - ARC * np.sin(a)); y = np.where(s > TAIL, 0, -ARC * (1 - np.cos(a))); return np.stack([x, y], -1), np.stack([-np.sin(a), np.cos(a)], -1)
def link(n, V, F, m='snow'): return ba.obj(n, V @ TURN.T, F, bb.MATS[m] if isinstance(m, str) else m)
HAND_AT = lambda: (world(posed('hand.R', (bb.WR + [.62, 0, -.10]) * [-1, 1, 1])) @ TURN)       # fingers of the inside hand
def ground():
    hx, hy = HAND_AT()[:2]; gx, gy = np.arange(-9.5, 5.2, .032), np.arange(-7.5, 4.0, .032); G = np.stack(np.meshgrid(gx, gy, indexing='ij'), -1).reshape(-1, 2); S = np.linspace(-9.6, 2.7, 1200); p, n = path(S)
    from mathutils.kdtree import KDTree
    k = KDTree(len(p)); [k.insert((*q, 0), i) for i, q in enumerate(p)]; k.balance(); f = [k.find((*q, 0)) for q in G]; i = np.array([a[1] for a in f]); r = np.array([a[2] for a in f]); side = ((G - p[i]) * n[i]).sum(-1); s = S[i]; e = np.sign(side) * r
    P3 = np.c_[G, 0 * r]; z = .020 * lumps(P3, 1.6, 3) + .006 * lumps(P3, 9, 4); live = ss(s, 2.65, .9)
    cut = np.where(e < 0, ss(e, -.13, -.03), ss(e, .26, .05)); z = z * (1 - .8 * cut * live) - .20 * cut * live + live * .10 * np.exp(-((e - .40) / .13) ** 2) * (1 + .5 * lumps(P3, 5, 8)) + live * .030 * np.exp(-((e + .20) / .06) ** 2)
    # the hand draws its own small furrow
    t = np.array([-1., -.05]); q = G - [hx, hy]; a = q @ t; b = np.abs(q @ [t[1], -t[0]]); z = z - .07 * np.exp(-(b / .16) ** 2) * ss(a, -.35, .05) * ss(a, 2.6, 1.2)
    A = np.maximum.reduce([ss(r, 2.0, .45) * ss(s, -9.0, -4.5) * (r > -1), ss(np.hypot(q[:, 0] + .1, q[:, 1]), 2.2, .5), ss(np.hypot((G[:, 0] + .3) / 1.6, (G[:, 1] + .2)), 2.1, .7)])
    A = np.clip(A * (1 + .25 * lumps(P3, 2.2, 6) * (1 - A)), 0, 1); o = link('Snow ground', np.c_[G, z], bb.grid_faces(len(gx), len(gy)), bb.MATS['ground']); o.data.attributes.new('cut', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(cut * live, np.float32)); o.data.attributes.new('fade', 'FLOAT', 'POINT').data.foreach_set('value', A.astype(np.float32))
def spray(r, n, top=1., spread=1.):
    """grains thrown off the edge: each left the board at an earlier moment, further back on the track, and has been flying since. Tongues of snow leave a jagged crest"""
    s = 1.7 - 4.4 * r.beta(1.5, 1.0, n); jag = .13 * np.sin(s * 5.3 + 1) + .12 * np.sin(s * 12.7) + .07 * np.sin(s * 27 + 2); up = C.wall * (.36 + .64 * ss(s, 1.9, -1.2)) * (1 + jag); k = r.random(n) ** .42 * top; vu = up * k * (1 + r.normal(0, .03, n) * spread); T = r.random(n) ** .75 * 1.25 * vu / 9
    p, q = path(s - C.back * T); out = (.5 + 1.2 * k) * T * (1 + r.normal(0, .10, n) * spread); P = np.c_[p + q * out[:, None] + r.normal(0, .03 * spread, (n, 2)), .02 + vu * T - 4.5 * T * T]
    w = ss(P[:, 0], -3.6, -2.9); low = np.clip(P[:, 2], 0, 1.12) / math.tan(math.radians(C.edge)) + .13 + .12 * r.random(n) ** 2; P[:, 1] = np.where(P[:, 1] < low, P[:, 1] * (1 - w) + low * w, P[:, 1]); return P, k, T      # it leaves from under the base, so it never crosses the deck
def build_snow():
    r = np.random.default_rng(11); ground(); P, k, T = spray(r, 95000); R = (.026 + .070 * r.random(len(P)) ** 4) * (1.15 - .30 * ss(k, .7, 1.)); keep = (P[:, 2] > -.05) & (r.random(len(P)) > .60 * ss(k, .84, 1.)); link('Snow wall', *sb.balls(P[keep], R[keep], .0225, rough=.012), 'wall')
def build_grains(inside):
    """loose lumps and dust; inside() drops what would be cut by the edge of the picture"""
    r = np.random.default_rng(12); sp, fs = bb.cubesphere(5); P, k, T = spray(r, 3000, 1.07, 2.); P = P[(P[:, 2] > 0) & (k > .3)]; q = .010 + .038 * r.random(len(P)) ** 3; i = inside(P); link('Snow lumps', *bb.join([(c + sp * a * (1 + .06 * lumps(sp, 5, i)[:, None]), fs) for i, (c, a) in enumerate(zip(P[i], q[i]))]), 'wall')
    # powder turned up along the buried edge
    n = 1500; s = r.uniform(-2.6, 2.0, n); H = np.c_[s, .02 - .30 * r.random(n) ** 1.6, .015 + .16 * r.random(n) ** 2]; link('Snow edge', *sb.balls(H, .016 + .045 * r.random(n) ** 3, .010, rough=.008, seed=4), 'wall')
    s1, f1 = bb.cubesphere(1); P, k, T = spray(r, 38000, 1.08, 2.0); P = P[P[:, 2] > 0]
    # a small rooster tail from the fingers
    h = HAND_AT(); n = 2600; t = r.random(n) * .5; w = np.stack([-3.2 * r.random(n), r.normal(0, .5, n), 3.0 * r.random(n)], -1); H = np.array([h[0], h[1], .02]) + r.normal(0, .06, (n, 3)) + w * t[:, None] - np.array([0, 0, 4.5]) * t[:, None] ** 2; H = H[H[:, 2] > 0]
    m = len(H) // 3; i = inside(H[:m]); link('Snow hand', *sb.balls(H[:m][i], (.015 + .035 * r.random(m) ** 2)[i], .008, rough=.006, seed=9), 'wall'); P = np.vstack([P, H]); P = P[inside(P)]; q = .0040 + .010 * r.random(len(P)) ** 2
    link('Snow dust', (P[:, None] + s1[None] * q[:, None, None]).reshape(-1, 3), (np.array(f1)[None] + np.arange(len(P))[:, None, None] * len(s1)).reshape(-1, 4), 'wall')
def fade_edge(inside):
    """the snow surface is gone before the edge of the picture"""
    a = bpy.data.objects['Snow ground'].data; V = np.empty(len(a.vertices) * 3, np.float32); a.vertices.foreach_get('co', V); f = np.empty(len(a.vertices), np.float32); a.attributes['fade'].data.foreach_get('value', f); g = np.linspace(.015, .13, 24); t = np.mean([inside(V.reshape(-1, 3) @ TURN, x) for x in g], axis=0); a.attributes['fade'].data.foreach_set('value', (f * t * t * (3 - 2 * t)).astype(np.float32))
def ground_material():
    next(n for n in bb.MATS['visor'].node_tree.nodes if n.type == 'BSDF_GLOSSY').inputs['Roughness'].default_value = .38      # the key light would show as a hard disc from this side
    m = bb.MATS['snow'].copy(); m.name = 'Snowboard ground'; nt = m.node_tree; b = nt.nodes['Principled BSDF']; a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'fade'; nt.links.new(a.outputs['Fac'], b.inputs['Alpha']); bb.MATS['ground'] = m
    d = nt.nodes.new('ShaderNodeAttribute'); d.attribute_name = 'cut'; M, mix = ba.nodes(nt); nt.links.new(mix(d.outputs['Fac'], srgb('E3E9F5'), srgb('9DB7E6')), b.inputs['Base Color'])      # packed, bluer snow in the carved line
    m = ba.mat('wall', 'D3DFF8', .75, .25, Subsurface_Weight=.6, Subsurface_Radius=(.5, .7, 1.0), Subsurface_Scale=.12, Emission_Color=srgb('C9D6FA'), Emission_Strength=.05); m.name = 'Snowboard spray'

# ------------------------------------------------------------------ camera
def verts(names=None):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in ('Backdrop', 'Snow ground', 'Snow dust'): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); M = np.array(e.matrix_world); out.append((V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[::3]); e.to_mesh_clear()
    return np.vstack(out)
def frame(sc):
    """camera at C.el degrees above the snow, framed on everything that must not be cropped"""
    c = sc.camera; e = math.radians(C.el); at = np.array([0, 0, 1.6]); ba.aim(c, at + C.dist * np.array([0, -math.cos(e), math.sin(e)]), at); c.matrix_world = c.matrix_world if False else Matrix.LocRotScale(c.location, (c.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(C.roll), 3, 'Z')), None); bpy.context.view_layer.update()
    V = verts(); M = np.array(c.matrix_world.inverted()); q = V @ M[:3, :3].T + M[:3, 3]; u = q[:, :2] / -q[:, 2:]; lo, hi = u.min(0), u.max(0); w = (hi - lo).max() / (1 - 2 * C.margin); c.data.lens = 36 / w; m = (lo + hi) / 2 / w; c.data.shift_x, c.data.shift_y = m
    def inside(P, gap=.018): q = P @ TURN.T @ M[:3, :3].T + M[:3, 3]; return (np.abs(q[:, :2] / -q[:, 2:] / w - m) < .5 - gap).all(1)
    print('FRAME', (lo / w - m).round(3), (hi / w - m).round(3), 'lens %.0f' % c.data.lens); return inside

def main():
    out = os.path.abspath(ARGV[ARGV.index('--out') + 1]) if '--out' in ARGV else os.path.join(HERE, 'carve.blend'); t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(os.path.join(BASE, 'bee-base.blend')) as (a, b): b.collections = ['Bee', 'Studio']; b.worlds = ['Studio']
    sc = bpy.context.scene; BEE, st = bpy.data.collections['Bee'], bpy.data.collections['Studio']; sc.collection.children.link(BEE); sc.collection.children.link(st); sc.world = bpy.data.worlds['Studio']; RIG = bpy.data.objects['BeeRig']; PROPS = bpy.data.collections.new('Snowboard'); sc.collection.children.link(PROPS)
    ba.PROPS, ba.BEE, ba.RIG = sb.PROPS, sb.BEE, sb.RIG = PROPS, BEE, RIG
    for o in list(bpy.data.objects):
        if o.name.split('.')[0] in ('Arm', 'Leg', 'Shoe', 'Body', 'Collar', 'Stinger', 'Glasses', 'Floor (shadow catcher)'): bpy.data.objects.remove(o)
    RIDER = sb.RIDER = bpy.data.objects.new('Rider', None); PROPS.objects.link(RIDER); RIDER.empty_display_size = 1.5; RIG.parent = RIDER
    skins = [m for o in BEE.objects if o.type == 'MESH' for m in o.modifiers]
    for m in skins: m.show_viewport = False
    sb.limbs_longer(); pose()
    if '--pose-only' in ARGV: return
    sb.materials(); ground_material()
    for f in (build_jacket, build_trousers, sb.build_mitts, sb.build_helmet, sb.build_goggles, sb.build_boots, sb.build_board, face): t = time.time(); f(); print('%s %.1fs' % (f.__name__, time.time() - t), flush=True)
    for m in skins:
        try: m.show_viewport = True
        except ReferenceError: pass      # the old mouth and brows
    RIDER.matrix_world = Matrix(m4(RW, RP)); bpy.context.view_layer.update(); t = time.time(); build_snow(); print('snow %.1fs' % (time.time() - t)); sb.scene(sc); bpy.data.objects['Rim'].visible_glossy = False      # it grazes the goggles from this side and turns a clip white
    inside = frame(sc); build_grains(inside); fade_edge(inside)
    sc.frame_start = sc.frame_end = 0; sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('built %.1fs -> %s' % (time.time() - t0, out)); sys.stdout.flush(); os._exit(0)      # saved. Blender with openvdb loaded sometimes crashes while it shuts down
if __name__ == '__main__': main()
