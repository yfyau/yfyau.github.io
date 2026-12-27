"""ROUGH animatic 2: linked S-turns after real carving footage. Body, head and board incline as one line; tall and calm at the edge change.

blender -b --factory-startup --python-exit-code 1 -P rough2_build.py -- [--out FILE.blend] [--frames DIR] [--size 560] [--step 1] [--no-snow] [--check]
blender -b --factory-startup -P rough2_build.py -- --frames DIR --mp4 FILE.mp4      (only packs the frames, three loops)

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
A, opt = v1.A, v1.opt; N, MS = 120, 50; SEC = N * MS / 1000; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); v1.N = N

# ------------------------------------------------------------------ the turn: - heel-side, + toe-side. Slow build, deepest late, quicker rise, a rest at flat
KEYS = [(0, 0), (.05, -.06), (.12, -.28), (.21, -.66), (.30, -.93), (.37, -1.), (.415, -.93), (.455, -.55), (.49, -.12), (.53, 0),
        (.57, .06), (.64, .30), (.72, .68), (.80, .94), (.86, 1.), (.90, .92), (.935, .52), (.965, .12), (1., 0)]
_n = 2400; _u = np.arange(_n) / _n; _k = np.fft.rfftfreq(_n, 1 / _n)
_r = np.fft.irfft(np.fft.rfft(np.interp(_u, *zip(*KEYS))) * np.exp(-2 * (np.pi * _k * .018) ** 2), _n); _r /= np.abs(_r).max()
def cyc(a, t): return np.interp(np.asarray(t, float) % 1, np.arange(_n + 1) / _n, np.r_[a, a[0]])
def turn(t): return cyc(_r, t)
# the path: constant speed along a heading that the turn changes, so yaw, track and lean belong together
MEAN, SWING, SPEED = 38., 21., 5.2
_h = -np.cumsum(_r - _r.mean()); _h -= (_h.max() + _h.min()) / 2; _h = MEAN + SWING * _h / _h.max(); _v = np.stack([np.cos(np.radians(_h)), np.sin(np.radians(_h))], -1) * SPEED
LAPV = _v.mean(0) * SEC; _d = np.cumsum(_v - _v.mean(0), 0) * SEC / _n; _d -= (_d.max(0) + _d.min(0)) / 2; DRIFT = -_v.mean(0); DIR = nrm(LAPV)
def heading(t): return cyc(_h, t)
def dev(t): return np.stack([cyc(_d[:, 0], t), cyc(_d[:, 1], t)], -1)
def left(t): h = np.radians(heading(t)); return np.stack([-np.sin(h), np.cos(h)], -1)
HEEL, TOE = 53., 51.
CAM = float(opt('--az', 78)); RIGHT = np.array([math.cos(math.radians(CAM)), math.sin(math.radians(CAM)), 0.])          # the camera stands this far round towards the nose, degrees from the -Y side; and picture right
HEAD_YAW = [float(x) for x in opt('--yaw', '27,40').split(',')]          # deep heel-side, deep toe-side. The board already points 46 and 32 degrees away from the camera there: more hides the face behind the helmet
def edge(t): r = turn(t); return np.where(r < 0, HEEL, TOE) * r
def press(t): return np.clip((np.abs(turn(t)) - .22) / .78, 0, 1) ** 1.2
def board(t):
    """rider space -> world: tipped about the edge that cuts, and that edge stays on the path"""
    r = float(turn(t)); a = float(edge(t)); R = rotm(Z, float(heading(t))) @ rotm(Y, -2. * max(-r, 0)) @ rotm(X, a) @ rotm(Z, -sb.YAW)
    low = (v1.BASE @ R.T)[:, 2]; k = 60.; z = np.log(np.exp(-k * low).mean()) / k + .02; p = dev(t) + left(t) * sb.HALF * math.cos(math.radians(a)) * math.tanh(2.5 * r); return m4(R, [*p, z - .07 * r * r])

# ------------------------------------------------------------------ pose, in rider space: whatever is upright on the board leans with the board
def mix(t, heel, up, toe):
    r = float(turn(t)); h, k = max(-r, 0) ** 1.15, max(r, 0) ** 1.15; return np.array(heel, float) * h + np.array(up, float) * (1 - h - k) + np.array(toe, float) * k
def pose(f):
    t = f / N; P = sb.RIG.pose.bones; T = bee_rig.turn; W = board(t); log = {}; v = lambda a: np.array(a, float)
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update()
    #                              heel               tall             toe
    hips = mix(t - .008, [-.08, .40, .42], [0, .18, .87], [-.04, .00, .77]); M = P['hips'].matrix.copy(); M.translation += Vector(hips); P['hips'].matrix = M; bpy.context.view_layer.update()
    # he looks down the path: hips, chest and head each turn a share of the way to the nose of the board, about their own upright axis, and only then fold
    h = float(heading(t)); up = 57 + .3 * (h - MEAN) - h; yaw = float(mix(t + .01, HEAD_YAW[0], up, HEAD_YAW[1]))          # face against the cross axis of the board
    fold, twist = mix(t - .012, [15, .28], [1, .15], [0, .20]); T('hips', Z, sb.YAW + twist * yaw); T('hips', X, fold)
    fold, side_, twist = mix(t - .012, [15, -3, .62], [1, 0, .30], [-9, 5, .50]); T('chest', sb.bone_m('chest')[:3, 2], twist * yaw); T('chest', X, fold); T('chest', Y, side_)
    # head: it leans with the body, but about its own line of sight, so the chin stays level to the snow
    pitch, tilt, neck = mix(t - .015, [3, 30, .09], [0, 0, .07], [-3, -28, .20]); q = sb.bone_m('chest')[:3, :3]
    H = W[:3, :3].T @ rotm(Z, h + yaw) @ rotm(Y, tilt * math.sin(math.radians(yaw))) @ rotm(X, pitch); ba.set_world(P['head'], H, v(P['head'].head) + q[:, 2] * neck)
    f_ = lambda M: math.degrees(math.atan2(-M[0, 1], M[1, 1])) - sb.YAW; log['yaw'] = (round(yaw), round(f_(q)), round(f_(sb.bone_m('hips')[:3, :3])), round(math.degrees(Matrix(q.T @ H).to_quaternion().angle)), round(h + yaw)); w1, w2 = (float(turn(t - a) - turn(t - a - .05)) for a in (.03, .06))
    for sd, s in (('L', 1), ('R', -1)):
        T('antenna1.' + sd, H @ v(X), 9 * w1); T('antenna2.' + sd, H @ v(X), 16 * w2); T('antenna2.' + sd, H @ v(Y), -6); beat = math.sin(2 * math.pi * 24 * t + .3 * s); back = float(mix(t - .03, -45, 10, 22)); fold_ = float(mix(t - .03, 1, 0, 0))
        T('WingUp.' + sd, q @ v(X), -back); T('WingUp.' + sd, q @ v(Z), s * (5 + 4 * beat)); T('WingUp.' + sd, q @ v(Y), s * (20 - 14 * fold_ + 3 * beat)); T('WingLo.' + sd, q @ v(X), 75 * fold_); T('WingLo.' + sd, q @ v(Z), s * (4 + 3 * beat)); T('WingLo.' + sd, q @ v(Y), s * (7 - 20 * fold_))
        for n, k in (('WingUp.', (1, 1.34, 1.35)), ('WingLo.', (1, 1.55, 1.45))): M = P[n + sd].matrix.copy(); M.translation = Vector(sb.posed('chest', v(sb.ROOT[n]) * [s, 1, 1])); P[n + sd].matrix = M; P[n + sd].scale = k
    log['leg'] = [float(sb.leg_ik(sd, F)) for sd, F in sb.feet().items()]
    # quiet arms: a small range, slow, both the same way
    ARM = {'R': (([-.90, -.10, -.52], [-.76, -.22, -.62], [-.95, -.05, -.22]), ([-.95, .10, -.40], [-.7, -.25, -.65], [-1, 0, -.15])),
           'L': (([.95, -.30, -.18], [.76, -.10, -.62], [.95, -.22, -.25]), ([1, -.20, -.05], [.7, -.15, -.65], [1, -.2, -.15]))}
    L = np.linalg.norm(bb.EL - bb.SH) + np.linalg.norm(bb.WR - bb.EL); log['arm'] = []; log['hand'] = []
    for sd, s in (('L', 1), ('R', -1)):
        d, h = nrm(mix(t - .025, *ARM[sd][0])), nrm(mix(t - .03, *ARM[sd][1])); sh = v(P['upperarm.' + sd].head); wr = sh + d * L * .92; Q = ba.swing((s, 0, 0), h) @ rotm(X, -30)
        g = ba.arm_ik(sd, Q, wr - Q @ (bb.WR * [s, 1, 1]), (.25, .45, -.5)); log['arm'].append(g['reach']); log['hand'].append(ap(W, sb.posed('hand.' + sd, (bb.WR + [.55, 0, -.10]) * [s, 1, 1])))
    return log

# ------------------------------------------------------------------ snow
def build_snow(hands):
    rb.N = N; r = np.random.default_rng(3); G = 9.
    for m in ('Snowboard snow',): q = bpy.data.materials[m].node_tree.nodes['Principled BSDF'].inputs; q['Emission Strength'].default_value = .36; q['Subsurface Weight'].default_value = 0.
    big, small, _ = rb.clumps(); g = rb.snow_nodes()
    def fly(P, V, t, name, sh, size, lim=(3.9, 5.6)):
        T = np.minimum(2 * V[:, 2] / G + .05, (P @ RIGHT + r.uniform(*lim, len(P))) / np.maximum(-V @ RIGHT, .5)).clip(.1)[:, None]; rb.stream(name, g, sh, r, P, V * T, np.array([0, 0, -G / 2]) * T * T, t * N, T[:, 0] / SEC * N, size, .08, .62)
    def spray(name, n, tail, sh, a, b, e):
        t = r.random(n * 8); t = t[r.random(n * 8) < press(t)][:n]; n = len(t); w = turn(t); p = press(t); s = r.uniform(-2.5, -1.3, n) if tail else -2.4 + 3.7 * r.beta(1., 1.7, n); P = np.empty((n, 3)); toe = w > 0
        for i in range(n): P[i] = ap(board(t[i]), sb.board_pt(s[i], sb.HALF * (-1 if toe[i] else 1), -sb.THICK - sb.lift(s[i])))
        # thrown to the outside of the turn, off the base; toe-side that is behind the board, apart from a low spill along the near edge
        P[:, 2] = .02; out = np.where(toe, 1., -1.); low = toe & (r.random(n) < (0. if tail else .45)); L_ = left(t); off = out * r.uniform(.02, .16, n) + np.where(toe, np.where(low, -.2, .85), 0.); up = (r.uniform(.8, 5., n) if tail else r.uniform(.3, 2.2, n)) * (.3 + .7 * p) * np.where(low, .4, np.where(toe, 1.25, 1.)) + np.where(toe & ~low, 1.1 * p, 0); side = np.where(low, -.3 * r.random(n), out * r.uniform(.2, 1.7, n) * (.4 + .6 * p))
        P[:, :2] += L_ * off[:, None]; fly(P, np.c_[DRIFT * r.uniform(.45, .9, n)[:, None] + L_ * side[:, None], up], t, name, sh, a + b * r.random(n) ** e)
    for q in (('Snow burst', 7000, True, big, .040, .130, 2.), ('Snow edge', 5500, False, big, .028, .085, 2.2), ('Snow burst fine', 13000, True, small, .010, .022, 1.5), ('Snow edge fine', 9000, False, small, .009, .018, 1.5)): spray(*q)
    for i, sd in enumerate('LR'):       # what a low hand drags up
        t = r.random(9000); H = hands[(t * N).astype(int) % N, i]; k = H[:, 2] < .40; t, H = t[k][:1400], H[k][:1400]; n = len(t)
        if n > 20: fly(H * [1, 1, 0] + np.c_[r.normal(0, .08, (n, 2)), 0 * t + .02], np.c_[DRIFT * r.uniform(.4, .9, n)[:, None] + r.normal(0, .35, (n, 2)), r.uniform(.6, 2.8, n)], t, 'Snow hand ' + sd, big, .020 + .065 * r.random(n) ** 2)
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
    t0 = time.time(); out = os.path.abspath(opt('--out', os.path.join(HERE, 'rough2.blend'))); assert os.path.basename(out) not in ('snowboard.blend', 'carve.blend', 'ride.blend', 'rough.blend')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(v1.SNOW, 'snowboard.blend')); D = bpy.data; sc = bpy.context.scene
    sb.RIG, sb.RIDER, sb.PROPS, sb.BEE = D.objects['BeeRig'], D.objects['Rider'], D.collections['Snowboard'], D.collections['Bee']; ba.RIG, ba.PROPS, ba.BEE = sb.RIG, sb.PROPS, sb.BEE
    el = bb.SH + (bb.EL - bb.SH) * sb.ARM; bb.EL, bb.WR = el, el + (bb.WR - bb.EL) * sb.ARM; bb.MATS.update({m.name.split(' ', 1)[1]: m for m in D.materials if m.name.startswith(('Bee ', 'Snowboard '))})
    for o in [o for o in D.objects if o.name.startswith('Snow') or o.name == 'Deck crumbs']: D.objects.remove(o)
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
    for f in (0, 20, 40, 44, 60, 80, 96, 101, 110): print('frame %d: head yaw %d, chest %d, hips %d from the cross axis; head against chest %d; face %d from the camera' % ((f,) + logs[f]['yaw']))
    for m in skins: m.show_viewport = True
    print('keyed; leg reach %.2f to %.2f; arm %.2f; largest bone turn in a frame' % (min(min(l['leg']) for l in logs), max(max(l['leg']) for l in logs), max(max(l['arm']) for l in logs)), worst, '| path x +-%.2f y +-%.2f, heading %.0f to %.0f' % (*_d.max(0), _h.min(), _h.max()), flush=True)
    o = D.objects['Board'].data; k = np.empty(len(o.polygons), np.int32); o.polygons.foreach_get('material_index', k); k[len(k) // 25 * 21:] = len(o.materials); o.materials.append(ba.mat('Rough base', '2B2A30', .38, .5)); o.polygons.foreach_set('material_index', k)      # dark base, as in the storyboard
    build_ground(sc)
    if '--no-snow' not in A: build_snow(np.array([l['hand'] for l in logs[:N]]))
    c = sc.camera; c.data.lens = float(opt('--lens', 61)); c.data.shift_x = c.data.shift_y = 0; e = math.radians(float(opt('--el', 25))); at = RIGHT * float(opt('--cx', 0)) + [0, 0, float(opt('--cz', 2.1))]; TZ = rotm(Z, CAM); ba.aim(c, at + TZ @ (17.5 * np.array([0, -math.cos(e), math.sin(e)])), at)       # stands still
    for o in D.objects:       # lights and backdrop go round with the camera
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
