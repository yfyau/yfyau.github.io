"""blender -b carve.blend --python-exit-code 1 -P carve_check.py : overlaps, stance, boots, edge angle, hand on the snow, clearance and cropping, measured on the posed meshes.

The overlap test and its limits are those of ../snowboard_check.py, with more pairs. One riding rule is replaced: there the shoulders stay
in line with the board, here the chest is meant to open towards the nose, so the shoulders have a range of their own.
"""
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data.objects; RAYS = [Vector(d).normalized() for d in np.random.default_rng(1).normal(size=(25, 3))]; bad = []; RW = np.array(D['Rider'].matrix_world); sc = bpy.context.scene
def ev(n):
    """rider space: deck top at z = 0"""
    dg = bpy.context.evaluated_depsgraph_get(); e = D[n].evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T)
    M = np.array(D['Rider'].matrix_world.inverted() @ e.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); T = T.reshape(-1, 3); return V, BVHTree.FromPolygons(V.tolist(), T.tolist())
def world(P): return P @ RW[:3, :3].T + RW[:3, 3]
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
    r = 0.
    for (P, _), (Q, t) in ((a, b), (b, a)):
        P = P[((P > Q.min(0)) & (P < Q.max(0))).all(1)]
        for v in P[::max(1, len(P) // 2500)]:
            v = Vector(v); d = t.find_nearest(v)[3]
            if d > r and inside(t, v): r = d
    return r
def say(ok, text): print(('OK   ' if ok else 'FAIL ') + text, flush=True); bad.extend([] if ok else [text])
SNOW = [o.name for o in D if o.type == 'MESH' and o.name.startswith('Snow')]; E = {o.name: ev(o.name) for o in D if o.type == 'MESH' and o.name != 'Backdrop' and o.name not in SNOW}
pairs = [('Head', 'Jacket'), ('Head', 'Helmet'), ('Head', 'Goggles frame'), ('Helmet', 'Jacket'), ('Goggles frame', 'Jacket'), ('Goggles clips', 'Jacket'), ('Trousers', 'Board'), ('Jacket', 'Board'), ('Mitt.L', 'Mitt.R')]
pairs += [(a + s, b) for s in 'LR' for a, b in (('Mitt.', 'Trousers'), ('Binding.', 'Trousers'), ('Mitt.', 'Board'), ('WingUp.', 'Helmet'), ('WingLo.', 'Jacket'), ('WingUp.', 'Jacket'), ('Antenna.', 'Helmet'), ('Boot.', 'Board'), ('Eye.pupil.', 'Goggles lens'),
                                                 ('Mitt.', 'Head'), ('Mitt.', 'Helmet'), ('Mitt.', 'Boot.' + s), ('Mitt.', 'WingUp.' + s), ('Mitt.', 'WingLo.' + s), ('WingLo.', 'Helmet'), ('Boot.', 'Jacket'), ('Binding.', 'Jacket'), ('Binding straps.', 'Jacket'), ('Binding straps.', 'Trousers'))]
# the cuffs are modelled over the ankle straps, .16 and .19 deep in the accepted riding scene; that is the reference for the .20 here
for a, b in pairs: d = depth(E[a], E[b]); lim = .05 if a.startswith('Wing') and b == 'Jacket' else .20 if a.startswith('Binding straps') and b == 'Trousers' else .004; say(d <= lim, 'overlap %s / %s: %.3f' % (a, b, d))
lens = E['Goggles lens'][1]
for s in 'LR':
    g = min(lens.find_nearest(Vector(v))[3] for v in E['Eye.pupil.' + s][0][::7]); say(g > .05, 'eye %s to lens: %.3f' % (s, g))
    z = E['Boot.' + s][0][:, 2].min(); say(0 < z < .06, 'boot %s sole above the deck, on its base plate: %.3f' % (s, z))
    b, k = E['Boot.' + s][0], E['Binding.' + s][0]; c = b[b[:, 2] < .4][:, :2]; say((c.min(0) > k[:, :2].min(0) - .25).all() and (c.max(0) < k[:, :2].max(0) + .25).all(), 'boot %s sits in its binding, centres %.2f apart' % (s, np.linalg.norm((c.min(0) + c.max(0) - k[:, :2].min(0) - k[:, :2].max(0)) / 2)))
    for w in ('WingUp.', 'WingLo.'): g = min(E['Jacket'][1].find_nearest(Vector(v))[3] for v in E[w + s][0][::5]); say(g < .01, '%s%s to jacket gap: %.3f' % (w, s, g))
def axis(P): q = P[:, :2] - P[:, :2].mean(0); w, v = np.linalg.eigh(q.T @ q); return v[:, 1]
u = axis(E['Board'][0]); u = u * np.sign(u[0]); out = np.array([u[1], -u[0]]); B = D['BeeRig'].pose.bones; hd = lambda n: np.array(B[n].head)
def ang(v): v = np.asarray(v)[:2]; return np.degrees(np.arctan2(v @ u, v @ out))
for s, want in (('L', 12), ('R', -12)):
    t = axis(E['Boot.' + s][0]); t = t * np.sign(t @ out); say(abs(ang(t) - want) < 1, '%s boot angle: %+.1f' % ('front' if s == 'L' else 'back', ang(t)))
    a = ang(hd('shin.' + s) - hd('foot.' + s)); say(abs(a - want) < 8, 'knee %s tracks over the toes: %+.1f' % (s, a)); v = (hd('thigh.' + s) - hd('shin.' + s), hd('foot.' + s) - hd('shin.' + s)); k = 180 - np.degrees(np.arccos(v[0] @ v[1] / np.linalg.norm(v[0]) / np.linalg.norm(v[1]))); say(k > 90, 'knee %s deeply bent: %.0f (riding: %d)' % (s, k, dict(L=73, R=79)[s]))
v = (hd('thigh.L') - hd('thigh.R'))[:2]; a = np.degrees(np.arctan2(v @ out, v @ u)); say(abs(a) < 6, 'hips in line with the board: %+.1f off' % a)
v = (hd('upperarm.L') - hd('upperarm.R'))[:2]; a = -np.degrees(np.arctan2(v @ out, v @ u)); say(10 < a < 35, 'chest opens towards the nose: %+.1f' % a)
r = [E[w + s][0][np.argsort(np.linalg.norm(E[w + s][0] - hd(w + s), axis=1))[:10]].mean(0) for w in ('WingUp.', 'WingLo.') for s in 'LR']; g = max(np.linalg.norm(a - b) for a in r for b in r); say(g < .45, 'wing roots together: %.2f apart at most' % g)
# the carve, in world space: z = 0 is the snow
P = E['Board'][0]; mid = P[(np.abs(P[:, 0]) < 1.3) & (np.abs(P[:, 2]) < .002)]; n = np.linalg.svd(world(mid) - world(mid).mean(0), full_matrices=False)[2][2]; edge = np.degrees(np.arccos(abs(n[2]))); say(55 <= edge <= 65, 'board on edge, measured on the deck: %.1f' % edge)
z = world(P)[:, 2]; W = world(mid); say(-.2 < z.min() < 0, 'edge cuts the snow, deepest point %.3f' % z.min()); toe = W[mid[:, 1] < -.5][:, 2].max(); heel = W[mid[:, 1] > .5][:, 2].min(); say(toe < .12 and heel > .8, 'toe edge down (%.2f), heel edge up (%.2f)' % (toe, heel))
lean = lambda b: np.degrees(np.arccos((RW[:3, :3] @ np.array(B[b].matrix @ B[b].bone.matrix_local.inverted())[:3, :3])[2, 2])); say(45 < lean('chest') < 70 and 45 < lean('hips') < 70, 'body inclined into the turn: hips %.0f, chest %.0f from vertical; head %.0f' % (lean('hips'), lean('chest'), lean('head')))
f = (RW[:3, :3] @ np.array(B['head'].matrix @ B['head'].bone.matrix_local.inverted())[:3, :3]) @ [0, -1, 0]; go = RW[:3, 0]; cam = np.array(sc.camera.matrix_world)[:3, 3] - world(hd('head')); cam = cam / np.linalg.norm(cam); say(go[0] > .7, 'rides towards picture right, %.0f degrees towards the viewer' % np.degrees(np.arctan2(-go[1], go[0]))); t = np.degrees(np.arctan2(f[0], -f[1]) - np.arctan2(cam[0], -cam[1])); say(f @ cam > .80 and t > 15, 'face turned %.0f degrees from the camera towards the travel, still visible (%.0f off in all)' % (t, np.degrees(np.arccos(f @ cam))))
G = D['Snow ground']; V = np.empty(len(G.data.vertices) * 3, np.float32); G.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); from mathutils.kdtree import KDTree
K = KDTree(len(V)); [K.insert((x, y, 0), i) for i, (x, y, _) in enumerate(V)]; K.balance(); over = lambda P: np.array([p[2] - V[K.find((p[0], p[1], 0))[1], 2] for p in P[np.argsort(P[:, 2])[:400]]]).min()
g = over(world(E['Mitt.R'][0])); say(-.12 < g < .02, 'inside hand on the snow, lowest point %+.3f' % g)
for n in ('Helmet', 'Goggles frame', 'Jacket', 'Trousers', 'Mitt.L'): g = over(world(E[n][0])); say(g > .05, '%s clear of the snow by %.2f' % (n, g))
h = world((hd('thigh.L') + hd('thigh.R'))[None] / 2)[0, 2]; say(h < 1.44, 'hips low: %.2f above the snow (riding: %.2f above the deck)' % (h, 1.64))
# cropping: everything solid keeps a margin, loose snow stays inside, and the snow surface has faded out before the edge of the picture
from bpy_extras.object_utils import world_to_camera_view as w2c
cm = np.array(sc.camera.matrix_world.inverted()); fx = sc.camera.data.lens / 36; sh = np.array([sc.camera.data.shift_x, sc.camera.data.shift_y])
def pic(P): q = P @ cm[:3, :3].T + cm[:3, 3]; return q[:, :2] / -q[:, 2:] * fx - sh + .5
p = Vector(world(hd('head'))); t = w2c(sc, sc.camera, p); assert np.abs(pic(np.array(p)[None])[0] - np.array(t)[:2]).max() < 1e-4
A = {n: pic(world(E[n][0])) for n in E}; q = np.vstack(list(A.values())); m = min(q.min(), 1 - q.max()); say(m > .03, 'bee and board inside the picture, smallest margin %.3f' % m)
for n in SNOW:
    if n == 'Snow ground': continue
    M = np.array(D[n].matrix_world); V_ = np.empty(len(D[n].data.vertices) * 3, np.float32); D[n].data.vertices.foreach_get('co', V_); q = pic(V_.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); m = min(q.min(), 1 - q.max()); say(m > .005, '%s inside the picture, margin %.3f' % (n, m))
a = np.empty(len(V), np.float32); G.data.attributes['fade'].data.foreach_get('value', a); q = pic(V); e = np.minimum(q, 1 - q).min(1); e = a[(e < .01) & (e > -.02)]; say(len(e) == 0 or e.max() < .05, 'snow surface faded out at the edge of the picture: %.3f' % (e.max() if len(e) else 0))
for n in E:
    o = D[n]
    while o.parent: o = o.parent
    if o.name != 'Rider': say(False, n + ' does not follow the Rider')
err = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file] + [l.filepath for l in bpy.data.libraries]; say(not err, 'no external files %s' % err); print('vertices', sum(len(o.data.vertices) for o in D if o.type == 'MESH')); assert not bad, '%d checks failed' % len(bad); print('ALL OK')
