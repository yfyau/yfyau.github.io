"""blender -b ride.blend --python-exit-code 1 -P ride_check.py [-- --frames 0,5,10] : the still's own check on the neutral pose, then every frame of the loop.

Neutral pose (hidden frame -10): snowboard_check.py runs unchanged, with its own limits.
Moving frames: overlaps, wing seats and boot angles keep the limits of the still. Only what is meant to move has a range of its own, in RANGE.
"""
import bpy, sys, os, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sc = bpy.context.scene; argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
N = sc.frame_end + 1; frames = [int(x) for x in argv[argv.index('--frames') + 1].split(',')] if '--frames' in argv else list(range(N)); snow = [o for o in bpy.data.objects if o.name.startswith('Snow ') and 'birth' in o.data.attributes]
for o in snow: o.hide_viewport = True
print('--- neutral pose, snowboard_check.py unchanged'); sc.frame_set(-10); src = open(os.path.join(HERE, 'snowboard_check.py'), encoding='utf8').read(); exec(compile(src, 'snowboard_check.py', 'exec'))      # stops here if the still's limits are broken
print('--- %d moving frames' % len(frames)); BOOT0 = {s: E['Boot.' + s][0] for s in 'LR'}; HEADM = lambda: np.array(B['head'].matrix); inv = np.linalg.inv; loc = lambda M, V: (V - M[:3, 3]) @ M[:3, :3]
HELM0 = {n: loc(HEADM(), E[n][0]) for n in ('Head', 'Helmet', 'Goggles frame')}
# lowest and highest value allowed while he moves; the still's limits for the neutral pose are 8 degrees for a knee and 6 for hips and shoulders
RANGE = {'knee over toes, off by': (0, 8), 'hips off the board line': (0, 6), 'shoulders off the board line': (0, 8), 'knee bend': (50, 100), 'boot sole height': (.0, .06), 'boot angle error': (0, 1), 'boot drift in the binding': (0, .002), 'wing root gap': (0, .010), 'wing roots apart': (0, .45), 'eye to lens': (.05, 1), 'helmet and goggles drift on the head': (0, .002)}
PAIRS = [(a, b) for a, b in pairs if (a, b) not in (('Head', 'Helmet'), ('Head', 'Goggles frame'))] + [('WingUp.' + s, 'Mitt.' + s) for s in 'LR'] + [('WingLo.' + s, 'Mitt.' + s) for s in 'LR'] + [('WingLo.' + s, 'Trousers') for s in 'LR']      # what sits on the head moves with it: covered by the drift value
seen = {k: [] for k in RANGE}; over = {p: (0., None) for p in PAIRS}; need = sorted({n for p in PAIRS for n in p} | {'Goggles lens'} | set(HELM0)); turn = []; add = lambda k, v, f: seen[k].append((float(v), f))
for f in frames:
    sc.frame_set(f); E = {n: ev(n) for n in need}
    for p in PAIRS:
        d = depth(E[p[0]], E[p[1]])
        if d > over[p][0]: over[p] = (d, f)
    for s, want in (('L', 12), ('R', -12)):
        V = E['Boot.' + s][0]; add('boot drift in the binding', np.abs(V - BOOT0[s]).max(), f); t = axis(V); t = t * np.sign(t @ out); add('boot angle error', abs(ang(t) - want), f); add('boot sole height', V[:, 2].min(), f)
        add('knee over toes, off by', abs(ang(hd('shin.' + s) - hd('foot.' + s)) - want), f); a, b = hd('thigh.' + s) - hd('shin.' + s), hd('foot.' + s) - hd('shin.' + s); add('knee bend', 180 - np.degrees(np.arccos(a @ b / np.linalg.norm(a) / np.linalg.norm(b))), f)
        add('eye to lens', min(E['Goggles lens'][1].find_nearest(Vector(v))[3] for v in E['Eye.pupil.' + s][0][::9]), f)
        for w in ('WingUp.', 'WingLo.'): add('wing root gap', min(E['Jacket'][1].find_nearest(Vector(v))[3] for v in E[w + s][0][::5]), f)
    r = [E[w + s][0][np.argsort(np.linalg.norm(E[w + s][0] - hd(w + s), axis=1))[:10]].mean(0) for w in ('WingUp.', 'WingLo.') for s in 'LR']; add('wing roots apart', max(np.linalg.norm(a - b) for a in r for b in r), f)
    for k, b in (('hips off the board line', 'thigh.'), ('shoulders off the board line', 'upperarm.')): v = (hd(b + 'L') - hd(b + 'R'))[:2]; add(k, abs(np.degrees(np.arctan2(v @ out, v @ u))), f)
    add('helmet and goggles drift on the head', max(np.abs(loc(HEADM(), E[n][0]) - HELM0[n]).max() for n in HELM0), f); turn.append((ang(np.array(B['head'].matrix @ B['head'].bone.matrix_local.inverted())[:3, :3] @ [0, -1, 0]), f))
for (a, b), (d, f) in over.items(): lim = .05 if a.startswith('Wing') and b == 'Jacket' else .004; say(d <= lim, 'overlap %s / %s: %.3f%s' % (a, b, d, '' if f is None else ' at frame %d' % f))
for k, v in seen.items(): lo, hi = min(v), max(v); say(RANGE[k][0] <= lo[0] and hi[0] <= RANGE[k][1], '%s: %.3f (frame %d) to %.3f (frame %d), allowed %g to %g' % (k, *lo, *hi, *RANGE[k]))
print('     head turned %+.1f (frame %d) to %+.1f (frame %d) towards the nose' % (*min(turn), *max(turn)))

# the seam: how far bones move from the last frame to the first, beside the steps around it
P = []; R = bpy.data.objects['Rider']; names = [b.name for b in B if not b.name.startswith(('index', 'middle', 'ring', 'pinky', 'thumb', 'stinger'))]
for f in range(N): sc.frame_set(f); P.append([(R.matrix_world @ B[n].tail)[:] for n in names])
P = np.array(P); step = np.linalg.norm(np.roll(P, -1, 0) - P, axis=2); acc = np.linalg.norm(np.roll(P, -1, 0) - 2 * P + np.roll(P, 1, 0), axis=2); near = np.r_[step[-4:-1], step[:3]].max(0)
i = int(np.argmax(step[-1] / np.maximum(near, 1e-3))); say((step[-1] <= near * 1.35 + .004).all(), 'seam: last to first frame, largest step %.3f; steps beside it %.3f; worst bone %s %.3f against %.3f' % (step[-1].max(), near.max(), names[i], step[-1][i], near[i]))
say(acc[[0, -1]].max() <= acc[1:-1].max(), 'seam: change of speed %.3f, elsewhere up to %.3f' % (acc[[0, -1]].max(), acc[1:-1].max()))

# snow, from the same numbers the nodes use
cam = sc.camera; C = np.array(cam.matrix_world.inverted()); tan = 18 / cam.data.lens
def grains(o, f):
    me = o.data; n = len(me.vertices); g = lambda k, w, c: (lambda x: (me.attributes[k].data.foreach_get(w, x), x.reshape(-1, c) if c > 1 else x)[1])(np.empty(n * c, np.float32)); p = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', p); a = np.mod(f - g('birth', 'value', 1), N) / g('life', 'value', 1); k = a < 1
    return (p.reshape(-1, 3) + g('A', 'vector', 3) * a[:, None] + g('B', 'vector', 3) * (a * a)[:, None])[k], g('size', 'value', 1)[k], a[k], int((~k).sum())
edge = (0, '', 0); count = {o.name: [] for o in snow}; hit = {}; first = {}
for o in snow:
    life = np.empty(len(o.data.vertices), np.float32); o.data.attributes['life'].data.foreach_get('value', life); say(life.max() < N, '%s: longest life %.0f frames, shorter than the loop, so every grain is gone before it returns' % (o.name, life.max()))
    for f in range(N):
        q, s, a, _ = grains(o, f); count[o.name].append(len(q)); q = q @ C[:3, :3].T + C[:3, 3]; edge = max(edge, (float(((np.abs(q[:, :2]) + 2.4 * s[:, None]) / (-q[:, 2:] * tan)).max()), o.name, f))
say(edge[0] < 1, 'snow stays inside the picture: reaches %.0f%% of the way from the middle to the edge (%s, frame %d)' % (edge[0] * 100, *edge[1:]))
for n, c in count.items(): print('     %s: %d to %d grains, last frame %d, first %d' % (n, min(c), max(c), c[-1], c[0]))
for f in frames[::10]:      # lumps that pass through him or the board
    sc.frame_set(f); W = np.array(R.matrix_world)
    for n in ('Head', 'Jacket', 'Mitt.L', 'Mitt.R', 'Trousers', 'Boot.L', 'Boot.R', 'Binding.L', 'Binding.R', 'Board'):
        V, t = ev(n); c = 0
        for o in snow:
            if o.name == 'Snow dust': continue
            q, s, a, _ = grains(o, f); q = (q - W[:3, 3]) @ W[:3, :3]; q = q[((q > V.min(0)) & (q < V.max(0))).all(1)]; c += sum(inside(t, Vector(x)) for x in q)
        hit[n] = max(hit.get(n, 0), c)
say(max(hit.values()) <= 3, 'most lumps inside him or the board at one time: %s' % hit)
assert not bad, '%d checks failed' % len(bad); print('RIDE OK')
