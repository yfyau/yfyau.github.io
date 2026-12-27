"""blender -b snowboard.blend --python-exit-code 1 -P snowboard_check.py : overlaps, contacts, riding posture and rig binding, measured on the posed meshes."""
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data.objects; RAYS = [Vector(d).normalized() for d in np.random.default_rng(1).normal(size=(25, 3))]; bad = []
def ev(n):
    dg = bpy.context.evaluated_depsgraph_get(); e = D[n].evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T)
    M = np.array(D['Rider'].matrix_world.inverted() @ e.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); T = T.reshape(-1, 3); return V, BVHTree.FromPolygons(V.tolist(), T.tolist())      # in rider space: deck top at z = 0
def inside(t, v):
    k = 0
    for d in RAYS:
        o, n = v.copy(), 0
        while n < 40:
            h = t.ray_cast(o, d)
            if h[0] is None: break
            n += 1; o = h[0] + d * 1e-4
        k += n % 2
    return k > 12
def depth(a, b):
    """deepest point of either mesh inside the other"""
    r = 0.
    for (P, _), (Q, t) in ((a, b), (b, a)):
        P = P[((P > Q.min(0)) & (P < Q.max(0))).all(1)]
        for v in P[::max(1, len(P) // 2500)]:
            v = Vector(v); d = t.find_nearest(v)[3]
            if d > r and inside(t, v): r = d
    return r
def say(ok, text): print(('OK   ' if ok else 'FAIL ') + text); bad.extend([] if ok else [text])
E = {o.name: ev(o.name) for o in D if o.type == 'MESH' and o.name not in ('Backdrop',) and not o.name.startswith('Snow')}
# wing roots are set a little into the jacket on purpose
pairs = [('Head', 'Jacket'), ('Head', 'Helmet'), ('Head', 'Goggles frame'), ('Helmet', 'Jacket'), ('Goggles frame', 'Jacket'), ('Trousers', 'Board')] + [(a + s, b) for s in 'LR' for a, b in (('Mitt.', 'Trousers'), ('Binding.', 'Trousers'), ('Mitt.', 'Board'), ('WingUp.', 'Helmet'), ('WingLo.', 'Jacket'), ('WingUp.', 'Jacket'), ('Antenna.', 'Helmet'), ('Boot.', 'Board'), ('Eye.pupil.', 'Goggles lens'))]
for a, b in pairs: d = depth(E[a], E[b]); lim = .05 if a.startswith('Wing') and b == 'Jacket' else .004; say(d <= lim, 'overlap %s / %s: %.3f' % (a, b, d))
lens = E['Goggles lens'][1]
for s in 'LR':
    g = min(lens.find_nearest(Vector(v))[3] for v in E['Eye.pupil.' + s][0][::7]); say(g > .05, 'eye %s to lens: %.3f' % (s, g))
    z = E['Boot.' + s][0][:, 2].min(); say(0 < z < .06, 'boot %s sole above the deck, on its base plate: %.3f' % (s, z))
for s in 'LR':      # a wing should start at the jacket, not in the air
    for w in ('WingUp.', 'WingLo.'): g = min(E['Jacket'][1].find_nearest(Vector(v))[3] for v in E[w + s][0][::5]); say(g < .01, '%s%s to jacket gap: %.3f' % (w, s, g))
# riding posture, measured on the meshes and bones, seen from above the deck; angles from straight across the board, + towards the nose
def axis(P): q = P[:, :2] - P[:, :2].mean(0); w, v = np.linalg.eigh(q.T @ q); return v[:, 1]
u = axis(E['Board'][0]); u = u * np.sign(u[0]); out = np.array([u[1], -u[0]]); B = D['BeeRig'].pose.bones; hd = lambda n: np.array(B[n].head)
def ang(v): v = np.asarray(v)[:2]; return np.degrees(np.arctan2(v @ u, v @ out))
for s, want in (('L', 12), ('R', -12)):
    t = axis(E['Boot.' + s][0]); t = t * np.sign(t @ out); say(abs(ang(t) - want) < 1, '%s boot angle: %+.1f' % ('front' if s == 'L' else 'back', ang(t)))
    a = ang(hd('shin.' + s) - hd('foot.' + s)); say(abs(a - want) < 8, 'knee %s tracks over the toes: %+.1f' % (s, a)); v = (hd('thigh.' + s) - hd('shin.' + s), hd('foot.' + s) - hd('shin.' + s)); print('     knee %s bent %.0f' % (s, 180 - np.degrees(np.arccos(v[0] @ v[1] / np.linalg.norm(v[0]) / np.linalg.norm(v[1])))))
for n, b in (('hips', 'thigh.'), ('shoulders', 'upperarm.')): v = (hd(b + 'L') - hd(b + 'R'))[:2]; a = np.degrees(np.arctan2(v @ out, v @ u)); say(abs(a) < 6, '%s in line with the board: %+.1f off' % (n, a))
v = np.array(B['head'].matrix @ B['head'].bone.matrix_local.inverted())[:3, :3] @ [0, -1, 0]; print('     head turned %+.1f towards the nose' % ang(v))
r = [E[w + s][0][np.argsort(np.linalg.norm(E[w + s][0] - hd(w + s), axis=1))[:10]].mean(0) for w in ('WingUp.', 'WingLo.') for s in 'LR']; g = max(np.linalg.norm(a - b) for a in r for b in r); say(g < .45, 'wing roots together: %.2f apart at most' % g)
for n in E:
    o = D[n]; r = o
    while r.parent: r = r.parent
    if r.name != 'Rider': say(False, n + ' does not follow the Rider')
err = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file] + [l.filepath for l in bpy.data.libraries]; say(not err, 'no external files %s' % err); print('vertices', sum(len(o.data.vertices) for o in D if o.type == 'MESH')); assert not bad, '%d checks failed' % len(bad); print('ALL OK')
