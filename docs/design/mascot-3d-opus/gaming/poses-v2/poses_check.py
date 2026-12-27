"""Check the saved stills in one Blender process. Based on ../f18-test-v2/f18_check.py.
Use -- --bad to move the grip and a wing in memory before measuring. Expect exit 1.
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
REF = os.path.join(HERE, '..', 'f18-test-v2')
sys.path.insert(0, REF)
import armlook, solve as S, bee_build as bb, bee_rig
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def opt(k, default):
    return argv[argv.index(k)+1] if k in argv else default

def geometry(o):
    return bee_rig.co(o), len(o.data.polygons)


def camera(sc):
    c = sc.camera
    return np.r_[np.array(c.matrix_world).ravel(), c.data.lens, c.data.shift_x,
                 c.data.shift_y, c.data.sensor_width, c.data.sensor_height,
                 sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage,
                 sc.render.pixel_aspect_x, sc.render.pixel_aspect_y]


def palm_frame():
    # The edge, the guard-side grip and the left palm must stay locked together.
    obj = bpy.data.objects
    return np.linalg.inv(np.array(obj['BeeRig'].pose.bones['hand.L'].matrix)) @ np.array(obj['Katana blade'].matrix_world)


def reference():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(REF, 'f18.blend'), load_ui=False)
    sc = bpy.context.scene
    names = [o.name for o in sc.objects if o.type == 'MESH'
             and o.name not in bpy.data.collections['Bee'].objects
             and not o.name.startswith(('Sash tail', 'Haori sleeve'))]
    meshes = {n: geometry(sc.objects[n]) for n in names + ['Arm.L', 'Arm.R']}
    matrices = {n: np.array(sc.objects[n].matrix_world) for n in names if not n.startswith('Katana')}
    bones = {b.name: np.array(b.matrix) for b in sc.objects['BeeRig'].pose.bones}
    sword = np.array(sc.objects['Katana blade'].matrix_world)
    return camera(sc), palm_frame(), meshes, matrices, bones, sword


sleeves = {}


def check(key):
    single = key in ('F00', 'F56')
    hold = 'L' if single else 'LR'
    label = key[:3]
    D = bpy.data
    sc = bpy.context.scene
    RIG = D.objects['BeeRig']
    P = RIG.pose.bones
    BAD = '--bad' in sys.argv
    WINGS = [n + s for n in ('WingUp.', 'WingLo.') for s in 'LR']
    R0 = .052
    FLOOR = -.085
    TOL = dict(gap=.012, press=.04, end=.10, between=.06, length=1e-3, inside=.03, sole=.01, wing=1e-3, blade=10., see=.25)
    ARM = dict(wrist=30., twist=60., elbow=60., thin=.94, fat=1.06, turn=50., crease=20., hem=.08)
    bee = [o.name for o in D.collections['Bee'].objects if o.type == 'MESH' and o.name.split('.')[0] not in ('Haori', 'Haori trim', 'Haori cap', 'Haori cap trim', 'Haori sleeve', 'Haori sleeve trim', 'Sash', 'Sash knot')]
    with D.libraries.load(os.path.join(HERE, '..', '..', 'bee-base.blend')) as (a, b):
        names = [n for n in a.objects if n in bee or n == 'BeeRig']
        missing = [n for n in a.objects if n not in D.objects and not n.startswith(('Camera', 'Key', 'Fill', 'Rim', 'Floor'))]
        b.objects = list(names)
    base = dict(zip(names, b.objects))
    if BAD:
        D.objects['Katana hilt'].location.x += .35
        P['WingUp.L'].location.x += .12
        P['hand.L'].rotation_quaternion.rotate(Matrix.Rotation(1.4, 4, 'X'))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    def posed(n):
        o = D.objects[n].evaluated_get(dg)
        m = o.to_mesh()
        V = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get('co', V)
        N = np.empty_like(V)
        m.vertices.foreach_get('normal', N)
        W = np.array(o.matrix_world)
        f = [tuple(p.vertices) for p in m.polygons]
        o.to_mesh_clear()
        return S.ap(W, V.reshape(-1, 3)), f, N.reshape(-1, 3) @ np.linalg.inv(W[:3, :3])
    G = {n: posed(n) for n in ('Arm.L', 'Arm.R', 'Head', 'Hair', 'Body', 'Glasses.rims', 'Glasses.metal', 'Haori', 'Katana hilt', 'Katana blade', 'Katana guard', 'Shoe.L', 'Shoe.R')}
    T = {n: BVHTree.FromPolygons([tuple(v) for v in V], f) for n, (V, f, _) in G.items()}
    def depth(V, n):
        """how far the deepest of these points lies inside mesh n; negative: smallest gap"""
        r = [T[n].find_nearest(Vector(v)) for v in V]
        return max((q[3] if (Vector(v) - q[0]).dot(q[1]) < 0 else -q[3]) for v, q in zip(V, r))
    M = {b.name: np.array(b.matrix) for b in P}
    rest = {b.name: np.array(b.bone.matrix_local) for b in P}
    C = M['chest'] @ np.linalg.inv(rest['chest'])
    HM = np.array(D.objects['Katana hilt'].matrix_world)
    out = []
    def say(name, ok, note):
        out.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + name + ': ' + note)
    bones = base['BeeRig'].data.bones
    same_bones = set(rest) == set(bones.keys()) and all(
        np.allclose(rest[n], bones[n].matrix_local, atol=1e-6) and
        abs(P[n].bone.length - bones[n].length) < 1e-6 for n in rest)
    say('base rig', same_bones and np.allclose(RIG.matrix_world, np.eye(4), atol=1e-6),
        'compared %d rest bones and rig transform' % len(bones))
    say('still frame', sc.frame_current == sc.frame_start == sc.frame_end == int(label[1:]),
        'frame %d' % sc.frame_current)
    say('camera', np.allclose(camera(sc), ref_cam, atol=1e-5, rtol=0),
        'largest camera or output difference %.6f' % np.max(abs(camera(sc) - ref_cam)))
    if label == 'F18':
        error = max(np.max(abs(ref_bones[n] - M[n])) for n in ref_bones)
        error = max(error, np.max(abs(ref_sword - HM)))
        say('accepted F18 pose', error < 1e-5, 'largest bone or sword matrix difference %.7f' % error)
    say('colour and focus', sc.view_settings.view_transform == 'Standard' and sc.view_settings.look == 'None'
        and sc.camera.data.dof.use_dof and sc.cycles.use_denoising, 'shared studio colour transform and depth of field')
    same = [n for n, (verts, faces) in ref_geo.items() if not (single and n == 'Arm.R')
            and (n not in sc.objects or sc.objects[n].hide_render or not sc.objects[n].visible_camera
                 or not np.array_equal(bee_rig.co(sc.objects[n]), verts)
                 or len(sc.objects[n].data.polygons) != faces)]
    same += [n for n, mat in ref_set.items() if not np.allclose(sc.objects[n].matrix_world, mat)]
    for n in ('Katana blade','Katana guard'):
        if not np.allclose(D.objects[n].matrix_world, HM, atol=1e-5):
            same.append(n)
    say('set, sword and closed fists match F18', not same, 'different %s' % (same or 'none'))
    say('left palm locks to sword', np.allclose(palm_frame(), ref_edge, atol=2e-4),
        'maximum matrix difference %.6f' % np.max(abs(palm_frame()-ref_edge)))
    hidden = [o.name for o in D.collections['Bee'].objects if o.type == 'MESH'
              and (o.hide_render or not o.visible_camera or o.name not in sc.objects)]
    say('complete visible bee', not hidden and all(n in D.collections['Bee'].objects for n in base),
        'hidden %s' % hidden)
    # Grip bands are selected in rest coordinates. Measure on the posed mesh.
    hy = S.ap(np.linalg.inv(HM), G['Katana hilt'][0])[:, 1]
    gy = S.ap(np.linalg.inv(HM), G['Katana guard'][0])
    disc = gy[np.hypot(gy[:, 0], gy[:, 2]) > .15][:, 1].min()
    butt = hy.min()
    fist = {}
    gap, press, thumbs = {}, {}, {}
    for sd in hold:
        X0 = bee_rig.co(D.objects['Arm.' + sd]) * [1 if sd == 'L' else -1, 1, 1]
        V = G['Arm.' + sd][0]
        Q = S.ap(np.linalg.inv(HM), V)
        i = np.hypot(X0[:, 0] - S.BAR[0], X0[:, 2] - S.BAR[2]) < .24       # the fist, chosen on the rest mesh
        fist[sd] = (Q[i][:, 1].min(), Q[i][:, 1].max())
        thumbs[sd] = Q[i & (X0[:, 1] < -.2)][:, 1].mean() - Q[i & (X0[:, 1] > .15)][:, 1].mean()
        q = Q[i]
        r = np.hypot(q[:, 0], q[:, 2]) - R0
        a = np.arctan2(q[:, 0], q[:, 2])
        near = sorted([r[(a > t) & (a <= t + np.pi / 4)].min() if ((a > t) & (a <= t + np.pi / 4)).any() else 9 for t in np.arange(-np.pi, np.pi - .01, np.pi / 4)])
        gap[sd], press[sd] = near[4], -r.min()
    e1 = disc - fist['L'][1]
    say('left fist at guard', abs(e1) < TOL['end'] and min(thumbs.values()) > .2, 'gap %.3f, thumb offsets %s' % (e1, thumbs))
    if single:
        clear = all(not T['Arm.R'].overlap(T['Katana ' + part]) for part in ('blade', 'guard', 'hilt'))
        say('free right hand', clear and np.array_equal(bee_rig.co(D.objects['Arm.R']), bee_rig.co(base['Arm.R'])), 'original open hand, sword clear %s' % clear)
    else:
        e2, mid = fist['R'][0] - butt, fist['L'][0] - fist['R'][1]
        say('right at butt', abs(e2) < TOL['end'] and mid > TOL['between'], 'end %.3f, between %.3f' % (e2, mid))
    say('grip wraps hilt', max(gap.values()) < TOL['gap'] and max(press.values()) < TOL['press'], 'gap %s press %s' % (gap,press))
    # Base lengths, body clearances and planted soles.
    seg = lambda A, a, b: np.linalg.norm(A[b][:3, 3] - A[a][:3, 3])
    L = {}
    JO = 0.
    for sd in 'LR':
        for a, b in (('upperarm.', 'forearm.'), ('forearm.', 'hand.'), ('thigh.', 'shin.'), ('shin.', 'foot.')): L[a + sd] = seg(M, a + sd, b + sd) / np.linalg.norm(np.array(base['BeeRig'].data.bones[b + sd].head_local) - np.array(base['BeeRig'].data.bones[a + sd].head_local)) - 1
        JO = max(JO, np.linalg.norm(M['upperarm.' + sd][:3, 3] - S.ap(C, rest['upperarm.' + sd][:3, 3])))
    sq = max(abs(np.linalg.norm(M[n][:3, :3], axis=0) - 1).max() for n in M if not n.startswith('Wing'))
    say('bones keep the base length', max(map(abs, L.values())) < TOL['length'] and JO < TOL['length'] and sq < TOL['length'], 'arm and leg bones differ by at most %.5f of their length, shoulders off the chest %.5f, bone scale error %.5f' % (max(map(abs, L.values())), JO, sq))
    diff = max(np.abs(bee_rig.co(D.objects[n]) - bee_rig.co(base[n])).max() if len(D.objects[n].data.vertices) == len(base[n].data.vertices) else 9. for n in base if n != 'BeeRig' and not n.startswith('Arm'))
    say('base meshes unchanged except the arms', diff < 1e-5 and not missing, '%d meshes compared, largest difference %.6f, missing %s' % (len(base) - 3, diff, missing or 'none'))
    def finish(o):
        return [(m.name.split('.')[0], tuple(m.diffuse_color), sorted(n.type for n in m.node_tree.nodes))
                for m in o.data.materials]
    changed = [n for n in base if n != 'BeeRig' and finish(base[n]) != finish(D.objects[n])]
    say('base material slots, swatches and node types', not changed, 'changed %s' % changed)
    lights = {'Key': (590,6.5,1,.965,.91), 'Fill': (250,8,1,.97,.95), 'Rim': (320,5,1,.95,.88)}
    off = [n for n, values in lights.items() if not np.allclose(
        (sc.objects[n].data.energy, sc.objects[n].data.size, *sc.objects[n].data.color), values)]
    say('barista softboxes', not off, 'changed %s' % off)
    free = {sd: np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0]) > bb.SH[0] + .20 for sd in 'LR'}
    d = {(sd, n): depth(G['Arm.' + sd][0][free[sd]][::3], n) for sd in 'LR' for n in ('Head', 'Hair', 'Body')}
    say('arms and hands clear of head and body', max(d.values()) < TOL['inside'], 'deepest point inside, limit %.2f, minus is a gap: ' % TOL['inside'] + ', '.join('%s %s %.3f' % (*k, v) for k, v in d.items()) + ' (shoulder root, first .20 of the arm, not counted: it is joined to the body)')
    x = depth(G['Arm.L'][0][free['L']][::3], 'Arm.R')
    say('arms clear of each other', x < 0 and not T['Arm.L'].overlap(T['Arm.R']), 'smallest gap %.3f' % -x)
    s = {(k, n): depth(G['Katana ' + k][0], n) for k in ('hilt', 'guard', 'blade') for n in ('Head', 'Body')}
    hit = [k + '/' + n for k in ('hilt', 'guard', 'blade') for n in ('Head', 'Hair', 'Body') if T['Katana ' + k].overlap(T[n])]
    say('sword clear of head and body', max(s.values()) < 0 and not hit, 'smallest gap %.3f, touching: %s' % (-max(s.values()), hit or 'none'))
    so = {sd: G['Shoe.' + sd][0][:, 2].min() - FLOOR for sd in 'LR'}
    belly = G['Body'][0][:, 2].min() - FLOOR
    plant = 'L' if label == 'F40' else 'LR'
    say('shoes on deck', all(abs(so[s]) < TOL['sole'] for s in plant) and (label != 'F40' or so['R'] > .06) and belly > 0, 'sole to floor L %.4f R %.4f belly %.3f' % (so['L'], so['R'], belly))
    ws = max(abs(np.linalg.norm(M[n][:3, :3], axis=0) - 1).max() for n in WINGS)
    wr = max(np.linalg.norm(M[n][:3, 3] - S.ap(C, rest[n][:3, 3])) for n in WINGS)
    say('wings unscaled', ws < TOL['wing'], 'scale error %.6f' % ws)
    say('wing roots fixed', wr < TOL['wing'], 'root error against the chest %.6f' % wr)
    # Same projection and convex face envelope as the accepted test.
    cam = sc.camera
    S.CAM = np.array(cam.matrix_world.translation)
    S.RIGHT, S.UP, S.FWD = (np.array(cam.matrix_world)[:3, k] * g for k, g in ((0, 1), (1, 1), (2, -1)))
    S.LENS = cam.data.lens
    face = S.screen(np.vstack([G[n][0] for n in ('Head', 'Hair', 'Glasses.rims', 'Glasses.metal')]))
    a = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    U = np.stack([np.cos(a), np.sin(a)])
    BV = G['Katana blade'][0]
    own = np.vstack([BV[:-5] * (1 - t) + BV[5:] * t for t in (0, .5)] + [G['Katana guard'][0][gy[:, 1] > 0]])
    k = (S.screen(own) @ U - (face @ U).max(0)).max(1).min()
    say('blade and guard off the face', k > 0, 'closest %.3f picture widths outside the outline of head, hair and glasses' % k)
    grip = S.screen(np.vstack([G['Katana hilt'][0], G['Katana guard'][0]] + [G['Arm.' + sd][0][np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0]) > bb.WR[0]] for sd in 'LR']))
    part = {n: S.screen(posed(n)[0]) for n in ('Glasses.rims', 'Mouth', 'Nose')}
    kk = {n: (grip[::4] @ U - (v @ U).max(0)).max(1).min() for n, v in part.items()}
    say('hands and hilt off glasses, nose and mouth', min(kk.values()) > 0, 'picture widths clear: ' + ', '.join('%s %.3f' % v for v in kk.items()))
    y = S.ap(np.linalg.inv(HM), BV)[:, 1]
    p, t = BV[y < y.min() + .01].mean(0), BV[y > y.max() - .01].mean(0)
    v = np.diff(S.screen(np.array([p, t])), axis=0)[0]
    ang = math.degrees(math.atan2(-v[1], v[0]))
    w = HM[:3, 1]
    ha = math.degrees(math.atan2(w @ S.UP, w @ S.RIGHT))
    tip = S.screen(t[None])[0]
    lo, hi = dict(F00=(-170,-120), F18=(-10,10), F32=(8,42), F40=(45,83), F56=(-180,-150))[label]
    say('blade direction and length', lo < ang < hi and np.linalg.norm(v) > .16 and (tip > 0).all() and (tip < 1).all(), 'guard to tip %.1f degrees up (hilt axis %.1f), length %.2f of the picture, tip at %.2f, %.2f' % (ang, ha, np.linalg.norm(v), *tip))
    # Arm shape on evaluated geometry, including the free arm.
    r = {sd: armlook.measure(sd) for sd in 'LR'}
    w = lambda f, k, p='%.0f': ' '.join(sd + ' ' + p % f(r[sd][k]) for sd in 'LR')
    tw = {sd: abs(r[sd]['roll_elbow'] + r[sd]['roll_wrist']) for sd in 'LR'}
    one = lambda v: v
    say('elbows point down and out', min(r[sd][k] for sd in 'LR' for k in ('down', 'out')) > 0, 'elbow off the line shoulder to wrist: down %s, out %s' % (w(one, 'down', '%.3f'), w(one, 'out', '%.2f')))
    say('elbow bend', max(r[sd]['elbow'] for sd in 'LR') < ARM['elbow'], w(one, 'elbow') + ' degrees, limit %.0f' % ARM['elbow'])
    say('wrist bend', max(r[sd]['wrist'] for sd in 'LR') < ARM['wrist'], w(one, 'wrist') + ' degrees, limit %.0f' % ARM['wrist'])
    say('forearm twist', max(tw.values()) < ARM['twist'], 'upper arm to hand: L %.0f R %.0f degrees, limit %.0f' % (tw['L'], tw['R'], ARM['twist']))
    say('arm keeps its thickness', min(r[sd]['thin'] for sd in 'LR') > ARM['thin'] and max(r[sd]['fat'] for sd in 'LR') < ARM['fat'], 'thinnest %s, thickest %s of the T-pose' % (w(one, 'thin', '%.2f'), w(one, 'fat', '%.2f')))
    say('no corner or crease', max(r[sd]['turn'] for sd in 'LR') < ARM['turn'] and max(r[sd]['crease'] for sd in 'LR') < ARM['crease'], 'sharpest turn within .20 of arm %s degrees (limit %.0f), sharpest edge %s (limit %.0f)' % (w(one, 'turn', '%.2f'), ARM['turn'], w(one, 'crease', '%.2f'), ARM['crease']))
    hem = {}
    for sd in 'LR':
        n = [k + sd for k in ('Haori sleeve trim.', 'Haori cap trim.') if k + sd in D.objects][0]
        V = posed(n)[0]
        hem[sd] = max(T['Arm.' + sd].find_nearest(Vector(v))[3] for v in V)
    say('sleeve opening fits the arm', max(hem.values()) < ARM['hem'], 'widest from arm to outside of the trim L %.3f R %.3f, limit %.2f' % (hem['L'], hem['R'], ARM['hem']))
    if key in ('F00','F18','F32','F40','F56'):
        matching = True
        for n in ('Haori sleeve.', 'Haori sleeve trim.'):
            for sd in 'LR':
                obj = sc.objects[n+sd]
                skin = tuple(tuple((obj.vertex_groups[w.group].name, w.weight) for w in v.groups)
                             for v in obj.data.vertices)
                coords = bee_rig.co(obj)
                old, weights = sleeves.setdefault(n+sd, (coords, skin))
                matching &= (np.array_equal(old, coords) and skin == weights and all(skin)
                             and any(m.type == 'ARMATURE' and m.object == RIG for m in obj.modifiers))
        say('shared sleeve pattern and weights', matching, 'compared %d sleeve and trim meshes' % len(sleeves))
    see = {}
    for sd in 'LR':          # front-facing arm points the lens really sees, slice by slice from the sleeve to the wrist, then the fist
        V, _, N = G['Arm.' + sd]
        X0 = np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0])
        e = np.r_[np.linspace(bb.SH[0] + .34, bb.WR[0], 8), 2.3]
        r = []
        for lo, hi in zip(e, e[1:]):
            i = np.where((X0 >= lo) & (X0 < hi))[0]
            to = S.CAM - V[i]
            to /= np.linalg.norm(to, axis=1)[:, None]
            i, to = i[(N[i] * to).sum(1) > .2], to[(N[i] * to).sum(1) > .2]
            i, to = i[::max(1, len(i) // 150)], to[::max(1, len(to) // 150)]
            r.append(np.mean([not sc.ray_cast(dg, Vector(V[j] + u * .012), Vector(u), distance=9.)[0] for j, u in zip(i, to)]) if len(i) else 0.)
        see[sd] = r
    say('each arm visible from sleeve to hand', min(min(r) for r in see.values()) > TOL['see'], 'seen share per slice, sleeve to fist: ' + ', '.join(sd + ' ' + ' '.join('%.2f' % v for v in see[sd]) for sd in 'LR'))
    for sd in 'LR':
        A_, f_, _ = G['Arm.' + sd]
        X0 = np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0])
        h = [X0[list(f_[i])].mean() for i, _ in T['Arm.' + sd].overlap(T['Haori'])]
        h = [x for x in h if x > bb.SH[0] + .20]
        print('NOTE rough coat, %s arm: ' % sd + ('touches it from %.2f to %.2f along the arm (elbow %.2f, wrist %.2f)' % (min(h), max(h), bb.EL[0], bb.WR[0]) if h else 'clear of it beyond the sleeve'))
    hz = S.ap(HM, [0, 0, 0])[2]
    if label == 'F32':
        head = M['head'] @ np.linalg.inv(rest['head'])
        pitch = math.degrees(math.asin(head[2,1]))
        lean = math.degrees(math.atan2(C[0,2], C[2,2]))
        drop = ref_sword[2,3] - hz
        say('impact stance and low grip', pitch > 0 and lean > 0 and drop > 0
            and hz < min(M['upperarm.'+s][2,3] for s in 'LR'),
            'head down %.1f degrees, spine right %.1f degrees, hilt below F18 by %.3f' % (pitch,lean,drop))
    ch = G['Head'][0][:, 2].min()
    print('NOTE hilt centre z %.2f, underside of the head z %.2f, shoulders z %.2f / %.2f, chest turned %.0f degrees' % (hz, ch, M['upperarm.L'][2, 3], M['upperarm.R'][2, 3], math.degrees(math.atan2(C[1, 0], C[0, 0]))))
    for n in ('Haori sleeve.L', 'Haori sleeve.R'):
        T[n] = BVHTree.FromPolygons(*posed(n)[:2])
    for n in WINGS:
        W, f, _ = posed(n)
        expect = S.ap(M[n] @ np.linalg.inv(rest[n]), bee_rig.co(base[n]))
        tree = BVHTree.FromPolygons(W, f)
        clash = [t for t in ('Head','Hair','Arm.L','Arm.R','Haori sleeve.L','Haori sleeve.R')
                 if tree.overlap(T[t])]
        say(n + ' rigid', np.max(np.abs(W-expect)) < 1e-4,
            'largest vertex difference %.6f' % np.max(np.abs(W-expect)))
        if label == 'F18':
            # Original F18 has pre-existing wing/head overlap. Report it unchanged.
            print('NOTE accepted reference', n, 'intersections', clash)
        else:
            say(n + ' clearance', not clash, 'intersections %s' % clash)
    frame = S.screen(np.vstack([posed(o.name)[0] for o in D.collections['Bee'].objects if o.type=='MESH'] + [BV,G['Katana guard'][0]]))
    say('framing', frame.min() > .005 and frame.max() < .995, 'bounds %s - %s' % (frame.min(0),frame.max(0)))
    clear = {n: float(posed(n)[0][:,2].min()-FLOOR)
             for n in ('Haori','Sash tail 0','Sash tail 1','Katana blade','Katana guard')}
    say('props above deck', min(clear.values()) > 0, str({k:round(v,4) for k,v in clear.items()}))
    overlaps = []
    for n in ('Sash tail 0','Sash tail 1','Sash wraps','Sash knot'):
        shape = BVHTree.FromPolygons(*posed(n)[:2])
        overlaps.extend((n, part) for part in ('Head','Arm.L','Arm.R','Shoe.L','Shoe.R',
            'Katana blade','Katana guard','Katana hilt') if T[part].overlap(shape))
    say('sash clears arms, head, shoes and sword', not overlaps, str(overlaps))
    if label in ('F32','F40'):
        enemy = sc.objects['Enemy blade']
        ev, ef, _ = posed('Enemy blade')
        enemy_tree = BVHTree.FromPolygons(ev, ef)
        sky = S.screen(ev)
        sep = (sky @ U - (face @ U).max(0)).max(1).min()
        say('incoming or deflected blade clear of face', sep > 0 and not enemy.hide_render and enemy.visible_camera
            and sky[:,0].max() > .99 and sky[:,1].min() < .35 and np.any(((sky>0)&(sky<1)).all(axis=1)),
            'minimum clearance %.4f' % sep)
        tree = T['Katana blade']
        touch = bool(tree.overlap(enemy_tree))
        if label == 'F32':
            delta, j = min((tree.find_nearest(Vector(v))[3],i) for i,v in enumerate(ev))
            near = BVHTree.FromPolygons(ev + S.FWD * .001, ef)
            say('steel contact', not touch and bool(tree.overlap(near)) and delta < .003,
                'nearest sampled enemy vertex %.6f, overlap %s' % (delta,touch))
            flare = sc.objects['Sparks']
            flash = S.screen(np.array(flare.matrix_world.translation))
            streaks = S.screen(posed('Sparks')[0])
            err = np.linalg.norm(flash - sky[j])
            say('visible sparks at contact', err < .005 and np.ptp(streaks,axis=0).min() > .07
                and not flare.hide_render and flare.visible_camera and sc.objects['Spark light'].data.energy > 0,
                'screen offset %.6f, extent %s' % (err, np.ptp(streaks,axis=0)))
        else:
            separation = np.linalg.norm(sky[:,None,:] - S.screen(BV)[None,:,:], axis=2).min()
            say('blades apart', not touch and separation > .035 and 'Sparks' not in sc.objects,
                'projected gap %.3f' % separation)
    elif 'Enemy blade' in sc.objects or 'Sparks' in sc.objects:
        say('no enemy or sparks', False, 'unexpected effects')
    left, right = (M['foot.'+sd][:3,3] for sd in 'LR')
    print('STANCE hip %.3f, ankle span %.3f, torso yaw %.1f, roll %.1f, soles L %.3f R %.3f'
          % (M['hips'][2,3], np.linalg.norm((left-right)[:2]), math.degrees(math.atan2(C[1,0],C[0,0])),
             math.degrees(math.atan2(-C[2,0], C[2,2])), so['L'], so['R']))
    print(sum(out), 'of', len(out), 'passed')
    sys.stdout.flush()
    return all(out)

ref_cam, ref_edge, ref_geo, ref_set, ref_bones, ref_sword = reference()
results = {}
keys = opt('--poses','F00,F18,F32,F40,F56').split(',')
for key in keys:
    path = os.path.join(opt('--dir', HERE), key+'.blend')
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path), load_ui=False)
    print('***',key, flush=True)
    results[key] = check(key)
print('RESULT', results, flush=True)
if not all(results.values()):
    raise RuntimeError('scene check failed')
