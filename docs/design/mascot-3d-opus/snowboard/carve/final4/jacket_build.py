"""Builds final4/carve_ride.blend: final3's animated scene with a jacket whose shoulders, elbows and hood are round on every frame.

blender -b ../final3/carve_ride.blend --python-exit-code 1 -P jacket_build.py -- [--out FILE.blend] [--at 0,10,24]

The old jacket was one thick tube bent by bone weights: sharp at the elbow, square at the shoulder, with a wide hood cut to a crest by the head.
Here the sleeve is swept along a smooth curve through shoulder, elbow and wrist, and the cloth round shoulder and hood is laid, frame by frame, onto one
rounded shape (torso + sleeves + hood roll - head). The result is stored as one shape key a frame. Poses, camera, plaid, snow and trims are final3's.
"""
import bpy, sys, os, time
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'final3'))
import carve_ride_build as c3                 # read only: plaid, helpers
sb, bb, ba, ss, ap, nrm, A, opt, N = c3.sb, c3.bb, c3.ba, c3.ss, c3.ap, c3.nrm, c3.A, c3.opt, c3.N
D = bpy.data; sc = bpy.context.scene; RIG = sb.RIG = D.objects['BeeRig']; smin, smax = sb.smin, sb.smax; BY = bb.BY
EL = bb.SH + (bb.EL - bb.SH) * sb.ARM; WR = EL + (bb.WR - bb.EL) * sb.ARM
VOX = .016
KNOT = np.array([-.3, .25, bb.SH[0], EL[0], WR[0], 2.7]); U = np.linspace(-.1, 2.5, 80)          # along the arm, by rest x
RAD = ([.25, .67, 1.0, 1.33, 1.99], [.28, .325, .335, .330, .300])
BLUR = .17          # how softly the sleeve turns at shoulder and elbow

def bones(): return {n: sb.bone_m(n) for n in ('hips', 'chest', 'head', 'upperarm.L', 'upperarm.R', 'forearm.L', 'forearm.R')}
REST = {n: np.eye(4) for n in ('hips', 'chest', 'head', 'upperarm.L', 'upperarm.R', 'forearm.L', 'forearm.R')}
def curve(M, sd):
    """centre line of a sleeve: points, tangents and a frame carried along without twisting, then turned evenly to meet the forearm"""
    m = np.array([1 if sd == 'L' else -1, 1, 1]); C = M['chest']; k0 = ap(C, np.array([[-.3, .03, 1.93], [.25, .03, 1.95]]) * m); a = ap(C, (bb.SH - [0, 0, .06]) * m); e, w = ap(M['upperarm.' + sd], EL * m), ap(M['forearm.' + sd], WR * m)
    K = np.vstack([k0, a, e, w, w + (w - e) / (WR[0] - EL[0]) * (2.7 - WR[0])]); fine = np.linspace(-.3, 2.7, 301); P = np.stack([np.interp(fine, KNOT, K[:, i]) for i in range(3)], 1); g = np.exp(-.5 * (np.arange(-60, 61) * .01 / BLUR) ** 2); g /= g.sum()
    pad = np.vstack([P[0] + (P[1] - P[0]) * np.arange(-60, 0)[:, None], P, P[-1] + (P[-1] - P[-2]) * np.arange(1, 61)[:, None]]); P = np.stack([np.convolve(pad[:, i], g, 'valid') for i in range(3)], 1); T = nrm(np.gradient(P, axis=0))
    R = [C[:3, :3] @ ba.swing(tuple(m * [1, 0, 0]), nrm(C[:3, :3].T @ T[0]))]
    for i in range(1, 301): R.append(np.array(ba.swing(tuple(T[i - 1]), T[i])) @ R[-1])
    R = np.array(R); i = int(round((WR[0] + .3) / .01)); F = M['forearm.' + sd][:3, :3]; v = R[i].T @ (F @ [0, 0, 1.]); x0 = R[i].T @ T[i]; z = np.array([0, 0, 1.]); z = nrm(z - x0 * (z @ x0)); v = nrm(v - x0 * (v @ x0)); tw = np.arctan2(np.cross(z, v) @ x0, z @ v)
    q = np.clip((fine - .55) / (WR[0] - .55), 0, 1) * tw; c, s = np.cos(q), np.sin(q); Tx = np.zeros((301, 3, 3)); Tx[:, 0, 1], Tx[:, 0, 2], Tx[:, 1, 2] = -T[:, 2], T[:, 1], -T[:, 0]; Tx -= Tx.transpose(0, 2, 1)
    Q = np.eye(3) * c[:, None, None] + s[:, None, None] * Tx + (1 - c)[:, None, None] * T[:, :, None] * T[:, None, :]; return fine, P, T, Q @ R
def tube(P, cv):
    fine, c, T, _ = cv; c, T, u = c[20:281:4], T[20:281:4], fine[20:281:4]; i = ((P * P).sum(1)[:, None] - 2 * P @ c.T + (c * c).sum(1)).argmin(1); q = P - c[i]; t = np.clip((q * T[i]).sum(1), -.03, .03); q = q - T[i] * t[:, None]; u = u[i] + t; return np.linalg.norm(q, axis=1) - np.interp(u, *RAD), u
def torso(Q):
    keep = sb.bone_m; sb.bone_m = lambda b: np.eye(4); d = sb.torso_sdf(Q)[0]; sb.bone_m = keep; return d
def hood(Q):
    """a soft roll lying round the neck: slim at the zip, fuller behind, round all over"""
    q = Q - [0, BY, 0]; a = np.arctan2(q[:, 0], -q[:, 1]); b = ss(np.abs(a), .30, 2.3); r = np.hypot(q[:, 0], q[:, 1] / np.where(q[:, 1] > 0, .86, .92)); R = .62 + .165 * b; w, h = .10 + .10 * b, .17 + .01 * b; k = np.hypot((r - R) / w, (Q[:, 2] - 2.18 - .04 * b) / h); return (k - 1) * np.minimum(w, h) * .95
def neck(Q): return sb.ell(Q, np.array([0, BY - .03, 2.50]), np.array([.55, .52, .42]))          # room for the neck
def head(P, M):
    e = np.full(len(P), 9.); H = ap(np.linalg.inv(M['head']), P); k = np.linalg.norm(H - bb.HC, axis=1) < 1.9
    if k.any(): e[k] = sb.head_off(H[k])[0] - .03 - .17 * ss(np.abs(np.arctan2(H[k][:, 0], -(H[k][:, 1] - bb.HC[1]))), .95, 1.15) * ss(H[k][:, 2], 2.42, 2.58)
    return e
def shape(P, M, cv, chin=True):
    Q = ap(np.linalg.inv(M['chest']), P); d = torso(Q)
    for sd in 'LR': d = smin(d, tube(P, cv[sd])[0], .24)
    d = smax(smin(d, hood(Q), .13), -neck(Q), .08); return smax(d, -head(P, M), .14) if chin else d

def cut():
    """the jacket at rest, arms out"""
    cv = {s: curve(REST, s) for s in 'LR'}
    def fn(P):
        d = torso(P)
        for s in 'LR':
            t, u = tube(P, cv[s]); end = np.abs(P[:, 0]) - WR[0] - .02; end = np.where(P[:, 0] * (1 if s == 'L' else -1) > 0, end, -2.)
            t = t - .022 * ss(end, -.15, -.12) + .013 * np.exp(-((end + .135) / .012) ** 2); hole = t + .055; t = smax(t, end, .07); t = smax(t, -np.maximum(hole, -.10 - end), .05); d = smin(d, t, .24)
        return smax(smin(d, hood(P), .13), -neck(P), .08)
    V, F = sb.mesh(fn, [-2.15, -1.2, .8], [2.15, 1.4, 2.6], VOX / sb.VOX); V = np.asarray(V); a = np.arctan2(V[:, 0], BY - V[:, 1]); V[:, 2] -= .063 * np.cos(a) * np.minimum(np.hypot(V[:, 0], V[:, 1] - BY), 1) * (1 - ss(V[:, 2], .95, 1.65)); return V, F          # the hem dips in front as in final3, where the zip ends
def spread(x, a, b, deg, n, times, k=.5):
    for _ in range(times): x = x + k * ((np.bincount(a, x[b], n) + np.bincount(b, x[a], n)) / deg - x)
    return x

def zip_on_top():
    """in the deep heel-side fold the cloth would swallow part of the zip"""
    for k, off in (('Zip tape', .010), ('Zip teeth', .022)):
        q = D.objects[k].modifiers.new('Over jacket', 'SHRINKWRAP'); q.target = D.objects['Jacket']; q.wrap_method = 'NEAREST_SURFACEPOINT'; q.wrap_mode = 'OUTSIDE'; q.offset = off
def main():
    t0 = time.time(); out = os.path.abspath(opt('--out', os.path.join(HERE, 'carve_ride.blend'))); assert 'final3' not in out
    J = D.objects['Jacket']; old = np.empty(len(J.data.vertices) * 3, np.float32); J.data.vertices.foreach_get('co', old); old = old.reshape(-1, 3); oldt = sb.tree(old, [p.vertices[:] for p in J.data.polygons]); mat = J.data.materials[0]; welts = [m for m in D.objects['Pocket welts'].data.materials]
    V, F = cut(); n = len(V); me = D.meshes.new('Jacket'); me.from_pydata(V.tolist(), [], F); me.update(); J.modifiers.clear(); J.vertex_groups.clear(); olddata = J.data; J.data = me; D.meshes.remove(olddata); me.name = 'Jacket'
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); print('cut: %d points, %.0fs' % (n, time.time() - t0), flush=True)
    c3.plaid_jacket(J); m = me.materials[0]; me.materials.clear(); me.materials.append(mat); D.materials.remove(m); mat.name = 'Snowboard jacket plaid'; w = D.objects['Pocket welts'].data.materials; w.clear(); [w.append(x) for x in welts]
    newt = sb.tree(V, F)          # the trims move with the front of the jacket
    for k in ('Zip tape', 'Zip teeth', 'Zip pull', 'Pocket welts', 'Pocket zips'):
        o = D.objects[k].data; q = np.empty(len(o.vertices) * 3, np.float32); o.vertices.foreach_get('co', q); q = q.reshape(-1, 3); dy = []
        for v in q:
            a, b = (t.ray_cast(Vector((v[0], -2.5, min(v[2], 2.27))), Vector((0, 1, 0)))[0] for t in (oldt, newt)); dy.append(b.y - a.y if a and b else 0.)
        dy = np.array(dy); print('trim %s: moved %.3f to %.3f' % (k, dy.min(), dy.max())); q[:, 1] += dy; o.vertices.foreach_set('co', q.ravel()); o.update()
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); a, b = E.reshape(-1, 2).T; deg = np.bincount(a, minlength=n) + np.bincount(b, minlength=n); x = np.abs(V[:, 0]); z = V[:, 2]
    up = np.maximum(ss(z, 1.55, 1.85), ss(x, 1.10, 1.25)); arm = spread(ss(x, .50, 1.02) * up, a, b, deg, n, 150); arm[x > 1.4] = 1; arm = np.clip(arm, 0, 1)
    lay = spread(np.maximum(ss(z, 1.78, 1.96), ss(x, .50, .80) * ss(z, 1.60, 1.85)) * (1 - ss(x, 1.30, 1.55)), a, b, deg, n, 40); ease = spread((ss(x, .40, .60) * (1 - ss(x, 1.25, 1.5)) * ss(z, 1.55, 1.8)), a, b, deg, n, 60); hs = ss(z, .95, 1.75)[:, None]; side = V[:, 0] > 0; near = np.where((lay > .01) | (ease > .01))[0]; to = np.zeros(n, int); to[near] = range(len(near)); k = (np.isin(a, near) & np.isin(b, near)); ea, eb = to[a[k]], to[b[k]]; c = len(near); dg = np.maximum(np.bincount(ea, minlength=c) + np.bincount(eb, minlength=c), 1)[:, None]; r0 = {}; F_ = np.array(F)[np.isin(np.array(F), near).all(1)]; Fn = to[F_]
    for s in 'LR': r0[s] = curve(REST, s)
    def normals(Y): g = np.cross(Y[Fn[:, 2]] - Y[Fn[:, 0]], Y[Fn[:, 3]] - Y[Fn[:, 1]]); return nrm(np.stack([sum(np.bincount(Fn[:, j], g[:, i], c) for j in range(4)) for i in range(3)], 1) + 1e-12)
    def bake(f):
        sc.frame_set(f); M = bones(); cv = {s: curve(M, s) for s in 'LR'}; Y = ap(M['hips'], V) * (1 - hs) + ap(M['chest'], V) * hs
        for s, q in (('L', side), ('R', ~side)):
            i = np.where(q & (arm > 0))[0]; u = np.clip((x[i] + .3) / .01, 0, 299); j = u.astype(int); g = (u - j)[:, None]; mixv = lambda A_: A_[j] * (1 - g) + A_[j + 1] * g; o = V[i] - mixv(r0[s][1]); R = cv[s][3][j] @ r0[s][3][j].transpose(0, 2, 1); S = mixv(cv[s][1]) + (R @ o[..., None])[..., 0]; Y[i] += arm[i, None] * (S - Y[i])
        X = Y[near]; ly, es = lay[near][:, None], ease[near][:, None]; avg = lambda X: np.stack([np.bincount(ea, X[eb, i], c) + np.bincount(eb, X[ea, i], c) for i in range(3)], 1) / dg
        for it in range(26):
            if it < 20:
                for _ in range(6): X = X + es * .5 * (avg(X) - X)
            d = shape(X, M, cv); e = 4e-3; G = nrm(np.stack([shape(X + e * np.eye(3)[i], M, cv) - d for i in range(3)], 1) + 1e-12) if it % 5 == 0 or it > 22 else G; X = X - ly * (np.clip(d, -.12, .12))[:, None] * G * (.6 if it < 20 else .9)
        for _ in range(3): X = X + ly * .5 * (avg(X) - X)
        Y[near] = X; return Y, float(np.abs(shape(X, M, cv) * lay[near]).max())
    frames = [int(i) for i in opt('--at', '').split(',')] if '--at' in A else range(N); J.shape_key_add(name='rest'); K = me.shape_keys; got = {}
    for f in frames: t = time.time(); got[f], d = bake(f); print('laid %d: off the shape by at most %.3f, %.1fs' % (f, d, time.time() - t), flush=True)
    for f in range(N): Y = got.get(f, next(iter(got.values()))); q = J.shape_key_add(name='f%03d' % f, from_mix=False); q.data.foreach_set('co', Y.astype(np.float32).ravel()); q.interpolation = 'KEY_LINEAR'
    K.use_relative = False; at = [q.frame for q in K.key_blocks]
    for f in range(N): K.eval_time = at[f + 1]; K.keyframe_insert('eval_time', frame=f)
    # the outside of the jacket stays outside the trousers, as before
    Nn = np.empty(n * 3, np.float32); me.vertices.foreach_get('normal', Nn); Nn = Nn.reshape(-1, 3); rad = V - [0, BY, 0]; outer = ((rad[:, :2] * Nn[:, :2]).sum(1) / np.maximum(np.linalg.norm(rad[:, :2], axis=1), 1e-6) > -.15) & (x < 1.3); w = np.round(outer * (1 - ss(z, 1.75, 2.05)), 2); g = J.vertex_groups.new(name='Over trousers')
    for y in np.unique(w[w > 0]): g.add(np.where(w == y)[0].tolist(), float(y), 'REPLACE')
    q = J.modifiers.new('Over trousers', 'SHRINKWRAP'); q.target = D.objects['Trousers']; q.wrap_method = 'NEAREST_SURFACEPOINT'; q.wrap_mode = 'OUTSIDE'; q.offset = .022; q.vertex_group = g.name
    zip_on_top()
    sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('saved %.0fs' % (time.time() - t0), flush=True)
if __name__ == '__main__': main()
