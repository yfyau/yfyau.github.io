"""Measures the saved still on the posed meshes: the checks of ../f18-test plus natural arms (armlook.py). Limits: brief (wrist, twist), accepted barista arms (elbow, turn, crease).
The rejected first still must fail:  blender -b ../f18-test/f18.blend --python-exit-code 1 -P f18_check.py

blender -b f18.blend --python-exit-code 1 -P f18_check.py                      the real check; any failure exits 1
blender -b f18.blend --python-exit-code 1 -P f18_check.py -- --bad             spoils the scene; exits 1 unless EVERY check fails
blender -b f18.blend --python-exit-code 1 -P f18_check.py -- --bad --strict    spoiled scene through the normal exit; must exit 1
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import armlook, solve as S, bee_build as bb, bee_rig
D = bpy.data; sc = bpy.context.scene; RIG = D.objects['BeeRig']; P = RIG.pose.bones; BAD = '--bad' in sys.argv; WINGS = [n + s for n in ('WingUp.', 'WingLo.') for s in 'LR']; R0 = .052; FLOOR = -.085
TOL = dict(gap=.012, press=.04, end=.10, between=.06, length=1e-3, inside=.03, sole=.01, wing=1e-3, blade=10., see=.25)
ARM = dict(wrist=30., twist=60., elbow=60., thin=.94, fat=1.06, turn=50., crease=20., hem=.08)
bee = [o.name for o in D.collections['Bee'].objects if o.type == 'MESH' and o.name.split('.')[0] not in ('Haori', 'Haori trim', 'Haori cap', 'Haori cap trim', 'Haori sleeve', 'Haori sleeve trim', 'Sash', 'Sash knot')]
with D.libraries.load(os.path.join(HERE, '..', '..', 'bee-base.blend')) as (a, b): names = [n for n in a.objects if n in bee or n == 'BeeRig']; missing = [n for n in a.objects if n not in D.objects and not n.startswith(('Camera', 'Key', 'Fill', 'Rim', 'Floor'))]; b.objects = list(names)
base = dict(zip(names, b.objects))
if BAD:
    for n in ('Katana hilt', 'Katana blade', 'Katana guard'): o = D.objects[n]; o.matrix_world = Matrix.Translation((-.45, .25, .45)) @ o.matrix_world @ Matrix.Rotation(math.radians(35), 4, 'X')
    P['WingUp.L'].scale = (1.05,) * 3; P['WingUp.R'].location = (.03, 0, 0); D.objects['Body'].data.vertices[0].co.x += .05
    m = P['head'].matrix.copy(); m.translation += Vector((0, -.25, -.55)); P['head'].matrix = m; P['root'].location.z += .06; P['upperarm.R'].scale.y = 1.7; bpy.context.view_layer.update()
if BAD:
    for n, ax, a in (('upperarm.L', 'X', -70), ('forearm.L', 'Z', 100), ('forearm.L', 'Y', 170), ('hand.L', 'X', 80)): P[n].matrix_basis = P[n].matrix_basis @ Matrix.Rotation(math.radians(a), 4, ax); bpy.context.view_layer.update()
    t = (P['forearm.L'].matrix.translation - P['upperarm.R'].matrix.translation).length; P['upperarm.R'].scale.y = 1.7 * t / (P['hand.R'].matrix.translation - P['upperarm.R'].matrix.translation).length; bpy.context.view_layer.update()
    m = P['upperarm.R'].matrix.copy(); a = m.translation.copy(); t = P['forearm.L'].matrix.translation - P['upperarm.R'].matrix.translation; P['upperarm.R'].matrix = Matrix.Translation(a) @ (P['hand.R'].matrix.translation - a).rotation_difference(t).to_matrix().to_4x4() @ Matrix.Translation(-a) @ m; bpy.context.view_layer.update()
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def posed(n):
    o = D.objects[n].evaluated_get(dg); m = o.to_mesh(); V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', V); N = np.empty_like(V); m.vertices.foreach_get('normal', N); W = np.array(o.matrix_world); f = [tuple(p.vertices) for p in m.polygons]; o.to_mesh_clear(); return S.ap(W, V.reshape(-1, 3)), f, N.reshape(-1, 3) @ np.linalg.inv(W[:3, :3])
G = {n: posed(n) for n in ('Arm.L', 'Arm.R', 'Head', 'Hair', 'Body', 'Glasses.rims', 'Glasses.metal', 'Haori', 'Katana hilt', 'Katana blade', 'Katana guard', 'Shoe.L', 'Shoe.R')}; T = {n: BVHTree.FromPolygons([tuple(v) for v in V], f) for n, (V, f, _) in G.items()}
def depth(V, n):
    """how far the deepest of these points lies inside mesh n; negative: smallest gap"""
    r = [T[n].find_nearest(Vector(v)) for v in V]; return max((q[3] if (Vector(v) - q[0]).dot(q[1]) < 0 else -q[3]) for v, q in zip(V, r))
M = {b.name: np.array(b.matrix) for b in P}; rest = {b.name: np.array(b.bone.matrix_local) for b in P}; C = M['chest'] @ np.linalg.inv(rest['chest']); HM = np.array(D.objects['Katana hilt'].matrix_world); out = []
def say(name, ok, note): out.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + ': ' + note)
hy = S.ap(np.linalg.inv(HM), G['Katana hilt'][0])[:, 1]; gy = S.ap(np.linalg.inv(HM), G['Katana guard'][0]); disc = gy[np.hypot(gy[:, 0], gy[:, 2]) > .15][:, 1].min(); butt = hy.min(); fist = {}; gap, press, thumbs = {}, {}, {}
for sd in 'LR':
    X0 = bee_rig.co(D.objects['Arm.' + sd]) * [1 if sd == 'L' else -1, 1, 1]; V = G['Arm.' + sd][0]; Q = S.ap(np.linalg.inv(HM), V); i = np.hypot(X0[:, 0] - S.BAR[0], X0[:, 2] - S.BAR[2]) < .24       # the fist, chosen on the rest mesh
    fist[sd] = (Q[i][:, 1].min(), Q[i][:, 1].max()); thumbs[sd] = Q[i & (X0[:, 1] < -.2)][:, 1].mean() - Q[i & (X0[:, 1] > .15)][:, 1].mean(); q = Q[i]
    r = np.hypot(q[:, 0], q[:, 2]) - R0; a = np.arctan2(q[:, 0], q[:, 2]); near = sorted([r[(a > t) & (a <= t + np.pi / 4)].min() if ((a > t) & (a <= t + np.pi / 4)).any() else 9 for t in np.arange(-np.pi, np.pi - .01, np.pi / 4)]); gap[sd], press[sd] = near[4], -r.min()
lead, rear = sorted('LR', key=lambda s: -sum(fist[s])); side = {'L': 'LEFT', 'R': 'RIGHT'}; e1, e2, mid = disc - fist[lead][1], fist[rear][0] - butt, fist[lead][0] - fist[rear][1]
say('one hand at the guard, one at the butt', abs(e1) < TOL['end'] and abs(e2) < TOL['end'] and mid > TOL['between'] and min(thumbs.values()) > .2, '%s fist %.3f from the guard, %s fist %.3f from the butt end, %.3f of hilt between them; thumb side towards the guard L %.2f R %.2f' % (side[lead], e1, side[rear], e2, mid, thumbs['L'], thumbs['R']))
say('both fists wrap the hilt', max(gap.values()) < TOL['gap'] and max(press.values()) < TOL['press'], 'largest gap on the best five of eight sides L %.3f R %.3f (minus: pressed in), deepest press L %.3f R %.3f, hilt radius %.3f' % (gap['L'], gap['R'], press['L'], press['R'], R0))
seg = lambda A, a, b: np.linalg.norm(A[b][:3, 3] - A[a][:3, 3]); L = {}; JO = 0.
for sd in 'LR':
    for a, b in (('upperarm.', 'forearm.'), ('forearm.', 'hand.'), ('thigh.', 'shin.'), ('shin.', 'foot.')): L[a + sd] = seg(M, a + sd, b + sd) / np.linalg.norm(np.array(base['BeeRig'].data.bones[b + sd].head_local) - np.array(base['BeeRig'].data.bones[a + sd].head_local)) - 1
    JO = max(JO, np.linalg.norm(M['upperarm.' + sd][:3, 3] - S.ap(C, rest['upperarm.' + sd][:3, 3])))
sq = max(abs(np.linalg.norm(M[n][:3, :3], axis=0) - 1).max() for n in M if not n.startswith('Wing')); say('bones keep the base length', max(map(abs, L.values())) < TOL['length'] and JO < TOL['length'] and sq < TOL['length'], 'arm and leg bones differ by at most %.5f of their length, shoulders off the chest %.5f, bone scale error %.5f' % (max(map(abs, L.values())), JO, sq))
diff = max(np.abs(bee_rig.co(D.objects[n]) - bee_rig.co(base[n])).max() if len(D.objects[n].data.vertices) == len(base[n].data.vertices) else 9. for n in base if n != 'BeeRig' and not n.startswith('Arm')); say('base meshes unchanged except the arms', diff < 1e-5 and not missing, '%d meshes compared, largest difference %.6f, missing %s' % (len(base) - 3, diff, missing or 'none'))
free = {sd: np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0]) > bb.SH[0] + .20 for sd in 'LR'}; d = {(sd, n): depth(G['Arm.' + sd][0][free[sd]][::3], n) for sd in 'LR' for n in ('Head', 'Hair', 'Body')}
say('arms and hands clear of head and body', max(d.values()) < TOL['inside'], 'deepest point inside, limit %.2f, minus is a gap: ' % TOL['inside'] + ', '.join('%s %s %.3f' % (*k, v) for k, v in d.items()) + ' (shoulder root, first .20 of the arm, not counted: it is joined to the body)')
x = depth(G['Arm.L'][0][free['L']][::3], 'Arm.R'); say('arms clear of each other', x < 0 and not T['Arm.L'].overlap(T['Arm.R']), 'smallest gap %.3f' % -x)
s = {(k, n): depth(G['Katana ' + k][0], n) for k in ('hilt', 'guard', 'blade') for n in ('Head', 'Body')}; hit = [k + '/' + n for k in ('hilt', 'guard', 'blade') for n in ('Head', 'Hair', 'Body') if T['Katana ' + k].overlap(T[n])]; say('sword clear of head and body', max(s.values()) < 0 and not hit, 'smallest gap %.3f, touching: %s' % (-max(s.values()), hit or 'none'))
so = {sd: G['Shoe.' + sd][0][:, 2].min() - FLOOR for sd in 'LR'}; flat = {sd: M['foot.' + sd][2, 3] - rest['foot.' + sd][2, 3] for sd in 'LR'}; say('feet on the floor', max(abs(v) for v in [*so.values(), *flat.values()]) < TOL['sole'] and G['Body'][0][:, 2].min() > FLOOR, 'sole to floor L %.4f R %.4f, belly %.2f above it' % (so['L'], so['R'], G['Body'][0][:, 2].min() - FLOOR))
ws = max(abs(np.linalg.norm(M[n][:3, :3], axis=0) - 1).max() for n in WINGS); wr = max(np.linalg.norm(M[n][:3, 3] - S.ap(C, rest[n][:3, 3])) for n in WINGS); say('wings unscaled', ws < TOL['wing'], 'scale error %.6f' % ws); say('wing roots fixed', wr < TOL['wing'], 'root error against the chest %.6f' % wr)
cam = sc.camera; S.CAM = np.array(cam.matrix_world.translation); S.RIGHT, S.UP, S.FWD = (np.array(cam.matrix_world)[:3, k] * g for k, g in ((0, 1), (1, 1), (2, -1))); S.LENS = cam.data.lens; face = S.screen(np.vstack([G[n][0] for n in ('Head', 'Hair', 'Glasses.rims', 'Glasses.metal')])); a = np.linspace(0, 2 * np.pi, 180, endpoint=False); U = np.stack([np.cos(a), np.sin(a)]); BV = G['Katana blade'][0]; own = np.vstack([BV[:-5] * (1 - t) + BV[5:] * t for t in (0, .5)] + [G['Katana guard'][0][gy[:, 1] > 0]]); k = (S.screen(own) @ U - (face @ U).max(0)).max(1).min(); say('blade and guard off the face', k > 0, 'closest %.3f picture widths outside the outline of head, hair and glasses' % k)
grip = S.screen(np.vstack([G['Katana hilt'][0], G['Katana guard'][0]] + [G['Arm.' + sd][0][np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0]) > bb.WR[0]] for sd in 'LR'])); part = {n: S.screen(posed(n)[0]) for n in ('Glasses.rims', 'Mouth', 'Nose')}
kk = {n: (grip[::4] @ U - (v @ U).max(0)).max(1).min() for n, v in part.items()}; say('hands and hilt off glasses, nose and mouth', min(kk.values()) > 0, 'picture widths clear: ' + ', '.join('%s %.3f' % v for v in kk.items()))
y = S.ap(np.linalg.inv(HM), BV)[:, 1]; p, t = BV[y < y.min() + .01].mean(0), BV[y > y.max() - .01].mean(0); v = np.diff(S.screen(np.array([p, t])), axis=0)[0]; ang = math.degrees(math.atan2(-v[1], v[0])); w = HM[:3, 1]; ha = math.degrees(math.atan2(w @ S.UP, w @ S.RIGHT)); tip = S.screen(t[None])[0]; say('blade about level, to screen right', abs(ang) < TOL['blade'] and v[0] > .2 and (tip > 0).all() and (tip < 1).all(), 'guard to tip %.1f degrees up (hilt axis %.1f), length %.2f of the picture, tip at %.2f, %.2f' % (ang, ha, np.linalg.norm(v), *tip))
r = {sd: armlook.measure(sd) for sd in 'LR'}; w = lambda f, k, p='%.0f': ' '.join(sd + ' ' + p % f(r[sd][k]) for sd in 'LR'); tw = {sd: abs(r[sd]['roll_elbow'] + r[sd]['roll_wrist']) for sd in 'LR'}; one = lambda v: v
say('elbows point down and out', min(r[sd][k] for sd in 'LR' for k in ('down', 'out')) > 0, 'elbow off the line shoulder to wrist: down %s, out %s' % (w(one, 'down', '%.2f'), w(one, 'out', '%.2f')))
say('elbow bend', max(r[sd]['elbow'] for sd in 'LR') < ARM['elbow'], w(one, 'elbow') + ' degrees, limit %.0f' % ARM['elbow']); say('wrist bend', max(r[sd]['wrist'] for sd in 'LR') < ARM['wrist'], w(one, 'wrist') + ' degrees, limit %.0f' % ARM['wrist'])
say('forearm twist', max(tw.values()) < ARM['twist'], 'upper arm to hand: L %.0f R %.0f degrees, limit %.0f' % (tw['L'], tw['R'], ARM['twist'])); say('arm keeps its thickness', min(r[sd]['thin'] for sd in 'LR') > ARM['thin'] and max(r[sd]['fat'] for sd in 'LR') < ARM['fat'], 'thinnest %s, thickest %s of the T-pose' % (w(one, 'thin', '%.2f'), w(one, 'fat', '%.2f')))
say('no corner or crease', max(r[sd]['turn'] for sd in 'LR') < ARM['turn'] and max(r[sd]['crease'] for sd in 'LR') < ARM['crease'], 'sharpest turn within .20 of arm %s degrees (limit %.0f), sharpest edge %s (limit %.0f)' % (w(one, 'turn'), ARM['turn'], w(one, 'crease'), ARM['crease']))
hem = {}
for sd in 'LR':
    n = [k + sd for k in ('Haori sleeve trim.', 'Haori cap trim.') if k + sd in D.objects][0]; V = posed(n)[0]; hem[sd] = max(T['Arm.' + sd].find_nearest(Vector(v))[3] for v in V)
say('sleeve opening fits the arm', max(hem.values()) < ARM['hem'], 'widest from arm to outside of the trim L %.3f R %.3f, limit %.2f' % (hem['L'], hem['R'], ARM['hem']))
see = {}
for sd in 'LR':          # front-facing arm points the lens really sees, slice by slice from the sleeve to the wrist, then the fist
    V, _, N = G['Arm.' + sd]; X0 = np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0]); e = np.r_[np.linspace(bb.SH[0] + .34, bb.WR[0], 8), 2.3]; r = []
    for lo, hi in zip(e, e[1:]):
        i = np.where((X0 >= lo) & (X0 < hi))[0]; to = S.CAM - V[i]; to /= np.linalg.norm(to, axis=1)[:, None]; i, to = i[(N[i] * to).sum(1) > .2], to[(N[i] * to).sum(1) > .2]; i, to = i[::max(1, len(i) // 150)], to[::max(1, len(to) // 150)]
        r.append(np.mean([not sc.ray_cast(dg, Vector(V[j] + u * .012), Vector(u), distance=9.)[0] for j, u in zip(i, to)]) if len(i) else 0.)
    see[sd] = r
say('each arm visible from sleeve to hand', min(min(r) for r in see.values()) > TOL['see'], 'seen share per slice, sleeve to fist: ' + ', '.join(sd + ' ' + ' '.join('%.2f' % v for v in see[sd]) for sd in 'LR'))
for sd in 'LR': A_, f_, _ = G['Arm.' + sd]; X0 = np.abs(bee_rig.co(D.objects['Arm.' + sd])[:, 0]); h = [X0[list(f_[i])].mean() for i, _ in T['Arm.' + sd].overlap(T['Haori'])]; h = [x for x in h if x > bb.SH[0] + .20]; print('NOTE rough coat, %s arm: ' % sd + ('touches it from %.2f to %.2f along the arm (elbow %.2f, wrist %.2f)' % (min(h), max(h), bb.EL[0], bb.WR[0]) if h else 'clear of it beyond the sleeve'))
hz = S.ap(HM, [0, 0, 0])[2]; ch = G['Head'][0][:, 2].min(); print('NOTE hilt centre z %.2f, underside of the head z %.2f, shoulders z %.2f / %.2f, chest turned %.0f degrees' % (hz, ch, M['upperarm.L'][2, 3], M['upperarm.R'][2, 3], math.degrees(math.atan2(C[1, 0], C[0, 0]))))
print('NOTE hand at the guard: ' + side[lead])
print(sum(out), 'of', len(out), 'passed'); sys.stdout.flush()
if BAD and '--strict' not in sys.argv: assert not any(out), 'a check missed the spoiled scene'; print('SPOILED SCENE: every check failed, as it should')
else: assert all(out), 'a check failed'
