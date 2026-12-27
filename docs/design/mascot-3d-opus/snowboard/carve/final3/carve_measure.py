"""Hands, clearances and overlaps of single frames, on the posed meshes: called by carve_ride_build.py --measure, or
blender -b carve_ride.blend -P carve_measure.py -- 24,63. World: z = 0 is the snow."""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def mesh(n):
    e = bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T)
    M = np.array(e.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); T = T.reshape(-1, 3); return V, BVHTree.FromPolygons(V.tolist(), T.tolist())
RAYS = [Vector(d).normalized() for d in np.random.default_rng(1).normal(size=(5, 3))]
def inside(t, v):
    k = 0
    for d in RAYS:
        o, n = v.copy(), 0
        while n < 40:
            h = t.ray_cast(o, d)
            if h[0] is None: break
            n += 1; o = h[0] + d * 1e-4
        k += n % 2
    return k > 2
def depth(a, b):
    r = 0.
    for (P, _), (Q, t) in ((a, b), (b, a)):
        P = P[((P > Q.min(0)) & (P < Q.max(0))).all(1)]
        for v in P[::max(1, len(P) // 900)]:
            v = Vector(v); d = t.find_nearest(v)[3]
            if d > r and inside(t, v): r = d
    return r
def report(frames, logs=None):
    sc = bpy.context.scene; D = bpy.data.objects
    names = ['Helmet', 'Head', 'Goggles frame', 'Jacket', 'Trousers', 'Mitt.L', 'Mitt.R', 'WingUp.L', 'WingUp.R', 'WingLo.L', 'WingLo.R', 'Antenna.L', 'Antenna.R', 'Boot.L', 'Boot.R', 'Board']
    pairs = [('Mitt.L', b) for b in ('Trousers', 'Jacket', 'Boot.L', 'Board', 'Head', 'Helmet')] + [('Mitt.R', b) for b in ('Trousers', 'Jacket', 'Boot.R', 'Board', 'Head', 'Helmet')] + [('Trousers', 'Board'), ('Jacket', 'Board'), ('Jacket', 'Helmet'), ('Jacket', 'Head'), ('Jacket', 'Boot.L'), ('Jacket', 'Boot.R'), ('Boot.L', 'Boot.R'), ('Trousers', 'Helmet'), ('Goggles frame', 'Jacket')]
    pairs += [(w + s, b) for w in ('WingUp.', 'WingLo.') for s in 'LR' for b in ('Helmet', 'Jacket', 'Trousers', 'Mitt.' + s, 'Board')]
    for f in frames:
        sc.frame_set(f); E = {n: mesh(n) for n in names}; down, free = ('R', 'L') if f < sc.frame_end / 2 else ('L', 'R'); print('--- frame %d: palm on the snow %s, free hand %s' % (f, down, free))
        if logs: print('  arms', logs[f]['ik'], '| legs x%.2f' % logs[f]['long'])
        o = D['Mitt.' + down]; rest = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', rest); rest = rest.reshape(-1, 3); nn = np.empty(len(rest) * 3, np.float32); o.data.vertices.foreach_get('normal', nn); nn = nn.reshape(-1, 3); s = 1 if down == 'L' else -1
        x = rest[:, 0] * s; P = E['Mitt.' + down][0]; y = rest[:, 1]
        for n, k in (('heel of the hand', (x > 2.02) & (x < 2.18) & (abs(y) < .15)), ('middle of the palm', (x > 2.28) & (x < 2.45) & (abs(y) < .15)), ('fingers', (x > 2.55) & (x < 2.72) & (abs(y) < .2)), ('front edge', (y > .15) & (x > 2.2) & (x < 2.6)), ('thumb', (y < -.40))):
            k = k & (nn[:, 2] < -.9); print('  gap %-18s lowest %+.3f median %+.3f highest %+.3f' % (n, P[k, 2].min(), np.median(P[k, 2]), P[k, 2].max()))
        V, t = E['Mitt.' + free]; o = D['Mitt.' + free]; o.data.vertices.foreach_get('co', rest.ravel()) if 0 else None; d = np.array([E['Trousers'][1].find_nearest(Vector(v))[3] for v in V[::5]]); print('  free hand to trousers: nearest %.3f, a tenth of the mitt within %.3f' % (d.min(), np.percentile(d, 10)))
        B = D['BeeRig']; at = lambda b: np.array(B.matrix_world @ B.pose.bones[b].head); W = np.array(D['Rider'].matrix_world); u = W[:3, 0] / np.linalg.norm(W[:3, 0]); mid = (at('foot.L') + at('foot.R')) / 2; half = (at('foot.L') - at('foot.R')) @ u / 2
        print('  towards the nose, 1 = front foot: hips %.2f chest %.2f head %.2f' % tuple(((at(b) - mid) @ u) / half for b in ('hips', 'chest', 'head')), '| trunk %.0f deg above the snow' % np.degrees(np.arcsin((at('head') - at('hips'))[2] / np.linalg.norm(at('head') - at('hips')))))
        print('  lowest z:', ', '.join('%s %.2f' % (n, E[n][0][:, 2].min()) for n in names)); q = {'%s/%s' % p: depth(E[p[0]], E[p[1]]) for p in pairs}; print('  overlaps:', ', '.join('%s %.3f' % i for i in q.items() if i[1] > .004) or 'none')
        c = sc.camera; C = np.array(c.matrix_world.inverted()); m = np.vstack([E[n][0] for n in names]) @ C[:3, :3].T + C[:3, 3]; m = m[:, :2] / -m[:, 2:] * c.data.lens / 36 + .5; print('  picture: x %.2f..%.2f y %.2f..%.2f' % (m[:, 0].min(), m[:, 0].max(), m[:, 1].min(), m[:, 1].max()), flush=True)
if __name__ == '__main__': report([int(x) for x in sys.argv[sys.argv.index('--') + 1].split(',')])
