"""Builds blockout.blend: the bee shinobi parry, 80 frames at 20 fps, every frame keyed. Rough clothes and set on purpose.

blender -b --factory-startup --python-exit-code 1 -P blockout_build.py -- [--out FILE.blend]
"""
import bpy, sys, os, math, json, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import solve as S, bee_build as bb, bee_rig, barista_build as ba
from solve import ap, rot, nrm, X, Y, Z, RIGHT, UP, FWD
N = 80; GOLD, INDIGO, RED = 'E0A02E', '232B4D', 'C23A32'

# ------------------------------------------------------------------ timing. Each curve: frame -> value, repeated every 80 frames, eased without overshoot
K = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'keys.json'))).items()}
def curve(keys):
    """periodic monotone cubic through {frame: vector}"""
    t = np.array(sorted(keys), float); v = np.array([np.atleast_1d(np.asarray(keys[int(k)], float)) for k in t]); t = np.r_[t[-2:] - N, t, t[:2] + N]; v = np.vstack([v[-2:], v, v[:2]])
    h = np.diff(t); d = np.diff(v, axis=0) / h[:, None]; m = np.zeros_like(v)
    for i in range(1, len(t) - 1):
        a, b = d[i - 1], d[i]; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; ok = a * b > 0; m[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0)
    def f(x):
        x = x % N; i = int(np.clip(np.searchsorted(t, x, 'right') - 1, 1, len(t) - 3)); u = (x - t[i]) / h[i]
        return v[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h[i] * u * (1 - u) ** 2 + v[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h[i] * u * u * (u - 1)
    return f
g = lambda n: {k: K[k][n] for k in K}; mix = lambda a, b, t: (np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t).tolist()
def track(n, t0, t18, t32, t33, t40, back, t76=74, extra=None):
    """the four solved poses of parameter n at this part's own frames, so hips lead, then chest, then hands"""
    v = g(n); D = {t0: v[0], t18: v[18], t32: v[32], t33: mix(v[32], v[40], .06), t40: v[40], back: mix(v[40], v[0], .55), t76: v[0]}; D.update(extra or {}); return curve(D)
LOOK = curve({6: 5, 14: 11, 18: 12, 32: 10, 40: 9, 47: 11, 66: 5})       # where the face points, whatever hips and chest do: degrees towards his left
C_ = dict(hip=track('hip', 7, 18, 31, 33, 40, 53), hip_r=track('hip_r', 6, 17, 30, 32, 39, 52), chest_r=track('chest_r', 7, 18, 31, 33, 40, 54), hilt=track('hilt', 8, 19, 32, 33, 40, 54), ang=curve({8: K[0]['ang'], 18: 17, 19: 18, 24: 27, 29: 45, 32: 53, 33: 52, 36: 42, 40: 30, 47: 21, 58: -4, 68: -15, 75: K[0]['ang']}),
          depth=track('depth', 8, 19, 32, 33, 40, 54), swL=track('swL', 8, 18, 32, 33, 40, 54), swR=track('swR', 8, 18, 32, 33, 40, 54), poleL=track('poleL', 8, 18, 32, 33, 40, 54), poleR=track('poleR', 8, 18, 32, 33, 40, 54),
          nod=curve({6: (-17, 1), 18: (-9, 6), 32: (-9, -5), 34: (-9, -5), 40: (-11, -3), 54: (-13, 0), 72: (-17, 1)}), gaze=curve({3: 0, 9: 1, 42: 1, 54: 0}), sash=curve({0: 28, 12: 30, 18: 38, 27: 20, 33: 8, 40: -14, 48: 16, 56: 40, 64: 26, 72: 30}))
def pose(f):
    q = {n: c(f) for n, c in C_.items()}; w = 2 * math.pi * f / N; br = math.sin(2 * w); q['ang'], q['depth'], q['swL'], q['swR'], q['gaze'], q['sash'] = (float(q[n][0]) for n in ('ang', 'depth', 'swL', 'swR', 'gaze', 'sash'))
    q['hip'] = q['hip'] + [0, 0, .006 * br]; q['chest_r'] = q['chest_r'] + [0, .4 * br, 0]; nod, roll = q['nod']; q['head_r'] = np.array([float(LOOK(f)[0]) - q['hip_r'][0] - q['chest_r'][0], nod + .4 * math.sin(2 * w - .8), roll]); return q

# ------------------------------------------------------------------ helpers
def mat(name, col, rough=.6, spec=.3, **kw): return bb.pbsdf('gb ' + name, ba.srgb(col), rough, spec, **kw)[0]
def glow(name, col, e=1.):
    m = bpy.data.materials.new('gb ' + name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a, o = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial'); a.inputs[0].default_value = ba.srgb(col); a.inputs[1].default_value = e; nt.links.new(a.outputs[0], o.inputs[0]); return m
def obj(name, V, F, m, smooth=True): o = ba.obj(name, V, F, m, smooth=smooth); return ba.recalc(o)
def cloth(o, W=None):
    """dress mesh follows hips and chest with the body's own weights"""
    ba.PROPS.objects.unlink(o); ba.BEE.objects.link(o); t = bee_rig.ss(bee_rig.co(o)[:, 2], .95, 1.75); ba.bind(o, W or {'hips': 1 - t, 'chest': t})

# ------------------------------------------------------------------ swords. Local axes: x across the flat, y towards the tip, z the cutting edge. Origin midway between the hands
def blade(L0, L1, width, thick, sori, n=60, point=1.6):
    """a curved single-edged blade with a ridge line; sori: how far the tip curls away from the edge"""
    y = np.r_[np.linspace(L0, L1 - point * width, n - 14), np.linspace(L1 - point * width, L1, 15)[1:]]; t = (y - L0) / (L1 - L0); z0 = -sori * t ** 2; k = np.clip((L1 - y) / (point * width), 0, 1); w = width * (1 - .18 * t) * np.sqrt(np.clip(1 - (1 - k) ** 2, 0, 1)) + 1e-4; w1 = width * (1 - .18 * t)
    sp = z0 - w1 / 2; ed = sp + w; rid = sp + w * .42; th = thick / 2 * (1 - .35 * t) * np.minimum(1, w / w1 * 1.4); c = np.stack([np.stack([a, y, b], -1) for a, b in ((0 * y, ed), (th, rid), (th * .8, sp), (-th * .8, sp), (-th, rid))], 1); m = c.shape[1]
    V = c.reshape(-1, 3); return V, [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(y) - 1) for j in range(m)] + [tuple(range(m)), tuple((len(y) - 1) * m + j for j in range(m))]
def swords():
    steel, dark, gold, wrap = mat('steel', 'C3CDDD', .2, .5, Metallic=.95), mat('dark steel', '4A4648', .35, .5, Metallic=.7), mat('gold', GOLD, .3, .5, Metallic=.7), mat('hilt', '1F2A4A', .8)
    V, F = blade(S.BLADE0, S.BLADE1, .19, .05, .30); a = obj('Katana blade', V, F, steel, False)
    y = np.linspace(-.58, .46, 12); g_ = [bb.sweep(np.stack([0 * y, y, 0 * y], -1), .052, np.array([[0, 0, 1.]] * 12), 20, 1.)]; h = obj('Katana hilt', *g_[0], wrap)
    ang = np.radians(np.arange(8) * 45 + 22.5); r = .235; V = [(r * math.cos(t) * .95, S.BLADE0 + s, r * math.sin(t)) for s in (-.03, .03) for t in ang]; F = [tuple(range(8)), tuple(range(8, 16))] + [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)]
    P = [(np.array(V), F), bb.sweep(np.array([[0, -.64, 0], [0, -.60, 0], [0, -.53, 0]]), .068, np.array([[0, 0, 1.]] * 3), 20), bb.sweep(np.array([[0, .44, 0], [0, .56, 0]]), .07, np.array([[0, 0, 1.]] * 2), 16)]; t = obj('Katana guard', *bb.join(P), gold, False); b = t.modifiers.new('Bevel', 'BEVEL'); b.width = .015; b.segments = 2
    V, F = blade(-6.0, 0, .33, .09, .45, point=3.6); e = obj('Enemy blade', V, F, dark, False); return a, h, t, e
def sword_matrix(q):
    d, _ = S.grips(q); a = math.radians(q['ang']); M = np.eye(4); M[:3, :3] = S.hilt_frame(d, math.sin(a) * RIGHT - math.cos(a) * UP); M[:3, 3] = q['hilt']; return M
ENEMY_ANG = 132.; CROSS = 2.3        # direction from its hilt to its tip in the picture; where on the silver blade they meet
FOE_TIP = 1.05                        # length of dark blade beyond the crossing
# offsets from the contact place: picture right, picture up, towards the viewer
FOE = curve({0: (2.6, 2.2, .3), 8: (2.5, 2.1, .3), 12: (1.75, 1.35, .3), 18: (1.32, 1.02, .28), 24: (.98, .80, .36), 28: (.62, .56, .36), 31: (.16, .20, .12), 32: (0, 0, 0), 33: (.035, -.02, 0), 34: (.13, .16, .20), 36: (.56, .54, .42), 40: (1.42, 1.12, .42), 42: (2.5, 2.1, .3), 60: (2.6, 2.2, .3)})
FOE_MID = 0.                          # local height of the dark blade's middle at the crossing, measured from its mesh in main()
def enemy_matrix(at, off):
    a = math.radians(ENEMY_ANG); d = math.cos(a) * RIGHT + math.sin(a) * UP; e = math.cos(a + math.pi / 2) * RIGHT + math.sin(a + math.pi / 2) * UP; M = np.eye(4); M[:3, :3] = S.hilt_frame(d, e); M[:3, 3] = np.asarray(at) + d * FOE_TIP - e * FOE_MID + off[0] * RIGHT + off[1] * UP - off[2] * FWD; return M
def tree(o, M): return BVHTree.FromPolygons([tuple(v) for v in ap(M, bee_rig.co(o))], [tuple(p.vertices) for p in o.data.polygons])
def touch(sil, foe, Ms, at, off):
    """slide the dark blade towards the viewer until the two flats just meet"""
    T = tree(sil, Ms); lo, hi = -.1, .4
    for _ in range(18):
        m = (lo + hi) / 2
        if T.overlap(tree(foe, enemy_matrix(at, (off[0], off[1], m)))): lo = m
        else: hi = m
    return (off[0], off[1], hi)

# ------------------------------------------------------------------ clothes: rough shells offset from the body
def surf(z, a, off): z, a = np.broadcast_arrays(np.asarray(z, float), a); r = np.where(z < 1.40, np.maximum(S.radius(z), S.radius(1.40)) + (1.40 - z) * .16, S.radius(z)) + off; return np.stack([r * np.sin(a), bb.BY - bb.BR * r * np.cos(a), z], -1)
def clothes():
    ind, gold, red = mat('indigo', INDIGO, .85, .2), bpy.data.materials['Bee gb gold'], mat('red', RED, .8, .2)
    zz = np.linspace(2.13, .98, 56); gap = np.interp(zz, [.98, 1.25, 1.45, 1.8, 2.13], [.62, .40, .34, .38, .60]); s = np.linspace(0, 1, 121); A = gap[None] + (2 * math.pi - 2 * gap[None]) * s[:, None]; Z_ = np.broadcast_to(zz, A.shape); nu, nv = A.shape; f = bb.grid_faces(nu, nv); o2 = nu * nv
    V = np.vstack([surf(Z_, A, .055).reshape(-1, 3), surf(Z_, A, .025).reshape(-1, 3)]); ring = [i * nv for i in range(nu)] + [(nu - 1) * nv + k for k in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [k for k in range(nv - 2, 0, -1)]
    F = f + [tuple(o2 + k for k in q[::-1]) for q in f] + [(a, b, o2 + b, o2 + a) for a, b in zip(ring, ring[1:] + ring[:1])]; cloth(obj('Haori', V, F, ind)); hem = surf(Z_, A, .042).reshape(-1, 3)[ring]; cloth(obj('Haori trim', *bb.sweep(np.vstack([hem, hem[:1]]), .026, None, 10), gold))
    for sd, s_ in (('L', 1), ('R', -1)):       # short cap round the arm hole, half with the chest and half with the arm
        t = np.linspace(0, 2 * math.pi, 41); c = lambda x, r: np.stack([np.full(41, s_ * x), bb.SH[1] + r * .92 * np.cos(t), bb.SH[2] + r * np.sin(t)], -1); G = np.stack([c(.50, .20), c(.62, .235), c(.74, .24), c(.84, .235), c(.84, .205), c(.70, .195)], 1); W = {'chest': .45, 'upperarm.' + sd: .55}
        for o in (obj('Haori cap.' + sd, G.reshape(-1, 3), bb.grid_faces(41, 6), ind), obj('Haori cap trim.' + sd, *bb.sweep(c(.842, .22), .025, None, 10), gold)): cloth(o, {k: np.full(len(o.data.vertices), v) for k, v in W.items()})
    a = np.linspace(0, 2 * math.pi, 97)[:-1]; h = np.linspace(-1, 1, 11); P = np.stack([surf(1.37 + .115 * k, a, .055 + .055 * (1 - abs(k) ** 3) + .008 * math.cos(k * 9)) for k in h], 1); cloth(obj('Sash', P.reshape(-1, 3), bb.grid_faces(96, 11, True), red))
    n, fs = bb.cubesphere(10); c = surf(np.array(1.37), np.array(KNOT), .15); cloth(obj('Sash knot', c + n * [.125, .10, .135], fs, red))
KNOT = -.62
TAILS = ((1.08, 14, .13, 1.0), (.98, -10, .12, 1.3))       # length, extra droop, half width, lag
def tail(f, H, C, k):
    """one ribbon: each piece takes the direction the knot-end had a few frames earlier"""
    L, droop, hw, lag = TAILS[k]; M = (H + C) / 2; p = ap(M, surf(np.array(1.37 - .05 * k), np.array(KNOT), .16)); P = [p]; n = 14
    for i in range(n):
        u = i / n; th = math.radians(float(C_['sash']((f - 7 * lag * u) % N)[0]) + droop + 12 * u * math.sin(2 * math.pi * 3 * f / N - 4 * u)); P.append(P[-1] + L / n * nrm(-math.cos(th) * X - math.sin(th) * Z - (.22 - .5 * u) * Y))
    P = np.array(P); T = nrm(np.gradient(P, axis=0)); W = nrm(np.cross(T, -Y)); w = hw * np.interp(np.linspace(0, 1, n + 1), [0, .15, 1], [.45, .8, 1.15])[:, None]; th = .02; Q = np.cross(T, W)
    return np.stack([P + W * w + Q * th, P + W * w - Q * th, P - W * w - Q * th, P - W * w + Q * th], 1).reshape(-1, 3), [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n) for j in range(4)] + [(0, 1, 2, 3), tuple(n * 4 + j for j in range(4))]

# ------------------------------------------------------------------ the bridge and the far background
def bridge():
    wood, dark = mat('wood', 'A8693F', .6), mat('wood dark', '8A5231', .7); Zf = -.085; box = lambda n, lo, hi, m, r=.015: ba.rbox(n, lo, hi, r, m)
    yaw = math.atan2(RIGHT[1], RIGHT[0]); R = np.eye(4); R[:3, :3] = rot(Z, math.degrees(yaw)); made = []
    for i in range(16): y = -4.6 + i * .52; made.append(box('Plank %d' % i, (-7, y, Zf - .12), (7, y + .505, Zf), wood if i % 3 else dark))
    xs = np.linspace(-6, 6, 60); arch = lambda x: .10 * (1 - (x / 5) ** 2)
    for z, r in ((1.42, .11), (.72, .09)): V, F = bb.sweep(np.stack([xs, 0 * xs + 3.0, z + arch(xs)], -1), r, np.array([[0, 0, 1.]] * 60), 8, 1.); made.append(obj('Rail', V, F, wood))
    for x in (-4.3, -2.35, -.4, 1.3): made.append(box('Post', (x - .13, 2.9, Zf), (x + .13, 3.1, 1.5), wood))
    made.append(box('End post', (3.02, 2.75, Zf), (3.56, 3.25, 1.68), wood, .05)); n, f = bb.cubesphere(12); made += [obj('Post ball', n * .27 + [3.29, 3.0, 1.95], f, wood), box('Post cap', (2.96, 2.69, 1.62), (3.62, 3.31, 1.74), dark, .04)]
    for o in made: o.matrix_world = Matrix(R) @ o.matrix_world
    m = bpy.data.materials.new('gb sky'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, o_, tc, sp, rp = (nt.nodes.new('ShaderNode' + n) for n in ('Emission', 'OutputMaterial', 'TexCoord', 'SeparateXYZ', 'ValToRGB')); L = nt.links.new; L(tc.outputs['Window'], sp.inputs[0]); L(sp.outputs[1], rp.inputs[0]); L(rp.outputs[0], e.inputs[0]); L(e.outputs[0], o_.inputs[0]); c = rp.color_ramp.elements; c[0].position, c[0].color = .45, ba.srgb('F9CDAE'); c[1].position, c[1].color = 1, ba.srgb('EFB4A8')
    def sheet(name, pts, dist, m):
        """flat shape square to the camera, corners given in picture fractions from the top left"""
        k = dist * 36 / S.LENS; V = [S.CAM + FWD * dist + RIGHT * (x - .5) * k + UP * (.5 - y) * k for x, y in pts]; o = ba.obj(name, V, [tuple(range(len(V)))], m)
        for a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow'): setattr(o, a, False)
    sheet('Sky', [(-.2, -.2), (1.2, -.2), (1.2, 1.2), (-.2, 1.2)], 40, m); x = np.linspace(-.1, 1.1, 90)
    for i, (y0, col, am, ph) in enumerate(((.40, 'A9B3CB', .035, .6), (.455, '8C9DBE', .03, 2.4), (.52, '7488AE', .02, 4.4))): y = y0 - am * np.sin(x * 7 + ph) - am * .5 * np.sin(x * 15 + ph * 2); sheet('Hill %d' % i, [*zip(x, y), (1.1, 1.2), (-.1, 1.2)], 36 - 3 * i, glow('hill %d' % i, col))
def lights():
    for n, e, size, c in (('Key', 620, 5, (1, .90, .78)), ('Fill', 260, 8, (1, .94, .92)), ('Rim', 520, 4.5, (1, .80, .62))): l = bpy.data.objects[n].data; l.energy, l.size, l.color = e, size, c
def gaze_keys():
    """'side' and 'foe': irises towards his left, and further and up; each eye has its own outward shift so both look the same way"""
    for n, (dx, dy) in (('side', (5., 0.)), ('foe', (6.5, -5.))):
        for sd, s in (('L', 1), ('R', -1)):
            E1 = bb.build_eye(shift=(dx * s, dy))[0]
            for p in E1: o = bpy.data.objects[f'Eye.{p}.{sd}']; k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set('co', (E1[p][0] * [s, 1, 1]).astype(np.float32).ravel())
def sparks():
    rng = np.random.default_rng(4); n, f = bb.cubesphere(4); P = [(n * [.06, .02, .06], f)]; k = 0
    for a in np.radians(np.arange(0, 360, 24) + rng.uniform(-7, 7, 15)): r0, r1 = .09 + .05 * (k % 2), (.30, .44, .22)[k % 3]; d = np.array([math.cos(a), 0, math.sin(a)]); P.append(bb.sweep(np.array([d * r0, d * (r0 + r1) / 2, d * r1]), [.004, .013, .002], None, 6)); k += 1
    V, F = bb.join(P); o = ba.obj('Sparks', V @ np.stack([RIGHT, FWD, UP]), F, glow('spark', 'FFC85A', 5.)); return o

# ------------------------------------------------------------------ rig keys
FOLLOW = .95                  # share of the chest's twist the wings give back, so both pairs stay in view
def wing_turn(n, f, yaw):
    """turn about the wing's own root in chest space: lowered to clear the head, plus a light flutter"""
    s = 1 if n[-1] == 'L' else -1; a = 2 * math.pi * 10 * f / N - (.7 if 'Lo' in n else 0); up = n.startswith('WingUp'); far = max(0., yaw) if s > 0 else 0.; return rot(Y, s * ((17 + .45 * far if up else 6 + .3 * far) + (4. if up else 3.) * math.sin(a))) @ rot(Z, s * (2 + 1.5 * math.cos(a)) - FOLLOW * yaw)
def put(name, R, head):
    b = ba.RIG.pose.bones[name]; M = np.eye(4); M[:3, :3] = R; W = Matrix(M) @ b.bone.matrix_local.to_3x3().to_4x4(); W.translation = Vector(head); b.matrix = W; bpy.context.view_layer.update()
def key_pose(f, q, prev):
    P = ba.RIG.pose.bones; H, C, M = S.body(q); A = S.arms(q, C)
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); h = lambda n: np.array(P[n].bone.head_local); put('hips', H[:3, :3], ap(H, h('hips'))); put('chest', C[:3, :3], ap(H, h('chest'))); put('head', M[:3, :3], ap(C, h('head')))
    for sd in 'LR':
        for n, R, p in zip(('upperarm.', 'forearm.', 'hand.'), A[sd]['R'], A[sd]['P']): put(n + sd, R, p)
        l = S.leg(sd, H)
        for n, R, p in zip(('thigh.', 'shin.', 'foot.'), l['R'], l['P']): put(n + sd, R, p)
        lag = float(LOOK(f)[0] - LOOK(f - 2)[0]); swing = float(C_['nod'](f - 3)[1] - C_['nod'](f)[1]); w = 2 * math.pi * f / N
        for n, k in (('antenna1.', .8), ('antenna2.', 1.6)): bee_rig.turn(n + sd, Y, k * swing * 1.2 + k * math.sin(2 * w - 1)); bee_rig.turn(n + sd, Z, -k * lag * .5)
        for n in ('WingUp.', 'WingLo.'): put(n + sd, C[:3, :3] @ wing_turn(n + sd, f, q['hip_r'][0] + q['chest_r'][0]), ap(C, h(n + sd))); P[n + sd].location = (0, 0, 0); P[n + sd].scale = (1, 1, 1)
    for b in P:
        n = b.name.split('.')[0].rstrip('12')
        if n in ('hips', 'chest', 'head', 'upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot', 'antenna', 'WingUp', 'WingLo'):
            r = b.rotation_quaternion.copy(); r = -r if b.name in prev and r.dot(prev[b.name]) < 0 else r; prev[b.name] = r; b.scale = (1, 1, 1); b.rotation_quaternion = r; b.keyframe_insert('rotation_quaternion', frame=f)
            if not n.startswith('Wing'): b.keyframe_insert('location', frame=f)
    return H, C, M, A
def key_obj(o, M, f, prev): 
    l, r, _ = Matrix(M).decompose(); o.rotation_mode = 'QUATERNION'; r = -r if o.name in prev and r.dot(prev[o.name]) < 0 else r; prev[o.name] = r; o.location, o.rotation_quaternion = l, r; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'blockout.blend'); t0 = time.time(); D = bpy.data
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with D.libraries.load(os.path.join(BASE, 'bee-base.blend')) as (a, b): b.collections = ['Bee', 'Studio']; b.worlds = ['Studio']
    sc = bpy.context.scene; ba.BEE, st = D.collections['Bee'], D.collections['Studio']; sc.collection.children.link(ba.BEE); sc.collection.children.link(st); sc.world = D.worlds['Studio']; ba.RIG = D.objects['BeeRig']; ba.PROPS = D.collections.new('Parry'); sc.collection.children.link(ba.PROPS); D.objects.remove(D.objects['Floor (shadow catcher)'])
    bb.MATS.update({n: D.materials['Bee ' + n] for n in ('black', 'yellow', 'ink')}); h = bb.build_head(); me = h.data; D.objects.remove(h); D.meshes.remove(me); gaze_keys(); ba.grip_arms(); sil, hilt, guard, foe = swords(); clothes(); bridge(); lights(); sp = sparks()
    # contact place: a point on the silver blade at F32
    M32 = sword_matrix(pose(32)); mid = lambda o, y: (lambda V: (lambda k: V[k:k + 5, 2].min() * .5 + V[k:k + 5, 2].max() * .5)(np.argmin(np.abs(V[:, 1] - y)) // 5 * 5))(bee_rig.co(o)); globals()['FOE_MID'] = mid(foe, -FOE_TIP); at_z = mid(sil, CROSS); at = at0 = ap(M32, [0, CROSS, at_z]); prev = {}; tails = [[], []]
    skins = [m for o in ba.BEE.objects if o.type == 'MESH' for m in o.modifiers]
    for m in skins: m.show_viewport = False
    for f in range(N + 1):
        q = pose(f % N); H, C, M, A = key_pose(f, q, prev); Ms = sword_matrix(q)
        for o in (sil, hilt, guard): key_obj(o, Ms, f, prev)
        off = FOE(f % N); at = ap(Ms, [0, CROSS, at_z]) if f in (32, 33) else at0; off = touch(sil, foe, Ms, at, off) if f in (32, 33) else off; key_obj(foe, enemy_matrix(at, off), f, prev); vis = f % N in (32, 33)
        for o, h_ in ((foe, not 9 <= f % N <= 41), (sp, not vis)): o.hide_render = o.hide_viewport = h_; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        if vis: sp.location = at - FWD * .09; sp.scale = (1.0,) * 3 if f == 32 else (1.3,) * 3; sp.keyframe_insert('location', frame=f); sp.keyframe_insert('scale', frame=f)
        for k in (0, 1): tails[k].append(tail(f % N, H, C, k)[0])
        for o in D.objects:
            if o.name.startswith('Eye.'):
                for n, v in (('side', .8 * (1 - q['gaze'])), ('foe', q['gaze'])): kb = o.data.shape_keys.key_blocks[n]; kb.value = v; kb.keyframe_insert('value', frame=f)
        if f in (0, 18, 32, 40, 76) or f % 10 == 0: print('POSE %d' % f, {s: (round(float(A[s]['reach']), 2), round(A[s]['wrist']), round(A[s]['twist'])) for s in 'LR'}, 'legs', [round(float(S.leg(s, H)['reach']), 2) for s in 'LR'])
        assert max(A[s]['reach'] for s in 'LR') < .999, 'a hand cannot reach the hilt'; assert max(S.leg(s, H)['reach'] for s in 'LR') < .999, 'a foot is off the ground'
    for m in skins: m.show_viewport = True
    for k in (0, 1): o = ba.obj('Sash tail %d' % k, tails[k][0], tail(0, *S.body(pose(0))[:2], k)[1], bpy.data.materials['Bee gb red']); ba.bake(o, tails[k])
    c = sc.camera = D.objects['Camera']; c.data.shift_x = c.data.shift_y = 0; c.data.lens = S.LENS; ba.aim(c, tuple(S.CAM), tuple(S.AT)); sc.render.engine = 'CYCLES'; sc.cycles.seed = 7; sc.cycles.use_denoising = True; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.resolution_x = sc.render.resolution_y = 640; sc.frame_start, sc.frame_end = 0, N - 1; sc.render.fps = 20; sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('built %.1fs -> %s' % (time.time() - t0, out))
if __name__ == '__main__': main()
