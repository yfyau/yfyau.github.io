"""Measures how an arm looks, on the posed mesh: joint angles, roll, thickness, how sharply the centre line turns. Used by f18_check.py; also runs alone on any scene with the bee.

blender -b FILE.blend --python-exit-code 1 -P armlook.py -- [--frames 0,24]
"""
import bpy, sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(HERE, '..', 'blockout'))
import solve as S, bee_build as bb, bee_rig
nrm = S.nrm
def angle(a, b): return math.degrees(math.acos(np.clip(nrm(a) @ nrm(b), -1, 1)))
def roll(A, B, ax):
    """turn of frame B against frame A about the axis ax (swing removed), degrees"""
    q = B @ A.T; w = math.sqrt(max(1e-9, 1 + np.trace(q))); t = 2 * math.atan2(np.array([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) @ ax / (2 * w), .5 * w); return math.degrees((t + math.pi) % (2 * math.pi) - math.pi)
def measure(sd):
    o = bpy.data.objects['Arm.' + sd]; rig = bpy.data.objects['BeeRig']; s = 1 if sd == 'L' else -1; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', V); V = S.ap(np.array(o.matrix_world), V.reshape(-1, 3))
    fa, fn = np.array([p.vertices[0] for p in m.polygons]), np.array([p.normal for p in m.polygons]); ed = {}
    for i, p in enumerate(m.polygons):
        for k in p.edge_keys: ed.setdefault(k, []).append(i)
    e.to_mesh_clear(); X0 = bee_rig.co(o) * [s, 1, 1]; x = X0[:, 0]; P = rig.pose.bones; M = {n: np.array(P[n + sd].matrix) for n in ('upperarm.', 'forearm.', 'hand.')}; T = {n: M[n][:3, :3] @ np.linalg.inv(np.array(rig.data.bones[n + sd].matrix_local))[:3, :3] for n in M}; sh, el, wr = (M[n][:3, 3] for n in M)
    R = {n: nrm(np.array(rig.data.bones[n + sd].tail_local) - np.array(rig.data.bones[n + sd].head_local)) for n in M}; fw = nrm(wr - el); C = np.array(P['chest'].matrix)[:3, :3] @ np.linalg.inv(np.array(rig.data.bones['chest'].matrix_local)[:3, :3]); hw = T['hand.'] @ R['forearm.']       # where the straight hand would point the forearm
    u = nrm(wr - sh); off = el - sh - u * ((el - sh) @ u); off = C.T @ off * [s, 1, 1]      # elbow away from the line shoulder-wrist, in chest space: x outward, z up
    xs = np.arange(.80, 1.70, .03); c, c0, t, t0 = [], [], [], []
    for a in xs: i = np.abs(x - a) < .022; c.append(V[i].mean(0)); c0.append(X0[i].mean(0))
    c, c0 = np.array(c), np.array(c0); d, d0 = np.gradient(c, axis=0), np.gradient(c0, axis=0); w = []
    for j, a in enumerate(xs):
        i = np.abs(x - a) < .022; r = []
        for Q, k, dd in ((V[i], c[j], d[j]), (X0[i], c0[j], d0[j])):
            n = nrm(dd); p = nrm(np.cross(n, [.31, .52, .79])); q = np.cross(n, p); an = np.linspace(0, np.pi, 24, endpoint=False); D = np.cos(an)[:, None] * p + np.sin(an)[:, None] * q; h = (Q - k) @ D.T; r.append((h.max(0) - h.min(0)).min())
        w.append(r[0] / r[1])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; dn = d / np.linalg.norm(d, axis=1)[:, None]; turn = [max([angle(dn[j], dn[k]) for k in range(j + 1, len(xs)) if L[k] - L[j] <= .20] or [0]) for j in range(len(xs))]
    inside = [k for k, f in ed.items() if len(f) == 2 and .80 < x[k[0]] < 1.70]; crease = max(math.degrees(math.acos(np.clip(fn[ed[k][0]] @ fn[ed[k][1]], -1, 1))) for k in inside)
    return dict(elbow=angle(el - sh, wr - el), wrist=angle(hw, fw), roll_elbow=roll(T['upperarm.'], T['forearm.'], fw), roll_wrist=roll(T['forearm.'], T['hand.'], fw), out=off[0], down=-off[2], back=off[1], thin=min(w), thin_at=xs[int(np.argmin(w))], fat=max(w), turn=max(turn), turn_at=xs[int(np.argmax(turn))], crease=crease, line=c, width=w)
def show(sd, r): print('%s: elbow bend %.0f, wrist bend %.0f, roll across elbow %.0f + wrist %.0f = %.0f; elbow out %.2f down %.2f back %.2f; thickness %.2f of rest at x %.2f (elbow 1.16, wrist 1.66), most %.2f; sharpest turn %.0f deg in .20 at x %.2f; crease %.0f' % (sd, r['elbow'], r['wrist'], r['roll_elbow'], r['roll_wrist'], r['roll_elbow'] + r['roll_wrist'], r['out'], r['down'], r['back'], r['thin'], r['thin_at'], r['fat'], r['turn'], r['turn_at'], r['crease']))
if __name__ == '__main__':
    fr = sys.argv[sys.argv.index('--frames') + 1].split(',') if '--frames' in sys.argv else [bpy.context.scene.frame_current]
    for f in fr:
        bpy.context.scene.frame_set(int(f)); bpy.context.view_layer.update(); print('FRAME', f); [show(sd, measure(sd)) for sd in 'LR']
