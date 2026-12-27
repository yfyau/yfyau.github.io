"""blender -b barista.blend --python-exit-code 1 -P barista_check.py [-- --frames 0,9,18] : contacts and overlaps on the posed meshes."""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; sc = bpy.context.scene; N = sc.frame_end + 1
fr = [int(x) for x in argv[argv.index('--frames') + 1].split(',')] if '--frames' in argv else list(range(0, N, 6)); D = bpy.data.objects
names = ['Arm.L', 'Arm.R', 'Head', 'Hair', 'Body', 'Apron', 'WingUp.L', 'WingUp.R', 'WingLo.L', 'WingLo.R', 'Cup', 'Pitcher', 'Milk stream', 'Coffee', 'Counter', 'Glasses.rims'] ; names = [n for n in names if n in D]
for o in D:      # only the measured meshes are evaluated, and without the cosmetic smoothing of hidden ones
    if o.type == 'MESH' and o.name not in names: o.hide_viewport = True
def ev(n, dg):
    e = D[n].evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T)
    M = np.array(e.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); return V, T.reshape(-1, 3)
RAYS = [Vector(d).normalized() for d in ((.31, .52, .79), (-.71, .23, .66), (.12, -.93, .35))]
MORE = [Vector(d).normalized() for d in np.random.default_rng(1).normal(size=(24, 3))]
def inside(t, v):
    """two of three rays leave through an odd number of walls, and so do most of 24 more (a ray that grazes a seam can miscount); does not depend on normals, and survives the open neck of the head"""
    return odd(t, v, RAYS) >= 2 and odd(t, v, MORE) > 12
def odd(t, v, rays):
    k = 0
    for d in rays:
        o, n = v.copy(), 0
        while n < 40:
            h = t.ray_cast(o, d)
            if h[0] is None: break
            n += 1; o = h[0] + d * 1e-4
        k += n % 2
    return k
def depth(P, t):
    """how far the deepest point of P sits inside mesh t (0 when apart)"""
    lo, hi = t[0].min(0), t[0].max(0); Q = P[((P > lo) & (P < hi)).all(1)]; d = 0.
    for v in Q[::max(1, len(Q) // 1500)]:
        v = Vector(v); r = t[2].find_nearest(v)[3]
        if r > d and inside(t[2], v): d = r
    return d
PAIRS = [('Cup', 'Pitcher', .0), ('Arm.R', 'Head', .0), ('Arm.L', 'Head', .0), ('Arm.R', 'Cup', .0), ('Pitcher', 'Head', .0), ('Cup', 'Apron', .0), ('Cup', 'Body', 0.), ('Pitcher', 'Apron', .0), ('Cup', 'Counter', 0.), ('Pitcher', 'Counter', 0.), ('WingUp.L', 'Head', 0.), ('WingUp.R', 'Head', 0.), ('WingUp.L', 'Hair', 0.), ('WingUp.R', 'Hair', 0.), ('Arm.L', 'WingUp.L', 0.), ('Arm.R', 'WingUp.R', 0.), ('Body', 'Apron', 0.), ('Arm.L', 'Counter', 0.)]
worst = {p[:2]: (0., None) for p in PAIRS}; grip = {'Arm.L': [], 'Arm.R': []}; fall = []; fore = {'Arm.L': 0., 'Arm.R': 0.}; root = {}
for f in fr:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); E = {}
    for n in names: V, T = ev(n, dg); E[n] = (V, T, BVHTree.FromPolygons(V.tolist(), T.tolist()))
    for a, b, _ in PAIRS:
        d = max(depth(E[a][0], E[b]), depth(E[b][0], E[a]))
        if d > worst[a, b][0]: worst[a, b] = (d, f)
    for a, v in (('Arm.L', 'Cup'), ('Arm.R', 'Pitcher')):
        # the handle should sit in the fist: at least two sides of the bar touched, and never deep in a finger
        P = E[a][0]; near = np.array([E[v][2].find_nearest(Vector(p))[3] for p in P[::9]]); grip[a].append((int((near < .012).sum()), depth(P, E[v]), depth(E[v][0], E[a])))
    for a in fore:
        x = np.abs(np.array([v.co.x for v in D[a].data.vertices])) if a not in root else root[a]; root[a] = x; fore[a] = max(fore[a], depth(E[a][0][x > 1.0], E['Body']), depth(E[a][0][x > 1.0], E['Apron']))
    for s in 'LR':
        w = E['WingUp.' + s][0]; fall_ = min(E['Body'][2].find_nearest(Vector(p))[3] for p in w[np.argsort(np.abs(w[:, 0]))[:80]]); root.setdefault('gap' + s, []).append(fall_)
    s = E['Milk stream'][0]; ext = np.ptp(s[:, 2])
    if ext > .2: fall.append((f, round(float(s[:, 2].min() - np.interp(0, [0, 1], [E['Coffee'][0][:, 2].mean()] * 2)), 3), round(min(E['Pitcher'][2].find_nearest(Vector(p))[3] for p in s[:64]), 3)))
print('frames', fr); bad = 0
for k, (d, f) in worst.items():
    if d > .004: print('OVERLAP %s / %s: %.3f at frame %s' % (*k, d, f)); bad += 1
print('no overlap in the other %d pairs' % (len(worst) - bad))
for a, g in grip.items(): print('GRIP %s: contact points min %d; hand into prop max %.3f, prop into hand max %.3f' % (a, min(x[0] for x in g), max(x[1] for x in g), max(x[2] for x in g)))
print('forearms into body or apron:', {k: round(v, 3) for k, v in fore.items()}); print('wing root to body gap:', {k: round(max(root['gap' + k]), 3) for k in 'LR'}); print('stream (frame, end below the surface, start from the lip):', fall)
err = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file] + [l.filepath for l in bpy.data.libraries]
assert not bad, 'props or limbs overlap'; assert not err, err; assert all(x[0] > 40 for g in grip.values() for x in g), 'a hand has left its handle'
assert max(root['gapL'] + root['gapR']) < .01, 'a wing root is off the body'
POUR_END = 96      # from here the tail of the milk falls free of the lip
assert all(-.03 < d < -.01 and (l < .005 or f >= POUR_END) for f, d, l in fall), 'the stream misses the lip or the coffee'; print('OK')
