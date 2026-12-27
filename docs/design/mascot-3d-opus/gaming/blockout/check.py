"""Measures the saved blockout on all 80 frames, on the posed meshes.

blender -b blockout.blend --python-exit-code 1 -P check.py            the real check
blender -b blockout.blend -P check.py -- --bad                        spoils the scene on purpose; every check must then fail
"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import solve as S, barista_build as ba, bee_rig
D = bpy.data; sc = bpy.context.scene; RIG = D.objects['BeeRig']; BAD = '--bad' in sys.argv; WINGS = [n + s for n in ('WingUp.', 'WingLo.') for s in 'LR']; BASE = os.path.join(HERE, '..', '..', 'bee-base.blend')
with D.libraries.load(BASE) as (a, b): b.objects = WINGS + ['BeeRig']
base = {n: o for n, o in zip(WINGS + ['BeeRig'], b.objects)}; same = max(np.abs(bee_rig.co(D.objects[n]) - bee_rig.co(base[n])).max() if len(D.objects[n].data.vertices) == len(base[n].data.vertices) else 9 for n in WINGS)
arms = max(abs(RIG.data.bones[n + s].length - base['BeeRig'].data.bones[n + s].length) for n in ('upperarm.', 'forearm.', 'hand.', 'thigh.', 'shin.') for s in 'LR')
def posed(n):
    o = D.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()); m = o.to_mesh(); V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', V); W = np.array(o.matrix_world); F = [tuple(p.vertices) for p in m.polygons] if n in FACES else None; o.to_mesh_clear(); return S.ap(W, V.reshape(-1, 3)), F
FACES = {'Katana blade', 'Enemy blade', 'Katana hilt', 'Body', 'Head', 'Hair'}; r0 = {}; R = {k: [] for k in 'gap deep slip feet wscale wroot face foe_face floor blades wing_head stretch'.split()}
def hull(P):
    a = np.linspace(0, 2 * np.pi, 180, endpoint=False); d = np.stack([np.cos(a), np.sin(a)], 1); return d, (P @ d.T).max(0)
def outside(P, h): return float((P @ h[0].T - h[1]).max(1).min())       # smallest distance outside the outline, picture widths; < 0 covers it
vis_foe = []; tree = lambda VF: BVHTree.FromPolygons([tuple(v) for v in VF[0]], VF[1])
for f in range(80):
    sc.frame_set(f); P = RIG.pose.bones
    if BAD:
        D.objects['Katana hilt'].location += Vector((.12, 0, .1)); D.objects['Katana blade'].location += Vector((-.9, 0, .5)); P['WingUp.L'].scale = (1.05,) * 3; P['WingUp.R'].location = (.03, 0, 0); P['foot.L'].scale = (1.05,) * 3 if f else (1, 1, 1); P['forearm.L'].scale = (1, 1.06, 1); D.objects['Enemy blade'].location += Vector((-1.4, 0, -.4)) if f != 50 else Vector((-3, 0, -2)); D.objects['Enemy blade'].hide_render = D.objects['Enemy blade'].hide_viewport = not 9 <= f <= 50; D.objects['Katana guard'].location.z -= 1.5; bpy.context.view_layer.update()
    M = {b.name: np.array(b.matrix) for b in P}; rest = {b.name: np.array(b.bone.matrix_local) for b in P}; C = M['chest'] @ np.linalg.inv(rest['chest']); blade, hilt = posed('Katana blade'), posed('Katana hilt'); HM = np.array(D.objects['Katana hilt'].matrix_world); T = tree(hilt); face = np.vstack([posed(n)[0] for n in ('Head', 'Glasses.rims', 'Glasses.metal', 'Hair')]); h = hull(S.screen(face)); gap = []; deep = []
    for sd in 'LR':
        o = D.objects['Arm.' + sd]; k = o.vertex_groups['hand.' + sd].index; V, _ = posed('Arm.' + sd)
        if (sd, 'i') not in r0: r0[sd, 'i'] = np.array([any(g.group == k and g.weight > .95 for g in v.groups) for v in o.data.vertices])
        Q = S.ap(np.linalg.inv(HM), V[r0[sd, 'i']]); q = Q[(np.abs(Q[:, 1]) < .62)]; rad = np.hypot(q[:, 0], q[:, 2]) - .052; a = np.arctan2(q[:, 0], q[:, 2]); near = [rad[(a > t) & (a <= t + np.pi / 4)] for t in np.arange(-np.pi, np.pi - .01, np.pi / 4)]; near = [x.min() if len(x) else 9 for x in near]
        gap.append(sorted(near)[4])        # the hand must close on at least five of eight sides of the hilt
        deep.append(rad.min()); y = Q[:, 1].mean(); r0.setdefault((sd, 'y'), y); R['slip'].append(abs(y - r0[sd, 'y']))
        s0 = r0.setdefault((sd, 'shoe'), posed('Shoe.' + sd)[0]); R['feet'].append(np.abs(posed('Shoe.' + sd)[0] - s0).max())
        e = [np.linalg.norm(M[b + sd][:3, 3] - M[a_ + sd][:3, 3]) / np.linalg.norm(rest[b + sd][:3, 3] - rest[a_ + sd][:3, 3]) for a_, b in (('upperarm.', 'forearm.'), ('forearm.', 'hand.'))]; sh = np.linalg.norm(M['upperarm.' + sd][:3, 3] - S.ap(C, rest['upperarm.' + sd][:3, 3])); R['stretch'].append(max(max(abs(np.array(e) - 1)), sh, max(abs(np.array(P['forearm.' + sd].scale) - 1))))
    R['gap'].append(max(gap)); R['deep'].append(min(deep)); R['wscale'].append(max(abs(np.linalg.norm(M[n][:3, :3], axis=0) - 1).max() for n in WINGS)); R['wroot'].append(max(np.linalg.norm(M[n][:3, 3] - S.ap(C, rest[n][:3, 3])) for n in WINGS))
    own = np.vstack([blade[0], posed('Katana guard')[0]]); fine = np.vstack([blade[0][i:i + 1] * (1 - t) + blade[0][i + 5:i + 6] * t for i in range(0, len(blade[0]) - 5) for t in (0, .5)]); R['face'].append(outside(S.screen(np.vstack([own, fine])), h)); R['floor'].append(own[:, 2].min() + .085)
    foe = posed('Enemy blade'); shown = not D.objects['Enemy blade'].hide_render; s = S.screen(foe[0]); inside = bool(((s > 0) & (s < 1)).all(1).any()); vis_foe.append(shown and inside)
    dens = np.vstack([foe[0][:-5] * (1 - t) + foe[0][5:] * t for t in (0, .25, .5, .75)]); R['foe_face'].append(outside(S.screen(dens), h) if shown else 1.)
    a, b_ = tree(blade), tree(foe); d = min(min(a.find_nearest(Vector(v))[3] for v in dens[::2]), min(b_.find_nearest(Vector(v))[3] for v in fine[::3])); R['blades'].append((-1 if a.overlap(b_) else 1) * d if shown else 9)
    hd = [tree(posed(n)) for n in ('Head', 'Hair')]; w = [posed(n)[0][::7] for n in WINGS]; R['wing_head'].append(max(sum(1 for v in x if (lambda q: q[3] < .25 and (Vector(v) - q[0]).dot(q[1]) < -.005)(hd[0].find_nearest(Vector(v)))) / len(x) for x in w))
R = {k: np.array(v) for k, v in R.items()}; bl = R['blades']; out = []
def say(name, ok, note): out.append(ok); print(('PASS ' if ok else 'FAIL ') + name + ': ' + note)
say('hands on hilt', R['gap'].max() < .012 and R['deep'].min() > -.04, 'gap to the hilt surface at most %.3f on five of eight sides (minus: pressed in), deepest press %.3f, hilt radius .052' % (R['gap'].max(), R['deep'].min())); say('hands do not slide', R['slip'].max() < .002, 'along the hilt %.4f' % R['slip'].max())
say('arms keep base length', arms < 1e-5 and R['stretch'].max() < 1e-3, 'rest bones differ %.6f, posed %.5f' % (arms, R['stretch'].max())); say('feet planted', R['feet'].max() < .002, 'largest shoe drift %.5f' % R['feet'].max())
say('wings unscaled', R['wscale'].max() < 1e-3 and same < 1e-5, 'scale error %.5f, mesh difference to base %.6f' % (R['wscale'].max(), same)); say('wing roots fixed', R['wroot'].max() < 1e-3, 'largest root move against the chest %.5f' % R['wroot'].max())
say('own blade off the face', R['face'].min() > 0, 'closest %.3f picture widths outside head, hair and glasses, F%02d' % (R['face'].min(), R['face'].argmin())); say('dark blade off the face', R['foe_face'].min() > 0, 'closest %.3f, F%02d' % (R['foe_face'].min(), R['foe_face'].argmin()))
say('blade contact', abs(bl[32]) < .01 and abs(bl[33]) < .01 and bl[31] > .02 and bl[34] > .02 and np.delete(bl, [32, 33]).min() > .02, 'F31 %.3f, F32 %.3f, F33 %.3f, F34 %.3f, closest elsewhere %.3f at F%02d' % (*bl[31:35], np.delete(bl, [32, 33]).min(), min((v, i) for i, v in enumerate(bl) if i not in (32, 33))[1])); say('dark blade off screen', not any(vis_foe[:8] + vis_foe[42:]) and vis_foe[18] and vis_foe[40], 'seen on F%s' % ('%02d-%02d' % (min(np.where(vis_foe)[0]), max(np.where(vis_foe)[0])) if any(vis_foe) else 'none'))
say('own blade above the planks', R['floor'].min() > .05, 'lowest %.2f' % R['floor'].min()); print('NOTE wing points inside the head: at most %.1f%% of a wing, F%02d' % (100 * R['wing_head'].max(), R['wing_head'].argmax()))
print(sum(out), 'of', len(out), 'passed'); sys.stdout.flush()
if BAD: os._exit(0)
assert all(out), 'a check failed'
