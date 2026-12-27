"""Pure maths for the parry: body, arm and leg solving in rig space (= world space, the rig stays at the origin). No scene access.

Run alone it searches the hilt place for each key pose:  blender -b --factory-startup -P solve.py -- [--tries 6000]
"""
import sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(os.path.dirname(HERE)); sys.dont_write_bytecode = True
for p in (BASE, os.path.join(BASE, 'barista'), HERE): sys.path.insert(0, p)
import bee_build as bb
nrm = bb.nrm; BAR = np.array([1.985, .03, 1.972])        # centre of the gripped bar in the rest pose of the left hand, as in the barista scene
HIP, CHEST, NECK = np.array([0, bb.BY, 1.0]), np.array([0, bb.BY, 1.35]), np.array([0, bb.BY, bb.zside(452)])
CAM, AT, LENS = np.array([-1.9, -11.6, 3.55]), np.array([.36, 0, 2.62]), 60.
FWD = nrm(AT - CAM); RIGHT = nrm(np.cross(FWD, [0, 0, 1.])); UP = np.cross(RIGHT, FWD)
def rot(ax, deg):
    a = nrm(np.asarray(ax, float)); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
X, Y, Z = np.eye(3)
def ypr(v): return rot(Z, v[0]) @ rot(X, v[1]) @ rot(Y, v[2])       # yaw to his left (screen right), pitch forward, roll to his left
def about(R, p, off=(0, 0, 0)): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p + np.asarray(off, float) - R @ p; return M
def ap(M, p): return np.asarray(p, float) @ M[:3, :3].T + M[:3, 3]
def screen(p):
    """world -> picture, 0..1 from the top left"""
    q = np.asarray(p, float) - CAM; k = LENS / 36 / (q @ FWD); return np.stack([.5 + k * (q @ RIGHT), .5 - k * (q @ UP)], -1)
def body(q):
    H = about(ypr(q['hip_r']), HIP, q['hip']); C = H @ about(ypr(q['chest_r']), CHEST); return H, C, C @ about(ypr(q['head_r']), NECK)
def hilt_dir(ang, depth):
    """ang: angle in the picture, depth: degrees towards the camera"""
    a, d = math.radians(ang), math.radians(depth); return math.cos(d) * (math.cos(a) * RIGHT + math.sin(a) * UP) - math.sin(d) * FWD
SPACE = .45                    # distance between the two fists along the hilt
SWING = {'L': 0., 'R': 0.}     # how each hand is turned round the hilt, degrees; the same in every pose, so the hands never spin on it
def hilt_frame(d, edge):
    """columns: across (towards the back of the hands), along the blade, edge direction"""
    e = np.asarray(edge, float); e = nrm(e - d * (e @ d)); return np.stack([np.cross(d, e), d, e], 1)
def swing_to(a, b):
    c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-9 else rot(c, math.degrees(math.atan2(s, a @ b)))
def arm(sd, C, p, d, out, pole):
    """rigid hand on the hilt at p (thumb towards the guard, back of the hand along out), then two straight bones of the base length"""
    s = 1 if sd == 'L' else -1; m = np.array([s, 1, 1]); y = -d; z = nrm(out - y * (out @ y)); R = np.stack([np.cross(y, z), y, z], 1); t = p - R @ (BAR * m)
    SH, EL, WR = bb.SH * m, bb.EL * m, bb.WR * m; l1, l2 = np.linalg.norm(EL - SH), np.linalg.norm(WR - EL); sh, wr = ap(C, SH), R @ WR + t
    D = np.linalg.norm(wr - sh); u = (wr - sh) / D; D2 = min(D, .999 * (l1 + l2)); pl = np.asarray(pole, float) * m; pl = nrm(pl - u * (pl @ u)); c = (l1 * l1 + D2 * D2 - l2 * l2) / (2 * l1 * D2); el = sh + l1 * (u * c + pl * math.sqrt(max(0, 1 - c * c)))
    a1, a2 = nrm(C[:3, :3] @ (EL - SH)), nrm(WR - EL); R1 = swing_to(a1, nrm(el - sh)) @ C[:3, :3]; ax = nrm(wr - el); R2 = swing_to(nrm(R1 @ a2), ax) @ R1
    q = R @ R2.T; tw = 2 * math.atan2(np.array([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) @ ax / (2 * math.sqrt(max(1e-9, 1 + np.trace(q)))), .5 * math.sqrt(max(1e-9, 1 + np.trace(q)))); mid = math.radians(-120 if s > 0 else 60); tw = (tw - mid + math.pi) % (2 * math.pi) - math.pi + mid       # one branch per arm, so the forearm never flips between poses
    R1 = rot(nrm(el - sh), math.degrees(tw) * .30) @ R1; R2 = rot(ax, math.degrees(tw) * .68) @ R2; q = R @ R2.T
    return dict(R=(R1, R2, R), P=(sh, el, wr), reach=D / (l1 + l2), twist=math.degrees(tw), wrist=math.degrees(math.acos(np.clip((np.trace(q) - 1) / 2, -1, 1))), elbow=math.degrees(math.acos(np.clip(nrm(el - sh) @ ax, -1, 1))))
def grips(q):
    """the two bar centres: his left hand near the guard, his right near the pommel"""
    d = hilt_dir(q['ang'], q['depth']); p = np.asarray(q['hilt'], float); return d, {'L': p + d * SPACE / 2, 'R': p - d * SPACE / 2}
def arms(q, C):
    d, g = grips(q); r = {}
    for sd in 'LR': o = nrm(np.cross(d, UP)) if False else None; base = -FWD - d * (-FWD @ d); r[sd] = arm(sd, C, g[sd], d, rot(d, q['sw' + sd]) @ nrm(base), q['pole' + sd])
    return r
FEET = {'L': np.array([.21, .02, 0]), 'R': np.array([-.21, .05, 0])}; TURN = {'L': 6., 'R': -4.}        # where the shoes stand against the T-pose, for the whole loop
def leg(sd, H):
    s = 1 if sd == 'L' else -1; h, k, a = (np.array([s * bb.LX, 0, z]) for z in (.86, .56, .26)); hh, aa = ap(H, h), a + FEET[sd]; D = np.linalg.norm(aa - hh); l = .30; D2 = min(D, .5999); u = (aa - hh) / D; p = np.array([s * .45, -1, 0]); p = nrm(p - u * (p @ u))
    kn = hh + u * D2 / 2 + p * math.sqrt(max(0, l * l - D2 * D2 / 4)); dn = np.array([0, 0, -1.]); base = rot(Z, TURN[sd] * .5); return dict(R=(swing_to(dn, nrm(kn - hh)) @ base, swing_to(dn, nrm(aa - kn)) @ base, rot(Z, TURN[sd])), P=(hh, kn, aa), reach=D / .6)

# ---- key poses. Angles in degrees, lengths in model units
BASEQ = dict(poleL=(1., .2, -.9), poleR=(1., .2, -.9), swL=105., swR=-25.)
KEYS = {
    0: dict(hip=(0, 0, -.14), hip_r=(2, 6, 0), chest_r=(-8, 13, 0), head_r=(10, -17, 1), ang=-20, depth=25, guard=(.52, .74), swR=(-45., -60., -75.)),
    18: dict(hip=(-.11, .05, -.23), hip_r=(4, 5, -3), chest_r=(8, 6, -2), head_r=(2, -5, 7), ang=17, depth=10, guard=(.49, .73)),
    32: dict(hip=(.08, -.03, -.17), hip_r=(16, 4, 2), chest_r=(14, 3, 0), head_r=(-14, -5, -4), ang=53, depth=0, guard=(.61, .60)),
    40: dict(hip=(-.02, .02, -.18), hip_r=(12, 2, -2), chest_r=(10, 0, -2), head_r=(-10, -5, -1), ang=30, depth=0, guard=(.58, .62)),
}
_z, _r = None, None
def radius(z):
    global _z, _r
    if _z is None:
        p = np.array([(440, 0.50), (447, .525), (452, .56), (458, .615), (466, .69), (480, .79), (494, .90), (508, .957), (522, .978), (536, .972), (550, .935), (564, .88), (578, .795), (590, .675), (600, .52), (606, .38), (610, .22), (612, .0)], float); _z, _r = bb.zside(p[:, 0])[::-1], p[::-1, 1]
    return np.interp(z, _z, _r)
def off_body(P, H, C):
    """rough signed distance to the bare body, whose waist bends between hips and chest"""
    P = np.atleast_2d(P); a, b = (ap(np.linalg.inv(M), P) for M in (H, C)); t = bb.sstep((a[:, 2] + b[:, 2]) / 2, .95, 1.75)[:, None]; q = a * (1 - t) + b * t; return (np.hypot(q[:, 0], (q[:, 1] - bb.BY) / bb.BR) - radius(q[:, 2])) * .93
_n = None
def off_head(P, M):
    """rough distance to the bare head, taken as two half ellipsoids"""
    q = ap(np.linalg.inv(M), np.atleast_2d(P)) - bb.HC; n = q / np.stack([np.full(len(q), bb.HA), np.full(len(q), bb.HB), np.where(q[:, 2] > 0, bb.C_UP, bb.C_LO)], 1); f = np.linalg.norm(n, axis=1); return np.linalg.norm(q, axis=1) * (1 - 1 / np.maximum(f, 1e-6))
def head_outline(M):
    """picture distance from the head centre by direction, with hair and glasses allowance"""
    global _n
    if _n is None: _n, _ = bb.cubesphere(8)
    V = bb.HC + (bb.skull(_n) - bb.HC) * 1.05; c = screen(ap(M, bb.HC)); s = screen(ap(M, V)) - c; return c, s
def clear_head(P, M):
    c, s = head_outline(M); q = screen(P) - c; a = np.linspace(0, 2 * np.pi, 72, endpoint=False); D = np.stack([np.cos(a), np.sin(a)], 1); return (q @ D.T - (s @ D.T).max(0)).max(1)       # > 0: outside the outline, in picture widths
BLADE0, BLADE1 = .47, 3.05       # guard face and tip, from the point midway between the hands
def score(q, full=False):
    H, C, M = body(q); d, g = grips(q); A = arms(q, C); p = np.asarray(q['hilt']); s = 0.; info = {}
    for sd in 'LR':
        a = A[sd]; sh, el, wr = a['P']; g_ = g[sd]; t = np.linspace(0, 1, 6)[:, None]; up, fo, fi = sh + (el - sh) * t[3:], el + (wr - el) * t, wr + (g_ - wr) * t[2:]
        b = np.concatenate([off_body(up, H, C) - .10, off_body(fo, H, C) - .17, off_body(fi, H, C) - .23]); h = np.concatenate([off_head(up, M) - .14, off_head(fo, M) - .13, off_head(fi, M) - .20])
        s += 300 * max(0, a['reach'] - .95) ** 1 + 60 * np.maximum(0, -b).max() + 60 * np.maximum(0, -h).max() + max(0, a['wrist'] - 25) * .08 + max(0, a['wrist'] - 55) * .3 + max(0, abs(a['twist']) - 70) * .05 + max(0, abs(a['twist']) - 150) * .4 + max(0, .72 - a['reach']) * 10
        info[sd] = dict(reach=round(a['reach'], 2), wrist=round(a['wrist']), twist=round(a['twist']), elbow=round(a['elbow']), body=round(float(b.min()), 2), head=round(float(h.min()), 2))
    pom = off_body(p - d * np.array([[.5], [.3]]), H, C).min() - .10; s += 60 * max(0, -pom); bl = p + d * np.linspace(BLADE0 - .1, BLADE1, 24)[:, None]; k = clear_head(bl, M).min(); s += 400 * max(0, .025 - k)
    gs = screen(p + d * BLADE0); s += 28 * np.linalg.norm(gs - q['guard']) + 150 * sum(max(0, leg(x, H)['reach'] - .97) for x in 'LR') ; info.update(pommel=round(float(pom), 2), clear=round(float(k), 3), guard=gs.round(3).tolist(), tip=screen(p + d * BLADE1).round(3).tolist(), tipz=round(float((p + d * BLADE1)[2]), 2), legs=[round(leg(x, H)['reach'], 2) for x in 'LR'])
    return (s, info) if full else s
def search(k, base, sw=None, tries=1500, starts=3, seed=1):
    """best hilt place, depth, elbow poles, chest yaw and hip shift for key k; sw: fixed (left, right) hand turns, or free"""
    rng = np.random.default_rng(seed); K = {**BASEQ, **base}; unit = np.array([.3, .3, .3, 15, .8, .8, .8, .8, 8, .08, 40, 40.])
    def q_of(x): return {**K, 'hilt': x[:3] * .3 + [.2, -1.05, 1.6], 'depth': K['depth'] + x[3] * 15, 'poleL': (1, .1 + .8 * x[4], -.7 + .8 * x[5]), 'poleR': (1, .1 + .8 * x[6], -.7 + .8 * x[7]), 'chest_r': (K['chest_r'][0] + 8 * x[8], *K['chest_r'][1:]), 'hip': (K['hip'][0] + .08 * x[9], *K['hip'][1:]), 'swL': sw[0] if sw else 40 * x[10], 'swR': sw[1] if sw else 40 * x[11]}
    cost = lambda x: score(q_of(x)) + .25 * (x[3:10] ** 2).sum(); best = None
    for _ in range(starts):
        x = np.r_[np.zeros(10), rng.uniform(-3.5, 3.5, 2)]; c = cost(x); sig = .8; ok = 0
        for i in range(tries):
            y = x + (rng.random(12) < rng.choice([.15, .4])) * rng.normal(size=12) * sig; cc = cost(y)
            if cc < c: x, c = y, cc; ok += 1
            if i % 100 == 99: sig = max(.01, sig * (.7 if ok < 12 else 1.1)); ok = 0
        if best is None or c < best[0]: best = (c, x)
    return best[0], q_of(best[1])
def show(k, c, q):
    s, i = score(q, True); print('F%02d' % k, 'cost', round(c, 2), {a: np.round(np.asarray(q[a], float), 2).tolist() for a in ('hilt', 'depth', 'swL', 'swR', 'poleL', 'poleR', 'chest_r', 'hip')}); [print('     ', a, b) for a, b in i.items()]; sys.stdout.flush()
if __name__ == '__main__':
    import json; res = {}
    for k, q in KEYS.items():
        c, q = min((search(k, q, (BASEQ['swL'], a), 1300, 4) for a in np.atleast_1d(q.get('swR', BASEQ['swR']))), key=lambda r: r[0]); show(k, c, q); res[k] = {a: np.round(np.asarray(q[a], float), 4).tolist() for a in ('hip', 'hip_r', 'chest_r', 'head_r', 'hilt', 'ang', 'depth', 'swL', 'swR', 'poleL', 'poleR')}
    json.dump(res, open(os.path.join(HERE, 'keys.json'), 'w'), indent=1)
