"""Builds f18.blend (still, natural arms) from pose.json and ../../bee-base.blend. Helpers come from ../blockout, which is not changed.

blender -b --factory-startup --python-exit-code 1 -P f18_build.py -- [--pose FILE] [--out FILE.blend]
"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
import f18_solve as F, solve as S
Q = json.load(open(opt('--pose', os.path.join(HERE, 'pose.json')))); F.view(Q)       # camera first: blockout_build copies its values on import
import blockout_build as B, bee_build as bb, bee_rig, barista_build as ba
from solve import ap, rot, nrm, X, Y, Z
R0 = .052
def sword(q):
    """blockout blade and fittings; the hilt is as long as the grip needs. Origin midway between the fists, y to the tip"""
    g0, e = q['space'] / 2 + .355, -q['space'] / 2 - .25; steel, gold, wrap = B.mat('steel', 'C3CDDD', .2, .5, Metallic=.95), B.mat('gold', B.GOLD, .3, .5, Metallic=.7), B.mat('hilt', '35508C', .8); up = lambda n: np.array([[0, 0, 1.]] * n)
    a = B.obj('Katana blade', *B.blade(g0, g0 + 2.0, .19, .05, .16), steel, False); y = np.linspace(e, g0, 12); h = B.obj('Katana hilt', *bb.sweep(np.stack([0 * y, y, 0 * y], -1), R0, up(12), 24, 1.), wrap)
    t = np.radians(np.arange(8) * 45 + 22.5); r = .235; V = [(r * math.cos(k) * .95, g0 + s, r * math.sin(k)) for s in (-.025, .025) for k in t]; f = [tuple(range(8)), tuple(range(8, 16))] + [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)]
    g = B.obj('Katana guard', *bb.join([(np.array(V), f), bb.sweep(np.array([[0, e - .06, 0], [0, e - .02, 0], [0, e + .02, 0]]), .072, up(3), 20), bb.sweep(np.array([[0, g0 - .05, 0], [0, g0 + .09, 0]]), .07, up(2), 16)]), gold, False); m = g.modifiers.new('Bevel', 'BEVEL'); m.width = .015; m.segments = 2
    d, _ = F.grips(q); k = math.radians(q['ang']); M = np.eye(4); M[:3, :3] = S.hilt_frame(d, math.sin(k) * S.RIGHT - math.cos(k) * S.UP); M[:3, 3] = q['hilt']
    for o in (a, h, g): o.matrix_world = Matrix(M)
WING = dict(up=(20., 4.), lo=(8., 4.))
def pose(q):
    P = ba.RIG.pose.bones; H, C, M = S.body(q); A = F.arms(q, C); h = lambda n: np.array(P[n].bone.head_local)
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); B.put('hips', H[:3, :3], ap(H, h('hips'))); B.put('chest', C[:3, :3], ap(H, h('chest'))); B.put('head', M[:3, :3], ap(C, h('head')))
    for sd, s in (('L', 1), ('R', -1)):
        l = F.leg(sd, H, q); assert A[sd]['reach'] < .995 and l['reach'] < .99, 'out of reach: %s arm %.2f leg %.2f' % (sd, A[sd]['reach'], l['reach'])
        for names, D in ((('upperarm.', 'forearm.', 'hand.'), A[sd]), (('thigh.', 'shin.', 'foot.'), l)):
            for n, R, p in zip(names, D['R'], D['P']): B.put(n + sd, R, p)
        for n, k in (('WingUp.', 'up'), ('WingLo.', 'lo')): B.put(n + sd, C[:3, :3] @ rot(Y, s * WING[k][0]) @ rot(Z, s * WING[k][1]), ap(C, h(n + sd)))
    for b in P:
        b.scale = (1, 1, 1)
        if b.name.startswith('Wing'): b.location = (0, 0, 0)
    bpy.context.view_layer.update(); print('POSE', {s: {k: round(float(A[s][k]), 2) for k in ('reach', 'elbow', 'wrist', 'twist', 'shoulder', 'down')} for s in 'LR'}, 'legs', [round(float(F.leg(s, H, q)['reach']), 2) for s in 'LR']); return H, C, A
def sleeves(A, C):
    """short sleeves that follow each posed upper arm: they start inside the coat and end in a trim round the arm. Placed for this still"""
    ind, gold = B.mat('indigo sleeve', B.INDIGO, .85, .2), bpy.data.materials['Bee gb gold']
    for sd, s in (('L', 1), ('R', -1)):
        sh, el, _ = A[sd]['P']; u = nrm(el - sh); inn = nrm(C[:3, :3] @ np.array([-s, 0, -.25])); T = np.array([-.30, -.18, -.06, .05, .14, .22, .30, .30, .22]); r = np.array([.17, .20, .21, .205, .197, .19, .185, .160, .150]); P = np.array([sh + (inn * -t * .8 if t < 0 else u * t) for t in T])
        V, f = tube(P, r, nrm(np.cross(u, [.2, .3, .9]))); B.obj('Haori sleeve.' + sd, V, f, ind)
        n = nrm(np.cross(u, [.2, .3, .9])); m = np.cross(u, n); a = np.linspace(0, 2 * math.pi, 49); ring = sh + u * .295 + .176 * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * m); B.obj('Haori sleeve trim.' + sd, *bb.sweep(ring, .024, None, 10), gold)
def tube(P, r, n, k=40):
    t = np.gradient(P[:7], axis=0); t = np.vstack([t, t[-1:], t[-1:]]); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.linspace(0, 2 * math.pi, k, endpoint=False); V = []
    for p, q, w in zip(P, t, r): e = nrm(n - q * (n @ q)); g = np.cross(q, e); V.append(p + w * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * g))
    return np.vstack(V), [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(P) - 1) for j in range(k)]
def main(q):
    D = bpy.data; bpy.ops.wm.read_factory_settings(use_empty=True)
    with D.libraries.load(os.path.join(HERE, '..', '..', 'bee-base.blend')) as (a, b): b.collections = ['Bee', 'Studio']; b.worlds = ['Studio']
    sc = bpy.context.scene; ba.BEE, st = D.collections['Bee'], D.collections['Studio']; sc.collection.children.link(ba.BEE); sc.collection.children.link(st); sc.world = D.worlds['Studio']; ba.RIG = D.objects['BeeRig']; ba.PROPS = D.collections.new('Parry'); sc.collection.children.link(ba.PROPS); D.objects.remove(D.objects['Floor (shadow catcher)'])
    bb.MATS.update({n: D.materials['Bee ' + n] for n in ('black', 'yellow', 'ink')}); h = bb.build_head(); me = h.data; D.objects.remove(h); D.meshes.remove(me); B.gaze_keys(); ba.grip_arms(); sword(q); H, C, A = pose(q)
    B.clothes(); [D.objects.remove(o) for o in list(D.objects) if o.name.startswith('Haori cap')]; sleeves(A, C); [B.obj('Sash tail %d' % k, *B.tail(18, H, C, k), D.materials['Bee gb red']) for k in (0, 1)]; B.bridge(); B.lights()
    for o in D.objects:
        if o.name.startswith('Eye.'): o.data.shape_keys.key_blocks['side'].value = .8
    c = sc.camera = D.objects['Camera']; c.data.shift_x = c.data.shift_y = 0; c.data.lens = S.LENS; ba.aim(c, tuple(S.CAM), tuple(S.AT)); sc.render.engine = 'CYCLES'; sc.cycles.seed = 7; sc.cycles.use_denoising = True; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.resolution_x = sc.render.resolution_y = 960; sc.frame_start = sc.frame_end = 18; sc.frame_set(18); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--out', os.path.join(HERE, 'f18.blend'))), compress=True)
if __name__ == '__main__': main(Q)
