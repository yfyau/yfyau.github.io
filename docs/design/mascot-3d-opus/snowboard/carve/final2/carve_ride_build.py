"""Builds carve_ride.blend: the snowboard bee in linked carves, a seamless loop of 4 s. After the mannequin the owner chose ("up-unweighted with
extension"): tall at the edge change, a compact fold into the turn, then stretched out low over the snow.

blender -b --factory-startup --python-exit-code 1 -P carve_ride_build.py -- [--out FILE.blend] [--no-snow] [--refit FILE.npz] [--preview DIR [--at 0,24,65] [--size 420]]
blender -b --factory-startup -P carve_ride_build.py -- --frames DIR --mp4 FILE.mp4      (only packs rendered frames f000.png..., three loops)

Reads ../../snowboard.blend (shapes, clothes, materials, lights) and never writes it. Final frames: barista_render.py, as for the riding loop.
World: z = 0 is the snow. The camera stands still; the snow slides past under the rider. Every channel is a function of frame / N, so frame N equals frame 0.
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'rough'))
import rough_build as v1                     # read only: small helpers
sb, rb, ba, bb, bee_rig = v1.sb, v1.rb, v1.ba, v1.bb, v1.bee_rig; ss, rotm, ap, nrm, m4, ev = v1.ss, v1.rotm, v1.ap, v1.nrm, v1.m4, v1.ev
A, opt = v1.A, v1.opt; N, MS = 80, 50; SEC = N * MS / 1000; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); v1.N = N

# ------------------------------------------------------------------ key poses on the beats of the reference, seconds. Everything is read from this table
# edge: board on the snow, + toe-side | hips: moved from the base pose, rider space | hip fold, twist | chest fold, side, twist (twist opens to the nose) | head roll about its sight, pitch, neck |
# wing tuck | right, left hand on the snow | right arm, left arm: along the travel, to the left of it, up
KEY = [
 (0.00, [  0,   0, .18, 1.02,  1,  2,   1, 0,  6,    0, 0, .07,  0,  0, 0,  -.70, -.22, -.66,   .70, -.18, -.66]),      # tall
 (0.48, [ 34, -.04, .16, .58,  14,  8,  12, 0, 16,   -4, 2, .42,  0,  0, 0,  -.56, -.45, -.70,   .62, -.45, -.62]),      # compact over the board, into the toe side
 (0.75, [ 58, -.04, .00, .78,  12,  9,   0, 0, 22,  -14, 3, .46,  0, .9, 0,  -.42, -.75, -.60,   .62,  .10, -.45]),
 (1.02, [ 74,  .36,  .02, 1.26,  4, 10,  -4, 16, 28, -26, 3, .57,  0,  1, 0,  -.25, -.92, -.50,   .50,  .72, -.05]),      # stretched out
 (1.28, [ 75,  .36,  .02, 1.28,  4, 10,  -4, 16, 30, -28, 3, .57,  0,  1, 0,  -.20, -.95, -.50,   .50,  .74, -.05]),
 (1.55, [ 56, -.02, .00, .60,  14,  8,   2, 0, 20,  -14, 2, .30,  0, .9, 0,  -.40, -.70, -.70,   .66, -.10, -.55]),      # gathers back
 (2.00, [  0,   0, .18, 1.02,  1,  2,   1, 0,  4,    0, 0, .07,  0,  0, 0,  -.70, -.22, -.66,   .70, -.18, -.66]),      # tall
 (2.48, [-36, -.06, .34, .80,  12,  8,  16, 0, 18,    6, 2, .24, .6, 0, .2,  -.80, -.42, -.45,   .66,  .30, -.66]),      # compact, into the heel side
 (2.75, [-56, -.06, .36, 1.00,  10,  9,  15, 0, 22,   16, 2, .32, .9, 0, .9,  -.70, -.62, -.20,   .48,  .65, -.60]),
 (3.02, [-71,  .40, .26, .88,  16, 10,  17, 11, 28,   26, 2, .27,  1, 0, 1,   -.52, -.84, -.05,   .35,  .88, -.55]),      # hips low behind the board, trunk curled up over the front foot
 (3.28, [-75,  .44, .23, .71,  20, 10,  23, 13, 30,   26, 2, .27,  1, 0, 1,   -.52, -.84, -.05,   .35,  .92, -.55]),
 (3.55, [-52, -.06, .32, .98,  9,  8,  12, 0, 20,   12, 2, .20, .8, 0, .7,  -.75, -.45, -.25,   .50,  .66, -.60])]
_n = 2400; _u = np.arange(_n) / _n; _k = np.fft.rfftfreq(_n, 1 / _n); _x = np.array([k[0] for k in KEY] + [SEC]) / SEC; _t = np.array([k[1] for k in KEY] + [KEY[0][1]], float)
_t = np.stack([np.fft.irfft(np.fft.rfft(np.interp(_u, _x, c)) * np.exp(-2 * (np.pi * _k * .085 / SEC) ** 2), _n) for c in _t.T], -1)
def par(t): x = (t % 1) * _n; i = int(x); f = x - i; return _t[i % _n] * (1 - f) + _t[(i + 1) % _n] * f
_r = _t[:, 0] / 70.
# who turns when, seconds. gaze: way the face points in the world, 0 = the -Y side, 90 = picture right of it (the camera stands at 108) | chest, hips: opened to the nose, from the cross axis of the board |
# lean: how far the head goes over with the body, + toe-side | chin: + down. The gaze starts into the new turn well before the edge change (0 and 2 s), the chest follows, the hips come last
LOOK = [(0.00,  92, 36, 14,   0,  0), (0.25,  74, 23, 13,   9, -2), (0.50,  63, 17, 10,  17, -9), (1.00,  80, 26, 10,  32, -33), (1.35,  78, 26, 10,  33, -33), (1.66,  70, 18, 5,  18, -10), (1.84,  66, 24, 5,  7, -3),
        (2.00,  82, 33, 6,   0,  0), (2.25,  99, 43, 9,  -10,  2), (2.50, 107, 45, 12,  -20,  5), (3.00, 113, 43, 16,  -36, 10), (3.35, 118, 42, 17,  -38, 10), (3.66, 119, 41, 17, -20,  5), (3.84, 107, 39, 16, -7,  2)]
_x = np.array([k[0] for k in LOOK] + [SEC]) / SEC; _l = np.array([k[1:] for k in LOOK] + [LOOK[0][1:]], float); _l = np.stack([np.fft.irfft(np.fft.rfft(np.interp(_u, _x, c)) * np.exp(-2 * (np.pi * _k * .10 / SEC) ** 2), _n) for c in _l.T], -1)
def look(t): return np.array([cyc(c, t) for c in _l.T], float)
def cyc(a, t): return np.interp(np.asarray(t, float) % 1, np.arange(_n + 1) / _n, np.r_[a, a[0]])
def turn(t): return cyc(_r, t)
# the path: constant speed along a heading that the turn changes, so yaw, track and lean belong together
MEAN, SWING, SPEED = 38., 20., 6.2
_h = -np.cumsum(_r - _r.mean()); _h -= (_h.max() + _h.min()) / 2; _h = MEAN + SWING * _h / _h.max(); _v = np.stack([np.cos(np.radians(_h)), np.sin(np.radians(_h))], -1) * SPEED
LAPV = _v.mean(0) * SEC; _d = np.cumsum(_v - _v.mean(0), 0) * SEC / _n; _d -= (_d.max(0) + _d.min(0)) / 2; DRIFT = -_v.mean(0); DIR = nrm(LAPV)
def heading(t): return cyc(_h, t)
def dev(t): return np.stack([cyc(_d[:, 0], t), cyc(_d[:, 1], t)], -1)
def left(t): h = np.radians(heading(t)); return np.stack([-np.sin(h), np.cos(h)], -1)
CAM = float(opt('--az', 108)); RIGHT = np.array([math.cos(math.radians(CAM)), math.sin(math.radians(CAM)), 0.])          # the camera stands this far round towards the nose, degrees from the -Y side; and picture right
def edge(t): return cyc(_t[:, 0], t)
def press(t): r = turn(t); return np.where(r > 0, np.clip((r - .15) / .80, 0, 1) ** .85, np.clip((-r - .22) / .78, 0, 1) ** 1.2)          # the toe side throws snow as soon as the edge bites
def board(t):
    """rider space -> world: tipped about the edge that cuts, and that edge stays on the path"""
    r = float(turn(t)); a = float(edge(t)); R = rotm(Z, float(heading(t))) @ rotm(Y, -2. * max(-r, 0)) @ rotm(X, a) @ rotm(Z, -sb.YAW)
    low = (v1.BASE @ R.T)[:, 2]; k = 60.; z = np.log(np.exp(-k * low).mean()) / k + .02; p = dev(t) + left(t) * sb.HALF * math.cos(math.radians(a)) * math.tanh(3 * r); return m4(R, [*p, z - .07 * r * r])

# ------------------------------------------------------------------ pose, in rider space: whatever is upright on the board leans with the board
KNEE = {}          # how far each knee swings round the line from hip to ankle, by frame: found by knee_ik, then smoothed round the loop by run()
def knee_ik(sd, F, f):
    """sb.leg_ik, with the swing of the knee taken from KNEE when it is there"""
    P = sb.RIG.pose.bones; hip = np.array(P['thigh.' + sd].head); an = ap(F, [0, 0, sb.ANKLE]); d = an - hip; D = np.linalg.norm(d); reach = D / (sb.THIGH + sb.SHIN); assert reach < .99, 'a leg is too short'
    u = d / D; c = (sb.THIGH ** 2 + D * D - sb.SHIN ** 2) / (2 * sb.THIGH * D); toe = F[:3, :3] @ np.array([0, -1., 0]); p = nrm(toe - u * (toe @ u)); q = np.cross(u, p); at = lambda a: hip + sb.THIGH * (u * c + (np.cos(a) * p + np.sin(a) * q) * math.sqrt(1 - c * c))
    if KNEE: k = KNEE[sd][f]
    else: a = np.linspace(-80, 80, 321); h = nrm((at(np.radians(a)[:, None]) - an)[:, :2]); k = a[np.argmax(h @ toe[:2])]
    kn = at(math.radians(k)); down = np.array([0, 0, -1.]); ba.set_world(P['thigh.' + sd], ba.swing(down, nrm(kn - hip)), hip); ba.set_world(P['shin.' + sd], ba.swing(down, nrm(an - kn)), kn); ba.set_world(P['foot.' + sd], F[:3, :3], an); return reach, k
def leg(sd, F, f):
    """the shared leg solver, with bones that grow just enough when he stretches out; boots keep their size"""
    P = sb.RIG.pose.bones; an = ap(F, [0, 0, sb.ANKLE]); D = np.linalg.norm(an - np.array(P['thigh.' + sd].head)); a, b = LEG; k = float(np.logaddexp(0, 40 * (D / (.95 * (a + b)) - 1)) / 40 + 1); sb.THIGH, sb.SHIN = a * k, b * k
    try: g, k_ = knee_ik(sd, F, f)
    finally: sb.THIGH, sb.SHIN = a, b
    M = {n: P[n + sd].matrix.copy() for n in ('thigh.', 'shin.', 'foot.')}
    for n in M: P[n + sd].matrix = M[n] @ Matrix.Diagonal((1, k if n != 'foot.' else 1, 1, 1)); bpy.context.view_layer.update()
    return float(g), k, float(k_)
LEG = (sb.THIGH, sb.SHIN)
FIT = {n + s: np.zeros((N, 4)) for n in ('WingUp.', 'WingLo.') for s in 'LR'}          # from fit_wings(): small extra turns of each wing, degrees, and how far its root moves out of the back
WINGS = {          # the finished fit, eighty frames of four numbers for each wing: three turns in tenths of a degree, then the root in thousandths. Made by fit_wings(); round frames 24 and 63 faded out, to keep the wings of the approved stills
 'WingUp.L': '''38,43,-118,-17 83,42,-148,-5 82,36,-151,1 15,45,-131,0 22,61,-78,-17 -11,111,-34,-36 -54,103,18,-43 -86,62,88,-48 -53,29,178,-53 -4,-21,201,-59 11,-72,178,-68 36,-54,200,-65 34,-62,191,-65 53,-71,197,-63 24,-32,184,-63 -20,8,144,-60 -56,60,123,-56 -90,79,98,-52 -27,43,44,-57 -3,6,3,-63 0,0,0,-64 0,0,0,-64 0,0,0,-64 0,0,0,-64 0,0,0,-64 0,0,0,-64 0,0,0,-64 0,0,0,-64 0,0,0,-64 -6,7,-1,-63 -30,34,4,-51 -44,66,13,-35 -23,75,12,-36 1,73,13,-40 28,56,25,-45 61,13,24,-47 57,26,3,-49 60,36,-9,-52 56,60,-10,-54 41,62,-7,-55 44,67,-3,-57 34,71,1,-68 16,73,10,-68 -19,73,22,-68 -27,78,30,-65 -35,84,43,-66 -51,75,61,-60 -78,73,70,-56 -118,79,87,-55 -97,69,93,-54 -96,67,95,-53 -101,74,97,-53 -110,74,105,-52 -131,74,98,-49 -139,73,105,-52 -122,64,86,-49 -48,25,35,-39 -6,3,5,-33 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 0,0,0,-32 -13,8,2,-33 -78,50,13,-37 -152,100,30,-44 -153,101,32,-44 -144,103,33,-43 -134,100,33,-44 -120,97,33,-43 -123,96,33,-43 -107,97,30,-43 -98,73,11,-40 -17,49,-63,-31''',
 'WingUp.R': '''-41,-26,6,-16 1,10,18,-6 10,28,24,-1 -8,22,24,0 -33,12,21,1 -12,35,21,4 9,40,30,1 -4,58,26,-2 -31,53,27,1 -46,53,40,1 -27,74,71,1 10,92,113,-7 47,93,152,-12 85,54,182,-36 85,59,201,-43 78,18,203,-45 51,-9,208,-41 30,-25,194,-37 4,-6,75,-27 0,0,9,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 -2,-3,8,-24 -27,-16,64,-28 -42,-33,127,-34 -26,-38,132,-37 -1,-44,142,-40 32,-53,137,-41 23,-58,140,-42 0,-62,129,-42 -25,-69,133,-41 -59,-104,128,-40 -95,-103,109,-39 -76,-104,101,-36 -45,-102,97,-36 -58,-101,99,-36 -63,-101,82,-36 -71,-107,72,-36 -89,-129,70,-38 -147,-179,61,-42 -140,-197,37,-42 -173,-215,24,-42 -126,-200,19,-38 -123,-197,21,-37 -164,-197,29,-43 -132,-167,39,-40 -110,-165,44,-37 -104,-157,42,-36 -90,-132,32,-35 -38,-54,10,-25 -7,-8,1,-18 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 -13,-13,0,-20 -87,-71,0,-34 -163,-140,0,-54 -154,-137,-2,-54 -148,-133,-7,-52 -153,-132,-18,-50 -185,-132,-31,-48 -168,-138,-51,-46 -153,-162,-22,-47 -159,-135,-12,-41 -86,-74,-8,-29''',
 'WingLo.L': '''33,30,0,-15 36,12,0,-16 39,3,0,-16 39,1,0,-16 37,0,0,-16 31,0,0,-16 22,0,0,-16 21,0,0,-16 21,0,0,-16 20,0,0,-16 20,0,0,-16 21,-1,2,-16 23,-5,6,-17 27,-17,22,-18 34,-41,57,-20 46,-21,43,-15 41,22,5,-9 40,30,-9,-3 21,18,-5,-9 3,3,-1,-16 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 0,0,0,-17 5,7,-4,-16 28,42,-23,-7 53,93,-48,5 52,97,-50,6 51,97,-50,7 50,97,-50,7 50,97,-50,6 50,97,-50,6 50,99,-50,5 50,105,-50,2 50,113,-50,3 48,100,-50,2 45,97,-50,1 37,100,-50,0 20,119,-50,-2 31,105,-49,-3 20,86,-40,-5 28,73,-43,-13 13,69,-37,-1 38,62,-36,-9 33,57,-35,-9 32,52,-34,-7 32,43,-34,-5 33,51,-34,-4 33,51,-34,-4 32,52,-34,-5 28,48,-30,-6 11,22,-13,-2 2,4,-2,1 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 0,0,0,2 2,8,0,1 12,49,0,-5 23,95,-1,-11 15,89,-1,-7 -2,65,0,-4 4,72,0,-5 5,69,0,-6 8,74,0,-7 13,71,0,-11 20,64,0,-12 29,51,0,-16''',
 'WingLo.R': '''28,-12,12,-19 29,-5,5,-19 30,-1,1,-19 35,0,0,-19 41,0,0,-18 40,0,0,-18 37,0,0,-17 36,0,0,-17 35,0,0,-17 35,0,0,-17 34,0,0,-17 34,0,0,-17 34,0,0,-17 34,-1,0,-16 34,-6,0,-16 37,-21,0,-14 50,-67,1,-11 50,-85,8,-6 19,-37,0,-7 2,-5,0,-10 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 5,-8,4,-10 30,-51,27,-5 63,-114,61,3 66,-120,65,3 66,-120,65,3 66,-120,65,3 66,-120,65,3 66,-120,65,3 66,-120,65,3 66,-120,65,3 66,-120,65,3 66,-118,64,3 74,-114,61,2 74,-109,58,0 72,-109,53,-1 66,-89,48,-3 48,-58,35,-5 59,-70,35,-12 36,-55,23,-1 46,-64,32,-12 50,-65,34,-10 50,-62,34,-9 50,-58,34,-8 51,-55,34,-8 53,-52,34,-8 58,-52,33,-10 54,-46,29,-12 21,-21,12,-3 2,-3,2,5 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 0,0,0,6 2,-3,2,4 15,-23,15,-10 40,-46,32,-25 34,-38,30,-21 16,-27,19,-14 20,-26,28,-12 12,-18,28,-11 24,-29,31,-11 27,-30,32,-12 28,-27,29,-15 28,-20,21,-18''',
}
for _k, _v in WINGS.items(): FIT[_k][:] = [[float(x) / d for x, d in zip(r.split(','), (10, 10, 10, 1000))] for r in _v.split()]
def fit_wings(outer):
    """on every frame, the smallest extra turn that keeps each wing off helmet, jacket, mitts, trousers and snow; then smoothed round the loop"""
    P = sb.RIG.pose.bones; sc = bpy.context.scene; V = Vector; data = []; dg = bpy.context.evaluated_depsgraph_get; RI = np.array(sb.RIDER.matrix_world)
    def mesh(n):
        e = bpy.data.objects[n].evaluated_get(dg()); me = e.to_mesh(); me.calc_loop_triangles(); X_, T = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32); me.vertices.foreach_get('co', X_); me.loop_triangles.foreach_get('vertices', T); M = np.array(sb.RIDER.matrix_world.inverted() @ e.matrix_world); e.to_mesh_clear(); return X_.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], T.reshape(-1, 3)
    for f in range(N):
        sc.frame_set(f); X_, T = mesh('Jacket'); J = BVHTree.FromPolygons(X_.tolist(), T[outer[T].all(1)].tolist()); O = {n: BVHTree.FromPolygons(*(a.tolist() for a in mesh(n))) for n in ('Helmet', 'Trousers', 'Mitt.L', 'Mitt.R')}; hd = np.array(P['head'].matrix @ P['head'].bone.matrix_local.inverted()); wing = {}
        for n in FIT:
            X_, _ = mesh(n); h = np.array(P[n].head); X_ = X_ - h; near = X_[np.linalg.norm(X_, axis=1) < .3]; X_ = np.r_[X_[::max(1, len(X_) // 110)], near[::max(1, len(near) // 45)]]; wing[n] = X_, np.linalg.norm(X_, axis=1), h
        data.append((J, O, hd, sb.bone_m('chest')[:3, :3], board(f / N), wing))
    H = np.array([v_.co[:] for v_ in bpy.data.objects['Helmet'].data.vertices]); mid = (H.min(0) + H.max(0)) / 2; big = (H.max(0) - H.min(0)) / 2          # the helmet as an ellipsoid, so that no wing hides inside it
    def cost(f, n, o, prev):
        J, O, hd, C, W, wing = data[f]; X_, d, h = wing[n]; Q = C @ rotm(Y, o[2]) @ rotm(Z, o[1]) @ rotm(X, o[0]) @ C.T; q = X_ @ Q.T + h + C[:, 1] * o[3]; low = 9.; c = 3 * max(0., .08 - float((q @ W[:3, :3].T + W[:3, 3])[:, 2].min())); e = (((q - hd[:3, 3]) @ hd[:3, :3] - mid) / big); c += max(0., .97 - float(np.linalg.norm(e[d > .5], axis=1).min()))
        a = b = m = 0.
        for x, k in zip(q, d):
            x = V(x); a = max(a, .08 - O['Helmet'].find_nearest(x)[3]); m = max(m, .05 - O['Mitt.' + n[-1]].find_nearest(x)[3], .04 - O['Trousers'].find_nearest(x)[3])
            y, nn, _, g = J.find_nearest(x); g = g if (x - y).dot(nn) > 0 else -g; low = min(low, g); b = max(b, (.015 if k > .28 else -.028) - g)
        e = np.r_[o[:3] / 30, o[3] / .08]; w = np.r_[(o - prev)[:3] / 8, (o - prev)[3] / .015]; return (c + a + b + m + max(0., low + .012)) / .008 + float(e @ e) + float(w @ w) + 3 * max(0., float(np.abs(o[:3]).max()) - 28)          # low: the root has to reach the jacket
    def best_of(f, n, starts, prev, steps):
        found = []
        for o in starts:
            best = cost(f, n, o, prev)
            for st in steps:
                go = True
                while go:
                    go = False
                    for i in range(4):
                        for sg in (st, -st):
                            z = o.copy(); z[i] += sg if i < 3 else sg * .002; k = cost(f, n, z, prev)
                            if k < best - 1e-6: best, o, go = k, z, True
            found.append((best, tuple(o)))
        return np.array(min(found)[1])
    def smooth(T, w): g = np.exp(-.5 * (np.minimum(np.arange(N), N - np.arange(N)) / w) ** 2); g /= g.sum(); return np.fft.irfft(np.fft.rfft(T, axis=0) * np.fft.rfft(g)[:, None], N, axis=0)
    for n in FIT:
        o = np.zeros(4); T = np.zeros((N, 4))
        for f in [*range(N - 8, N), *range(N)]: o = T[f] = best_of(f, n, (o, o * .4), o, (12, 5, 2))          # from the frame before, and from close to the designed path
        T = smooth(T, 1.2)
        for w in (.7, .45): T = smooth(np.array([best_of(f, n, (T[f],), T[f], (3, 1)) for f in range(N)]), w)          # what the smoothing let slip
        FIT[n][:] = T; print('wing fit %s: up to %.0f degrees, fastest %.1f a frame, root %.3f to %.3f' % (n, np.abs(T[:, :3]).max(), np.abs(np.diff(T[:, :3], axis=0)).max(), T[:, 3].min(), T[:, 3].max()), flush=True)
PALM = .260          # wrist above the snow when the palm lies on it: the underside of the mitt presses in a little
REST = {'L': (.36, 160, 8, .55), 'R': (.55, -15, -60, .58)}          # where the free hand lies: down the thigh from the hip, degrees round it from the front to the outside, turn of the fingers from the line of the thigh, thigh axis to the palm
ELBOW = {'L': (.6, .5, 1.4), 'R': (-.79, -.62, .4)}            # and where its elbow points, in the world
FOLD = {'WingUp.': {(13, 'LR'): ((.58, .54, -.90), (.50, .8, .25)), (14, 'L'): ((.90, .45, .55), (.1, 1, .25)), (14, 'R'): ((1., .25, .10), (.1, 1, .25))}, 'WingLo.': {(13, 'LR'): ((.30, .46, -.80), (.50, .8, .3)), (14, 'L'): ((.95, .50, .17), (.1, 1, .3)), (14, 'R'): ((.95, .30, -.35), (.1, 1, .3))}}          # KEY column of the hand that is down: tip of the wing and the way its flat side faces, chest space, for his left side
WING = {}            # length and thin direction of each wing in the rest pose, filled by main()
# seconds: starts, is there, starts back, is gone. DOWN: the palm goes to the snow, REST_T: the other hand to its thigh, both by hand; TUCK: the wings fold, by KEY column of the hand that is down
DOWN = {'R': (.40, .95, 1.42, 1.88), 'L': (2.38, 2.95, 3.40, 3.88)}
REST_T = {'L': (.36, 1.05, 1.36, 1.98), 'R': (2.30, 2.98, 3.36, 3.96)}
TUCK = {13: (.36, 1.02, 1.38, 2.02), 14: (2.24, 2.92, 3.38, 4.00)}
def env(k, t): x = t * SEC; return float(ss(x, k[0], k[1]) * (1 - ss(x, k[2], k[3])))
def lerp_hand(k, sh, p0, R0, p1, R1):
    """swings the wrist round the shoulder, so the arm never folds up on the way, and turns the hand"""
    a, b = p0 - sh, p1 - sh; la, lb = np.linalg.norm(a), np.linalg.norm(b); return sh + rotm(*turn_to(a / la, b / lb, k)) @ (a / la) * (la + (lb - la) * k), turn_hand(k, R0, R1)
def turn_to(a, b, k): x = np.cross(a, b); return tuple(nrm(x) if np.linalg.norm(x) > 1e-6 else (0., 0., 1.)), k * math.degrees(math.atan2(np.linalg.norm(x), a @ b))
def turn_hand(k, R0, R1): return np.array(Matrix(R0).to_quaternion().slerp(Matrix(R1).to_quaternion(), k).to_matrix())
def pose(f):
    t = f / N; P = sb.RIG.pose.bones; T = bee_rig.turn; W = board(t); I = W[:3, :3].T; log = {}; v = lambda a: np.array(a, float); q0, q1, q2, q3 = par(t), par(t - .008), par(t - .014), par(t - .022)          # hips first, then chest, head, hands
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update(); M = P['hips'].matrix.copy(); M.translation += Vector(q0[1:4]); P['hips'].matrix = M; bpy.context.view_layer.update()
    gaze, open_, hip, over, chin = look(t); T('hips', Z, sb.YAW + hip); T('hips', X, q0[4]); T('chest', sb.bone_m('chest')[:3, 2], open_ - hip); T('chest', X, q1[6]); T('chest', Y, q1[7])
    # head: aims into the turn, ahead of the board, and goes over with the body; nothing here knows where the camera is
    h = float(heading(t)); face = gaze; q = sb.bone_m('chest')[:3, :3]; u = np.array([math.cos(math.radians(h)), math.sin(math.radians(h)), 0]); H = I @ rotm(tuple(u), over) @ rotm(Z, face) @ rotm(X, chin); ba.set_world(P['head'], H, v(P['head'].head) + q[:, 2] * q2[11])
    f_ = lambda M: math.degrees(math.atan2(-M[0, 1], M[1, 1])) - sb.YAW; fw = W[:3, :3] @ H @ v([0, -1, 0]); log['world'] = (math.degrees(math.atan2(fw[0], -fw[1])), f_(q) + h, f_(sb.bone_m('hips')[:3, :3]) + h, h); log['yaw'] = (round(face - h), round(f_(q)), round(f_(sb.bone_m('hips')[:3, :3])), round(math.degrees(Matrix(q.T @ H).to_quaternion().angle)), round(face)); lag = lambda i, d: float(look(t - d)[i] - look(t)[i]); wide = lambda x: float(heading(x) + look(x)[1])
    for sd, s in (('L', 1), ('R', -1)):
        T('antenna1.' + sd, H @ v(Y), .45 * lag(0, .018)); T('antenna1.' + sd, H @ v(X), .5 * lag(3, .018)); T('antenna2.' + sd, H @ v(Y), .8 * lag(0, .032)); T('antenna2.' + sd, H @ v(X), .9 * lag(3, .032) + 5 * float(par(t - .02)[3] - par(t)[3]));      # they drag behind every move of the head
        beat = math.sin(2 * math.pi * 16 * t + .3 * s); w = float(par(t - .02)[12]); mix = lambda a, b: a + (b - a) * w; fu, fl = FIT['WingUp.' + sd][f], FIT['WingLo.' + sd][f]; trail = .55 * (wide(t - .03) - wide(t))
        T('WingUp.' + sd, q @ v(X), mix(0, -20 if s > 0 else 10)); T('WingUp.' + sd, q @ v(Z), s * (mix(-4, 0 if s > 0 else 12) + 4 * beat) + trail); T('WingUp.' + sd, q @ v(Y), s * (mix(26, -45 if s > 0 else -4) + 3 * beat)); T('WingLo.' + sd, q @ v(X), mix(0, 105)); T('WingLo.' + sd, q @ v(Z), s * (mix(14, 24) + 3 * beat) + trail); T('WingLo.' + sd, q @ v(Y), s * mix(17, -28))          # on the heel side w folds them clear of the snow: the lower, left one up beside the head, the right one stays spread
        for n, folds in FOLD.items():          # at the deepest point the wings lie back over the jacket, whatever the beat and the fit say
            for (j, on_), (tip, nr) in folds.items():
                k = env(TUCK[j], t)
                if k > 0 and sd in on_: a_, n_ = WING[n + sd]; m_ = v([s, 1, 1]); fr = lambda t_, u_: (lambda t_, u_: np.stack([t_, u_, np.cross(t_, u_)], 1))(nrm(t_), nrm(u_ - nrm(t_) * (u_ @ nrm(t_)))); to = q @ fr(v(tip) * m_, v(nr) * m_) @ fr(a_, n_ if n_[1] > 0 else -n_).T; b = P[n + sd]; ba.set_world(b, turn_hand(k, sb.bone_m(n + sd)[:3, :3], to), v(b.head))
        for n, x in (('WingUp.', fu), ('WingLo.', fl)): T(n + sd, q @ v(X), x[0]); T(n + sd, q @ v(Z), x[1]); T(n + sd, q @ v(Y), x[2])
        for n, k in (('WingUp.', (1, 1.34, 1.35)), ('WingLo.', (1, 1.55, 1.45))): M = P[n + sd].matrix.copy(); M.translation = Vector(sb.posed('chest', (v(sb.ROOT[n]) + [0, FIT[n + sd][f][3], -.09 * env(TUCK[13], t)]) * [s, 1, 1])); P[n + sd].matrix = M; P[n + sd].scale = [x * mix(1, .82) for x in k]
    g = [leg(sd, F, f) for sd, F in sb.feet().items()]; log['knee'] = [a[2] for a in g]; log['leg'] = [a[0] for a in g]; log['long'] = max(a[1] for a in g)
    # arms: directions in the world, so that a hand can lie on the snow. Its steepness is then solved from the height of the shoulder
    L = np.linalg.norm(bb.EL - bb.SH) + np.linalg.norm(bb.WR - bb.EL); log['arm'] = []; log['hand'] = []; B = rotm(Z, h)
    for sd, s, i, j in (('L', 1, 18, 14), ('R', -1, 15, 13)):
        w = float(np.clip(q3[j], 0, 1)); d = rotm(Z, (1 - w) * .8 * (float(look(t - .02)[1]) - (q3[5] + q3[8]))) @ nrm(q3[i:i + 3]); sh = v(P['upperarm.' + sd].head); high = ap(W, sh)[2]; full = L * .95 + .80; dz = -np.clip((high - .05) / full, -.2, .93); w = float(np.clip(q3[j], 0, 1)); dz = d[2] * (1 - w) + dz * w; dz = max(dz, -np.clip((high - .05) / full, -.2, .97)); d = np.r_[nrm(d[:2]) * math.sqrt(1 - dz * dz), dz]
        a = I @ B @ d; wr = sh + a * L * .95; e = I @ B @ nrm(d * [1, 1, 1 - .35 * w]); C = q; Q = ba.swing(nrm(C @ v([s, 0, 0])), e) @ C @ rotm(X, -30); pole = v([-.39, .63, -.61] if s > 0 else [.64, .68, .30])          # square to the way each arm swings, so the elbow never flips
        c, r_ = env(DOWN[sd], t), env(REST_T[sd], t); up = lambda p: I @ nrm(p) * [s, 1, 1]          # c: this palm goes flat on the snow, r_: the other one is down and this hand rests on its thigh
        if c > 0:
            d_ = nrm((B @ d)[:2]); full_ = .935 * L; drop = high - PALM; drop -= float(np.logaddexp(0, 16 * (drop - full_))) / 16; flat = math.sqrt(max((.955 * L) ** 2 - drop ** 2, .05)); Q0 = Q; wr, Q = lerp_hand(c, sh, wr, Q, sh + I @ np.r_[d_ * flat, -drop], I @ rotm(Z, math.degrees(math.atan2(d_[1], d_[0])) + (0 if s > 0 else 180))); Q = turn_hand(c * (1 - .55 * float(ss(high, 1.45, 2.1))), Q0, I @ rotm(Z, math.degrees(math.atan2(d_[1], d_[0])) + (0 if s > 0 else 180))); pole = nrm(pole * (1 - c) + c * up([*(np.array([-d_[1], d_[0]]) * s), .5]))
        elif r_ > 0:
            z_, az, turn_, fat = REST[sd]; th = sb.bone_m('thigh.' + sd)[:3, :3]; n = th @ v([math.sin(math.radians(az)) * s, -math.cos(math.radians(az)), 0]); fing = rotm(tuple(n), turn_ * s) @ (th @ v([0, 0, -1.])); C2 = np.stack([fing * s, np.cross(n, fing * s), n], 1)
            on = v(P['thigh.' + sd].head) + th @ v([0, 0, -z_]) + n * fat; to = on + n * (PALM + .5 * r_ * (1 - r_)) - fing * .37 - sh; far_ = np.linalg.norm(to) / L; to = to / far_ * (far_ - float(np.logaddexp(0, 40 * (far_ - .94))) / 40); wr, Q = lerp_hand(r_, sh, wr, Q, sh + to, C2); pole = nrm(pole * (1 - r_) + r_ * up(ELBOW[sd]))
        g = ba.arm_ik(sd, Q, wr - Q @ (bb.WR * [s, 1, 1]), pole); log.setdefault('ik', {})[sd] = dict(reach=round(g['reach'], 3), err=round(g['err'], 3), elbow=round(g['elbow']), wrist=round(g['wrist']), shoulder=round(high, 2)); log['arm'].append(g['reach']); log['hand'].append(ap(W, sb.posed('hand.' + sd, (bb.WR + [.55, 0, -.10]) * [s, 1, 1])))
    return log

# ------------------------------------------------------------------ snow
def build_snow(hands):
    """the grains of the riding loop: rough lumps and fine dust, each on one fixed path. They leave the cutting edge as a sheet along the base of the
    board, so on both sides the wall starts at the board; it rises and thickens with the angle of the edge"""
    rb.N = N; r = np.random.default_rng(3); G = 9.; big, small, pale = rb.clumps(); g = rb.snow_nodes(); K = 1600; TAB = np.array([board(i / K) for i in range(K)])
    def fly(P, V, t, name, sh, size, grow=.08, fade=.55, stretch=1.):
        T = np.minimum(2 * V[:, 2] / G + .04, (P @ RIGHT + r.uniform(3.4, 4.6, len(P))) / np.maximum(-V @ RIGHT, .4)); T = np.minimum(T, (r.uniform(3.6, 4.6, len(P)) - P @ RIGHT) / np.maximum(V @ RIGHT, .4)).clip(.08)[:, None]; return rb.stream(name, g, sh, r, P, V * T, np.array([0, 0, -G / 2]) * T * T, t * N, T[:, 0] / SEC * N, size, grow, fade, stretch)
    def wall(n):
        t = r.random(n * 9); t = t[r.random(n * 9) < press(t)][:n]; n = len(t); toe = turn(t) > 0; p = press(t); out = np.where(toe, 1., -1.); k = r.random(n)
        s = np.where(toe, 2.35 - 3.3 * r.beta(1.05, 1.7, n), 1.6 - 4.2 * r.beta(1.5, 1.0, n)); W = TAB[(t * K).astype(int) % K]; q = sb.board_pt(s, sb.HALF * -out, -sb.THICK - sb.lift(s)); P = np.einsum('nij,nj->ni', W[:, :3, :3], q) + W[:, :3, 3]; P[:, 2] = .02
        tail = ss(s, 2.2, -.6); up = (.7 + 6.6 * k ** 1.4) * (.25 + .75 * p) * np.where(toe, .80 + .28 * tail, .20 + .80 * tail ** 1.6); L_ = left(t); a = np.radians(np.abs(edge(t))).clip(.5); side = up * 1.12 / np.tan(a) + r.uniform(.25, 1.3, n) * (.4 + .6 * p) * np.where(toe, 2.0, 1.)
        P[:, :2] += L_ * (out * r.uniform(.03, .16, n))[:, None]; back = np.where(toe, r.uniform(-.06, .22, n), r.uniform(.40, .85, n)); return P, np.c_[DRIFT * back[:, None] + L_ * (out * side)[:, None] + r.normal(0, .12, (n, 2)), up], t
    def curl(n):
        """a low spill that rolls off right at the edge"""
        t = r.random(n * 9); t = t[r.random(n * 9) < np.clip((np.abs(turn(t)) - .30) / .70, 0, 1)][:n]; n = len(t); toe = turn(t) > 0; out = np.where(toe, 1., -1.); s = 1.9 - 4.3 * r.random(n); W = TAB[(t * K).astype(int) % K]; q = sb.board_pt(s, sb.HALF * -out, -sb.THICK - sb.lift(s)); P = np.einsum('nij,nj->ni', W[:, :3, :3], q) + W[:, :3, 3]; P[:, 2] = .015; L_ = left(t); w = np.where(r.random(n) < .5, 1., -1.) * out
        P[:, :2] += L_ * (w * r.uniform(.02, .10, n))[:, None]; return P, np.c_[DRIFT * r.uniform(.7, 1., n)[:, None] + L_ * (w * r.uniform(.05, .6, n))[:, None], r.uniform(.3, 1.3, n)], t
    Q = wall(85000); fly(*Q, 'Snow wall', big, .017 + .085 * r.random(len(Q[2])) ** 3.0); Q = wall(320000); fly(*Q, 'Snow wall dust', small, .0045 + .0095 * r.random(len(Q[2])) ** 2, .08, .55, 2.0)
    Q = curl(26000); fly(*Q, 'Snow curl', big, .014 + .050 * r.random(len(Q[2])) ** 3.0); Q = curl(60000); fly(*Q, 'Snow curl dust', small, .0045 + .009 * r.random(len(Q[2])) ** 2, .1, .6, 1.6)
    for i, sd in enumerate('LR'):       # what a low hand drags up
        t = r.random(160000); H = hands[(t * N).astype(int) % N, i]; f_ = t * N - np.floor(t * N); H = H * (1 - f_[:, None]) + hands[(np.floor(t * N).astype(int) + 1) % N, i] * f_[:, None]; k = H[:, 2] < .40; t, H = t[k][:30000], H[k][:30000]; n = len(t); assert n > 5000, 'hand %s never comes down' % sd; out = left(t) * (1 if sd == 'L' else -1)
        a = r.uniform(0, 2 * np.pi, n); a = np.where(np.c_[np.cos(a), np.sin(a)] @ [RIGHT[1], -RIGHT[0]] > .1, a + np.pi, a); ring = np.c_[np.cos(a), np.sin(a)] * r.uniform(.12, .34, n)[:, None]; V = np.c_[DRIFT * r.uniform(.20, .70 if sd == 'L' else .85, n)[:, None] + out * (r.uniform(.5, 2.6, n) if sd == 'L' else r.uniform(.1, 1.5, n))[:, None] + ring * 2.6 + r.normal(0, .15, (n, 2)), .5 + (2.6 if sd == 'L' else 2.4) * r.random(n) ** 1.5]          # starts at the edge of the glove, on the side away from the camera, flies back and away from him
        P = H * [1, 1, 0] + np.c_[ring, 0 * t + .015]; m = n // 4
        fly(P[:m], V[:m], t[:m], 'Snow hand ' + sd, big, .015 + .055 * r.random(m) ** 2.6); fly(P[m:], V[m:], t[m:], 'Snow hand dust ' + sd, small, .0045 + .009 * r.random(n - m) ** 2, .08, .55, 1.8)
    # loose flecks on the slope: they pass at the speed of the ground
    n = 7000; c = r.uniform(-1, 1, (n, 2)); f = np.clip(1.15 - np.linalg.norm(c, axis=1), 0, 1) ** .7; k = f > .05; c, f = c[k], f[k]; n = len(c); a = rotm(Z, CAM)[:2, :2]; life = r.uniform(.35, .7, n); D3 = np.r_[DRIFT, 0]; P = np.c_[(c * [2.3, 3.6]) @ a.T, 0 * f + .006] - D3 * life[:, None] / 2
    rb.stream('Snow flecks', g, pale, r, P, D3 * life[:, None], 0 * P, r.uniform(0, N, n), life / SEC * N, (.014 + .052 * r.random(n) ** 2.2) * (.4 + .6 * f), .25, .72)
def build_ground(sc):
    """a sheet of snow that fades out before the edge of the picture, and the S track he leaves: pressed snow between two low ridges. The track slides one lap per loop and ends under the board"""
    empty = lambda n: (lambda o: (sb.PROPS.objects.link(o), o)[1])(bpy.data.objects.new(n, None)); mover, end, mid = empty('Ground slide'), empty('Track end'), empty('Ground middle'); mid.rotation_euler = (0, 0, math.radians(CAM))
    def snow(name, col, track):
        m = ba.mat(name, col, .8, .2, Subsurface_Weight=.4, Subsurface_Radius=(.5, .7, 1.), Subsurface_Scale=.10, Emission_Color=ba.srgb('C9D6FA'), Emission_Strength=.10); m.name = 'Snowboard ' + name; nt = m.node_tree; M, mix_ = ba.nodes(nt); K = nt.links.new; b = nt.nodes['Principled BSDF']
        def axes(o): c, x = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'); c.object = o; K(c.outputs['Object'], x.inputs[0]); return x.outputs[0], x.outputs[1]
        x, y = axes(mid); d = M('SQRT', M('ADD', M('POWER', M('DIVIDE', M('ABSOLUTE', x), 5.1), 2.), M('POWER', M('DIVIDE', M('ABSOLUTE', y), 7.6), 2.))); a = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', 1., d), 1.8), 0.), 1.); a = M('MULTIPLY', M('MULTIPLY', a, a), M('SUBTRACT', 3., M('MULTIPLY', a, 2.)))
        if track:
            x, _ = axes(end); a = M('MULTIPLY', a, M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', 1.3, x), 1.6), 0.), 1.)); c = nt.nodes.new('ShaderNodeAttribute'); c.attribute_name = 'cut'; K(mix_(c.outputs['Fac'], ba.srgb(col), ba.srgb('8FAEE6')), b.inputs['Base Color'])
        K(a, b.inputs['Alpha']); return m
    ba.obj('Ground', [(-13, -13, 0), (13, -13, 0), (13, 13, 0), (-13, 13, 0)], [(0, 1, 2, 3)], snow('ground', 'E6ECF8', False))
    t = np.linspace(-.7, 1.5, 2600); half = .11 + (sb.HALF - .11) * np.exp(-(turn(t) / .2) ** 2); C = t[:, None] * LAPV + dev(t); n = left(t); prof = [(-.17, .001, 0), (-.10, .030, 0), (-.05, .045, .05), (.01, .010, .9), (None, .006, 1), (.01, .010, .9), (-.05, .045, .05), (-.10, .030, 0), (-.17, .001, 0)]; V, cut_ = [], []
    for j, (d, z, c) in enumerate(prof): o = 0 * half if d is None else (half - d) * (-1 if j < 4 else 1); V.append(np.c_[C + n * o[:, None], 0 * t + z]); cut_.append(0 * t + c)
    J = len(prof); V = np.stack(V, 1).reshape(-1, 3); q = ba.obj('Ground track', V, [(i * J + j, (i + 1) * J + j, (i + 1) * J + j + 1, i * J + j + 1) for i in range(len(t) - 1) for j in range(J - 1)], snow('track', 'E6ECF8', True)); q.data.attributes.new('cut', 'FLOAT', 'POINT').data.foreach_set('value', np.stack(cut_, 1).ravel().astype(np.float32)); q.parent = mover
    for f in (0, N): mover.location = (*(-LAPV * f / N), 0); mover.keyframe_insert('location', frame=f)
    for fc in mover.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    for f in range(N + 1): end.location = (*dev((f % N) / N), 0); end.rotation_euler = (0, 0, math.radians(float(heading((f % N) / N)))); end.keyframe_insert('location', frame=f); end.keyframe_insert('rotation_euler', frame=f)

# ------------------------------------------------------------------ clothes and eyes
def mend_trousers(o, wide=.17, times=6000):
    """the trousers were modelled with a flap across each shin, hidden in the still. It is filled again with the smoothest surface (its bilaplacian is zero) through the cloth around it"""
    me = o.data; n = len(me.vertices); V = np.empty(n * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); Nn = np.empty(n * 3, np.float32); me.vertices.foreach_get('normal', Nn); Nn = Nn.reshape(-1, 3); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); a, b = E.reshape(-1, 2).T
    t = BVHTree.FromPolygons(V.tolist(), [p.vertices[:] for p in me.polygons]); low = np.where(V[:, 2] < .45)[0]; fold = np.array([i for i in low if t.ray_cast(Vector(V[i] + Nn[i] * .004), Vector(Nn[i]), .09)[0] is not None and np.abs(V[i][0]) > .12]); hit = np.zeros(n, bool)
    for s in (1, -1):          # the flap is the long fold in front of the shin; the legs also touch each other in the middle
        f = fold[V[fold][:, 0] * s > 0]; print('trousers: fold %d points, x %.2f to %.2f, y %.2f to %.2f, z %.2f to %.2f' % (len(f), *(c for k in range(3) for c in (V[f][:, k].min(), V[f][:, k].max())))); hit[low[(np.linalg.norm(V[low][:, None] - V[f][None, ::max(1, len(f) // 300)], axis=2).min(1) < wide)]] = True
    ring = hit | (np.bincount(a, hit[b], n) + np.bincount(b, hit[a], n) > 0); ring |= np.bincount(a, ring[b], n) + np.bincount(b, ring[a], n) > 0; k = ring[a] & ring[b]; i = np.where(ring)[0]; at = np.zeros(n, int); at[i] = range(len(i)); a, b = at[a[k]], at[b[k]]; m = len(i); free = hit[i]; deg = np.bincount(a, minlength=m) + np.bincount(b, minlength=m)
    lap = lambda x: deg[:, None] * x - np.stack([np.bincount(a, x[b, c], m) + np.bincount(b, x[a, c], m) for c in range(3)], 1); inner = free | (np.bincount(a, free[b], m) + np.bincount(b, free[a], m) > 0)
    A_ = lambda x: lap(lap(x * free[:, None]) * inner[:, None]) * free[:, None]; x0 = V[i]; x = x0 * free[:, None]; r = -lap(lap(x0) * inner[:, None]) * free[:, None]; p = r.copy(); rr = (r * r).sum(0)          # conjugate gradients
    for _ in range(times):
        q = A_(p); al = rr / np.maximum((p * q).sum(0), 1e-30); x = x + al * p; r = r - al * q; r2 = (r * r).sum(0); p = r + p * (r2 / np.maximum(rr, 1e-30)); rr = r2
        if rr.max() < 1e-12: break
    x = np.where(free[:, None], x, x0); print('trousers: %d of %d points moved, up to %.2f, residual %.1e' % (free.sum(), n, np.linalg.norm(x - x0, axis=1).max(), rr.max())); V[i] = x; me.vertices.foreach_set('co', V.ravel()); me.update()
def layer_clothes():
    """the clothes were cut for a much smaller range: the outside of the jacket now stays outside the trousers on every frame, and its trims with it"""
    D = bpy.data.objects; J = D['Jacket']; me = J.data; n = len(me.vertices); V, Nn = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); me.vertices.foreach_get('normal', Nn); V, Nn = V.reshape(-1, 3), Nn.reshape(-1, 3); rad = V - [0, bb.BY, 0]
    outer = ((rad[:, :2] * Nn[:, :2]).sum(1) / np.maximum(np.linalg.norm(rad[:, :2], axis=1), 1e-6) > -.15) & (np.abs(V[:, 0]) < 1.3)
    def hold(o, w, off):
        g = o.vertex_groups.new(name='Over trousers'); w = np.round(w, 2)
        for x in np.unique(w[w > 0]): g.add(np.where(w == x)[0].tolist(), float(x), 'REPLACE')
        m = o.modifiers.new('Over trousers', 'SHRINKWRAP'); m.target = D['Trousers']; m.wrap_method = 'NEAREST_SURFACEPOINT'; m.wrap_mode = 'OUTSIDE'; m.offset = off; m.vertex_group = g.name
    def give(o, z, off):
        g = o.vertex_groups.new(name='Under head'); w = np.round(ss(z, 1.75, 2.0), 2)
        for x in np.unique(w[w > 0]): g.add(np.where(w == x)[0].tolist(), float(x), 'REPLACE')
        m = o.modifiers.new('Under head', 'SHRINKWRAP'); m.target = D['Head']; m.wrap_method = 'NEAREST_SURFACEPOINT'; m.wrap_mode = 'OUTSIDE'; m.offset = off; m.vertex_group = g.name
    hold(J, outer * (1 - ss(V[:, 2], 1.75, 2.05)), .022)
    mend_trousers(D['Trousers'])
    for k, off in (('Zip tape', .034), ('Zip teeth', .046), ('Pocket welts', .036), ('Pocket zips', .046)):
        o = D[k]; v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); hold(o, 1 - ss(v.reshape(-1, 3)[:, 2], 1.75, 2.05), off); give(o, v.reshape(-1, 3)[:, 2], off - .008)
    give(J, V[:, 2], .018)          # the collar gives way when the chin or the back of the head comes down
    return outer
def blink(f): return float(ss(f, 41.5, 43.6) * (1 - ss(f, 44.4, 47.8)))          # once, while the head swings into the heel-side turn

def main():
    if '--mp4' in A: v1.mp4(os.path.abspath(opt('--frames', '')), os.path.abspath(opt('--mp4', ''))); sys.stdout.flush(); os._exit(0)
    t0 = time.time(); out = os.path.abspath(opt('--out', os.path.join(HERE, 'carve_ride.blend'))); assert os.path.basename(out) not in ('snowboard.blend', 'carve.blend', 'ride.blend')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(v1.SNOW, 'snowboard.blend')); D = bpy.data; sc = bpy.context.scene
    sb.RIG, sb.RIDER, sb.PROPS, sb.BEE = D.objects['BeeRig'], D.objects['Rider'], D.collections['Snowboard'], D.collections['Bee']; ba.RIG, ba.PROPS, ba.BEE = sb.RIG, sb.PROPS, sb.BEE
    el = bb.SH + (bb.EL - bb.SH) * sb.ARM; bb.EL, bb.WR = el, el + (bb.WR - bb.EL) * sb.ARM; bb.MATS.update({m.name.split(' ', 1)[1]: m for m in D.materials if m.name.startswith(('Bee ', 'Snowboard '))})
    for o in [o for o in D.objects if o.name.startswith('Snow') or o.name == 'Deck crumbs']: D.objects.remove(o)          # still snow; the crumbs only read as noise on a moving board
    for b in sb.RIG.data.bones:
        if b.name.startswith(('shin.', 'foot.')): b.inherit_scale = 'NONE'
    prev, rot, logs, worst = {}, {}, [], (0,)
    for n in FIT: b = sb.RIG.data.bones[n]; V = np.array([w.co[:] for w in D.objects[n].data.vertices]); WING[n] = nrm(np.array(b.tail_local) - np.array(b.head_local)), np.linalg.svd(V - V.mean(0), full_matrices=False)[2][2]
    sb.RIDER.rotation_mode = 'QUATERNION'; eyes = [o for o in D.objects if o.name.startswith('Eye.') and o.data.shape_keys]; assert eyes
    def key(o, r, f): r = r.copy(); r = r if o.name not in prev or r.dot(prev[o.name]) > 0 else -r; prev[o.name] = r; o.rotation_quaternion = r; [o.keyframe_insert(c, frame=f) for c in ('rotation_quaternion', 'location', 'scale')]
    def run():
        nonlocal worst; hide = [m for o in D.objects if o.type == 'MESH' for m in o.modifiers if m.show_viewport]; logs.clear(); prev.clear(); rot.clear(); worst = (0,)
        for m in hide: m.show_viewport = False
        KNEE.clear(); K_ = np.array([pose(f)['knee'] for f in range(N)]); w = np.minimum(np.arange(N), N - np.arange(N)); w = np.exp(-.5 * (w / 2.2) ** 2); w /= w.sum(); K_ = np.stack([np.fft.irfft(np.fft.rfft(c) * np.fft.rfft(w), N) for c in K_.T]); KNEE.update(zip(sb.feet(), K_))
        for f in range(N + 1):
            logs.append(pose(f % N)); l, r, _ = Matrix(board((f % N) / N)).decompose(); sb.RIDER.location = l; key(sb.RIDER, r, f)
            for b in sb.RIG.pose.bones:
                q = b.rotation_quaternion.copy(); key(b, q, f)
                if b.name in rot and not b.name.startswith('Wing'): worst = max(worst, (round(math.degrees(2 * math.acos(min(1, abs(q.dot(rot[b.name]))))), 1), f, b.name))
                rot[b.name] = q
            for o in eyes: K = o.data.shape_keys.key_blocks['blink']; K.value = blink(f % N); K.keyframe_insert('value', frame=f)
        for m in hide: m.show_viewport = True
    run(); outer = layer_clothes()
    if '--refit' in A: [v.fill(0) for v in FIT.values()]; run(); fit_wings(outer); run(); np.savez(os.path.abspath(opt('--refit', '')), **FIT)          # needed again when the poses change; ten minutes
    for f in (0, 10, 20, 25, 30, 40, 50, 60, 65, 70): print('frame %d: head yaw %d, chest %d, hips %d from the cross axis; head against chest %d; face %d from the camera' % ((f,) + logs[f]['yaw']))
    C = np.array([l['world'] for l in logs[:N]]); fine = np.linspace(0, 1, 801)[:-1]; at = lambda c: np.interp(fine * N, np.arange(N + 1), np.r_[c, c[0]]); b = at(C[:, 3]); b = b - b.mean(); print('WORLD YAW   t   head chest hips board | head on screen (0 = at the camera)')
    for f in range(0, N, N // 8): print('  %4.2f s  %4.0f %4.0f %4.0f %4.0f | %4.0f' % (f * MS / 1000, *C[f], C[f, 0] - CAM))
    for n, c in zip(('head', 'chest', 'hips', 'board'), C.T): a = at(c); a = a - a.mean(); k = [float((np.roll(a, i) * b).sum()) for i in range(-200, 201)]; print('  %-5s sweep %3.0f deg, lowest at %.2f s, highest at %.2f s, best match with the board when delayed %.2f s' % (n, np.ptp(c), c.argmin() * MS / 1000, c.argmax() * MS / 1000, (int(np.argmax(k)) - 200) / 800 * SEC))
    print('keyed; leg reach %.2f to %.2f; arm %.2f; legs grown up to x%.2f; largest bone turn in a frame' % (min(min(l['leg']) for l in logs), max(max(l['leg']) for l in logs), max(max(l['arm']) for l in logs), max(l['long'] for l in logs)), worst, '| path x +-%.2f y +-%.2f, heading %.0f to %.0f' % (*_d.max(0), _h.min(), _h.max()), flush=True)
    o = D.objects['Board'].data; k = np.empty(len(o.polygons), np.int32); o.polygons.foreach_get('material_index', k); k[len(k) // 25 * 21:] = len(o.materials); o.materials.append(ba.mat('Snowboard base', '2B2A30', .38, .5)); o.polygons.foreach_set('material_index', k)      # dark base, as in the storyboard
    build_ground(sc)
    if '--no-snow' not in A: build_snow(np.array([l['hand'] for l in logs[:N]]))
    c = sc.camera; c.data.lens = float(opt('--lens', 58)); c.data.shift_x = c.data.shift_y = 0; e = math.radians(float(opt('--el', 18))); at = RIGHT * float(opt('--cx', 0)) + [0, 0, float(opt('--cz', 2.3))]; TZ = rotm(Z, CAM); ba.aim(c, at + TZ @ (17.5 * np.array([0, -math.cos(e), math.sin(e)])), at)       # stands still
    for o in D.objects:       # lights and backdrop go round with the camera
        if o.name == 'Backdrop': o.scale = (3, 1, 3); bpy.context.view_layer.update()
        if (o.type == 'LIGHT' or o.name == 'Backdrop') and not o.parent: o.matrix_world = Matrix(m4(TZ, [0, 0, 0])) @ o.matrix_world
    sc.frame_start, sc.frame_end = 0, N - 1; sc.render.fps = round(1000 / MS); sc.render.resolution_x = sc.render.resolution_y = 960
    sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('saved %.0fs' % (time.time() - t0), flush=True)
    if '--measure' in A: sys.path.insert(0, HERE); import carve_measure; carve_measure.report([int(x) for x in opt('--at', '24,63').split(',')], logs)
    if '--preview' in A:       # quick look with the fast renderer; the saved file keeps the final settings
        d = opt('--preview', ''); os.makedirs(d, exist_ok=True); sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16; sc.render.resolution_x = sc.render.resolution_y = int(opt('--size', 420))
        for f in ([int(x) for x in opt('--at', '').split(',')] if '--at' in A else range(0, N, 5)): sc.frame_set(f); sc.render.filepath = os.path.join(d, 'f%03d.png' % f); bpy.ops.render.render(write_still=True)
    sys.stdout.flush(); os._exit(0)
if __name__ == '__main__': main()
