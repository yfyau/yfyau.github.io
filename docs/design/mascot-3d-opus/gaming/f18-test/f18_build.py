"""Builds f18.blend, one still pose, from pose.json and ../../bee-base.blend. Helpers come from ../blockout, which is not changed.

blender -b --factory-startup --python-exit-code 1 -P f18_build.py -- [--pose FILE] [--out FILE.blend] [--bare]
"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import f18_solve as F, solve as S          # f18_solve sets this still's camera first; blockout_build copies those values when it is imported
import blockout_build as B, bee_build as bb, bee_rig, barista_build as ba
from solve import ap, rot, X, Y, Z
R0 = .052                                  # hilt radius, as in the blockout

def sword(q):
    """blockout blade and fittings on a longer hilt; origin midway between the fists, y to the tip"""
    steel, gold, wrap = B.mat('steel', 'C3CDDD', .2, .5, Metallic=.95), B.mat('gold', B.GOLD, .3, .5, Metallic=.7), B.mat('hilt', '35508C', .8); up = lambda n: np.array([[0, 0, 1.]] * n)
    a = B.obj('Katana blade', *B.blade(F.GUARD, F.TIP, .19, .05, .16), steel, False); y = np.linspace(F.BUTT, F.GUARD, 12); h = B.obj('Katana hilt', *bb.sweep(np.stack([0 * y, y, 0 * y], -1), R0, up(12), 24, 1.), wrap)
    t = np.radians(np.arange(8) * 45 + 22.5); r = .235; V = [(r * math.cos(k) * .95, F.GUARD + s, r * math.sin(k)) for s in (-.025, .025) for k in t]; f = [tuple(range(8)), tuple(range(8, 16))] + [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)]; e = F.BUTT
    g = B.obj('Katana guard', *bb.join([(np.array(V), f), bb.sweep(np.array([[0, e - .06, 0], [0, e - .02, 0], [0, e + .02, 0]]), .072, up(3), 20), bb.sweep(np.array([[0, F.GUARD - .05, 0], [0, F.GUARD + .09, 0]]), .07, up(2), 16)]), gold, False); m = g.modifiers.new('Bevel', 'BEVEL'); m.width = .015; m.segments = 2
    d, _ = F.grips(q); k = math.radians(q['ang']); M = np.eye(4); M[:3, :3] = S.hilt_frame(d, math.sin(k) * S.RIGHT - math.cos(k) * S.UP); M[:3, 3] = q['hilt']
    for o in (a, h, g): o.matrix_world = Matrix(M)
WING = dict(up=(20., 4.), lo=(8., 4.))     # turns about the fixed root in chest space: lowered to clear the head, swept back
def pose(q):
    P = ba.RIG.pose.bones; H, C, M = S.body(q); A = F.arms(q, C); h = lambda n: np.array(P[n].bone.head_local)
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); B.put('hips', H[:3, :3], ap(H, h('hips'))); B.put('chest', C[:3, :3], ap(H, h('chest'))); B.put('head', M[:3, :3], ap(C, h('head')))
    for sd, s in (('L', 1), ('R', -1)):
        l = F.leg(sd, H, q); assert A[sd]['reach'] < .99 and l['reach'] < .99, 'out of reach: %s arm %.2f leg %.2f' % (sd, A[sd]['reach'], l['reach'])
        for names, D in ((('upperarm.', 'forearm.', 'hand.'), A[sd]), (('thigh.', 'shin.', 'foot.'), l)):
            for n, R, p in zip(names, D['R'], D['P']): B.put(n + sd, R, p)
        for n, k in (('WingUp.', 'up'), ('WingLo.', 'lo')): B.put(n + sd, C[:3, :3] @ rot(Y, s * WING[k][0]) @ rot(Z, s * WING[k][1]), ap(C, h(n + sd)))
    for b in P:
        b.scale = (1, 1, 1)
        if b.name.startswith('Wing'): b.location = (0, 0, 0)
    bpy.context.view_layer.update(); print('POSE', {s: {k: round(float(A[s][k]), 2) for k in ('reach', 'wrist', 'twist', 'elbow')} for s in 'LR'}, 'legs', [round(float(F.leg(s, H, q)['reach']), 2) for s in 'LR']); return H, C
def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d; D = bpy.data; q = json.load(open(opt('--pose', os.path.join(HERE, 'pose.json'))))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with D.libraries.load(os.path.join(HERE, '..', '..', 'bee-base.blend')) as (a, b): b.collections = ['Bee', 'Studio']; b.worlds = ['Studio']
    sc = bpy.context.scene; ba.BEE, st = D.collections['Bee'], D.collections['Studio']; sc.collection.children.link(ba.BEE); sc.collection.children.link(st); sc.world = D.worlds['Studio']; ba.RIG = D.objects['BeeRig']; ba.PROPS = D.collections.new('Parry'); sc.collection.children.link(ba.PROPS); D.objects.remove(D.objects['Floor (shadow catcher)'])
    bb.MATS.update({n: D.materials['Bee ' + n] for n in ('black', 'yellow', 'ink')}); h = bb.build_head(); me = h.data; D.objects.remove(h); D.meshes.remove(me); B.gaze_keys(); ba.grip_arms(); sword(q); H, C = pose(q)
    if '--bare' not in argv:
        B.clothes(); [B.obj('Sash tail %d' % k, *B.tail(18, H, C, k), D.materials['Bee gb red']) for k in (0, 1)]
    B.bridge(); B.lights()
    for o in D.objects:
        if o.name.startswith('Eye.'): o.data.shape_keys.key_blocks['side'].value = .8
    c = sc.camera = D.objects['Camera']; c.data.shift_x = c.data.shift_y = 0; c.data.lens = S.LENS; ba.aim(c, tuple(S.CAM), tuple(S.AT)); sc.render.engine = 'CYCLES'; sc.cycles.seed = 7; sc.cycles.use_denoising = True; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.resolution_x = sc.render.resolution_y = 960; sc.frame_start = sc.frame_end = 18; sc.frame_set(18); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--out', os.path.join(HERE, 'f18.blend'))), compress=True)
if __name__ == '__main__': main()
