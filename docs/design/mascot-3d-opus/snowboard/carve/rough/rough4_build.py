"""ROUGH animatic 4 (the head leads the turn): carving "up-unweighted with extension", after the mannequin the owner chose. Tall at the edge change, a compact fold
into the turn, then the whole body stretched out low over the snow, two seconds a turn.

blender -b --factory-startup --python-exit-code 1 -P rough4_build.py -- [--out FILE.blend] [--frames DIR] [--size 560] [--step 1] [--no-snow] [--check]
blender -b --factory-startup -P rough4_build.py -- --frames DIR --mp4 FILE.mp4      (only packs the frames, three loops)

Reads ../../snowboard.blend and never writes it. World: +X picture right, -Y towards the camera, z = 0 the snow. He rides to the right
and towards the camera, which stands still above the snow on the nose side (CAM), so that face and lean both show; the snow slides past under him.
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rough_build as v1                     # read only: small helpers
sb, rb, ba, bb, bee_rig = v1.sb, v1.rb, v1.ba, v1.bb, v1.bee_rig; ss, rotm, ap, nrm, m4, ev = v1.ss, v1.rotm, v1.ap, v1.nrm, v1.m4, v1.ev
A, opt = v1.A, v1.opt; N, MS = 80, 50; SEC = N * MS / 1000; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); v1.N = N

# ------------------------------------------------------------------ key poses on the beats of the reference, seconds. Everything is read from this table
# edge: board on the snow, + toe-side | hips: moved from the base pose, rider space | hip fold, twist | chest fold, side, twist (twist opens to the nose) | head roll about its sight, pitch, neck |
# wing tuck | right, left hand on the snow | right arm, left arm: along the travel, to the left of it, up
KEY = [
 (0.00, [  0,   0, .18, 1.02,  1,  2,   1, 0,  6,    0, 0, .07,  0,  0, 0,  -.70, -.22, -.66,   .70, -.18, -.66]),      # tall
 (0.48, [ 34, -.04, .16, .34,  14,  8,  12, 0, 16,   -4, 2, .15,  0,  0, 0,  -.56, -.45, -.70,   .62, -.45, -.62]),      # compact over the board, into the toe side
 (0.75, [ 58, -.04, .00, .78,  12,  9,   0, 0, 22,  -14, 3, .20,  0, .9, 0,  -.42, -.75, -.60,   .62,  .10, -.45]),
 (1.02, [ 74, -.04, -.10, 1.30, -6, 10, -16, 0, 28, -26, 3, .26,  0,  1, 0,  -.25, -.92, -.50,   .50,  .72, -.05]),      # stretched out
 (1.28, [ 75, -.04, -.12, 1.36, -7, 10, -17, 0, 30, -28, 3, .27,  0,  1, 0,  -.20, -.95, -.50,   .50,  .74, -.05]),
 (1.55, [ 56, -.02, .00, .60,  14,  8,   2, 0, 20,  -14, 2, .18,  0, .9, 0,  -.40, -.70, -.70,   .66, -.10, -.55]),      # gathers back
 (2.00, [  0,   0, .18, 1.02,  1,  2,   1, 0,  4,    0, 0, .07,  0,  0, 0,  -.70, -.22, -.66,   .70, -.18, -.66]),      # tall
 (2.48, [-36, -.06, .40, .36,  18,  8,  16, 0, 18,    6, 2, .10, .6, 0, .2,  -.80, -.42, -.45,   .66,  .30, -.66]),      # compact, into the heel side
 (2.75, [-56, -.06, .38, .80,  14,  9,  15, 0, 22,   16, 2, .10, .9, 0, .9,  -.70, -.62, -.20,   .48,  .65, -.60]),
 (3.02, [-72, -.06, .30, 1.22,  6, 10,  11, 0, 28,   26, 2, .10,  1, 0, 1,   -.35, -.90, -.05,   .25,  .88, -.55]),      # reclined, hips just off the snow
 (3.28, [-73, -.06, .30, 1.28,  6, 10,  11, 0, 30,   26, 2, .10,  1, 0, 1,   -.35, -.90, -.05,   .20,  .92, -.55]),
 (3.55, [-50, -.06, .34, .76,  12,  8,  12, 0, 20,   12, 2, .09, .8, 0, .6,  -.75, -.45, -.25,   .55,  .60, -.60])]
_n = 2400; _u = np.arange(_n) / _n; _k = np.fft.rfftfreq(_n, 1 / _n); _x = np.array([k[0] for k in KEY] + [SEC]) / SEC; _t = np.array([k[1] for k in KEY] + [KEY[0][1]], float)
_t = np.stack([np.fft.irfft(np.fft.rfft(np.interp(_u, _x, c)) * np.exp(-2 * (np.pi * _k * .085 / SEC) ** 2), _n) for c in _t.T], -1)
def par(t): x = (t % 1) * _n; i = int(x); f = x - i; return _t[i % _n] * (1 - f) + _t[(i + 1) % _n] * f
_r = _t[:, 0] / 70.
# who turns when, seconds. gaze: way the face points in the world, 0 = the -Y side, 90 = picture right of it (the camera stands at 78) | chest, hips: opened to the nose, from the cross axis of the board |
# lean: how far the head goes over with the body, + toe-side | chin: + down. The gaze starts into the new turn well before the edge change (0 and 2 s), the chest follows, the hips come last
LOOK = [(0.00,  94, 34, 14,   0,  0), (0.25,  76, 22, 13,   9, -2), (0.50,  65, 17, 10,  17, -9), (1.00,  57, 17, 6,  27, -18), (1.35,  51, 17, 5,  28, -18), (1.60,  54, 19, 5,  20, -11), (1.80,  72, 27, 5,  9, -3),
        (2.00,  90, 38, 6,   0,  0), (2.25, 106, 46, 9,  -10,  2), (2.50, 114, 48, 12,  -20,  4), (3.00, 124, 47, 16,  -34,  6), (3.35, 133, 46, 17,  -35,  6), (3.60, 130, 44, 17, -22,  4), (3.80, 114, 40, 16, -9,  2)]
_x = np.array([k[0] for k in LOOK] + [SEC]) / SEC; _l = np.array([k[1:] for k in LOOK] + [LOOK[0][1:]], float); _l = np.stack([np.fft.irfft(np.fft.rfft(np.interp(_u, _x, c)) * np.exp(-2 * (np.pi * _k * .10 / SEC) ** 2), _n) for c in _l.T], -1)
def look(t): return np.array([cyc(c, t) for c in _l.T], float)
def cyc(a, t): return np.interp(np.asarray(t, float) % 1, np.arange(_n + 1) / _n, np.r_[a, a[0]])
def turn(t): return cyc(_r, t)
# the path: constant speed along a heading that the turn changes, so yaw, track and lean belong together
MEAN, SWING, SPEED = 38., 20., 6.2
_h = -np.cumsum(_r - _r.mean()); _h -= (_h.max() + _h.min()) / 2; _h = MEAN + SWING * _h / _h.max(); _v = np.stack([np.cos(np.radians(_h)), np.sin(np.radians(_h))], -1) * SPEED
LAPV = _v.mean(0) * SEC; _d = np.cumsum(_v - _v.mean(0), 0) * SEC / _n; _d -= (_d.max(0) + _d.min(0)) / 2; DRIFT = -_v.mean(0); DIR = nrm(LAPV)
def heading(t): return cyc(_h, t)
def dev(t): return np.stack([cyc(_d[:, 0], t), cyc(_d[:, 1], t)], -1)
def left(t): h = np.radians(heading(t)); return np.stack([-np.sin(h), np.cos(h)], -1)
CAM = float(opt('--az', 78)); RIGHT = np.array([math.cos(math.radians(CAM)), math.sin(math.radians(CAM)), 0.])          # the camera stands this far round towards the nose, degrees from the -Y side; and picture right
def edge(t): return cyc(_t[:, 0], t)
def press(t): return np.clip((np.abs(turn(t)) - .22) / .78, 0, 1) ** 1.2
def board(t):
    """rider space -> world: tipped about the edge that cuts, and that edge stays on the path"""
    r = float(turn(t)); a = float(edge(t)); R = rotm(Z, float(heading(t))) @ rotm(Y, -2. * max(-r, 0)) @ rotm(X, a) @ rotm(Z, -sb.YAW)
    low = (v1.BASE @ R.T)[:, 2]; k = 60.; z = np.log(np.exp(-k * low).mean()) / k + .02; p = dev(t) + left(t) * sb.HALF * math.cos(math.radians(a)) * math.tanh(3 * r); return m4(R, [*p, z - .07 * r * r])

# ------------------------------------------------------------------ pose, in rider space: whatever is upright on the board leans with the board
def leg(sd, F):
    """the shared leg solver, with bones that grow just enough when he stretches out; boots keep their size"""
    P = sb.RIG.pose.bones; an = ap(F, [0, 0, sb.ANKLE]); D = np.linalg.norm(an - np.array(P['thigh.' + sd].head)); a, b = LEG; k = float(np.logaddexp(0, 40 * (D / (.95 * (a + b)) - 1)) / 40 + 1); sb.THIGH, sb.SHIN = a * k, b * k
    try: g = sb.leg_ik(sd, F)
    finally: sb.THIGH, sb.SHIN = a, b
    M = {n: P[n + sd].matrix.copy() for n in ('thigh.', 'shin.', 'foot.')}
    for n in M: P[n + sd].matrix = M[n] @ Matrix.Diagonal((1, k if n != 'foot.' else 1, 1, 1)); bpy.context.view_layer.update()
    return float(g), k
LEG = (sb.THIGH, sb.SHIN)
def pose(f):
    t = f / N; P = sb.RIG.pose.bones; T = bee_rig.turn; W = board(t); I = W[:3, :3].T; log = {}; v = lambda a: np.array(a, float); q0, q1, q2, q3 = par(t), par(t - .008), par(t - .014), par(t - .022)          # hips first, then chest, head, hands
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); M = P['hips'].matrix.copy(); M.translation += Vector(q0[1:4]); P['hips'].matrix = M; bpy.context.view_layer.update()
    gaze, open_, hip, over, chin = look(t); T('hips', Z, sb.YAW + hip); T('hips', X, q0[4]); T('chest', sb.bone_m('chest')[:3, 2], open_ - hip); T('chest', X, q1[6]); T('chest', Y, q1[7])
    # head: aims into the turn, ahead of the board, and goes over with the body; nothing here knows where the camera is
    h = float(heading(t)); face = gaze; q = sb.bone_m('chest')[:3, :3]; u = np.array([math.cos(math.radians(h)), math.sin(math.radians(h)), 0]); H = I @ rotm(tuple(u), over) @ rotm(Z, face) @ rotm(X, chin); ba.set_world(P['head'], H, v(P['head'].head) + q[:, 2] * q2[11])
    f_ = lambda M: math.degrees(math.atan2(-M[0, 1], M[1, 1])) - sb.YAW; fw = W[:3, :3] @ H @ v([0, -1, 0]); log['world'] = (math.degrees(math.atan2(fw[0], -fw[1])), f_(q) + h, f_(sb.bone_m('hips')[:3, :3]) + h, h); log['yaw'] = (round(face - h), round(f_(q)), round(f_(sb.bone_m('hips')[:3, :3])), round(math.degrees(Matrix(q.T @ H).to_quaternion().angle)), round(face)); w1, w2 = (float(turn(t - a) - turn(t - a - .05)) for a in (.03, .06))
    for sd, s in (('L', 1), ('R', -1)):
        T('antenna1.' + sd, H @ v(X), 7 * w1); T('antenna2.' + sd, H @ v(X), 12 * w2); T('antenna2.' + sd, H @ v(Y), -6); beat = math.sin(2 * math.pi * 16 * t + .3 * s); w = float(q1[12]); back = 12 - 78 * w
        T('WingUp.' + sd, q @ v(X), -back); T('WingUp.' + sd, q @ v(Z), s * (5 + 4 * beat)); T('WingUp.' + sd, q @ v(Y), s * (20 - 14 * w + 3 * beat)); T('WingLo.' + sd, q @ v(X), 85 * w); T('WingLo.' + sd, q @ v(Z), s * (4 + 3 * beat)); T('WingLo.' + sd, q @ v(Y), s * (7 - 20 * w))
        for n, k in (('WingUp.', (1, 1.34, 1.35)), ('WingLo.', (1, 1.55, 1.45))): M = P[n + sd].matrix.copy(); M.translation = Vector(sb.posed('chest', v(sb.ROOT[n]) * [s, 1, 1])); P[n + sd].matrix = M; P[n + sd].scale = k
    g = [leg(sd, F) for sd, F in sb.feet().items()]; log['leg'] = [a[0] for a in g]; log['long'] = max(a[1] for a in g)
    # arms: directions in the world, so that a hand can lie on the snow. Its steepness is then solved from the height of the shoulder
    L = np.linalg.norm(bb.EL - bb.SH) + np.linalg.norm(bb.WR - bb.EL); log['arm'] = []; log['hand'] = []; B = rotm(Z, h)
    for sd, s, i, j in (('L', 1, 18, 14), ('R', -1, 15, 13)):
        w = float(np.clip(q3[j], 0, 1)); d = rotm(Z, (1 - w) * .8 * (float(look(t - .02)[1]) - (q3[5] + q3[8]))) @ nrm(q3[i:i + 3]); sh = v(P['upperarm.' + sd].head); high = ap(W, sh)[2]; full = L * .95 + .80; dz = -np.clip((high - .05) / full, -.2, .93); w = float(np.clip(q3[j], 0, 1)); dz = d[2] * (1 - w) + dz * w; dz = max(dz, -np.clip((high - .05) / full, -.2, .97)); d = np.r_[nrm(d[:2]) * math.sqrt(1 - dz * dz), dz]
        a = I @ B @ d; wr = sh + a * L * .95; e = I @ B @ nrm(d * [1, 1, 1 - .35 * w]); C = q; Q = ba.swing(nrm(C @ v([s, 0, 0])), e) @ C @ rotm(X, -30); pole = v([-.39, .63, -.61] if s > 0 else [.64, .68, .30])          # square to the way each arm swings, so the elbow never flips
        g = ba.arm_ik(sd, Q, wr - Q @ (bb.WR * [s, 1, 1]), pole); log['arm'].append(g['reach']); log['hand'].append(ap(W, sb.posed('hand.' + sd, (bb.WR + [.55, 0, -.10]) * [s, 1, 1])))
    return log

# ------------------------------------------------------------------ snow
def build_snow(hands):
    rb.N = N; r = np.random.default_rng(3); G = 9.
    for m in ('Snowboard snow',): q = bpy.data.materials[m].node_tree.nodes['Principled BSDF'].inputs; q['Emission Strength'].default_value = .36; q['Subsurface Weight'].default_value = 0.
    big, small, _ = rb.clumps(); g = rb.snow_nodes()
    def fly(P, V, t, name, sh, size, lim=(4.6, 6.6)):
        T = np.minimum(2 * V[:, 2] / G + .05, (P @ RIGHT + r.uniform(*lim, len(P))) / np.maximum(-V @ RIGHT, .5)).clip(.1)[:, None]; rb.stream(name, g, sh, r, P, V * T, np.array([0, 0, -G / 2]) * T * T, t * N, T[:, 0] / SEC * N, size, .08, .62)
    def spray(name, n, tail, sh, a, b, e):
        t = r.random(n * 8); t = t[r.random(n * 8) < press(t)][:n]; n = len(t); w = turn(t); p = press(t); s = r.uniform(-2.5, -1.3, n) if tail else -2.4 + 3.7 * r.beta(1., 1.7, n); P = np.empty((n, 3)); toe = w > 0
        for i in range(n): P[i] = ap(board(t[i]), sb.board_pt(s[i], sb.HALF * (-1 if toe[i] else 1), -sb.THICK - sb.lift(s[i])))
        # thrown to the outside of the turn, off the base; toe-side that is behind the board, apart from a low spill along the near edge
        P[:, 2] = .02; out = np.where(toe, 1., -1.); low = toe & (r.random(n) < (0. if tail else .45)); L_ = left(t); off = out * r.uniform(.02, .16, n) + np.where(toe, np.where(low, -.2, 2 * sb.HALF * np.cos(np.radians(edge(t))) + .10), 0.); up = (r.uniform(1., 6.2, n) if tail else r.uniform(.3, 2.2, n)) * (.3 + .7 * p) * np.where(low, .4, np.where(toe, 1.25, 1.)) + np.where(toe & ~low, 2.6 * p, 0); side = np.where(low, -.3 * r.random(n), out * r.uniform(.2, 1.7, n) * (.4 + .6 * p) * np.where(toe, 2.6, 1.))
        P[:, :2] += L_ * off[:, None]; fly(P, np.c_[DRIFT * r.uniform(.45, .9, n)[:, None] + L_ * side[:, None], up], t, name, sh, a + b * r.random(n) ** e)
    for q in (('Snow burst', 8500, True, big, .045, .150, 2.), ('Snow edge', 8000, False, big, .034, .100, 2.2), ('Snow burst fine', 13000, True, small, .010, .022, 1.5), ('Snow edge fine', 9000, False, small, .009, .018, 1.5)): spray(*q)
    for i, sd in enumerate('LR'):       # what a low hand drags up
        t = r.random(20000); H = hands[(t * N).astype(int) % N, i]; k = H[:, 2] < .40; t, H = t[k][:3200], H[k][:3200]; n = len(t)
        if n > 20: fly(H * [1, 1, 0] + np.c_[r.normal(0, .08, (n, 2)), 0 * t + .02], np.c_[DRIFT * r.uniform(.4, .9, n)[:, None] + r.normal(0, .35, (n, 2)), r.uniform(.8, 3.8, n)], t, 'Snow hand ' + sd, big,   .030 + .085 * r.random(n) ** 2)
def build_ground(sc):
    """sheet, S track and lumps. Track and lumps slide one lap per loop; the track ends under the board"""
    a, b, c = v1.ground_mats(); ba.obj('Ground', [(-11, -9, 0), (11, -9, 0), (11, 12, 0), (-11, 12, 0)], [(0, 1, 2, 3)], a); mover = bpy.data.objects.new('Ground slide', None); end = bpy.data.objects.new('Track end', None); sb.PROPS.objects.link(mover); sb.PROPS.objects.link(end)
    for m in (a, b, c):
        for q in m.node_tree.nodes:
            if q.type == 'MATH' and q.operation == 'DIVIDE': q.inputs[1].default_value = {5.2: 7.0, 6.5: 8.0}.get(round(q.inputs[1].default_value, 1), q.inputs[1].default_value)
    nt = b.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); tc.object = end; sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0]); q = next(q for q in nt.nodes if q.type == 'MATH' and q.operation == 'SUBTRACT' and abs(q.inputs[0].default_value - 1.35) < 1e-3 and not q.inputs[0].is_linked); nt.links.new(sx.outputs[0], q.inputs[1]); nt.nodes['Principled BSDF'].inputs['Base Color'].default_value = ba.srgb('7F9FDB')
    t = np.linspace(-.7, 1.5, 2200); w = np.exp(-(turn(t) / .2) ** 2); half = .13 + (sb.HALF * .95 - .13) * w; C = t[:, None] * LAPV + dev(t); n = left(t); V = np.stack([np.c_[C - n * half[:, None], 0 * t + .006], np.c_[C + n * half[:, None], 0 * t + .006]], 1).reshape(-1, 3)
    q = ba.obj('Ground track', V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(t) - 1)], b); q.parent = mover
    g = np.random.default_rng(8); sp, fs = bb.cubesphere(3); parts = []; perp = np.array([-DIR[1], DIR[0]])
    for i in range(800):
        u, x = g.random(), g.uniform(-10, 10); q = g.uniform(.03, .12) * np.array([1.4, 1, .5]); p = u * LAPV + perp * x
        if abs(x - dev(u) @ perp) > .9: parts += [(np.array([*(p + k * LAPV), 0]) + sp * q, fs) for k in (-1, 0, 1)]
    q = ba.obj('Ground lumps', *bb.join(parts), c); q.parent = mover
    for f in (0, N): mover.location = (*(-LAPV * f / N), 0); mover.keyframe_insert('location', frame=f)
    for fc in mover.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    for f in range(N + 1): end.location = (*dev((f % N) / N), 0); end.rotation_euler = (0, 0, math.radians(float(heading((f % N) / N)))); end.keyframe_insert('location', frame=f); end.keyframe_insert('rotation_euler', frame=f)

def check(sc):
    P = sb.RIG.pose.bones; print('  f turn head edge | near z  far z | hands z  L    R | seat  head  wing z | lean: boots-head line, mass from edge, head axis | path x y | overlaps')
    for f in range(0, N, 5):
        sc.frame_set(f); t = f / N; W = np.array(sb.RIDER.matrix_world); mid = lambda s: ap(W, sb.board_pt(np.linspace(-1.7, 1.7, 9), sb.HALF * s, -sb.THICK))[:, 2].min(); wings = [o.name for o in sb.BEE.objects if 'Wing' in o.name and o.type == 'MESH']; o = {n: ev(n) for n in ['Mitt.R', 'Mitt.L', 'Trousers', 'Helmet', 'Jacket', 'Board', 'Boot.L', 'Boot.R'] + wings}; low = lambda n: o[n][0][:, 2].min()
        hd = ap(W, sb.posed('head', bb.HC)); m = .30 * ap(W, sb.posed('hips', [0, bb.BY, 1.1])) + .30 * ap(W, sb.posed('chest', [0, bb.BY, 1.7])) + .40 * hd; r = float(turn(t)); e = ap(W, sb.board_pt(0, sb.HALF * (-1 if r > 0 else 1), -sb.THICK)); foot = ap(W, [0, 0, 0]); n = left(t); L = lambda d: -math.degrees(math.atan2(d[:2] @ n, d[2]))
        tr = {k: BVHTree.FromPolygons([tuple(map(float, q)) for q in o[k][0]], o[k][1]) for k in o if k not in wings}; hit = {a + '/' + b: len(tr[a].overlap(tr[b])) for a, b in (('Mitt.R', 'Trousers'), ('Mitt.L', 'Trousers'), ('Mitt.R', 'Board'), ('Mitt.L', 'Board'), ('Mitt.R', 'Boot.R'), ('Mitt.L', 'Boot.L'), ('Trousers', 'Board'), ('Jacket', 'Boot.L'), ('Jacket', 'Boot.R'), ('Helmet', 'Trousers'), ('Helmet', 'Jacket'))}
        print('%3d %5.2f %3.0f %4.0f | %5.2f %5.2f | %5.2f %5.2f | %5.2f %5.2f %5.2f | %4.0f %4.0f %4.0f | %5.2f %5.2f |' % (f, r, heading(t), edge(t), mid(-1), mid(1), low('Mitt.L'), low('Mitt.R'), low('Trousers'), low('Helmet'), min(map(low, wings)), L(hd - foot), L(m - e), L((W[:3, :3] @ sb.bone_m('head')[:3, :3])[:, 2]), *dev(t)), {k: q for k, q in hit.items() if q}, flush=True)
def main():
    if '--mp4' in A: v1.mp4(os.path.abspath(opt('--frames', '')), os.path.abspath(opt('--mp4', ''))); sys.stdout.flush(); os._exit(0)
    t0 = time.time(); out = os.path.abspath(opt('--out', os.path.join(HERE, 'rough4.blend'))); assert os.path.basename(out) not in ('snowboard.blend', 'carve.blend', 'ride.blend', 'rough.blend')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(v1.SNOW, 'snowboard.blend')); D = bpy.data; sc = bpy.context.scene
    sb.RIG, sb.RIDER, sb.PROPS, sb.BEE = D.objects['BeeRig'], D.objects['Rider'], D.collections['Snowboard'], D.collections['Bee']; ba.RIG, ba.PROPS, ba.BEE = sb.RIG, sb.PROPS, sb.BEE
    el = bb.SH + (bb.EL - bb.SH) * sb.ARM; bb.EL, bb.WR = el, el + (bb.WR - bb.EL) * sb.ARM; bb.MATS.update({m.name.split(' ', 1)[1]: m for m in D.materials if m.name.startswith(('Bee ', 'Snowboard '))})
    for o in [o for o in D.objects if o.name.startswith('Snow') or o.name == 'Deck crumbs']: D.objects.remove(o)
    for b in sb.RIG.data.bones:
        if b.name.startswith(('shin.', 'foot.')): b.inherit_scale = 'NONE'
    skins = [m for o in sb.BEE.objects if o.type == 'MESH' for m in o.modifiers if m.show_viewport]; prev, rot, logs, worst = {}, {}, [], (0,)
    for m in skins: m.show_viewport = False
    sb.RIDER.rotation_mode = 'QUATERNION'
    def key(o, r, f): r = r.copy(); r = r if o.name not in prev or r.dot(prev[o.name]) > 0 else -r; prev[o.name] = r; o.rotation_quaternion = r; [o.keyframe_insert(c, frame=f) for c in ('rotation_quaternion', 'location', 'scale')]
    for f in range(N + 1):
        logs.append(pose(f % N)); l, r, _ = Matrix(board((f % N) / N)).decompose(); sb.RIDER.location = l; key(sb.RIDER, r, f)
        for b in sb.RIG.pose.bones:
            q = b.rotation_quaternion.copy(); key(b, q, f)
            if b.name in rot and not b.name.startswith('Wing'): worst = max(worst, (round(math.degrees(2 * math.acos(min(1, abs(q.dot(rot[b.name]))))), 1), f, b.name))
            rot[b.name] = q
    for f in (0, 10, 20, 25, 30, 40, 50, 60, 65, 70): print('frame %d: head yaw %d, chest %d, hips %d from the cross axis; head against chest %d; face %d from the camera' % ((f,) + logs[f]['yaw']))
    for m in skins: m.show_viewport = True
    C = np.array([l['world'] for l in logs[:N]]); fine = np.linspace(0, 1, 801)[:-1]; at = lambda c: np.interp(fine * N, np.arange(N + 1), np.r_[c, c[0]]); b = at(C[:, 3]); b = b - b.mean(); print('WORLD YAW   t   head chest hips board | head on screen (0 = at the camera)')
    for f in range(0, N, N // 8): print('  %4.2f s  %4.0f %4.0f %4.0f %4.0f | %4.0f' % (f * MS / 1000, *C[f], C[f, 0] - CAM))
    for n, c in zip(('head', 'chest', 'hips', 'board'), C.T): a = at(c); a = a - a.mean(); k = [float((np.roll(a, i) * b).sum()) for i in range(-200, 201)]; print('  %-5s sweep %3.0f deg, lowest at %.2f s, highest at %.2f s, best match with the board when delayed %.2f s' % (n, np.ptp(c), c.argmin() * MS / 1000, c.argmax() * MS / 1000, (int(np.argmax(k)) - 200) / 800 * SEC))
    print('keyed; leg reach %.2f to %.2f; arm %.2f; legs grown up to x%.2f; largest bone turn in a frame' % (min(min(l['leg']) for l in logs), max(max(l['leg']) for l in logs), max(max(l['arm']) for l in logs), max(l['long'] for l in logs)), worst, '| path x +-%.2f y +-%.2f, heading %.0f to %.0f' % (*_d.max(0), _h.min(), _h.max()), flush=True)
    o = D.objects['Board'].data; k = np.empty(len(o.polygons), np.int32); o.polygons.foreach_get('material_index', k); k[len(k) // 25 * 21:] = len(o.materials); o.materials.append(ba.mat('Rough base', '2B2A30', .38, .5)); o.polygons.foreach_set('material_index', k)      # dark base, as in the storyboard
    build_ground(sc)
    if '--no-snow' not in A: build_snow(np.array([l['hand'] for l in logs[:N]]))
    c = sc.camera; c.data.lens = float(opt('--lens', 55)); c.data.shift_x = c.data.shift_y = 0; e = math.radians(float(opt('--el', 25))); at = RIGHT * float(opt('--cx', 0)) + [0, 0, float(opt('--cz', 2.3))]; TZ = rotm(Z, CAM); ba.aim(c, at + TZ @ (17.5 * np.array([0, -math.cos(e), math.sin(e)])), at)       # stands still
    for o in D.objects:       # lights and backdrop go round with the camera
        if o.name == 'Backdrop': o.scale = (3, 1, 3); bpy.context.view_layer.update()
        if (o.type == 'LIGHT' or o.name == 'Backdrop') and not o.parent: o.matrix_world = Matrix(m4(TZ, [0, 0, 0])) @ o.matrix_world
    sc.frame_start, sc.frame_end = 0, N - 1; sc.render.fps = round(1000 / MS); sc.render.resolution_x = sc.render.resolution_y = int(opt('--size', 560)); sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 32
    sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('saved %.0fs' % (time.time() - t0), flush=True)
    if '--check' in A: check(sc)
    if '--frames' in A:
        d = opt('--frames', ''); os.makedirs(d, exist_ok=True); t1 = time.time()
        for f in ([int(x) for x in opt('--at', '').split(',')] if '--at' in A else range(0, N, int(opt('--step', 1)))): sc.frame_set(f); sc.render.filepath = os.path.join(d, 'f%03d.png' % f); bpy.ops.render.render(write_still=True)
        print('RENDERED in %.0fs' % (time.time() - t1), flush=True)
    sys.stdout.flush(); os._exit(0)
if __name__ == '__main__': main()
