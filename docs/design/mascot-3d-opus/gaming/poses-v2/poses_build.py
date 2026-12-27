"""Build one or all five stills from the frozen pose settings and the original F18.
blender -b --factory-startup --python-exit-code 1 -P poses_build.py -- F00,F18,F32,F40,F56 [--dir FOLDER]
"""
import sys, os, math, json
argv = sys.argv[sys.argv.index('--') + 1:]
sys.argv = sys.argv[:sys.argv.index('--')]

def opt(k, default):
    return argv[argv.index(k) + 1] if k in argv else default


import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import poses_solve as PS

# blockout_build captures the camera basis at import.
PS.V.view(PS.F18)
import solve as S, blockout_build as B, bee_build as bb, bee_rig, barista_build as ba
from solve import ap, rot, X, Y, Z
import finish

LOOK = dict(
    F00=dict(eyes=(.8, 0), ant=(3, -21), frame=0, plant='LR'),
    F18=dict(eyes=(.8, 0), ant=(0, 0), frame=18, plant='LR'),
    F32=dict(eyes=(.94, .06), ant=(-.18, -.96), frame=32, plant='LR'),
    F40=dict(eyes=(0, 1.), ant=(2, -17), frame=40, plant='L'),
    F56=dict(eyes=(.9, 0), ant=(23, -8), frame=56, plant='LR'),
)
FLOOR = -.085
F18_WINGS = dict(up=(20., 4.), lo=(8., 4.))


def sleeve_rig():
    """One sleeve pattern. Blend the root into the chest and the hem onto the upper arm."""
    indigo = bpy.data.materials['Bee gb indigo sleeve']
    gold = bpy.data.materials['Bee gb gold']
    x = [.40, .50, .60, .70, .80, .89, .97, .97, .89]
    radius = [.17, .20, .21, .205, .197, .19, .185, .160, .150]
    faces = [(i*40+j, i*40+(j+1)%40, (i+1)*40+(j+1)%40, (i+1)*40+j)
             for i in range(len(x)-1) for j in range(40)]
    for sd, s in (('L', 1), ('R', -1)):
        def ring(u, r, angle):
            center = [np.interp(u, [bb.SH[0], bb.EL[0]], [bb.SH[k], bb.EL[k]]) for k in (1, 2)]
            return np.stack([np.full(len(angle), s*u), center[0] + r*np.cos(angle),
                             center[1] + r*np.sin(angle)], -1)

        angle = np.linspace(0, 2*math.pi, 41)[:-1]
        points = np.vstack([ring(u, r, angle) for u, r in zip(x, radius)])
        sleeve = B.obj('Haori sleeve.' + sd, points, faces, indigo)
        edge = ring(.965, .176, np.linspace(0, 2*math.pi, 49))
        trim = B.obj('Haori sleeve trim.' + sd, *bb.sweep(edge, .024, None, 10), gold)
        for ob in (sleeve, trim):
            u = np.abs(bee_rig.co(ob)[:, 0])
            chest = 1 - bee_rig.ss(u, .46, .74)
            elbow = bee_rig.ss(u, bb.EL[0] - .27, bb.EL[0] + .27)
            B.cloth(ob, {'chest': chest, 'upperarm.' + sd: (1-chest)*(1-elbow),
                         'forearm.' + sd: (1-chest)*elbow})


def pose(q, look):
    P = ba.RIG.pose.bones
    H, C, M = S.body(q)
    A = PS.arms(q, C)
    def h(n):
        return np.array(P[n].bone.head_local)

    for b in P:
        b.matrix_basis.identity()
    bpy.context.view_layer.update()
    B.put('hips', H[:3, :3], ap(H, h('hips')))
    B.put('chest', C[:3, :3], ap(H, h('chest')))
    B.put('head', M[:3, :3], ap(C, h('head')))
    for sd, s in (('L', 1), ('R', -1)):
        for n, R, p in zip(('upperarm.', 'forearm.', 'hand.'), A[sd]['R'], A[sd]['P']):
            B.put(n + sd, R, p)
        # Resolve planted ankles against the pitched shoe's lowest vertex.
        for _ in range(4):
            leg = PS.leg(sd, H, q)
            for n, R, p in zip(('thigh.', 'shin.', 'foot.'), leg['R'], leg['P']):
                B.put(n + sd, R, p)
            if 'liftL' not in q or sd not in look['plant']:
                break
            shoe = bpy.data.objects['Shoe.' + sd]
            foot = P['foot.' + sd]
            matrix = np.array(foot.matrix) @ np.linalg.inv(np.array(foot.bone.matrix_local))
            q['lift' + sd] -= float(ap(matrix, bee_rig.co(shoe))[:, 2].min() - FLOOR)
        assert leg['reach'] < .995 and A[sd]['reach'] < .995, 'out of reach: ' + sd
        for n, k in (('WingUp.', 'up'), ('WingLo.', 'lo')):
            y, z, *roll = q.get(k + sd, q.get(k, F18_WINGS[k]))
            axis = np.array(P[n + sd].bone.tail_local) - h(n + sd)
            R = rot(Y, s*y) @ rot(Z, s*z) @ rot(axis, s*sum(roll))
            B.put(n + sd, C[:3, :3] @ R, ap(C, h(n + sd)))
        if look['frame'] == 32:
            # Sweep both stalks back about their skull anchors, keeping the natural arc.
            first, last = P['antenna1.' + sd], P['antenna2.' + sd]
            home = np.array(last.bone.tail_local - first.bone.head_local)
            cast = np.array([look['ant'][0], .05, 1.] if sd == 'L' else [look['ant'][1], -.22, .51])
            swing = S.swing_to(S.nrm(M[:3,:3] @ home), S.nrm(cast)) @ M[:3,:3]
            B.put(first.name, swing, np.array(first.head))
            B.put(last.name, swing, np.array(first.tail))
            continue
        sway = look['ant'][0] + (s * 28 if look['frame'] == 0 else 0)
        for n, k in (('antenna1.', .4), ('antenna2.', .6)):
            bee_rig.turn(n + sd, Y, k * sway)
            bee_rig.turn(n + sd, X, k * look['ant'][1])
    for b in P:
        b.scale = (1, 1, 1)
        if b.name.startswith('Wing'):
            b.location = (0, 0, 0)
    bpy.context.view_layer.update()
    return H, C


def open_hand():
    """Recover the unmodified, weighted right hand from the base in single-hand poses."""
    D = bpy.data
    with D.libraries.load(os.path.join(HERE, '..', '..', 'bee-base.blend')) as (_, lib):
        lib.objects = ['Arm.R']
    arm = lib.objects[0]
    D.objects.remove(D.objects['Arm.R'])
    arm.name = 'Arm.R'
    arm.parent = ba.RIG
    arm.modifiers['BeeRig'].object = ba.RIG
    ba.BEE.objects.link(arm)
    for n, a in (('index', 12), ('middle', 17), ('ring', 21), ('pinky', 24), ('thumb', 6)):
        bee_rig.local(n + '1.R', x=-a)
        bee_rig.local(n + '2.R', x=-a)

def world(x, y, offset):
    distance = np.linalg.norm(S.AT - S.CAM) - offset
    plane = S.RIGHT * (x - .5) + S.UP * (.5 - y)
    return S.CAM + (S.FWD + plane * 36 / S.LENS) * distance


def mid(blade, y):
    # B.blade returns five vertices per cross section.
    sections = bee_rig.co(blade).reshape(-1, 5, 3)
    z = sections[np.argmin(abs(sections[:, 0, 1] - y)), :, 2]
    return (z.max() + z.min()) / 2


def sparks(contact):
    # Nudge the streaks towards the lens on the contact ray so the far flat
    # cannot mask the flash. The point light illuminates the actual steel.
    rng = np.random.default_rng(37)
    at = contact + .03 * (S.CAM - contact)
    sphere, faces = bb.cubesphere(5)
    groups = [[(sphere * [.072, .017, .072], faces)], []]
    for i in range(64):
        a = rng.uniform(0, 2*math.pi) if i < 33 else rng.uniform(-.11, 1.74)
        ray = np.array([math.cos(a), 0, math.sin(a)])
        side = np.array([-math.sin(a), 0, math.cos(a)])
        start = rng.uniform(.06, .27)
        end = start + rng.uniform(.12, .93) * (1.72 if ray[2] > .4 else 1.03)
        if ray[0] < 0:
            end = min(end, .32 / -ray[0])
        width = rng.uniform(.007, .021)
        points = [start * ray, (.74*start + .26*end)*ray, end*ray + rng.uniform(-.018,.018)*side]
        groups[i % 2].append(bb.sweep(np.array(points), [.001, width, .0006], None, 6))
        if i % 3 == 0:
            groups[1].append((sphere * width * 1.3 + ray*(end+.04), faces))
    for parts, (name, tint, power) in zip(groups, [('Sparks','FFDF80',6.), ('Embers','FF7310',3.4)]):
        vertices, faces = bb.join(parts)
        ob = ba.obj(name, vertices @ np.stack([S.RIGHT, S.FWD, S.UP]), faces, B.glow(name, tint, power))
        ob.location = at
    light = bpy.data.objects.new('Spark light', bpy.data.lights.new('Spark light', 'POINT'))
    light.data.energy, light.data.color, light.data.shadow_soft_size = 37, (1, .46, .085), .19
    light.location = contact - S.FWD * .38
    ba.PROPS.objects.link(light)


def enemy(name, sil):
    mat = B.mat('dark steel', '423D43', .33, .5, Metallic=.7)
    foe = B.obj('Enemy blade', *B.blade(-6.0, 0, .33, .09, .45, point=3.6), mat, False)
    if name == 'F40':
        B.ENEMY_ANG, B.FOE_TIP, B.FOE_MID = 218., 0., 0.
        foe.matrix_world = Matrix(B.enemy_matrix(world(.865, .16, -.3), (0, 0, 0)))
        return
    y = PS.TIP - .19
    B.ENEMY_ANG, B.FOE_TIP = 258., 1.28
    B.FOE_MID = mid(foe, -B.FOE_TIP)
    Ms = np.array(sil.matrix_world)
    at = ap(Ms, [0, y, mid(sil, y)])
    offset = B.touch(sil, foe, Ms, at, (0, 0, 0))
    Me = B.enemy_matrix(at, offset)
    foe.matrix_world = Matrix(Me)
    tree = B.tree(sil, Ms)
    vertices = ap(Me, bee_rig.co(foe))
    nearest = min((tree.find_nearest(Vector(v)) for v in vertices), key=lambda q: q[3])
    assert nearest[3] < .01, 'enemy misses the edge'
    sparks(np.array(nearest[0]))


def build(name):
    key = name
    with open(opt('--pose', os.path.join(HERE, 'poses', key + '.json'))) as file:
        q = json.load(file)
    look = LOOK[key]
    assert q['cam'] == PS.CAM and q['space'] == PS.SPACE and q['lead'] == 'L'
    q.setdefault('hands', 2)
    if key == 'F18':
        assert all(q[k] == v for k,v in PS.F18.items()), 'F18 input changed'
    PS.V.view(q)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'f18-test-v2', 'f18.blend'), load_ui=False)
    sc = bpy.context.scene
    D = bpy.data
    ba.BEE, ba.PROPS, ba.RIG = D.collections['Bee'], D.collections['Parry'], D.objects['BeeRig']
    for ob in list(D.objects):
        if ob.name.startswith(('Haori sleeve', 'Sash tail')):
            D.objects.remove(ob)
    sleeve_rig()
    H, C = pose(q, look)
    if q['hands'] == 1:
        open_hand()
    # The blade edge stays at the F18 angle in the left palm.
    d, _ = PS.V.grips(q)
    k = math.radians(q['ang'])
    W = np.eye(4)
    W[:3, :3] = S.hilt_frame(d, math.sin(k) * S.RIGHT - math.cos(k) * S.UP) @ rot(Y, q['swL'] - PS.F18['swL'])
    W[:3, 3] = q['hilt']
    for n in ('Katana blade', 'Katana hilt', 'Katana guard'):
        D.objects[n].matrix_world = Matrix(W)
    if key == 'F18':
        for k in (0, 1):
            B.obj('Sash tail %d' % k, *B.tail(18, H, C, k), D.materials['Bee gb red'])
    bpy.context.view_layer.update()
    if name in ('F32', 'F40'):
        enemy(name, D.objects['Katana blade'])
    for o in ba.BEE.objects:
        if o.name.startswith('Eye.'):
            keys = o.data.shape_keys.key_blocks
            keys['side'].value, keys['foe'].value = look['eyes']
    finish.dress(key)
    sc['pose'], sc['hands'] = key, q['hands']
    sc.frame_start = sc.frame_end = look['frame']
    sc.frame_set(look['frame'])
    sc.cycles.samples = 16
    bpy.context.preferences.filepaths.save_version = 0
    path = opt('--out', os.path.join(opt('--dir', HERE), name + '.blend'))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True, copy=True)

if __name__ == '__main__':
    for name in argv[0].split(','):
        build(name)
