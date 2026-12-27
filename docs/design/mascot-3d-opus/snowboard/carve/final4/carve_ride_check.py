"""blender -b carve_ride.blend --python-exit-code 1 -P carve_ride_check.py [-- --frames 0,5,10 | --part 0/4] : every frame of the loop, measured on the posed meshes.

Overlap test and limits are those of ../../snowboard_check.py, with more pairs. --part shares the frames between several runs; the seam, snow and
timing tests cover the whole loop in every run unless --part is not 0. World: z = 0 is the snow. Added to the check of ../final: the snow has to be there,
the palm lies flat while its shoulder is low enough, the other hand rests on its thigh, and no bone snaps from one frame to the next.
The wings have to be those of bee-base.blend in points, size and root; they come out through the jacket, so only their outer part is tested against it.
"""
import bpy, os, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data.objects; sc = bpy.context.scene; N = sc.frame_end + 1; RAYS = [Vector(d).normalized() for d in np.random.default_rng(1).normal(size=(9, 3))]; bad = []
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; get = lambda k: argv[argv.index(k) + 1] if k in argv else None
part, parts = map(int, (get('--part') or '0/1').split('/')); frames = [int(x) for x in get('--frames').split(',')] if get('--frames') else list(range(part, N, parts))
# Accepted overlap, printed as KNOWN and not counted as a failure; anything deeper, or in another frame, fails. The back of the helmet lies in the jacket collar when he looks up
# on the toe side. It was .086 in the stills approved for ../final2, comes from the approved pose of the head, and cannot be seen.
KNOWN = {('Helmet', 'Jacket'): (.085, range(17, 34))}
# The base wings, which may only turn: where the head leans back over them no rotation keeps them clear. Depths are the measured ones, rounded up.
KNOWN.update({
    ('WingLo.L', 'Helmet'): (0.043, {*range(16, 23)}),
    ('WingLo.L', 'Trousers'): (0.331, {*range(13, 36)}),
    ('WingUp.L', 'Head'): (0.202, {*range(10, 35), 61, 62, *range(65, 68)}),
    ('WingUp.L', 'Helmet'): (0.074, {1, *range(6, 28), *range(29, 33), 36, 41, 46, 47, *range(50, 53), 56, 57, *range(60, 73), 76, 77}),
    ('WingUp.R', 'Head'): (0.060, {*range(17, 32)}),
    ('WingUp.R', 'Helmet'): (0.038, {*range(22, 28)}),
})
# Not all of that is hidden: points of a wing that the camera sees going into helmet or head, at most, and the frames; and the frames in which it sees a root
KNOWN_CUT = {
    ('WingLo.L', 'Helmet'): (10, {21, 22}),
    ('WingUp.L', 'Head'): (18, {*range(24, 33)}),
    ('WingUp.L', 'Helmet'): (44, {*range(20, 28), *range(29, 33), 63, 64, 66}),
}
KNOWN_ROOT = {'WingLo.L': {*range(21, 25)}}
def say(ok, text): print(('OK   ' if ok else 'FAIL ') + text, flush=True); bad.extend([] if ok else [text])
def ev(n):
    """rider space: deck top at z = 0"""
    dg = bpy.context.evaluated_depsgraph_get(); e = D[n].evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T)
    M = np.array(D['Rider'].matrix_world.inverted() @ e.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); T = T.reshape(-1, 3); return V, BVHTree.FromPolygons(V.tolist(), T.tolist()), T
def inside(t, v):
    k = 0
    for d in RAYS:
        o, n = v.copy(), 0
        while n < 40:
            h = t.ray_cast(o, d)
            if h[0] is None: break
            n += 1; o = h[0] + d * 1e-4
        k += n % 2
    return k > 4
def depth(a, b):
    """deepest point of either mesh inside the other"""
    r = 0.
    for (P, *_), (Q, t, _) in ((a, b), (b, a)):
        P = P[((P > Q.min(0)) & (P < Q.max(0))).all(1)]
        for v in P[::max(1, len(P) // 1200)]:
            v = Vector(v); d = t.find_nearest(v)[3]
            if d > r and inside(t, v): r = d
    return r
PAIRS = [('Head', 'Jacket'), ('Head', 'Helmet'), ('Helmet', 'Jacket'), ('Goggles frame', 'Jacket'), ('Goggles clips', 'Jacket'), ('Trousers', 'Board'), ('Jacket', 'Board'), ('Mitt.L', 'Mitt.R'), ('Antenna.L', 'Antenna.R'), ('Boot.L', 'Boot.R'), ('WingUp.L', 'Antenna.L'), ('WingUp.R', 'Antenna.R')]
PAIRS += [(a + s, b) for s in 'LR' for a, b in (('Mitt.', 'Trousers'), ('Binding.', 'Trousers'), ('Mitt.', 'Board'), ('WingUp.', 'Helmet'), ('WingUp.', 'Head'), ('WingLo.', 'Head'), ('WingLo.', 'Trousers'), ('WingUp.', 'Trousers'), ('WingLo.', 'Board'), ('Antenna.', 'Helmet'), ('Antenna.', 'Jacket'),
          ('Boot.', 'Board'), ('Mitt.', 'Head'), ('Mitt.', 'Helmet'), ('Mitt.', 'Goggles frame'), ('Mitt.', 'Boot.' + s), ('Mitt.', 'WingUp.' + s), ('Mitt.', 'WingLo.' + s), ('WingLo.', 'Helmet'), ('Boot.', 'Jacket'), ('Binding.', 'Jacket'), ('Binding straps.', 'Jacket'), ('Binding straps.', 'Trousers'))]
# the cuffs are modelled over the ankle straps, .16 and .19 deep in the accepted riding scene; that is the reference for the .20 here
limit = lambda a, b: .20 if a.startswith('Binding straps') and b == 'Trousers' else .004
B = D['BeeRig'].pose.bones; R = D['Rider']; cam = sc.camera; C = np.array(cam.matrix_world.inverted()); fx = cam.data.lens / 36
view = lambda P: P @ C[:3, :3].T + C[:3, 3]
def pic(P): q = view(P); return q[:, :2] / -q[:, 2:] * fx + .5
def seen(k, v, f): rec.setdefault(k, []).append((float(v), f))
over = {p: (0., None) for p in PAIRS}; known = {}; rec = {}; need = sorted({n for p in PAIRS for n in p} | {'Goggles lens', 'Eye.pupil.L', 'Eye.pupil.R'}); me = D['Jacket'].data; g = D['Jacket'].vertex_groups['Over trousers'].index
rest = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', rest); rest = rest.reshape(-1, 3); outer = np.array([any(x.group == g and x.weight > .3 for x in v.groups) for v in me.vertices]); outer &= rest[:, 2] > rest[outer, 2].min() + .08; BOOT = {}
tr = np.empty(len(D['Trousers'].data.vertices) * 3, np.float32); D['Trousers'].data.vertices.foreach_get('co', tr); covered = tr.reshape(-1, 3)[:, 2] > rest[outer, 2].min() + .10          # what the jacket covers in the riding pose
# the snow is made by the build; --no-snow leaves it out
NEED = ['Snow wall', 'Snow wall dust', 'Snow curl', 'Snow curl dust', 'Snow flecks'] + ['Snow hand %s%s' % (d, s) for d in ('', 'dust ') for s in 'LR']; lost = [n for n in NEED if n not in D or 'birth' not in D[n].data.attributes or len(D[n].data.vertices) < 1000 or D[n].hide_render or not any(m.type == 'NODES' for m in D[n].modifiers)]
J_ = D['Jacket'].data; say(all(k in J_.uv_layers for k in ('plaid body', 'plaid sleeve')) and 'sleeve' in J_.attributes and J_.materials[0].name == 'Snowboard jacket plaid', 'jacket: the plaid is stored on the cloth')
say(not lost, 'snow: all %d sets of grains are there' % len(NEED) if not lost else 'snow missing: ' + ', '.join(lost))
DOWN = {'R': range(20, 28), 'L': range(60, 67)}; REST_ = {'L': range(21, 28), 'R': range(60, 68)}; PALM_ = {}          # frames in which a palm is on the snow, and in which the other hand lies on its thigh
for s in 'LR':
    me_ = D['Mitt.' + s].data; v = np.empty(len(me_.vertices) * 3, np.float32); me_.vertices.foreach_get('co', v); v = v.reshape(-1, 3); m = np.empty(len(v) * 3, np.float32); me_.vertices.foreach_get('normal', m); m = m.reshape(-1, 3); x, y = abs(v[:, 0]), v[:, 1]; u = m[:, 2] < -.9
    PALM_[s] = {'heel of the hand': u & (x > 2.02) & (x < 2.18) & (abs(y) < .15), 'middle': u & (x > 2.28) & (x < 2.45) & (abs(y) < .15), 'fingers': u & (x > 2.55) & (x < 2.72) & (abs(y) < .2)}
# the wings are the base character's: same points, same size, root in the same place on the chest. They may only turn
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../bee-base.blend'); WINGS = [n + s for s in 'LR' for n in ('WingUp.', 'WingLo.')]
with bpy.data.libraries.load(BASE) as (src, dst): dst.objects = ['BeeRig'] + WINGS
base = dict(zip(['BeeRig'] + WINGS, dst.objects)); co = lambda m: np.array([v.co for v in m.vertices]); faces = lambda m: [p.vertices[:] for p in m.polygons]; mat = lambda b: np.array(b.matrix_local); ROOT_, POINTS = {}, {}
nodes = lambda m: str([(x.type, [tuple(i.default_value) if hasattr(i.default_value, '__iter__') and not isinstance(i.default_value, str) else i.default_value for i in x.inputs if hasattr(i, 'default_value')]) for x in m.node_tree.nodes])
for n in WINGS:
    b = base['BeeRig'].data.bones; ROOT_[n] = (np.linalg.inv(mat(b['chest'])) @ mat(b[n]))[:3, 3]; POINTS[n] = co(base[n].data); a = D[n]
    say(len(a.data.vertices) == len(POINTS[n]) and np.abs(co(a.data) - POINTS[n]).max() < 1e-6 and faces(a.data) == faces(base[n].data), '%s: the mesh is the base mesh, %d points' % (n, len(POINTS[n])))
    say(nodes(a.data.materials[0]) == nodes(base[n].data.materials[0]) and [m.type for m in a.modifiers] == ['ARMATURE'] and not a.data.shape_keys and not a.hide_render, '%s: base material, nothing but the rig acts on it' % n)
def open_to(E, p):
    """does the camera see this point, past everything solid?"""
    c = R.matrix_world.inverted() @ cam.matrix_world.translation; v = Vector(p); d = v - c; return not any(E[k][1].ray_cast(c, d.normalized(), d.length - 2e-3)[0] is not None for k in ('Jacket', 'Head', 'Helmet', 'Trousers', 'Mitt.L', 'Mitt.R', 'Goggles frame'))
EDGES = {n: np.array([e.vertices[:] for e in D[n].data.edges]) for n in WINGS}
def cuts_in_view(E, n):
    """points of a wing just outside helmet, head or trousers whose neighbour is inside, and which the camera sees: a cut the viewer could notice"""
    P, k = E[n][0], {}
    for o in ('Helmet', 'Head', 'Trousers'):
        t = E[o][1]; near = [i for i in range(len(P)) if t.find_nearest(Vector(P[i]), .06)[0] is not None]; q = np.zeros(len(P), bool); have = np.zeros(len(P), bool); have[near] = True
        for i in near: q[i] = inside(t, Vector(P[i]))
        e = EDGES[n]; e = e[have[e].all(1)]; m = e[q[e[:, 0]] != q[e[:, 1]]]; k[o] = sum(open_to(E, P[i]) for i in {int(a if not q[a] else b) for a, b in m})
    return k
def wings_are_base(f, E):
    C = np.array(B['chest'].matrix); IR = np.array(D['BeeRig'].matrix_world.inverted() @ R.matrix_world)
    for n in WINGS:
        M = np.array(B[n].matrix); seen('wing size, difference from the base', max(np.abs(np.linalg.norm(M[:3, :3], axis=0) - 1).max(), np.abs(np.array(B[n].scale) - 1).max()), f); seen('wing root, distance from its place in the base', np.linalg.norm((np.linalg.inv(C) @ M)[:3, 3] - ROOT_[n]), f)
        V = E[n][0] @ IR[:3, :3].T + IR[:3, 3]; r = POINTS[n]; h = np.array(base['BeeRig'].data.bones[n].head_local); k = slice(0, None, 29); far = lambda P, c: np.linalg.norm(P[k] - c, axis=1); d = lambda P: np.linalg.norm(P[k][:, None] - P[k][None], axis=2)
        seen('wing as drawn, stretched or moved off its root', max(np.abs(far(V, M[:3, 3]) - far(r, h)).max(), np.abs(d(V) - d(r)).max()), f); o = open_to(E, (np.linalg.inv(IR) @ np.r_[M[:3, 3], 1])[:3]); o and print('ROOT %s %d%s' % (n, f, ' known' if f in KNOWN_ROOT.get(n, ()) else '')); seen('wing root in view, frames not known', float(o and f not in KNOWN_ROOT.get(n, ())), f)
        c = cuts_in_view(E, n); [c[o] and print('CUT %s %s %d %d' % (n, o, f, c[o])) for o in c]; ok = lambda o: (n, o) in KNOWN_CUT and f in KNOWN_CUT[n, o][1] and c[o] <= KNOWN_CUT[n, o][0]; seen('wing cutting into helmet, head or trousers in view, points not known', sum(c[o] for o in c if not ok(o)), f)
        t = E['Jacket'][1]; out = E[n][0][np.linalg.norm(r - h, axis=1) > .85][::9]; assert len(out) > 100; seen('outer part of a wing in the jacket', max([t.find_nearest(Vector(v))[3] for v in out if inside(t, Vector(v))], default=0.), f)
for f in frames:
    sc.frame_set(f); W = np.array(R.matrix_world); world = lambda P: P @ W[:3, :3].T + W[:3, 3]; E = {n: ev(n) for n in need}
    wings_are_base(f, E)
    for p in PAIRS:
        d = depth(E[p[0]], E[p[1]])
        if limit(*p) < d <= KNOWN.get(p, (0,))[0] and f in KNOWN[p][1]: known[p] = max(known.get(p, (0., 0)), (d, f))
        elif d > over[p][0]: over[p] = (d, f)
        if p[0].startswith('Wing') and d > limit(*p): print('WING %s %s %d %.3f' % (*p, f, d))
    # trousers through the outside of the jacket: beyond an outer face that looks away from the body. The underside of the hem looks down; trousers are always below it
    HM = np.array(B['hips'].matrix @ B['hips'].bone.matrix_local.inverted())[:3, :3]
    V, t, T = E['Jacket']; mid = V[outer].mean(0); assert len(V) == len(outer); ok = outer[T].all(1); P = E['Trousers'][0][covered][::3]; r = 0.
    for v in P:
        q, n, i, d = t.find_nearest(Vector(v), .3)
        if q is not None and ok[i] and d > r and (Vector(v) - q).dot(n) > .7 * d and abs((HM.T @ n)[2]) < .6 and (HM.T @ n)[:2] @ (HM.T @ (np.array(q) - mid))[:2] > 0 and not inside(t, Vector(v)): r = d          # a point deep in the cloth can still lie nearest to a face of the sleeve that is buried in the body: that is not a leak
    seen('trousers outside the jacket', r, f)
    for n in ('Helmet', 'Head', 'Goggles frame', 'Jacket', 'Trousers', 'Mitt.L', 'Mitt.R', 'WingUp.L', 'WingUp.R', 'WingLo.L', 'WingLo.R', 'Antenna.L', 'Antenna.R', 'Boot.L', 'Boot.R'): seen('height over the snow, ' + n, world(E[n][0])[:, 2].min(), f)
    for s in 'LR':
        h = world(E['Mitt.' + s][0])
        if f in DOWN[s]:
            for n, k in PALM_[s].items(): seen('palm on the snow %s, gap under the %s' % (s, n), np.median(h[k, 2]), f)
        if f in REST_[s]: seen('free hand to its thigh %s' % s, min(E['Trousers'][1].find_nearest(Vector(v))[3] for v in E['Mitt.' + s][0][::9]), f)
    z = world(E['Board'][0])[:, 2]; q = pic(world(E['Board'][0])) if 36 <= f < 51 else None; q is None or seen('board, width in the picture while he stands', np.ptp(q[:, 0]), f); seen('board, lowest point', z.min(), f); q = np.vstack([pic(world(E[n][0])) for n in E]); seen('margin of bee and board in the picture', min(q.min(), 1 - q.max()), f)
    for s in 'LR':
        b = E['Boot.' + s][0]; c = b[b[:, 2] < .35].mean(0); BOOT.setdefault(s, c); seen('boot moves in its binding', np.abs(c - BOOT[s]).max(), f); seen('boot sole over the deck', b[:, 2].min(), f)
        seen('eye to lens', min(E['Goggles lens'][1].find_nearest(Vector(v))[3] for v in E['Eye.pupil.' + s][0][::9]), f)
for (a, b), (d, f) in over.items():
    if d > 0 or parts == 1: say(d <= limit(a, b), 'overlap %s / %s: %.3f%s' % (a, b, d, '' if f is None else ' at frame %d' % f))
for (a, b), (d, f) in sorted(known.items()): print('KNOWN overlap %s / %s: %.3f at frame %d ' % (a, b, d, f))
RANGE = {'outer part of a wing in the jacket': (0, .05), 'wing size, difference from the base': (0, 1e-5), 'wing root, distance from its place in the base': (0, 1e-5), 'wing as drawn, stretched or moved off its root': (0, 2e-5), 'wing root in view, frames not known': (0, 0), 'wing cutting into helmet, head or trousers in view, points not known': (0, 0), 'board, width in the picture while he stands': (.22, 1), 'trousers outside the jacket': (0, .004), 'board, lowest point': (-.25, .03), 'margin of bee and board in the picture': (.03, 1), 'boot moves in its binding': (0, .01), 'boot sole over the deck': (0, .06), 'eye to lens': (.05, 1)}
# hands touch the snow; at 75 degrees the boots reach past the edge into the groove it cuts
RANGE.update({k: (-.04, .05) if 'palm' in k else (0, .06) for k in rec if k.startswith(('palm', 'free hand'))})
for k, v in rec.items():
    lo, hi = min(v), max(v); a, b = RANGE.get(k, (-.12 if 'Mitt' in k else -.18 if 'Boot' in k else -.004, 99)); say(a <= lo[0] and hi[0] <= b, '%s: %.3f (frame %d) to %.3f (frame %d)' % (k, *lo, *hi))
if part == 0 and not get('--frames'):
    # seam: how far the bones move from the last frame to the first, beside the steps around it
    P, face, bl, names = [], [], [], [b.name for b in B if not b.name.startswith(('index', 'middle', 'ring', 'pinky', 'thumb', 'stinger'))]; eye = next(o for o in D if o.name.startswith('Eye.') and o.data.shape_keys); heads = []
    for f in range(N):
        sc.frame_set(f); P.append([(R.matrix_world @ B[n].tail)[:] for n in names]); M = R.matrix_world @ B['head'].matrix @ B['head'].bone.matrix_local.inverted(); face.append((M.to_3x3() @ Vector((0, -1, 0)))[:]); heads.append((R.matrix_world @ B['head'].head)[:]); bl.append(eye.data.shape_keys.key_blocks['blink'].value)
    P = np.array(P); step = np.linalg.norm(np.roll(P, -1, 0) - P, axis=2); acc = np.linalg.norm(np.roll(P, -1, 0) - 2 * P + np.roll(P, 1, 0), axis=2); near = np.r_[step[-4:-1], step[:3]].max(0)
    i = int(np.argmax(step[-1] / np.maximum(near, 1e-3))); say((step[-1] <= near * 1.35 + .004).all(), 'seam: last to first frame, largest step %.3f; steps beside it %.3f; worst bone %s' % (step[-1].max(), near.max(), names[i])); side = np.r_[acc[-6:-1], acc[1:6]].max(0); j = int(np.argmax(acc[[0, -1]].max(0) - side)); say((acc[[0, -1]].max(0) <= side * 1.35 + .02).all(), 'seam: change of speed %.3f, in the frames beside it %.3f, in the whole loop %.3f; worst bone %s %.3f against %.3f' % (acc[[0, -1]].max(), side.max(), acc[1:-1].max(), names[j], acc[[0, -1], j].max(), side[j]))
    bl = np.array(bl); k = int(((bl > .5) & (np.roll(bl, 1) <= .5)).sum()); say(k == 1 and bl[0] == bl[-1] == 0, 'blinks once: closed most at frame %d, value %.2f' % (bl.argmax(), bl.max()))
    face = np.array(face); a = np.degrees(np.arctan2(face[:, 0], -face[:, 1])); h = np.array(cam.matrix_world)[:3, 3] - np.array(heads); off = np.degrees(np.arccos((face * h).sum(1) / np.linalg.norm(h, axis=1))); say(off.max() < 75, 'face against the camera: %.0f to %.0f degrees (frame %d)' % (off.min(), off.max(), off.argmax())); print('     head yaw sweeps %.0f degrees: lowest %.2f s, highest %.2f s; the board changes edge at 0 and 2 s' % (np.ptp(a), a.argmin() * .05, a.argmax() * .05))
    # snaps: how far each bone turns, and how the hands move, from frame to frame
    Q_, H_ = [], []; turns = [b.name for b in B]
    for f in range(N): sc.frame_set(f); M = R.matrix_world.to_3x3().normalized(); Q_.append([(M @ B[n].matrix.to_3x3().normalized()).to_quaternion()[:] for n in turns]); H_.append([(R.matrix_world @ B['hand.' + s].head)[:] for s in 'LR'])
    Q_, H_ = np.array(Q_), np.array(H_); g = np.degrees(2 * np.arccos(np.clip(np.abs((Q_ * np.roll(Q_, -1, 0)).sum(-1)), 0, 1))); w = np.array([n.startswith('Wing') for n in turns])
    for n, k, top in (('body', ~w, 25), ('wings', w, 27)): i, j = np.unravel_index(np.argmax(g[:, k]), g[:, k].shape); say(g[:, k].max() < top, 'largest turn in a frame, %s: %.0f degrees (%s, frame %d)' % (n, g[:, k].max(), np.array(turns)[k][j], i))
    a_ = np.linalg.norm(np.roll(H_, -1, 0) - 2 * H_ + np.roll(H_, 1, 0), axis=-1); say(a_.max() < .15, 'hands: largest change of speed %.2f (frame %d)' % (a_.max(), a_.max(1).argmax())); low_ = H_[:, :, 2].min(0); say(low_.min() > .24, 'hands: lowest wrist L %.2f, R %.2f' % tuple(low_))
    # snow, from the same numbers the nodes use
    snow = [o for o in D if o.name.startswith('Snow ') and 'birth' in o.data.attributes]; far = (0, '', 0); cover, count = [], np.zeros(N, int)
    def grains(o):
        me = o.data; n = len(me.vertices); g = lambda k, w, c: (lambda x: (me.attributes[k].data.foreach_get(w, x), x.reshape(-1, c) if c > 1 else x)[1])(np.empty(n * c, np.float32)); p = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', p); return p.reshape(-1, 3), g('A', 'vector', 3), g('B', 'vector', 3), g('birth', 'value', 1), g('life', 'value', 1), g('size', 'value', 1)
    G = {o.name: grains(o) for o in snow}; face_ = np.zeros(N, int)
    for f in range(N):
        sc.frame_set(f); W = np.array(R.matrix_world); L = ev('Goggles lens')[0] @ W[:3, :3].T + W[:3, 3]; q = pic(L); c, z = (q.min(0) + q.max(0)) / 2, view(L)[:, 2].max(); w = (q.max(0) - q.min(0)) / 2 * [1.1, 1.6]
        for n, (p, A, B_, birth, life, size) in G.items():
            a = np.mod(f - birth, N) / life; k = a < 1; a = a[k][:, None]; X = p[k] + A[k] * a + B_[k] * a * a; q = pic(X); r = size[k] * 1.2 * fx / -view(X)[:, 2]
            if not len(q): continue
            if n != 'Snow flecks': count[f] += len(q)
            i = (np.abs(q - .5).max(1) + r).max() * 2; far = max(far, (float(i), n, f)); face_[f] += int(((np.abs(q - c) < w).all(1) & (view(X)[:, 2] > z) & (size[k] > .012)).sum())
    for n, g_ in G.items(): say(g_[4].max() < N, '%s: longest life %.0f frames, shorter than the loop' % (n, g_[4].max()))
    say(far[0] < 1, 'snow stays inside the picture: reaches %.0f%% of the way to the edge (%s, frame %d)' % (far[0] * 100, *far[1:])); say(face_.max() <= 12, 'lumps in front of the face: at most %d (frame %d)' % (face_.max(), face_.argmax()))
    hand = {s: [f for f in range(N) if (np.mod(f - G['Snow hand ' + s][3], N) < G['Snow hand ' + s][4]).sum() > 150] if 'Snow hand ' + s in G else [] for s in 'LR'}; say(set(DOWN['R'][2:]) <= set(hand['R']) and set(DOWN['L'][2:]) <= set(hand['L']), 'spray at the hands: R frames %s, L frames %s' % tuple('%d to %d' % (min(f for f in hand[s] if (f - 1) % N not in hand[s]), max(f for f in hand[s] if (f + 1) % N not in hand[s])) if 0 < len(hand[s]) < N else 'none' if not hand[s] else 'all' for s in 'RL')); say(min(count[14:36].min(), count[52:72].min()) > 3000, 'grains in the air in both turns: at least %d' % min(count[14:36].min(), count[52:72].min()))
    print('     grains in the air, frame: count ' + ', '.join('%d: %d' % (f, count[f]) for f in range(0, N, 10)))
assert not bad, '%d checks failed' % len(bad); print('CARVE RIDE OK')
