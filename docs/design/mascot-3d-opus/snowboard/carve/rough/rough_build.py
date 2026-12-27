"""ROUGH animatic: the snowboard bee swings from a heel-side carve to a toe-side carve and back, as a seamless loop.

blender -b --factory-startup --python-exit-code 1 -P rough_build.py -- [--out FILE.blend] [--frames DIR] [--size 560] [--step 1] [--no-snow] [--check]
blender -b --factory-startup -P rough_build.py -- --frames DIR --mp4 FILE.mp4      (only packs the frames, three loops)

Reads ../../snowboard.blend and never writes it. Everything follows one signed number, turn(t): -1 heel-side, 0 flat, +1 toe-side.
World: +X picture right and the way he rides, -Y towards the camera, z = 0 the snow. The snow slides to -X under him.
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); SNOW = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, SNOW)
import snowboard_build as sb, ride_build as rb          # read only: board, legs, arms, snow stream nodes
ba, bb, bee_rig = sb.ba, sb.bb, sb.bee_rig; ss, rotm, ap, nrm, m4 = sb.ss, sb.rotm, sb.ap, sb.nrm, sb.m4
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda n, d: A[A.index(n) + 1] if n in A else d
N, MS = 100, 50; SEC = N * MS / 1000; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

# ------------------------------------------------------------------ the one curve, and the track that belongs to it
HEEL, TOE = 50., 47.                 # board against the snow at the deepest point, degrees
LEAN_H, LEAN_T = 37., 30.            # lean of the whole body into the turn
SPEED = 6.5; LAP = SPEED * SEC       # snow units per second, and per loop
SWAY = 1.25                          # how far the board swings out to each side under the body
def turn(t): c = np.cos(2 * np.pi * np.asarray(t, float)) + .16; s = np.tanh(1.55 * c); return np.where(s > 0, -s / math.tanh(1.55 * 1.16), s / math.tanh(1.55 * .84) * -1)      # heel longest, never quite frozen
_n = 2000; _r = -turn(np.arange(_n) / _n); _k = np.fft.rfftfreq(_n, 1 / _n); _c = np.fft.rfft(_r); _c[0] = 0; _c[1:] /= -(2 * np.pi * _k[1:]) ** 2; _y = np.fft.irfft(_c, _n); _y -= (_y.max() + _y.min()) / 2; _y *= SWAY / _y.max()     # sideways path: its curvature is the turn
def side(t): return np.interp(np.asarray(t) % 1, np.arange(_n + 1) / _n, np.r_[_y, _y[0]])
def heading(t): return np.degrees(np.arctan((side(np.asarray(t) + .002) - side(np.asarray(t) - .002)) / (.004 * LAP)))
def edge(t): r = turn(t); return np.where(r < 0, HEEL, TOE) * r          # + puts the near (toe) edge in
def lean(t): r = turn(t); return np.where(r < 0, LEAN_H, LEAN_T) * r
def press(t): return np.clip((np.abs(turn(t)) - .25) / .75, 0, 1) ** 1.3
_s, _t = np.meshgrid(np.linspace(-2.9, 2.9, 41), [-sb.HALF, 0, sb.HALF]); BASE = sb.board_pt(_s.ravel(), _t.ravel(), -sb.THICK)
def board(t):
    """rider space -> world. The last turn lines the board up with X; it was built 5 degrees off"""
    r = float(turn(t)); R = rotm(Z, float(heading(t))) @ rotm(Y, -3.5 * max(-r, 0) - 1.0 * max(r, 0)) @ rotm(X, float(edge(t))) @ rotm(Z, -sb.YAW)
    low = (BASE @ R.T)[:, 2]; k = 60.; z = np.log(np.exp(-k * low).mean()) / k + .02; return m4(R, [0, float(side(t)), z - .06 * abs(r) ** 2 + .010 * abs(r) * math.sin(2 * math.pi * 17 * t)])

# ------------------------------------------------------------------ pose: three key poses, mixed by the turn. Every part reads the turn a little later than the board
def mix(t, heel, up, toe):
    r = float(turn(t)); h, k = float(ss(-r, 0, 1)), float(ss(r, 0, 1)); return np.array(heel, float) * h + np.array(up, float) * (1 - h - k) + np.array(toe, float) * k
def pose(f):
    t = f / N; RIG = sb.RIG; P = RIG.pose.bones; T = bee_rig.turn; W = board(t); R = W[:3, :3]; I = R.T; log = {}
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); at = lambda p: ap(W, np.asarray(p, float))
    #                                              heel              up                toe
    hips = mix(t - .012, [-.25, .42, .29], [0, .20, .76], [-.10, .06, .62]) + [0, 0, .022 * math.sin(2 * math.pi * 4 * t)]          # from the base pose, in rider space
    fold, side_, twist = mix(t - .02, [20, 0, 0], [3, 0, 0], [0, 0, 6]); M = P['hips'].matrix.copy(); M.translation += Vector(hips); P['hips'].matrix = M; bpy.context.view_layer.update()
    T('hips', X, fold); T('hips', Z, sb.YAW + twist)
    fold, side_, twist = mix(t - .03, [8, -29, 4], [0, 0, 4], [-5, 25, -4]); T('chest', X, fold); T('chest', Y, side_); T('chest', Z, twist)        # shoulders drop towards the hand that goes down
    # head: set in the picture, half levelled; it looks into the next turn early
    tilt, pitch = mix(t - .035, [-9, -4], [0, -2], [9, 10]); look = float(mix(t + .06, 30, 20, 12)); H = rotm(Y, tilt) @ rotm(X, pitch) @ rotm(Z, look)
    q = sb.bone_m('chest')[:3, :3]; ba.set_world(P['head'], I @ H, np.array(P['head'].head) + q[:, 2] * .07)
    v = float(turn(t - .05) - turn(t - .10)); u = float(turn(t - .09) - turn(t - .14))
    for sd, s in (('L', 1), ('R', -1)):
        D = I @ H; T('antenna1.' + sd, D @ np.array(X), 14 * v); T('antenna2.' + sd, D @ np.array(X), 26 * u); T('antenna2.' + sd, D @ np.array(Y), -9)
        q = sb.bone_m('chest')[:3, :3]; beat = math.sin(2 * math.pi * 20 * t + .3 * s); back = float(mix(t - .04, -28, 10, 34))
        T('WingUp.' + sd, q @ np.array(X), -back); T('WingUp.' + sd, q @ np.array(Z), s * (5 + 4 * beat)); T('WingUp.' + sd, q @ np.array(Y), s * (22 + 3 * beat)); T('WingLo.' + sd, q @ np.array(Z), s * (4 + 3 * beat)); T('WingLo.' + sd, q @ np.array(Y), s * 7)
        for n, k in (('WingUp.', (1, 1.34, 1.35)), ('WingLo.', (1, 1.55, 1.45))): M = P[n + sd].matrix.copy(); M.translation = Vector(sb.posed('chest', np.array(sb.ROOT[n]) * [s, 1, 1])); P[n + sd].matrix = M; P[n + sd].scale = k
    log['leg'] = [float(sb.leg_ik(sd, F)) for sd, F in sb.feet().items()]
    # arms: direction from the shoulder and direction of the fingers, both in the picture. They swing over one after the other
    ARM = {'R': dict(lag=.030, d=([-.86, -.10, -1.0], [-1, -.12, .02], [-.95, .25, .55]), h=([-.75, -.10, -.75], [-1, -.12, .10], [-1, .1, .45])),
           'L': dict(lag=.045, d=([1.0, -.20, .20], [1, -.12, .02], [.72, -.42, -.80]), h=([1, -.25, .12], [1, -.12, .10], [.62, -.45, -.75]))}
    L = np.linalg.norm(bb.EL - bb.SH) + np.linalg.norm(bb.WR - bb.EL); log['arm'] = []
    for sd, s in (('L', 1), ('R', -1)):
        a = ARM[sd]; d, h = nrm(mix(t - a['lag'], *a['d'])), nrm(mix(t - a['lag'] - .015, *a['h'])); sh = np.array(P['upperarm.' + sd].head); wr = sh + I @ d * L * .96
        Q = I @ ba.swing((s, 0, 0), h) @ rotm(X, -25); g = ba.arm_ik(sd, Q, wr - Q @ (bb.WR * [s, 1, 1]), (I @ np.array([.1 * s, .45, -.6])) * [s, 1, 1]); log['arm'].append(g['reach']); log.setdefault('twist', []).append(g['twist'])
    log['hand'] = at(sb.posed('hand.R', (bb.WR + [.55, 0, -.10]) * [-1, 1, 1])); return log

# ------------------------------------------------------------------ snow
def edge_pt(t, s, r):
    """the cutting edge in the world, s along the board"""
    out = np.empty((len(t), 3))
    for i, (a, b, c) in enumerate(zip(t, s, r)): out[i] = ap(board(a), sb.board_pt(b, sb.HALF * (-1 if c > 0 else 1), -sb.THICK - sb.lift(b)))
    return out
def build_snow(hand):
    rb.N = N
    for m in ('Snowboard snow', 'Snowboard fleck'):
        b = bpy.data.materials.get(m)
        if b: q = b.node_tree.nodes['Principled BSDF'].inputs; q['Emission Strength'].default_value = .34; q['Subsurface Weight'].default_value = 0.
    r = np.random.default_rng(3); big, small, pale = rb.clumps(); g = rb.snow_nodes(); G = 9.
    def spray(n, tail):
        t = r.random(n * 6); t = t[r.random(n * 6) < .015 + .985 * press(t)][:n]; n = len(t); w = turn(t); p = press(t); s = (r.uniform(-2.6, -1.5, n) if tail else -2.4 + 3.7 * r.beta(1., 1.7, n)); P = edge_pt(t, s, w); P[:, 2] = .02
        out = np.where(w > 0, 1., -1.); up = (r.uniform(.8, 5.6, n) if tail else r.uniform(.3, 2.3, n) * (1 + 1.1 * (w > 0))) * (.35 + .65 * p); vy = out * r.uniform(.2, 1.7, n) * np.where(w > 0, 1.25, .7) * (.4 + .6 * p); vx = -SPEED * r.uniform(.42, .85, n)
        P[:, 1] += out * r.uniform(.02, .16, n); toe = w > 0; low = toe & (r.random(n) < (0. if tail else .45))
        # toe-side the board stands between the camera and its snow: it comes up behind the board, and only a low spill runs along the near edge
        P[toe & ~low, 1] += .95; up = np.where(toe & ~low, up * 1.25 + 1.2 * p, up * 1.2); P[low, 1] -= .16; vy = np.where(low, -.35 * r.random(n), vy); up = np.where(low, up * .35, up); T = np.minimum(2 * up / G + .05, (P[:, 0] + r.uniform(3.2, 4.8, n)) / -vx); T = np.clip(T, .1, None)[:, None]
        return P, np.stack([vx, vy, up], -1) * T, np.array([0, 0, -G / 2]) * T * T, t * N, T[:, 0] / SEC * N
    for name, n, tail, sh, a, b, e in (('Snow burst', 7500, True, big, .045, .150, 2.0), ('Snow edge', 5200, False, big, .028, .085, 2.2), ('Snow burst fine', 13000, True, small, .010, .022, 1.5), ('Snow edge fine', 9000, False, small, .009, .018, 1.5)):
        Q = spray(n, tail); rb.stream(name, g, sh, r, *Q, a + b * r.random(len(Q[0])) ** e, .08, .62)
    # what the back hand drags up while it is down
    n = 1500; t = r.random(n * 6); H = hand[(t * N).astype(int) % N]; k = H[:, 2] < .45; t, H = t[k][:n], H[k][:n]; n = len(t); H = H * [1, 1, 0] + np.c_[r.normal(0, .08, (n, 2)), 0 * t + .02]; V = np.c_[-SPEED * r.uniform(.3, .8, n), r.normal(-.2, .5, n), r.uniform(.6, 3.2, n)]; T = np.minimum(2 * V[:, 2] / G, (H[:, 0] + r.uniform(3.2, 4.8, n)) / -V[:, 0]).clip(.1)[:, None]
    rb.stream('Snow hand', g, big, r, H, V * T, np.array([0, 0, -G / 2]) * T * T, t * N, T[:, 0] / SEC * N, .022 + .07 * r.random(n) ** 2, .10, .60)
def ground_mats():
    def m(name, col, em): q = ba.mat(name, col, .8, .1, Emission_Color=ba.srgb(col), Emission_Strength=em); q.name = 'Rough ' + name; return q
    def fade(q, build): nt = q.node_tree; M, mix_ = ba.nodes(nt); p = nt.nodes.new('ShaderNodeSeparateXYZ'); g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs['Position'], p.inputs[0]); nt.links.new(build(M, p.outputs[0], p.outputs[1]), nt.nodes['Principled BSDF'].inputs['Alpha'])
    clamp = lambda M, v: M('MINIMUM', M('MAXIMUM', v, 0.), 1.)
    far = lambda M, x, y: clamp(M, M('MULTIPLY', M('SUBTRACT', 1., M('SQRT', M('ADD', M('POWER', M('DIVIDE', M('ABSOLUTE', x), 5.2), 2.), M('POWER', M('DIVIDE', M('ABSOLUTE', M('SUBTRACT', y, .5)), 6.5), 2.)))), 2.2))
    a, b, c = m('snow', 'E9EFFB', .12), m('track', '93AEE0', .10), m('lumps', 'C3D2F3', .12); fade(a, far); fade(c, far)
    fade(b, lambda M, x, y: M('MULTIPLY', far(M, x, y), clamp(M, M('MULTIPLY', M('SUBTRACT', 1.35, x), 2.))))       # the track ends under the board
    return a, b, c
def build_ground():
    """a still sheet of snow; the track and the lumps lie on an empty that slides one lap per loop"""
    a, b, c = ground_mats(); ba.obj('Ground', [(-9, -9, 0), (9, -9, 0), (9, 11, 0), (-9, 11, 0)], [(0, 1, 2, 3)], a); mover = bpy.data.objects.new('Ground slide', None); sb.PROPS.objects.link(mover)
    t = np.linspace(-.5, 1.4, 1500); e = np.radians(edge(t)); r = turn(t); h = np.radians(heading(t)); n = np.stack([-np.sin(h), np.cos(h)], -1); C = np.stack([t * LAP, side(t)], -1); flat = np.exp(-(r / .22) ** 2); o = np.where(r > 0, -1, 1) * sb.HALF * np.cos(e)
    o0, o1 = o + .07 * np.sign(o), o - np.sign(o) * (.10 + (2 * sb.HALF * .97 - .10) * flat); lo, hi = np.minimum(o0, o1), np.maximum(o0, o1)
    V = np.stack([np.c_[C + n * lo[:, None], 0 * t + .006], np.c_[C + n * hi[:, None], 0 * t + .006]], 1).reshape(-1, 3); q = ba.obj('Ground track', V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(t) - 1)], b); q.parent = mover
    g = np.random.default_rng(8); sp, fs = bb.cubesphere(3); parts = []
    for i in range(520):
        x, y = g.uniform(0, LAP), g.uniform(-4.5, 7); q = g.uniform(.025, .10) * np.array([1.5, 1, .45])
        if abs(y - side(x / LAP)) < 1.1: continue
        parts += [(np.array([x + k * LAP, y, 0]) + sp * q, fs) for k in (-1, 0, 1) if -9 < x + k * LAP < LAP + 9]
    q = ba.obj('Ground lumps', *bb.join(parts), c); q.parent = mover
    for f in (0, N): mover.location.x = -LAP * f / N; mover.keyframe_insert('location', index=0, frame=f)
    ac = mover.animation_data.action
    for fc in ac.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

# ------------------------------------------------------------------ camera, render, checks
def camera(sc):
    """low and fixed in size; it only rolls and shifts a little with the turn"""
    c = sc.camera; c.data.lens = float(opt('--lens', 62)); c.data.shift_x = c.data.shift_y = 0; c.rotation_mode = 'QUATERNION'; e = math.radians(10.5); at = np.array([-.30, 0, 2.42]); prev = None
    for f in range(N + 1):
        r = float(turn((f % N) / N - .03)); a = at + [0, 0, .10 * r]; ba.aim(c, a + 15.2 * np.array([0, -math.cos(e), math.sin(e)]), a); c.rotation_mode = 'QUATERNION'
        q = (Vector(a) - c.location).to_track_quat('-Z', 'Y') @ Matrix.Rotation(math.radians(-5.5 * max(-r, 0) + 1.5 * max(r, 0)), 3, 'Z').to_quaternion(); prev = q if prev is None or q.dot(prev) > 0 else -q; q = prev
        c.rotation_quaternion = q; c.keyframe_insert('rotation_quaternion', frame=f); c.keyframe_insert('location', frame=f)
def ev(n):
    e = bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); F = [tuple(p.vertices) for p in me.polygons]; M = np.array(e.matrix_world); e.to_mesh_clear(); return ap(M, V.reshape(-1, 3)), F
def check(sc):
    feet0 = {sd: np.array(F) for sd, F in sb.feet().items()}; P = sb.RIG.pose.bones; print('  f  turn  edge | toe edge z, heel edge z | hand R z, L z | seat z, helmet z | lean of mass from edge (body lean) | boot drift | overlaps')
    for f in range(0, N, 5):
        sc.frame_set(f); t = f / N; W = np.array(sb.RIDER.matrix_world); mid = lambda s: ap(W, sb.board_pt(np.linspace(-1.7, 1.7, 9), sb.HALF * s, -sb.THICK))[:, 2].min(); o = {n: ev(n) for n in ('Mitt.R', 'Mitt.L', 'Trousers', 'Helmet', 'Jacket', 'Board', 'Boot.L', 'Boot.R')}; low = lambda n: o[n][0][:, 2].min()
        m = .30 * ap(W, sb.posed('hips', [0, bb.BY, 1.1])) + .30 * ap(W, sb.posed('chest', [0, bb.BY, 1.7])) + .40 * ap(W, sb.posed('head', bb.HC)); r = float(turn(t)); e = ap(W, sb.board_pt(0, sb.HALF * (-1 if r > 0 else 1), -sb.THICK)); d = m - e
        drift = max(np.abs(np.array(P['foot.' + sd].head) - ap(F, [0, 0, sb.ANKLE])).max() for sd, F in feet0.items()); tr = {n: BVHTree.FromPolygons([tuple(map(float, v)) for v in V], F) for n, (V, F) in o.items()}
        hit = {a + '/' + b: len(tr[a].overlap(tr[b])) for a, b in (('Mitt.R', 'Trousers'), ('Mitt.L', 'Trousers'), ('Mitt.R', 'Board'), ('Mitt.L', 'Board'), ('Mitt.R', 'Boot.R'), ('Mitt.L', 'Boot.L'), ('Trousers', 'Board'), ('Jacket', 'Boot.L'), ('Jacket', 'Boot.R'), ('Helmet', 'Trousers'), ('Helmet', 'Jacket'))}
        print('%3d %5.2f %5.0f | %5.2f %5.2f | %5.2f %5.2f | %5.2f %5.2f | %4.0f (%3.0f) | %.4f |' % (f, r, edge(t), mid(-1), mid(1), low('Mitt.R'), low('Mitt.L'), low('Trousers'), low('Helmet'), -math.degrees(math.atan2(d[1], d[2])), lean(t), drift), {k: v for k, v in hit.items() if v}, flush=True)
def mp4(frames, out, loops=3):
    """packs f000.png... with Blender's own encoder"""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; F = ['f%03d.png' % f for f in range(N)]; im = bpy.data.images.load(os.path.join(frames, F[0])); q = sc.render; q.resolution_x, q.resolution_y = im.size; q.resolution_percentage = 100; q.fps = round(1000 / MS); se = sc.sequence_editor_create()
    for k in range(loops):
        st = se.strips.new_image('loop%d' % k, os.path.join(frames, F[0]), 1, 1 + k * N); [st.elements.append(n) for n in F[1:]]; st.frame_final_duration = N
    sc.frame_start, sc.frame_end = 1, loops * N; sc.view_settings.view_transform = 'Standard'; q.image_settings.media_type = 'VIDEO'; q.image_settings.file_format = 'FFMPEG'; q.ffmpeg.format = 'MPEG4'; q.ffmpeg.codec = 'H264'; q.ffmpeg.constant_rate_factor = 'HIGH'; q.use_file_extension = False; q.filepath = out; bpy.ops.render.render(animation=True); print('MP4', out, os.path.getsize(out))
def main():
    if '--mp4' in A: mp4(os.path.abspath(opt('--frames', '')), os.path.abspath(opt('--mp4', ''))); sys.stdout.flush(); os._exit(0)      # only packs frames that exist
    t0 = time.time(); out = os.path.abspath(opt('--out', os.path.join(HERE, 'rough.blend'))); assert os.path.basename(out) not in ('snowboard.blend', 'carve.blend', 'ride.blend')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SNOW, 'snowboard.blend')); D = bpy.data; sc = bpy.context.scene
    sb.RIG, sb.RIDER, sb.PROPS, sb.BEE = D.objects['BeeRig'], D.objects['Rider'], D.collections['Snowboard'], D.collections['Bee']; ba.RIG, ba.PROPS, ba.BEE = sb.RIG, sb.PROPS, sb.BEE
    el = bb.SH + (bb.EL - bb.SH) * sb.ARM; bb.EL, bb.WR = el, el + (bb.WR - bb.EL) * sb.ARM; bb.MATS.update({m.name.split(' ', 1)[1]: m for m in D.materials if m.name.startswith(('Bee ', 'Snowboard '))})
    for o in [o for o in D.objects if o.name.startswith('Snow') or o.name == 'Deck crumbs']: D.objects.remove(o)
    skins = [m for o in sb.BEE.objects if o.type == 'MESH' for m in o.modifiers if m.show_viewport]; prev = {}; rot = {}; worst = (0,)
    for m in skins: m.show_viewport = False
    sb.RIDER.rotation_mode = 'QUATERNION'; logs = []
    def key(o, r, f): r = r.copy(); r = r if o.name not in prev or r.dot(prev[o.name]) > 0 else -r; prev[o.name] = r; o.rotation_quaternion = r; [o.keyframe_insert(c, frame=f) for c in ('rotation_quaternion', 'location', 'scale')]
    for f in range(N + 1):
        logs.append(pose(f % N)); l, r, _ = Matrix(board((f % N) / N)).decompose(); sb.RIDER.location = l; key(sb.RIDER, r, f)
        for b in sb.RIG.pose.bones:
            key(b, b.rotation_quaternion, f); q = b.rotation_quaternion.copy()
            if b.name in rot and not b.name.startswith('Wing'): worst = max(worst, (round(math.degrees(2 * math.acos(min(1, abs(q.dot(rot[b.name]))))), 1), f, b.name))
            rot[b.name] = q
    for m in skins: m.show_viewport = True
    print('keyed %.0fs; leg reach %.2f to %.2f; arm reach up to %.2f; largest turn of a bone in one frame' % (time.time() - t0, min(min(l['leg']) for l in logs), max(max(l['leg']) for l in logs), max(max(l['arm']) for l in logs)), worst, flush=True)
    build_ground(); o = D.objects['Board'].data; k = np.empty(len(o.polygons), np.int32); o.polygons.foreach_get('material_index', k); k[len(k) // 25 * 21:] = len(o.materials); o.materials.append(ba.mat('Rough base', '2B2A30', .38, .5)); o.polygons.foreach_set('material_index', k)      # dark base, as in the storyboard
    if '--no-snow' not in A: build_snow(np.array([l['hand'] for l in logs[:N]]))
    camera(sc); sc.frame_start, sc.frame_end = 0, N - 1; sc.render.fps = round(1000 / MS); size = int(opt('--size', 560)); sc.render.resolution_x = sc.render.resolution_y = size; sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 32
    sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('saved %.0fs' % (time.time() - t0), flush=True)
    if '--check' in A: check(sc)
    if '--frames' in A:
        d = opt('--frames', ''); os.makedirs(d, exist_ok=True); t1 = time.time()
        for f in range(0, N, int(opt('--step', 1))): sc.frame_set(f); sc.render.filepath = os.path.join(d, 'f%03d.png' % f); bpy.ops.render.render(write_still=True)
        print('RENDERED in %.0fs' % (time.time() - t1), flush=True)
    sys.stdout.flush(); os._exit(0)
if __name__ == '__main__': main()
