"""Builds carve_ride.blend: the snowboard bee in linked carves, a seamless loop of 4 s. After the mannequin the owner chose ("up-unweighted with
extension"): tall at the edge change, a compact fold into the turn, then stretched out low over the snow.

blender -b --factory-startup --python-exit-code 1 -P carve_ride_build.py -- [--out FILE.blend] [--no-snow] [--refit FILE.npz] [--settle FILE.npy --wing WingUp.L] [--preview DIR [--at 0,24,65] [--size 420]]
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
 (0.48, [ 34, -.04, .16, .58,  14,  8,  12, 0, 16,   -4, 2, .42,  0,  0, 0,  -.46, -.34, -.82,   .60,  .35, -.65]),      # compact over the board, into the toe side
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
SPEED = 6.2
# heading of the board, frame: degrees; 18 points straight at the camera. He leaves the toe side with the nose swinging back, so that the board stays in three-quarter view while he stands (frames 36 to 50)
HEAD = [(0, 58), (4, 57.5), (8, 55.5), (12, 52), (16, 47), (20, 41), (24, 34), (28, 31), (32, 35.5), (36, 43), (40, 49), (44, 51), (48, 49.5), (52, 45), (56, 40.5), (60, 38.5), (63, 40), (66, 44.5), (70, 51), (74, 55.5), (77, 57.5)]
_h = np.fft.irfft(np.fft.rfft(np.interp(_u, [k[0] / N for k in HEAD] + [1], [k[1] for k in HEAD] + [HEAD[0][1]])) * np.exp(-2 * (np.pi * _k * .07 / SEC) ** 2), _n); _v = np.stack([np.cos(np.radians(_h)), np.sin(np.radians(_h))], -1) * SPEED
LAPV = _v.mean(0) * SEC; _d = np.cumsum(_v - _v.mean(0), 0) * SEC / _n; _d -= (_d.max(0) + _d.min(0)) / 2
# he stands where he stood in the approved stills at frames 24 and 63; in between the difference is a slow slide of a few degrees against the heading
_g = [int(_n * f / N) for f in (24, 63)]; _w = np.interp(_u, [0, 24 / N, 63 / N, 1], [17 / 41, 1, 0, 17 / 41]); _w = (.5 - .5 * np.cos(np.pi * _w))[:, None]; _d += _w * ([-.829, 1.091] - _d[_g[0]]) + (1 - _w) * ([.864, -1.083] - _d[_g[1]]); DRIFT = -_v.mean(0); DIR = nrm(LAPV)
def heading(t): return cyc(_h, t)
def dev(t): return np.stack([cyc(_d[:, 0], t), cyc(_d[:, 1], t)], -1)
def left(t): h = np.radians(heading(t)); return np.stack([-np.sin(h), np.cos(h)], -1)
CAM = float(opt('--az', 108)); RIGHT = np.array([math.cos(math.radians(CAM)), math.sin(math.radians(CAM)), 0.])          # the camera stands this far round towards the nose, degrees from the -Y side; and picture right
VIEW = np.array([*(rotm(Z, CAM) @ [0, -math.cos(math.radians(18)), 0])[:2], math.sin(math.radians(18))])          # towards the camera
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
WINGS = {          # the finished fit, eighty frames of four numbers for each wing: three turns in tenths of a degree, then the root in thousandths. Made by fit_wings(); frames 5 to 36 keep the numbers of ../final2, because the fit turned the wings edge-on there
 'WingUp.L': '''91,11,26,-27 138,-14,14,-18 162,-27,7,-13 155,-22,6,-15 123,-3,12,-20 78,18,30,-24 34,31,65,-23 2,28,109,-18 -9,10,151,-13 -3,-17,177,-13 11,-41,188,-14 25,-54,191,-15 32,-56,191,-14 28,-46,184,-13 10,-23,170,-12 -16,8,147,-9 -39,35,119,-7 -45,45,86,-7 -34,37,53,-8 -18,21,25,-11 -6,8,9,-13 -2,2,2,-14 0,0,0,-14 0,0,0,-14 0,0,0,-14 0,0,0,-14 0,0,0,-14 -2,2,0,-13 -6,7,1,-11 -12,18,3,-7 -17,33,9,-1 -7,46,20,4 25,49,38,2 77,42,62,-5 132,33,87,-16 173,29,106,-27 191,36,115,-36 192,50,117,-41 180,64,114,-44 163,70,109,-47 144,71,105,-48 129,71,104,-50 118,72,103,-50 110,72,102,-50 103,73,101,-49 97,73,99,-48 90,73,99,-46 81,73,99,-45 71,72,100,-44 62,71,100,-43 53,71,101,-43 42,71,100,-43 29,72,100,-43 16,73,99,-43 6,73,98,-43 -1,73,97,-43 -6,73,97,-43 -11,73,96,-43 -14,73,94,-43 -17,73,92,-43 -18,74,88,-43 -18,74,86,-43 -16,77,86,-44 -15,82,89,-44 -15,86,90,-43 -19,85,87,-43 -22,81,81,-42 -25,75,77,-42 -27,72,75,-42 -28,71,74,-42 -29,71,74,-41 -30,72,74,-41 -31,73,73,-41 -32,73,71,-40 -32,73,70,-40 -31,73,70,-39 -27,71,70,-39 -16,67,66,-39 5,56,57,-38 42,37,42,-34''',
 'WingUp.R': '''127,-23,34,-27 159,-4,54,-22 181,6,71,-19 192,7,81,-19 191,7,82,-20 171,11,73,-21 129,20,59,-19 74,33,46,-14 24,46,43,-8 -4,59,55,-4 -5,71,80,-4 14,77,112,-10 42,75,145,-19 63,62,171,-29 71,44,189,-37 66,22,194,-40 50,3,182,-39 32,-7,146,-35 16,-7,94,-30 6,-4,46,-26 2,-1,16,-24 0,0,4,-23 0,0,1,-23 0,0,0,-23 0,0,0,-23 0,0,0,-23 0,0,1,-23 -1,-1,3,-23 -4,-3,13,-24 -11,-9,33,-26 -17,-17,62,-29 -15,-26,85,-33 2,-33,86,-36 30,-37,62,-39 56,-40,21,-40 71,-39,-24,-42 74,-35,-60,-42 71,-25,-80,-44 67,-15,-84,-45 62,-8,-81,-46 57,-7,-76,-48 54,-12,-73,-48 53,-25,-72,-49 55,-45,-72,-49 58,-67,-72,-49 57,-84,-70,-48 49,-94,-67,-48 37,-98,-60,-47 25,-98,-52,-47 14,-98,-44,-47 7,-97,-38,-47 3,-97,-35,-47 1,-97,-34,-47 1,-97,-33,-47 0,-99,-33,-47 0,-102,-33,-47 0,-107,-33,-47 0,-112,-33,-47 0,-115,-33,-47 0,-116,-33,-47 0,-117,-33,-47 0,-117,-33,-47 0,-117,-33,-47 0,-117,-33,-47 0,-117,-33,-47 0,-117,-33,-47 0,-117,-33,-47 0,-116,-33,-47 0,-115,-33,-47 0,-112,-33,-47 0,-107,-33,-47 0,-102,-33,-47 0,-99,-33,-47 0,-97,-33,-47 1,-97,-33,-46 2,-96,-32,-46 8,-93,-29,-45 22,-85,-21,-43 49,-69,-6,-39 87,-47,13,-34''',
 'WingLo.L': '''42,26,0,-7 37,26,0,-8 40,27,0,-8 48,28,0,-7 55,29,0,-6 56,26,0,-3 50,20,0,1 41,13,0,6 32,7,0,10 25,2,1,12 22,-1,2,13 23,-4,6,13 25,-10,14,13 29,-16,25,13 34,-17,31,14 38,-8,27,16 37,5,15,19 31,14,3,21 21,14,-2,19 11,8,-2,17 4,3,-1,14 1,1,0,13 0,0,0,13 0,0,0,13 0,0,0,13 0,0,0,13 0,0,0,13 2,2,-1,14 6,9,-5,15 15,24,-13,18 30,46,-24,24 46,67,-34,28 62,77,-38,30 77,74,-35,28 90,63,-26,23 101,51,-17,17 107,42,-9,12 109,36,-3,8 106,34,-1,4 99,33,0,2 90,33,0,0 82,33,0,-2 76,33,0,-4 72,33,0,-6 69,33,0,-7 67,33,0,-8 67,33,0,-9 67,33,0,-9 69,33,0,-9 71,33,0,-8 73,33,0,-8 74,33,0,-7 74,33,0,-7 74,33,0,-7 73,33,0,-7 73,33,0,-7 72,33,0,-8 73,33,0,-8 73,34,0,-9 74,34,0,-9 74,36,0,-9 74,37,0,-10 75,39,0,-10 75,41,0,-10 73,42,0,-10 73,43,0,-10 73,43,0,-10 73,43,0,-10 73,43,0,-10 73,43,0,-10 73,43,0,-10 73,43,0,-10 73,42,0,-9 73,40,0,-9 73,38,0,-8 73,37,0,-8 72,35,0,-7 69,33,0,-7 62,31,0,-7 52,28,0,-7''',
 'WingLo.R': '''25,-22,-18,-12 39,-25,-5,-11 54,-28,8,-9 66,-32,20,-7 71,-38,25,-7 68,-43,20,-8 60,-39,11,-10 51,-27,4,-12 43,-15,1,-15 38,-6,0,-16 35,-2,0,-17 34,-1,0,-17 34,-2,0,-17 35,-6,0,-16 37,-16,0,-15 39,-32,1,-13 40,-47,2,-11 35,-50,3,-9 23,-38,2,-9 12,-20,1,-9 4,-8,0,-10 1,-2,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,0,0,-11 0,-1,0,-11 2,-3,2,-11 6,-11,6,-10 17,-29,15,-7 34,-57,27,-4 53,-84,35,-1 71,-100,27,1 86,-102,2,2 99,-96,-33,1 111,-87,-68,1 121,-80,-94,0 126,-76,-106,0 128,-78,-107,0 128,-83,-102,-1 125,-86,-96,-1 120,-84,-91,-2 112,-81,-87,-3 100,-75,-82,-4 85,-67,-77,-6 66,-56,-73,-7 47,-44,-70,-9 34,-34,-68,-9 28,-28,-68,-10 28,-25,-69,-10 29,-24,-70,-10 30,-25,-70,-11 31,-26,-69,-12 31,-29,-66,-14 30,-33,-62,-17 26,-36,-58,-19 22,-37,-55,-20 19,-36,-53,-21 18,-35,-53,-22 17,-34,-52,-22 17,-33,-52,-22 17,-33,-52,-22 17,-33,-52,-22 17,-33,-52,-22 17,-33,-52,-22 17,-33,-52,-22 17,-33,-52,-22 17,-33,-52,-22 17,-33,-51,-22 17,-33,-50,-22 17,-33,-50,-22 16,-33,-50,-22 14,-32,-51,-21 12,-31,-51,-20 8,-28,-51,-19 4,-23,-50,-18 2,-19,-49,-17 3,-17,-45,-16 7,-18,-39,-15 15,-20,-30,-14''',
}
for _k, _v in WINGS.items(): FIT[_k][:] = [[float(x) / d for x, d in zip(r.split(','), (10, 10, 10, 1000))] for r in _v.split()]
def fit_wings(outer):
    """on every frame, the smallest extra turn that keeps each wing off helmet, jacket, mitts, trousers and snow; then smoothed round the loop"""
    P = sb.RIG.pose.bones; sc = bpy.context.scene; V = Vector; data = []; dg = bpy.context.evaluated_depsgraph_get; RI = np.array(sb.RIDER.matrix_world)
    def mesh(n):
        e = bpy.data.objects[n].evaluated_get(dg()); me = e.to_mesh(); me.calc_loop_triangles(); X_, T = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32); me.vertices.foreach_get('co', X_); me.loop_triangles.foreach_get('vertices', T); M = np.array(sb.RIDER.matrix_world.inverted() @ e.matrix_world); e.to_mesh_clear(); return X_.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], T.reshape(-1, 3)
    for f in range(N):
        sc.frame_set(f); X_, T = mesh('Jacket'); root = np.array(P['WingUp.L'].head)
        def tree(X_, T, r): T = T[np.linalg.norm(X_[T[:, 0]] - root, axis=1) < r]; i, T = np.unique(T, return_inverse=True); return BVHTree.FromPolygons([*X_[i].tolist(), (9., 9., 9.), (9., 9., 9.1), (9., 9.1, 9.)], [*T.reshape(-1, 3).tolist(), [len(i), len(i) + 1, len(i) + 2]])          # only what a wing can reach, to save memory
        J = tree(X_, T[outer[T].all(1)], 1.2); O = {n: tree(*mesh(n), 1.7) for n in ('Helmet', 'Trousers', 'Mitt.L', 'Mitt.R')}; hd = np.array(P['head'].matrix @ P['head'].bone.matrix_local.inverted()); wing = {}
        for n in FIT:
            X_, _ = mesh(n); h = np.array(P[n].head); X_ = X_ - h; near = X_[np.linalg.norm(X_, axis=1) < .3]; X_ = np.r_[X_[::max(1, len(X_) // 110)], near[::max(1, len(near) // 45)]]; R0 = sb.bone_m(n)[:3, :3]; wing[n] = X_, np.linalg.norm(X_, axis=1), h, R0 / np.linalg.norm(R0, axis=0)
        data.append((J, O, hd, sb.bone_m('chest')[:3, :3], board(f / N), wing))
    H = np.array([v_.co[:] for v_ in bpy.data.objects['Helmet'].data.vertices]); mid = (H.min(0) + H.max(0)) / 2; big = (H.max(0) - H.min(0)) / 2          # the helmet as an ellipsoid, so that no wing hides inside it
    def cost(f, n, o, prev):
        J, O, hd, C, W, wing = data[f]; X_, d, h, _ = wing[n]; Q = C @ rotm(Y, o[2]) @ rotm(Z, o[1]) @ rotm(X, o[0]) @ C.T; q = X_ @ Q.T + h + C[:, 1] * o[3]; low = 9.; c = 3 * max(0., .08 - float((q @ W[:3, :3].T + W[:3, 3])[:, 2].min())); e = (((q - hd[:3, 3]) @ hd[:3, :3] - mid) / big); c += max(0., .97 - float(np.linalg.norm(e[d > .5], axis=1).min()))
        a = b = m = 0.
        for x, k in zip(q, d):
            x = V(x); a = max(a, .08 - O['Helmet'].find_nearest(x)[3]); m = max(m, .05 - O['Mitt.' + n[-1]].find_nearest(x)[3], .04 - O['Trousers'].find_nearest(x)[3])
            y, nn, _, g = J.find_nearest(x); g = g if (x - y).dot(nn) > 0 else -g; low = min(low, g); b = max(b, (.015 if k > .28 else -.028) - g)
        e = np.r_[o[:3] / 30, o[3] / .08]; a_, n_ = WING[n]; R0 = data[f][5][n][3]; fx = nrm(Q @ R0 @ n_); tp = nrm(Q @ R0 @ a_); se = W[:3, :3].T @ VIEW; se = se - tp * (tp @ se); m += .06 * max(0., .58 - abs(float(fx @ nrm(se)))); w = np.r_[(o - prev)[:3] / 8, (o - prev)[3] / .015]; return (c + a + b + m + max(0., low + .012)) / .008 + float(e @ e) + float(w @ w) + 3 * max(0., float(np.abs(o[:3]).max()) - 28)          # low: the root has to reach the jacket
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
    for n in ([opt('--wing', '')] if '--wing' in A else FIT):
        o = np.zeros(4); T = np.zeros((N, 4))
        for f in [*range(N - 8, N), *range(N)]: o = T[f] = best_of(f, n, (o, o * .4), o, (12, 5, 2))          # from the frame before, and from close to the designed path
        T = smooth(T, 1.2)
        for w in (.7, .45): T = smooth(np.array([best_of(f, n, (T[f],), T[f], (3, 1)) for f in range(N)]), w)          # what the smoothing let slip
        FIT[n][:] = T; print('wing fit %s: up to %.0f degrees, fastest %.1f a frame, root %.3f to %.3f' % (n, np.abs(T[:, :3]).max(), np.abs(np.diff(T[:, :3], axis=0)).max(), T[:, 3].min(), T[:, 3].max()), flush=True)
NUDGE = {n + s: np.zeros((N, 6)) for n in ('WingUp.', 'WingLo.') for s in 'LR'}          # last small correction of each wing: three turns, degrees, and the root out to the side, back and up
SETTLED = {          # eighty frames of six numbers for each wing: tenths of a degree, thousandths. Made by settle_wings(), then turned up to 11 degrees about their length to keep the width of the approved stills
 'WingUp.L': '''0,-3,2,0,-20,-2 1,-7,5,0,-25,-1 2,-13,7,0,-27,0 0,-17,9,0,-26,-1 -4,-22,11,1,-22,-3 -9,-29,13,3,-16,-5 -16,-34,12,7,-8,-8 -28,-40,10,12,4,-11 -36,-53,14,14,19,-13 -32,-76,24,16,33,-15 -27,-83,36,18,39,-22 -26,-42,50,15,45,-38 -6,-3,53,11,48,-56 24,25,42,8,48,-76 49,38,15,5,47,-100 61,37,-9,2,48,-120 70,30,-25,1,50,-134 78,27,-34,3,54,-143 83,29,-38,5,55,-149 87,29,-41,9,55,-154 91,27,-44,12,56,-158 94,27,-46,16,56,-160 92,31,-42,17,57,-159 89,34,-35,16,58,-156 85,36,-28,14,59,-153 78,39,-19,12,60,-146 66,39,-7,9,60,-140 54,37,11,8,62,-136 43,40,41,9,62,-133 29,44,82,13,60,-130 14,37,111,13,53,-116 -1,21,101,9,41,-90 -11,4,83,4,31,-67 -19,-2,65,0,23,-49 -19,-7,51,-2,17,-36 -14,-11,39,-2,12,-27 -11,-15,31,-2,8,-20 -7,-18,28,-2,6,-15 -4,-18,26,-1,4,-11 -1,-16,22,-1,2,-7 0,-13,18,-1,1,-5 0,-10,14,0,1,-4 0,-8,11,0,1,-3 0,-6,8,0,0,-2 0,-4,6,0,0,-1 0,-3,4,0,0,-1 0,-2,3,0,0,0 0,-1,2,0,0,0 0,-1,2,0,0,0 0,-1,1,0,0,0 0,0,1,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,-1,0 0,0,0,0,-1,0 0,1,0,0,-1,0 0,1,0,0,-2,0 0,1,1,0,-3,0 0,1,1,0,-4,0 0,1,1,0,-5,0 1,1,1,0,-7,0 1,1,1,0,-10,-1 1,0,1,0,-13,-1 1,-1,1,0,-16,-2''',
 'WingUp.R': '''7,0,0,0,-2,-1 8,-1,0,0,-3,-1 11,-1,1,0,-4,-1 14,-2,1,0,-6,-2 16,-4,1,1,-8,-2 17,-6,2,1,-10,-3 15,-9,2,4,-10,-4 16,-11,0,7,-6,-5 17,-10,-4,12,-1,-6 18,-7,-9,19,4,-7 22,1,-13,26,8,-11 31,17,-20,38,11,-19 50,38,-33,51,15,-27 83,62,-49,61,16,-35 117,96,-60,60,16,-42 129,121,-72,54,17,-51 113,113,-83,45,21,-63 97,93,-75,37,14,-69 85,76,-63,37,5,-74 80,60,-54,37,2,-81 79,45,-45,36,2,-88 80,34,-40,35,3,-94 76,31,-38,32,4,-97 71,30,-39,31,4,-97 68,29,-39,29,3,-95 63,28,-40,28,1,-90 60,26,-40,26,-1,-83 56,25,-40,23,-2,-76 52,22,-37,19,-2,-66 50,18,-31,15,1,-55 45,15,-23,10,4,-44 37,11,-17,7,5,-35 29,8,-13,5,4,-27 23,5,-9,4,3,-21 19,1,-7,2,3,-16 14,-3,-4,2,2,-12 10,-7,0,1,1,-8 4,-12,5,0,1,-5 -3,-17,8,0,0,-4 -9,-22,11,0,0,-2 -9,-23,13,0,0,-1 -5,-21,13,0,0,-1 0,-17,10,0,0,0 4,-13,7,0,0,1 7,-9,5,0,0,2 6,-6,6,0,-1,3 5,-4,9,0,-1,4 4,-3,13,0,-1,5 2,-1,17,0,-1,6 1,0,23,0,-1,8 -1,1,30,0,-1,10 -1,2,39,0,0,12 -1,4,48,1,1,14 1,6,57,2,4,16 3,8,63,3,6,17 2,8,59,3,7,17 1,7,50,2,5,15 0,5,41,1,3,14 -1,3,33,1,1,12 -1,2,26,1,0,10 -1,1,20,0,0,8 -1,1,15,0,-1,6 -1,0,12,0,-1,5 -1,0,9,0,-1,4 -1,0,6,0,-1,3 0,0,5,0,0,2 0,0,3,0,0,2 0,0,2,0,0,1 0,0,2,0,0,1 0,0,1,0,0,1 0,0,1,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 1,0,0,0,0,0 1,0,0,0,0,0 1,0,0,0,0,0 2,0,0,0,0,0 3,0,0,0,-1,0 4,0,0,0,-1,0 5,0,0,0,-1,0''',
 'WingLo.L': '''1,0,0,0,0,0 1,0,0,0,0,0 1,0,0,0,0,0 2,0,0,0,0,0 3,0,0,0,0,0 4,0,0,0,0,0 5,0,0,0,0,0 7,0,0,0,1,-1 9,0,0,0,1,-1 12,0,0,1,2,-2 15,0,-1,1,2,-3 19,0,0,1,3,-4 22,1,-1,1,4,-5 25,2,-2,1,5,-7 29,5,-3,1,7,-10 32,7,-6,1,8,-12 36,9,-9,1,9,-15 39,12,-11,0,12,-19 43,14,-14,0,15,-24 51,17,-18,0,19,-29 59,19,-21,-1,23,-34 62,21,-23,-1,25,-36 63,22,-23,0,26,-36 61,21,-23,1,26,-33 64,21,-22,1,25,-30 65,21,-20,1,24,-23 66,20,-17,2,22,-17 63,19,-13,2,19,-14 55,15,-9,1,15,-11 45,11,-6,1,12,-8 38,7,-3,1,9,-6 32,4,-1,0,6,-4 26,2,0,0,5,-3 21,0,1,0,3,-2 16,0,1,0,2,-1 12,0,0,0,1,-1 9,0,0,0,1,-1 7,0,0,0,1,0 5,0,0,0,0,0 4,0,0,0,0,0 3,0,0,0,0,0 2,0,0,0,0,0 1,0,0,0,0,0 1,0,0,0,0,0 1,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0''',
 'WingLo.R': '''0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 1,0,0,0,0,0 1,0,0,0,0,0 1,0,0,0,0,0 2,0,0,0,0,0 3,0,0,0,0,0 4,0,0,0,0,0 6,0,0,0,0,0 7,0,0,0,0,0 10,0,0,0,0,0 13,0,0,0,0,0 17,0,0,0,0,0 22,0,0,1,0,0 28,0,0,1,0,0 35,0,0,1,0,0 42,0,0,2,0,0 47,1,-4,2,1,-1 51,3,-1,2,2,-2 55,4,1,2,2,-2 59,6,3,3,3,-3 63,8,4,3,4,-4 61,13,5,2,4,-4 54,9,5,1,5,-4 45,7,4,1,3,-3 36,4,4,0,2,-2 29,3,3,0,1,-1 22,2,2,0,1,-1 17,1,1,0,0,0 13,0,0,0,0,0 10,0,0,0,0,0 8,0,0,0,0,0 6,0,0,0,0,0 4,0,0,0,0,0 3,1,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0 0,0,0,0,0,0''',
}
for _k, _v in SETTLED.items(): NUDGE[_k][:] = [[float(x) / d for x, d in zip(r.split(','), (10, 10, 10, 1000, 1000, 1000))] for r in _v.split()]
def settle_wings(n, run):
    """the smallest and calmest change that takes one wing out of the helmet and out of the depth of the jacket, keeps its root on the cloth and shows as much of its flat side as before. Starts from the finished look and stays close to it"""
    P = sb.RIG.pose.bones; data, wide = [], []; s = 1 if n[-1] == 'L' else -1; start = NUDGE[n].copy(); NUDGE[n].fill(0); run(); r = np.random.default_rng(5)
    def mesh(k):
        e = bpy.data.objects[k].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles(); X_, T = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32); me.vertices.foreach_get('co', X_); me.loop_triangles.foreach_get('vertices', T); M = np.array(sb.RIDER.matrix_world.inverted() @ e.matrix_world); e.to_mesh_clear(); return X_.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], T.reshape(-1, 3)
    def tree(X_, T, root, r): T = T[np.linalg.norm(X_[T[:, 0]] - root, axis=1) < r]; i, T = np.unique(T, return_inverse=True); return BVHTree.FromPolygons([*X_[i].tolist(), (9., 9., 9.), (9., 9., 9.1), (9., 9.1, 9.)], [*T.reshape(-1, 3).tolist(), [len(i), len(i) + 1, len(i) + 2]])
    for f in range(N):
        bpy.context.scene.frame_set(f); h = np.array(P[n].head);
        X_ = mesh(n)[0] - h; d = np.linalg.norm(X_, axis=1); near = X_[d < .5]; X_ = np.r_[X_[::max(1, len(X_) // 60)], near[::max(1, len(near) // 170)]]; see = board(f / N)[:3, :3].T @ VIEW; flat = nrm(sb.bone_m(n)[:3, :3] @ WING[n][1]); wide.append((see, flat, abs(float(see @ flat)))); data.append((X_, h, sb.bone_m('chest')[:3, :3], tree(*mesh('Helmet'), h, 1.5), tree(*mesh('Head'), h, 1.5), tree(*mesh('Jacket'), h, 1.1), tree(*mesh('Trousers'), h, 1.6)))
    def cost(f, o, mean):
        X_, h, C, He, Hd, Ja, Tr = data[f]; Q = C @ rotm(Y, o[2]) @ rotm(Z, o[1]) @ rotm(X, o[0]) @ C.T; q = X_ @ Q.T + h + C @ (o[3:] * [s, 1, 1]); a = [0.] * 4; low = 9.
        for x in q:
            x = Vector(x)
            for i, (t, lim) in enumerate(((He, .008), (Hd, .008), (Ja, -.036), (Tr, .008))):
                y, nn, _, g = t.find_nearest(x)
                if y[0] > 8: continue
                g = g if (x - y).dot(nn) > 0 else -g; a[i] = max(a[i], lim - g)
                if i == 2: low = min(low, g)
        w = np.array([9., 9., 9., .05, .05, .05]); thin = max(0., wide[f][2] - .02 - abs(float(wide[f][0] @ Q @ wide[f][1]))) / .05; return (sum(a) + max(0., low + .004)) / .0015 + thin * thin + float(((o / w) ** 2).sum()) + 6 * float((((o - mean) / w * 2) ** 2).sum())
    O = start; unit = np.array([1, 1, 1, .006, .006, .006])
    for sweep, steps in enumerate(((8, 4, 2), (4, 2), (3, 1), (2, 1), (1, .5))):
        for f in (range(N) if sweep % 2 == 0 else range(N - 1, -1, -1)):
            m = (O[f - 1] + O[(f + 1) % N]) / 2; o = O[f].copy(); best = cost(f, o, m); k = cost(f, m, m)
            if k < best: best, o = k, m.copy()
            for st in steps:
                go = True
                while go:
                    go = False
                    for i in range(6):
                        for sg in (st, -st):
                            z = o.copy(); z[i] += sg * unit[i]; k = cost(f, z, m)
                            if k < best - 1e-6: best, o, go = k, z, True
            for _ in range(24):          # and some steps in no particular direction, out of the corners
                z = o + r.normal(size=6) * unit * 1.5; k = cost(f, z, m)
                if k < best - 1e-6: best, o = k, z
            O[f] = o
        print('settle %s, sweep %d: turns up to %.1f, root up to %.3f, fastest %.1f degrees and %.3f a frame' % (n, sweep, np.abs(O[:, :3]).max(), np.abs(O[:, 3:]).max(), np.abs(np.roll(O, -1, 0) - O)[:, :3].max(), np.abs(np.roll(O, -1, 0) - O)[:, 3:].max()), flush=True)
    return O
PALM = .260          # wrist above the snow when the palm lies on it: the underside of the mitt presses in a little
REST = {'L': (.36, 160, 8, .55), 'R': (.55, -15, -60, .58)}          # where the free hand lies: down the thigh from the hip, degrees round it from the front to the outside, turn of the fingers from the line of the thigh, thigh axis to the palm
ELBOW = {'L': (.6, .5, 1.4), 'R': (-.79, -.62, .4)}            # and where its elbow points, in the world
FOLD = {'WingUp.': {(13, 'LR'): ((.58, .54, -.90), (.50, .8, .25)), (14, 'L'): ((.90, .45, .55), (.1, 1, .25)), (14, 'R'): ((1., .25, .10), (.1, 1, .25))}, 'WingLo.': {(13, 'LR'): ((.30, .46, -.80), (.50, .8, .3)), (14, 'L'): ((.95, .50, .17), (.1, 1, .3)), (14, 'R'): ((.95, .30, -.35), (.1, 1, .3))}}          # KEY column of the hand that is down: tip of the wing and the way its flat side faces, chest space, for his left side
TWIST = {}           # turn of each wing about its own length, by frame, so that its flat side never goes edge-on to the camera: found by run()
FACE = 48.           # the flat side of a wing looks at most about this far away from the camera, degrees, measured round the wing
SIZE = .88           # of all four wings, the same in every frame
WING = {}            # length and thin direction of each wing in the rest pose, filled by main()
# seconds: starts, is there, starts back, is gone. DOWN: the palm goes to the snow, REST_T: the other hand to its thigh, both by hand; TUCK: the wings fold, by KEY column of the hand that is down
DOWN = {'R': (.40, .95, 1.42, 1.88), 'L': (2.38, 2.95, 3.40, 3.88)}
REST_T = {'L': (.36, 1.05, 1.36, 1.98), 'R': (2.30, 2.98, 3.36, 3.96)}
TUCK = {13: (.36, 1.02, 1.38, 2.02), 14: (2.24, 2.92, 3.38, 4.00)}
def face_twist(F_):
    """the calmest path of turns round the loop that keeps the flat side within FACE of the camera; frames in which the wing points at the camera count little"""
    a, big = np.array(F_).T; g = np.arange(-100, 101, 4.); far = np.maximum(0, math.cos(math.radians(FACE)) - np.abs(np.cos(np.radians(a[:, None] - g)))); C = 60 * far ** 2 * big[:, None] ** 2 + .1 * (g / 60) ** 2; step = .5 * ((g[:, None] - g) / 8) ** 2; best = 0 * g; back = []
    for f in range(3 * N): x = best[:, None] + step; back.append(x.argmin(0)); best = x.min(0) + C[f % N]
    i = int(best.argmin()); path = []
    for b in reversed(back): path.append(g[i]); i = b[i]
    path = np.array(path[::-1])[N:2 * N]; w = np.minimum(np.arange(N), N - np.arange(N)); w = np.exp(-.5 * (w / 1.5) ** 2); path = np.fft.irfft(np.fft.rfft(path) * np.fft.rfft(w / w.sum()), N); print('wing twist: %.0f to %.0f degrees, fastest %.1f a frame, flat side at most %.0f from the camera' % (path.min(), path.max(), np.abs(np.roll(path, -1) - path).max(), np.degrees(np.arccos(np.abs(np.cos(np.radians(a - path)))))[big > .5].max())); return path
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
        for n in FOLD:
            a_, n_ = WING[n + sd]; m_ = sb.bone_m(n + sd)[:3, :3]; tip, nr = nrm(m_ @ a_), nrm(m_ @ n_); see = I @ VIEW; see = see - tip * (tip @ see); log.setdefault('face', {})[n + sd] = (math.degrees(math.atan2(see @ np.cross(tip, nr), see @ nr)), float(np.linalg.norm(see)))
            if TWIST: T(n + sd, tip, TWIST[n + sd][f])
        for n, x in (('WingUp.', fu), ('WingLo.', fl)): T(n + sd, q @ v(X), x[0]); T(n + sd, q @ v(Z), x[1]); T(n + sd, q @ v(Y), x[2]); T(n + sd, q @ v(X), NUDGE[n + sd][f][0]); T(n + sd, q @ v(Z), NUDGE[n + sd][f][1]); T(n + sd, q @ v(Y), NUDGE[n + sd][f][2])
        for n, k in (('WingUp.', (1, 1.34, 1.35)), ('WingLo.', (1, 1.55, 1.45))): M = P[n + sd].matrix.copy(); M.translation = Vector(sb.posed('chest', (v(sb.ROOT[n]) + [0, FIT[n + sd][f][3], -.09 * env(TUCK[13], t)] + NUDGE[n + sd][f][3:]) * [s, 1, 1])); P[n + sd].matrix = M; P[n + sd].scale = [x * SIZE for x in k]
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
CHECK = .52          # one repeat of the jacket check, world units; twice that of the barista's apron, to read in a small picture
def plaid_jacket(o):
    """the red and black buffalo check of the barista's apron. Cut like a jacket: one cloth round the body and hood, one round each sleeve, laid out on the rest shape and stored as UV, so it moves with the cloth"""
    m = ba.mat('jacket plaid', 'C4262B', .85, .2); m.name = 'Snowboard jacket plaid'; nt = m.node_tree; M, mix = ba.nodes(nt); side = nt.nodes.new('ShaderNodeAttribute'); side.attribute_name = 'sleeve'; arm = M('GREATER_THAN', side.outputs['Fac'], 0.); ab = []
    for k in ('plaid body', 'plaid sleeve'): uv, sp = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeSeparateXYZ'); uv.uv_map = k; nt.links.new(uv.outputs[0], sp.inputs[0]); ab.append([M('LESS_THAN', M('FRACT', M('ADD', sp.outputs[i], 100.)), .5) for i in (0, 1)])
    a, b = (M('ADD', M('MULTIPLY', ab[0][i], M('SUBTRACT', 1., arm)), M('MULTIPLY', ab[1][i], arm)) for i in (0, 1)); one = mix(M('MAXIMUM', a, b), ba.srgb('CF2A2E'), ba.srgb('701A1D')); nt.links.new(mix(M('MULTIPLY', a, b), one, ba.srgb('1E1919')), nt.nodes['Principled BSDF'].inputs['Base Color'])
    me = o.data; n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); k = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', k); first = np.repeat(np.cumsum(k) - k, k); x = np.abs(V[:, 0])
    # which cloth: a smooth number on the points, zero at the seam round the armhole; the shader cuts there, so the seam is as sharp as the picture
    h = np.minimum(x - .80, 1.4 * (.50 - np.hypot(V[:, 1] - .02, V[:, 2] - 2.035))); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); a, b = E.reshape(-1, 2).T; deg = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    for _ in range(700): h = .5 * h + .5 * (np.bincount(a, h[b], n) + np.bincount(b, h[a], n)) / deg
    me.attributes.new('sleeve', 'FLOAT', 'POINT').data.foreach_set('value', h.astype(np.float32))
    body = np.stack([np.arctan2(V[:, 0], bb.BY - V[:, 1]) / (2 * np.pi) * 12 + .25, (V[:, 2] - .93) / CHECK + .5], 1); tube = np.stack([np.arctan2(V[:, 1] - .02, V[:, 2] - 2.035) / (2 * np.pi) * 4 + .25, (2.04 - x) / CHECK + .5], 1)          # a red band at the hem and at the cuffs, against trousers and mitts
    for name, U, turn_ in (('plaid body', body[L], 12.), ('plaid sleeve', tube[L], 4.)): U[:, 0] -= np.round((U[:, 0] - U[first, 0]) / turn_) * turn_; me.uv_layers.new(name=name).data.foreach_set('uv', U.astype(np.float32).ravel())
    me.materials.clear(); me.materials.append(m)
    red = ba.mat('jacket welts', 'A82226', .85, .2); red.name = 'Snowboard jacket welts'; w = bpy.data.objects['Pocket welts'].data; w.materials.clear(); w.materials.append(red)
def round_shoulders(o, times=900):
    """the arms hang far below the pose the jacket was cut in, which folded a corner into each shoulder. The change from chest to arm is spread over more cloth, and what is left is smoothed after the bones"""
    me = o.data; n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); x = np.abs(V[:, 0]); names = [g.name for g in o.vertex_groups if g.name in sb.RIG.data.bones]; at = {o.vertex_groups[g].index: i for i, g in enumerate(names)}; W = np.zeros((n, len(names)))
    for q in me.vertices:
        for g in q.groups:
            if g.group in at: W[q.index, at[g.group]] = g.weight
    m = ss(x, .42, .62) * (1 - ss(x, 1.55, 1.80)) * np.maximum(ss(V[:, 2], 1.50, 1.75), ss(x, 1.1, 1.2)); near = np.where(m > 0)[0]; k = (m[E] > 0).all(1); to = np.zeros(n, int); to[near] = range(len(near)); a, b = to[E[k]].T; c = len(near); deg = np.maximum(np.bincount(a, minlength=c) + np.bincount(b, minlength=c), 1); m_ = m[near][:, None] * .9; w = W[near]
    for _ in range(times): w = w + m_ * (np.stack([np.bincount(a, w[b, i], c) + np.bincount(b, w[a, i], c) for i in range(w.shape[1])], 1) / deg[:, None] - w)
    w /= w.sum(1, keepdims=True); W = np.round(w, 3)
    for i, g in enumerate(names):
        g = o.vertex_groups[g]; g.remove(near.tolist())
        for x_ in np.unique(W[:, i]):
            if x_ > 0: g.add(near[W[:, i] == x_].tolist(), float(x_), 'REPLACE')
    d = np.linalg.norm((np.c_[x, V[:, 1:]] - [.82, .05, 2.1]) / [.55, .8, .5], axis=1); h = np.round(ss(1 - d, 0, .6) * ss(x, .38, .6), 2); g = o.vertex_groups.new(name='Shoulders')
    for x_ in np.unique(h[h > 0]): g.add(np.where(h == x_)[0].tolist(), float(x_), 'REPLACE')
    q = o.modifiers.new('Shoulders', 'SMOOTH'); q.factor = .5; q.iterations = 260; q.vertex_group = 'Shoulders'; o.modifiers.move(len(o.modifiers) - 1, 1)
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
    plaid_jacket(J); round_shoulders(J)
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
        TWIST.clear(); F_ = [pose(f)['face'] for f in range(N)]; TWIST.update({n: face_twist([x[n] for x in F_]) for n in FIT})
        for f in range(N + 1):
            logs.append(pose(f % N)); l, r, _ = Matrix(board((f % N) / N)).decompose(); sb.RIDER.location = l; key(sb.RIDER, r, f)
            for b in sb.RIG.pose.bones:
                q = b.rotation_quaternion.copy(); key(b, q, f)
                if b.name in rot and not b.name.startswith('Wing'): worst = max(worst, (round(math.degrees(2 * math.acos(min(1, abs(q.dot(rot[b.name]))))), 1), f, b.name))
                rot[b.name] = q
            for o in eyes: K = o.data.shape_keys.key_blocks['blink']; K.value = blink(f % N); K.keyframe_insert('value', frame=f)
        for m in hide: m.show_viewport = True
    run(); outer = layer_clothes()
    if '--refit' in A: [v.fill(0) for v in FIT.values()]; run(); fit_wings(outer); np.savez(os.path.abspath(opt('--refit', '')), **({opt('--wing', ''): FIT[opt('--wing', '')]} if '--wing' in A else FIT)); print('FITTED', flush=True); os._exit(0) if '--wing' in A else run()          # needed again when the poses change; ten minutes
    if '--settle' in A: np.save(os.path.abspath(opt('--settle', '')), settle_wings(opt('--wing', ''), run)); print('SETTLED', flush=True); os._exit(0)          # one wing at a time: --settle FILE.npy --wing WingUp.L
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
