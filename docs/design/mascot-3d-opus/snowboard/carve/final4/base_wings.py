"""Puts the base character's own wings on the snowboard bee: mesh, size and root exactly as in ../../../bee-base.blend. Only their rotation about the root is chosen, by frame.

blender -b carve_ride.blend --python-exit-code 1 -P base_wings.py -- [--search FILE.npz --part 0/6]   scores rotations for a share of the frames
blender -b carve_ride.blend --python-exit-code 1 -P base_wings.py -- --use DIR                        picks the calmest good path through DIR/*.npz, writes it to wing_turns.json, keys it and saves the scene
blender -b carve_ride.blend --python-exit-code 1 -P base_wings.py                                      keys the path in wing_turns.json, with the flutter, and saves the scene
"""
import bpy, sys, os, math, glob, json
import numpy as np
from mathutils import Matrix, Vector
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import jacket_build as jb
sb, bb, ap, nrm, ss, N, opt, A = jb.sb, jb.bb, jb.ap, jb.nrm, jb.ss, jb.N, jb.opt, jb.A
D = bpy.data; sc = bpy.context.scene; RIG = jb.RIG; WINGS = [n + s for s in 'LR' for n in ('WingUp.', 'WingLo.')]
B = {n: np.array(RIG.data.bones[n].matrix_local) for n in WINGS}; HEAD = {n: B[n][:3, 3] for n in WINGS}
# turns against the rest pose, for his left side, degrees: back about the chest's up axis, up, and about the wing's own length
G = np.array([(a, b, c) for a in range(-24, 73, 8) for b in range(-64, 73, 8) for c in (-45, -22, 0, 22, 45)], float)
def turns(n, g):
    """3 x 3 turns in chest space"""
    s = 1 if n[-1] == 'L' else -1; tip = B[n][:3, 1] * [s, 1, 1]; out = []
    flat = nrm(np.array([tip[0], tip[1], 0])); side = np.cross(flat, [0, 0, 1.])          # level axis square to the wing
    for a, b, c in np.atleast_2d(g):
        R = np.array(Matrix.Rotation(math.radians(a), 3, 'Z') @ Matrix.Rotation(math.radians(b), 3, Vector(side)) @ Matrix.Rotation(math.radians(c), 3, Vector(tip))); out.append(R * np.outer([s, 1, 1], [s, 1, 1]))
    return np.array(out)
def helmet_table():
    V = np.array([v.co for v in D.objects['Helmet'].data.vertices]); d, n = sb.head_off(V); T = np.zeros((25, 48)); i = np.clip(((n[:, 2] + 1) * 12.5).astype(int), 0, 24); j = ((np.arctan2(n[:, 0], -n[:, 1]) + np.pi) / (2 * np.pi) * 48).astype(int) % 48; np.maximum.at(T, (i, j), d); return T
def search(f, TAB):
    sc.frame_set(f); M = jb.bones(); cv = {s: jb.curve(M, s) for s in 'LR'}; W = np.array(RIG.matrix_world); cam = np.array(sc.camera.matrix_world)[:3, 3]; cam = ap(np.linalg.inv(W), cam); Hi = np.linalg.inv(M['head']); C = M['chest']; res = {}
    mid, big = bb.HC + [0, 0, .06], np.array([1.60, 1.42, 1.50])
    for n in WINGS:
        V = np.array([v.co for v in D.objects[n].data.vertices]); Nn = np.array([v.normal for v in D.objects[n].data.vertices]); k = slice(0, None, 47); V, Nn = V[k] - HEAD[n], Nn[k]; d = np.linalg.norm(V, axis=1); m = len(V)
        R = turns(n, G); Q = np.einsum('gij,vj->gvi', R, V) + HEAD[n]; P = ap(C, Q.reshape(-1, 3)); H = ap(Hi, P); nn = np.einsum('gij,vj->gvi', np.einsum('ij,gjk->gik', C[:3, :3], R), Nn)
        near = np.linalg.norm(H - bb.HC, axis=1) < 2.0; hit = np.zeros(len(P))
        o, q = sb.head_off(H[near]); i = np.clip(((q[:, 2] + 1) * 12.5).astype(int), 0, 24); j = ((np.arctan2(q[:, 0], -q[:, 1]) + np.pi) / (2 * np.pi) * 48).astype(int) % 48; hit[near] = np.maximum(TAB[i, j] + .02 - o, 0)
        z = ap(W, P)[:, 2].reshape(-1, m); snow = np.maximum(.04 - z, 0).max(1); raw = hit.reshape(-1, m); front = ((P - ap(M['head'], bb.HC)) * nrm(cam - P)).sum(1).reshape(-1, m) > -.25; hit = raw * np.where(front, 1, .12); inj = np.zeros(len(P)); cl = (np.linalg.norm(P - C[:3, 3] - C[:3, :3] @ [0, .05, 1.6], axis=1) < 1.9); inj[cl] = np.maximum(-jb.shape(P[cl], M, cv, False), 0); inj = inj.reshape(-1, m); far = d > .85          # the cloth may hide the first part only
        # what the camera sees: not behind head and helmet, nor behind the jacket
        a = (P - ap(M['head'], mid)) @ M['head'][:3, :3] / big; b = (cam - P) @ M['head'][:3, :3] / big; t = np.clip(-(a * b).sum(1) / (b * b).sum(1), 0, 1); clear = np.linalg.norm(a + b * t[:, None], axis=1) > 1
        see = nrm(cam - P); 
        for st in (.15, .35, .6, .9, 1.3): 
            x = np.where(clear)[0]; clear[x[jb.shape(P[x] + see[x] * st, M, cv, False) < -.01]] = False
        area = (clear.reshape(-1, m) * np.abs((nn * see.reshape(-1, m, 3)).sum(2)) * (inj < .005)).mean(1)
        I = np.array(sc.camera.matrix_world)[:3, :3].T @ W[:3, :3] @ C[:3, :3]; tip = np.einsum('ij,gj->gi', I, np.einsum('gij,j->gi', R, B[n][:3, 1]))
        res[n] = np.stack([hit.max(1), snow, (inj * far).max(1), area, raw.max(1), tip[:, 0], tip[:, 1]], 1)          # helmet: a cut that shows; raw: also one hidden behind it
    return res
def bad(r): return np.minimum(r[:, 0], .5) * 60 + np.minimum(r[:, 1], .5) * 60 + np.minimum(r[:, 2], .5) * 40
def choose(R):
    """both wings of a side together, frame by frame, and the calmest path round the loop"""
    out = {}
    for s in 'LR':
        cand, cost = [], []
        for f in range(N):
            u, l = R['WingUp.' + s][f], R['WingLo.' + s][f]; dev = ((G / [45, 45, 40]) ** 2).sum(1); cu = bad(u) + .55 * dev - 16 * np.minimum(u[:, 3], .32); cl = bad(l) + .55 * dev - 13 * np.minimum(l[:, 3], .32); iu, il = np.argsort(cu)[:130], np.argsort(cl)[:130]; a, b = np.meshgrid(iu, il, indexing='ij'); a, b = a.ravel(), b.ravel()
            open_ = 42 + G[a, 1] - G[b, 1]; c = cu[a] + cl[b] + 3 * (np.maximum(0, 34 - open_) / 12) ** 2 + (np.maximum(0, open_ - 66) / 16) ** 2 + (np.abs(G[a, 0] - G[b, 0]) / 18) ** 2 + .5 * (np.abs(G[a, 2] - G[b, 2]) / 30) ** 2; pu, pl = u[a, 5:7], l[b, 5:7]; ang = np.degrees(np.arctan2(np.abs(pu[:, 0] * pl[:, 1] - pu[:, 1] * pl[:, 0]), (pu * pl).sum(1))); c = c + 2.5 * (np.maximum(0, 26 - ang) / 10) ** 2; k = np.argsort(c)[:260]; cand.append(np.stack([a[k], b[k]], 1)); cost.append(c[k])
        best = None; X = [np.concatenate([G[c[:, 0]], G[c[:, 1]]], 1) / np.tile([9, 9, 12], 2) for c in cand]; acc = np.zeros(260); back = []
        for t in range(3 * N): f = t % N; st = ((X[f][:, None] - X[f - 1][None]) ** 2).sum(2) * .55 + acc; i = st.argmin(1); back.append(i); acc = st[np.arange(260), i] + cost[f]
        i = int(acc.argmin()); path = []
        for t in range(3 * N - 1, -1, -1): path.append(i); i = back[t][i]
        path = path[::-1][N:2 * N]
        for j, n in enumerate(('WingUp.', 'WingLo.')):
            g = np.array([G[cand[f][path[f], j]] for f in range(N)]); w = np.minimum(np.arange(N), N - np.arange(N)); w = np.exp(-.5 * (w / 1.8) ** 2); out[n + s] = np.fft.irfft(np.fft.rfft(g, axis=0) * np.fft.rfft(w / w.sum())[:, None], N, axis=0)
    return out
BEATS, SWING, ROLL = 16, 4.0, 2.5          # flutter: whole beats in the loop, so it closes; degrees up and down, and about the wing's length a quarter beat later
def flutter(n, f):
    a = 2 * math.pi * BEATS * f / N - (.6 if n.startswith('WingLo') else 0) - (.3 if n[-1] == 'R' else 0); return np.array([0, SWING * math.sin(a), -ROLL * math.cos(a)])
def put(f, T):
    sc.frame_set(f); C = sb.bone_m('chest')
    for n in WINGS:
        M = np.eye(4); M[:3, :3] = turns(n, T[n][f] + flutter(n, f))[0]; M[:3, 3] = HEAD[n] - M[:3, :3] @ HEAD[n]; b = RIG.pose.bones[n]; b.matrix = Matrix(C @ M @ B[n]); b.location = (0, 0, 0); b.scale = (1, 1, 1)
if __name__ == '__main__':
    if '--search' in A:
        i, k = map(int, opt('--part', '0/1').split('/')); TAB = helmet_table(); fr = list(range(i, N, k)); R = [search(f, TAB) for f in fr]; np.savez(opt('--search', ''), frames=fr, **{n: np.array([r[n] for r in R]) for n in WINGS}); sys.stdout.flush(); os._exit(0)
    FILE = os.path.join(HERE, 'wing_turns.json')
    if '--use' in A:
        F = [np.load(p) for p in glob.glob(os.path.join(opt('--use', ''), '*.npz'))]; R = {n: np.zeros((N, len(G), 7)) for n in WINGS}
        for z in F:
            for n in WINGS: R[n][z['frames']] = z[n]
        T = choose(R); json.dump({n: T[n].round(2).tolist() for n in WINGS}, open(FILE, 'w'))
    T = {n: np.array(t) for n, t in json.load(open(FILE)).items()}
    prev = {}
    for f in range(N + 1):
        put(f % N, T)
        for n in WINGS:
            b = RIG.pose.bones[n]; q = b.rotation_quaternion.copy(); q = -q if n in prev and q.dot(prev[n]) < 0 else q; prev[n] = q; b.rotation_quaternion = q; [b.keyframe_insert(c, frame=f) for c in ('rotation_quaternion', 'location', 'scale')]
    for n in WINGS if '--use' in A else []:
        g = np.array([np.abs(G - T[n][f]).sum(1).argmin() for f in range(N)]); r = R[n][np.arange(N), g]; best = np.array([bad(R[n][f]).min() for f in range(N)]); print('%s turns %s to %s, fastest %.0f a frame | nearest scored: helmet %.3f (f%d) snow %.3f (f%d) jacket %.3f (f%d) | seen %.2f (f%d) | deepest in the helmet, hidden behind it %.3f (f%d) | no free turn in %s' % (n, T[n].min(0).round(), T[n].max(0).round(), np.abs(np.diff(T[n], axis=0)).max(), *[v for c in range(3) for v in (r[:, c].max(), r[:, c].argmax())], r[:, 3].min(), r[:, 3].argmin(), r[:, 4].max(), r[:, 4].argmax(), np.where(best > .3)[0].tolist()), flush=True)
    print('STILLS', {f: {n: T[n][f].round().tolist() for n in WINGS} for f in (0, 10, 24, 44, 63)})
    # proof: size and root are the base's
    w = 0.; sz = 0.
    for f in range(N):
        sc.frame_set(f); C = sb.bone_m('chest')
        for n in WINGS: b = RIG.pose.bones[n]; w = max(w, np.linalg.norm(np.array(b.head) - ap(C, HEAD[n]))); sz = max(sz, np.abs(np.linalg.norm(np.array(b.matrix)[:3, :3], axis=0) - 1).max())
    print('PROOF root moves %.6f, size differs %.6f' % (w, sz))
    with D.libraries.load(os.path.abspath(os.path.join(HERE, '../../../bee-base.blend'))) as (a, b): b.materials = ['Bee wing']; b.meshes = [m for m in a.meshes if m.startswith('Wing')]
    text = lambda m: str([(x.type, [tuple(i.default_value) if hasattr(i.default_value, '__iter__') and not isinstance(i.default_value, str) else i.default_value for i in x.inputs if hasattr(i, 'default_value')]) for x in m.node_tree.nodes]); mine = D.objects['WingUp.L'].data.materials[0]; print('PROOF material as in the base:', text(mine) == text(b.materials[0]))
    for m in b.meshes:
        o = next((D.objects[n] for n in WINGS if m.name.startswith(n)), None); x, y = (np.array([v.co for v in q.vertices]) for q in (m, o.data)) if o else (0, 0); print('PROOF mesh', m.name, 'same points:', o is not None and x.shape == y.shape and float(np.abs(x - y).max()) < 1e-6)
    for m in list(b.meshes): D.meshes.remove(m)
    D.materials.remove(b.materials[0]); sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--out', bpy.data.filepath)), compress=True)
