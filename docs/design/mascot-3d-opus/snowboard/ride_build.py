"""Builds ride.blend: the accepted snowboard still, animated as a seamless loop. Reads snowboard.blend and never writes it.

blender -b --factory-startup --python-exit-code 1 -P ride_build.py -- [--out FILE.blend]

Every channel is a function of t = frame / N with whole cycles, so frame N would equal frame 0. The bee is keyed on every
frame. The snow is geometry nodes: each grain has one birth per loop and a fixed path (P + A a + B a^2, a = share of its life),
so there is no simulation and no seam. Frame NEUTRAL holds the still's own pose, for the still's own check.
"""
import bpy, sys, os, math, time, io, contextlib
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import snowboard_build as sb      # read only: pose(), board shape, mesh helpers
ba, bb, bee_rig = sb.ba, sb.bb, sb.bee_rig; ss, rotm, ap, nrm = sb.ss, sb.rotm, sb.ap, sb.nrm
N, MS, NEUTRAL = 100, 50, -10; DT = MS / 1000
SPEED = 4.2                       # how fast the snow passes, units per second (the board is 5.8 long)
HIPS0, TURN0, WRIST0, HAND0 = sb.HIPS.copy(), sb.HIP_TURN, dict(sb.WRIST), dict(sb.HAND)

# ------------------------------------------------------------------ motion
def wave(t, k, lag=0.): return math.sin(2 * math.pi * k * (t - lag))
def carve(t, lag=0.): return .86 * wave(t, 2, lag) + .22 * wave(t, 1, lag + .1)       # two turns per loop, one a little deeper; + digs the near edge in
def bump(f, a, b, c, d): f = f % N; return float(ss(f, a, b) * (1 - ss(f, c, d)))
def look(f): return bump(f, 14, 31, 54, 73)            # he looks where he is going during the deeper turn, then back at the viewer
def gaze(f): return bump(f, 11, 21, 51, 63)            # the eyes go first
def blink(f): return bump(f, 76.5, 79, 80, 83.5)
def rider(t):
    """the board: rocks nose to tail, tips from edge to edge, swings a little and rises between the turns"""
    roll = sb.ROLL + 2.6 * carve(t, .05) + .22 * wave(t, 13); tip = sb.TIP + 4.2 * carve(t) + .25 * wave(t, 11, .02); yaw = 3.0 * carve(t, .09)
    M = np.eye(4); M[:3, :3] = rotm((0, 0, 1), yaw) @ rotm((0, 1, 0), roll) @ rotm((1, 0, 0), tip); M[:3, 3] = [.05 * carve(t, .10), 0, .045 * wave(t, 2, .30) + .008 * wave(t, 13, .03)]; return M
def rider0(): M = np.eye(4); M[:3, :3] = rotm((0, 1, 0), sb.ROLL) @ rotm((1, 0, 0), sb.TIP); return M
def pose(f, amount=1.):
    """the still's pose() with moving targets, then the parts that follow late. amount 0 is exactly the still"""
    t = f / N; T = bee_rig.turn; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); c = lambda lag=0.: amount * carve(t, lag); w = lambda k, lag=0.: amount * wave(t, k, lag); l = amount * look(f); swing = amount * (look(f + 2) - look(f - 2))
    # knees soak up the turn, hips stay over the board while it rocks under him
    sb.HIPS = HIPS0 + [-.035 * c(.06), .03 * c(.04), -.050 * c(.07) - .018 * w(4, .02)]; sb.HIP_TURN = (TURN0[0] + 1.5 * c(.08), TURN0[1] - 1.5 * c(.07), TURN0[2] + 1.2 * c(.11))
    # arms balance against the turn, one after the other
    sb.WRIST = {'R': np.array(WRIST0['R']) + [0, .05 * c(.16), .13 * c(.13)], 'L': np.array(WRIST0['L']) + [0, -.05 * c(.20), -.12 * c(.18)]}
    sb.HAND = {'R': np.array(HAND0['R']) + [0, 0, .15 * c(.19)], 'L': np.array(HAND0['L']) + [0, 0, -.15 * c(.24)]}
    with contextlib.redirect_stdout(io.StringIO()): sb.pose()
    if not amount: return
    T('chest', Y, -1.4 * c(.10)); T('chest', X, 1.2 * c(.10)); T('chest', Z, 1.5 * l)
    T('head', Y, -1.2 * c(.13)); T('head', X, -1.4 * c(.12) - .5 * l); T('head', Z, 17 * l); b = sb.RIG.pose.bones['head']; b.matrix = Matrix.Translation((0, 0, .02 * l)) @ b.matrix       # lifts the chin clear of the collar
    for sd, s in (('L', 1), ('R', -1)):
        T('antenna1.' + sd, Y, 2.6 * c(.17) - 7 * swing); T('antenna1.' + sd, X, 1.8 * c(.20)); T('antenna2.' + sd, Y, 4.5 * c(.22) - 12 * swing + 1.2 * w(9, .01 * s)); T('antenna2.' + sd, X, 3.2 * c(.25))
        beat = w(20, .004 * s); late = w(20, .012 + .004 * s)       # flutter: four beats a second
        if s > 0: T('WingUp.L', Z, 2 * amount + 6 * l)       # out of the way of the helmet when he looks to the nose
        T('WingUp.' + sd, Z, s * (1.5 * amount + 4.0 * beat)); T('WingUp.' + sd, Y, s * (3.5 * amount + 3.5 * beat + 1.2 * c(.15))); T('WingLo.' + sd, Z, s * (1.5 * amount + 3.0 * late)); T('WingLo.' + sd, Y, s * 3.0 * late)
        b = sb.RIG.pose.bones['WingUp.' + sd]; b.matrix = Matrix.Translation((0, {'L': -.042, 'R': -.010}[sd] * amount, 0)) @ b.matrix       # keeps the root seated in the jacket through the beat
def gaze_keys():
    """shape key 'nose': both irises slide the same way, towards the nose of the board"""
    h = bb.build_head(); me = h.data; bpy.data.objects.remove(h); bpy.data.meshes.remove(me); E0 = bb.build_eye()[0]
    for sd, s in (('L', 1), ('R', -1)):
        E1 = bb.build_eye(shift=(s * 4.2, .8), size=.97)[0]
        for p in E0:
            o = bpy.data.objects[f'Eye.{p}.{sd}']; assert np.abs(bee_rig.co(o) - E0[p][0] * [s, 1, 1]).max() < 1e-4, 'the eye changed in the base'; k = o.shape_key_add(name='nose', from_mix=False); k.data.foreach_set('co', (E1[p][0] * [s, 1, 1]).astype(np.float32).ravel())

# ------------------------------------------------------------------ snow
def clumps():
    """rough lumps of fused grains, radius about 1; not linked to the scene, only instanced"""
    r = np.random.default_rng(4); col, pale = bpy.data.collections.new('Snow clumps'), bpy.data.collections.new('Snow pale clumps'); m = ba.mat('fleck', 'C4D2F2', .8, .1, Emission_Color=ba.srgb('D3DFFA'), Emission_Strength=.62); m.name = 'Snowboard fleck'       # loose flecks must not look like dirt on the white page
    for i in range(7):
        n = 16 + 3 * i; P = nrm(r.normal(size=(n, 3))) * (.62 * r.random(n) ** .5)[:, None] * [1.15, .95, .85]; v, f = sb.balls(P, r.uniform(.20, .48, n), .062, pad=.2, rough=.05, seed=i); o = ba.obj('Snow clump %d' % i, v, f, bb.MATS['snow']); sb.PROPS.objects.unlink(o); col.objects.link(o)
        o = ba.obj('Snow fleck %d' % i, v, f, m); sb.PROPS.objects.unlink(o); pale.objects.link(o)
    v, f = bb.cubesphere(2); o = ba.obj('Snow grain', v, f, bb.MATS['snow']); sb.PROPS.objects.unlink(o); g = bpy.data.collections.new('Snow grains'); g.objects.link(o); return col, g, pale
def snow_nodes():
    g = bpy.data.node_groups.new('Snow stream', 'GeometryNodeTree'); I = g.interface; K = g.links.new; add = lambda n: g.nodes.new(n)
    for n, kind in (('Geometry', 'NodeSocketGeometry'), ('Shapes', 'NodeSocketCollection'), ('Grow', 'NodeSocketFloat'), ('Fade', 'NodeSocketFloat'), ('Stretch', 'NodeSocketFloat')): I.new_socket(n, in_out='INPUT', socket_type=kind)
    I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); i, o = add('NodeGroupInput'), add('NodeGroupOutput')
    def at(name, kind='FLOAT'): q = add('GeometryNodeInputNamedAttribute'); q.data_type = kind; q.inputs['Name'].default_value = name; return q.outputs['Attribute']
    def put(s, v): K(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v)
    def M(op, *a): q = add('ShaderNodeMath'); q.operation = op; [put(q.inputs[j], v) for j, v in enumerate(a)]; return q.outputs[0]
    def V(op, *a, scale=None):
        q = add('ShaderNodeVectorMath'); q.operation = op; [put(q.inputs[j], v) for j, v in enumerate(a)]
        if scale is not None: put(q.inputs['Scale'], scale)
        return q.outputs[0]
    def S(x, a, b): q = add('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; put(q.inputs['Value'], x); put(q.inputs['From Min'], a); put(q.inputs['From Max'], b); return q.outputs[0]
    a = M('DIVIDE', M('FLOORED_MODULO', M('SUBTRACT', add('GeometryNodeInputSceneTime').outputs['Frame'], at('birth')), float(N)), at('life'))
    A, B = at('A', 'FLOAT_VECTOR'), at('B', 'FLOAT_VECTOR'); path = V('ADD', V('SCALE', A, scale=a), V('SCALE', B, scale=M('MULTIPLY', a, a))); vel = V('ADD', A, V('SCALE', B, scale=M('MULTIPLY', a, 2.)))
    d = add('GeometryNodeDeleteGeometry'); K(i.outputs['Geometry'], d.inputs['Geometry']); K(M('GREATER_THAN', a, .999), d.inputs['Selection']); sp = add('GeometryNodeSetPosition'); K(d.outputs[0], sp.inputs['Geometry']); K(path, sp.inputs['Offset'])
    env = M('MULTIPLY', at('size'), M('MULTIPLY', S(a, 0., i.outputs['Grow']), M('SUBTRACT', 1., S(a, i.outputs['Fade'], 1.)))); c = add('ShaderNodeCombineXYZ'); K(M('MULTIPLY', env, i.outputs['Stretch']), c.inputs[0]); K(env, c.inputs[1]); K(env, c.inputs[2])
    al = add('FunctionNodeAlignRotationToVector'); al.axis = 'X'; K(vel, al.inputs['Vector']); e = add('FunctionNodeEulerToRotation'); K(V('ADD', at('turn', 'FLOAT_VECTOR'), V('SCALE', at('spin', 'FLOAT_VECTOR'), scale=a)), e.inputs[0]); sw = add('GeometryNodeSwitch'); sw.input_type = 'ROTATION'; K(M('GREATER_THAN', i.outputs['Stretch'], 1.01), sw.inputs[0]); K(e.outputs[0], sw.inputs[1]); K(al.outputs[0], sw.inputs[2])
    ci = add('GeometryNodeCollectionInfo'); K(i.outputs['Shapes'], ci.inputs[0]); ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    ip = add('GeometryNodeInstanceOnPoints'); K(sp.outputs[0], ip.inputs['Points']); K(ci.outputs[0], ip.inputs['Instance']); ip.inputs['Pick Instance'].default_value = True; K(at('kind', 'INT'), ip.inputs['Instance Index']); K(sw.outputs[0], ip.inputs['Rotation']); K(c.outputs[0], ip.inputs['Scale']); K(ip.outputs[0], o.inputs[0]); return g
def stream(name, group, shapes, r, P, A, B, birth, life, size, grow, fade, stretch=1.):
    n = len(P); me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in P], [], []); o = bpy.data.objects.new(name, me); sb.PROPS.objects.link(o)
    for k, v, kind, field in (('A', A, 'FLOAT_VECTOR', 'vector'), ('B', B, 'FLOAT_VECTOR', 'vector'), ('turn', r.uniform(0, 6.28, (n, 3)), 'FLOAT_VECTOR', 'vector'), ('spin', r.normal(0, 2.0, (n, 3)), 'FLOAT_VECTOR', 'vector'), ('birth', birth, 'FLOAT', 'value'), ('life', life, 'FLOAT', 'value'), ('size', size, 'FLOAT', 'value')): me.attributes.new(k, kind, 'POINT').data.foreach_set(field, np.asarray(v, np.float32).ravel())
    me.attributes.new('kind', 'INT', 'POINT').data.foreach_set('value', r.integers(0, 7, n).astype(np.int32)); m = o.modifiers.new('Snow stream', 'NODES'); m.node_group = group
    for s in group.interface.items_tree:
        if s.in_out == 'INPUT' and s.name in ('Shapes', 'Grow', 'Fade', 'Stretch'): getattr(m.properties.inputs, s.identifier).value = dict(Shapes=shapes, Grow=grow, Fade=fade, Stretch=stretch)[s.name]
    print('%s: %d grains per loop, about %d at a time' % (name, n, round(float(np.sum(life)) / N))); return o
def press(t): return float(ss(carve(t), -1.05, .85))       # how hard the near edge digs in, 0..1
def build_snow():
    r = np.random.default_rng(21); big, small, pale = clumps(); g = snow_nodes(); W0 = rider0(); fwd = W0[:3, :3] @ sb.U; back = -fwd; near, up = np.array([0, -1., 0]), np.array([0, 0, 1.]); sec = lambda life: life * DT; u = lambda a, b, n: r.uniform(a, b, n)[:, None]
    W = np.stack([rider(f / N) for f in range(N)]); pr = np.array([press(f / N) for f in range(N)])
    def edge(b, s, t): i = b.astype(int) % N; p = sb.board_pt(s, t, -sb.THICK); return np.einsum('nij,nj->ni', W[i][:, :3, :3], p) + W[i][:, :3, 3]        # the board's edge where it is when the grain is born
    def births(n, lo=.12): b = r.uniform(0, N, n * 6); return b[r.random(n * 6) < lo + (1 - lo) * pr[b.astype(int) % N]][:n]                 # more in the turn
    flat = lambda s, t, z: ap(W0, sb.board_pt(s, t, z - sb.lift(s)))       # beside the flat of the board: the snow does not follow the curl of nose and tail
    # the snow surface beside the board: passes at full speed, thicker towards the tail where it has been ploughed up
    n = 4400; s0 = r.uniform(2.0, 2.9, n); s1 = r.uniform(-3.2, -2.5, n); fall = r.random(n) ** 1.2; P = flat(s0, -sb.HALF, -sb.THICK - .02) + near * u(.07, .36, n) + up * (.07 - .20 * fall)[:, None]
    stream('Snow surface', g, big, r, P, back * (s0 - s1)[:, None] + near * u(0, .10, n), -up * (.05 + .56 * fall)[:, None], r.uniform(0, N, n), (s0 - s1) / SPEED / DT, .034 + .066 * r.random(n) ** 2, .24, .80)
    # loose flecks on the slope further out, on both sides: the whole ground moves
    n = 1500; s0 = r.uniform(2.6, 3.5, n); s1 = r.uniform(-3.2, -2.4, n); P = flat(s0, 0, -sb.THICK - .05) + near * np.where(r.random(n) < .72, r.uniform(.75, 1.5, n), r.uniform(-1.3, -.8, n))[:, None] - up * u(.05, .20, n)
    stream('Snow flecks', g, pale, r, P, back * (s0 - s1)[:, None], 0 * P, r.uniform(0, N, n), (s0 - s1) / SPEED / DT, .012 + .026 * r.random(n) ** 2, .28, .70)
    def spray(n, lo):
        """thrown off the working edge: outwards and up, left behind by the board, falls back"""
        b = births(n); n = len(b); s = -2.55 + 4.6 * r.beta(1.0, 1.35, n); k = 1 - .65 * ss(s, -2.2, 2.0); p = pr[b.astype(int) % N]; life = r.uniform(11, 23, n); T = sec(life)[:, None]; e = (k * (.45 + .55 * p))[:, None]; reach = np.minimum(SPEED * r.uniform(.30, .85, n) * T[:, 0], s + 3.25)[:, None]
        rise = u(.2, 2.3, n) * T * e * (.45 + .55 * ss(-s, -.2, 2.0))[:, None]; fall = np.minimum(2.6 * T ** 2, rise + r.uniform(.25, .75, n)[:, None])       # gone before it drops out of the picture
        return edge(b, s, -sb.HALF) + near * .05 - up * .04, back * reach + near * u(.35, 1.6, n) * T * e + up * rise, -up * fall, b, life
    def plume(n):
        """rooster tail behind the tail: slows down and hangs before it is gone, inside the picture"""
        b = births(n); n = len(b); p = pr[b.astype(int) % N]; life = r.uniform(16, 32, n); d = u(.30, .90, n) * (.65 + .35 * p[:, None]); h = (r.random(n) ** 1.3 * (.55 + 1.15 * p))[:, None]; H = d * back * [1, 1, .5] + r.normal(0, .16, (n, 3)) * [.5, 1.5, 0]
        return edge(b, r.uniform(-3.04, -2.96, n), r.uniform(-.75, .15, n)) + r.normal(0, .03, (n, 3)) - up * u(0, .52, n), 2 * H + up * 2.6 * h, -H - up * (2.3 * h + .30), b, life
    Q = spray(9500, .1); n = len(Q[0]); stream('Snow spray', g, big, r, *Q, .013 + .055 * r.random(n) ** 3.2, .16, .50)
    Q = plume(7500); n = len(Q[0]); stream('Snow plume', g, big, r, *Q, .014 + .062 * r.random(n) ** 3.0, .16, .45)
    Q = [np.concatenate(q) for q in zip(spray(30000, .1), plume(34000))]; n = len(Q[0]); stream('Snow dust', g, small, r, *Q, .0035 + .0075 * r.random(n) ** 2, .10, .50, 2.4)

# ------------------------------------------------------------------ build
def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(HERE, 'ride.blend'); assert os.path.basename(out) != 'snowboard.blend'; t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'snowboard.blend')); D = bpy.data; sc = bpy.context.scene
    sb.RIG, sb.RIDER, sb.PROPS, sb.BEE = D.objects['BeeRig'], D.objects['Rider'], D.collections['Snowboard'], D.collections['Bee']; ba.RIG, ba.PROPS, ba.BEE = sb.RIG, sb.PROPS, sb.BEE
    el = bb.SH + (bb.EL - bb.SH) * sb.ARM; bb.EL, bb.WR = el, el + (bb.WR - bb.EL) * sb.ARM; assert np.abs(np.array(sb.RIG.data.bones['hand.L'].head_local) - bb.WR).max() < 1e-4, 'the arms changed in the still'
    bb.MATS.update({m.name.split(' ', 1)[1]: m for m in D.materials if m.name.startswith(('Bee ', 'Snowboard '))})
    for o in [o for o in D.objects if o.name.startswith('Snow')]: me = o.data; D.objects.remove(o); D.meshes.remove(me)       # the still's fixed spray
    gaze_keys(); skins = [m for o in sb.BEE.objects if o.type == 'MESH' for m in o.modifiers if m.show_viewport]; prev = {}
    for m in skins: m.show_viewport = False
    sb.RIDER.rotation_mode = 'QUATERNION'
    def key(o, r, f): r = r.copy(); r = r if o.name not in prev or r.dot(prev[o.name]) > 0 else -r; prev[o.name] = r; o.rotation_quaternion = r; [o.keyframe_insert(c, frame=f) for c in ('rotation_quaternion', 'location', 'scale')]
    for f in [NEUTRAL] + list(range(N + 1)):       # frame N repeats frame 0, so the timeline also closes inside Blender
        rest = f == NEUTRAL; pose(f % N if not rest else 0, 0. if rest else 1.); l, r, _ = Matrix(rider0() if rest else rider(f % N / N)).decompose(); sb.RIDER.location = l; key(sb.RIDER, r, f)
        for b in sb.RIG.pose.bones: key(b, b.rotation_quaternion, f)
        for o in D.objects:
            if o.name.startswith('Eye.') and o.data.shape_keys:
                bl, g = (0., 0.) if rest else (blink(f), gaze(f)); K = o.data.shape_keys.key_blocks
                for n, v in (('blink', bl), ('nose', (1 - bl) * g)): K[n].value = v; K[n].keyframe_insert('value', frame=f)
    for m in skins: m.show_viewport = True
    print('keyed %.1fs' % (time.time() - t0)); build_snow()
    c = sc.camera; c.data.lens = 65; ba.aim(c, (-.16, -15.2, 6.1), (-.16, 0, 2.42))       # a little wider than the still: room for the movement and the spray
    sc.frame_start, sc.frame_end = 0, N - 1; sc.render.fps = round(1000 / MS); sc.render.resolution_x = sc.render.resolution_y = 960; sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=False); print('built %.1fs -> %s' % (time.time() - t0, out))
if __name__ == '__main__': main()
