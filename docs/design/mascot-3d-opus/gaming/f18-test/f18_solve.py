"""F18 guard test: pose maths and search. Pure maths, no scene. Reuses ../blockout/solve.py; the hand order, spacing, elbows, legs and costs are new.

Searches and writes pose.json:  blender -b --factory-startup --python-exit-code 1 -P f18_solve.py -- [--starts 6] [--tries 5000] [--all] [--refine FILE] [--out FILE]
"""
import sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(HERE, '..', 'blockout'))
import solve as S, bee_build as bb
from solve import ap, rot, nrm, X, Y, Z
SPACE = .68                              # between the fist centres; a closed fist is .54 long on the hilt, so about .14 of hilt shows between them
GUARD = SPACE / 2 + .355                 # guard disc: just beyond the lead thumb
BUTT = -SPACE / 2 - .25                  # end of the hilt, just behind the rear little finger
TIP = GUARD + 2.0
SOLE = -.085

def camera(az, el, at, dist, lens):
    """aim the shared picture maths; az: degrees round the bee, minus is from his right side; el: degrees above level"""
    a, e = math.radians(az), math.radians(el); S.AT = np.asarray(at, float); S.LENS = lens
    S.CAM = S.AT + dist * np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    S.FWD = nrm(S.AT - S.CAM); S.RIGHT = nrm(np.cross(S.FWD, [0, 0, 1.])); S.UP = np.cross(S.RIGHT, S.FWD)
VIEW = dict(az=7., el=4.5, at=(.42, 0, 2.18), dist=11.8, lens=60.)
camera(**VIEW)

LEAD = 'L'                               # the hand under the guard. The brief asks for 'R'; reach.py found no clean grip that way with the blade towards screen right
def grips(q):
    """LEAD hand under the guard, the other at the butt"""
    d = S.hilt_dir(q['ang'], q['depth']); p = np.asarray(q['hilt'], float); return d, {LEAD: p + d * SPACE / 2, 'R' if LEAD == 'L' else 'L': p - d * SPACE / 2}
def arm(sd, C, p, d, out, pole):
    """rigid hand on the hilt (thumb to the guard, back of the hand along out), two straight bones of the base length, elbow towards pole (chest space, x outward)"""
    s = 1 if sd == 'L' else -1; m = np.array([s, 1, 1]); y = -d; z = nrm(out - y * (out @ y)); R = np.stack([np.cross(y, z), y, z], 1); t = p - R @ (S.BAR * m)
    SH, EL, WR = bb.SH * m, bb.EL * m, bb.WR * m; l1, l2 = np.linalg.norm(EL - SH), np.linalg.norm(WR - EL); sh, wr = ap(C, SH), R @ WR + t
    D = np.linalg.norm(wr - sh); u = (wr - sh) / D; D2 = min(D, .999 * (l1 + l2)); pl = C[:3, :3] @ (np.asarray(pole, float) * m); pl = nrm(pl - u * (pl @ u)); c = (l1 * l1 + D2 * D2 - l2 * l2) / (2 * l1 * D2); el = sh + l1 * (u * c + pl * math.sqrt(max(0, 1 - c * c)))
    a1, a2 = nrm(C[:3, :3] @ (EL - SH)), nrm(WR - EL); R1 = S.swing_to(a1, nrm(el - sh)) @ C[:3, :3]; ax = nrm(wr - el); R2 = S.swing_to(nrm(R1 @ a2), ax) @ R1
    q = R @ R2.T; w = math.sqrt(max(1e-9, 1 + np.trace(q))); tw = 2 * math.atan2(np.array([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) @ ax / (2 * w), .5 * w); tw = (tw + math.pi) % (2 * math.pi) - math.pi
    R1 = rot(nrm(el - sh), math.degrees(tw) * .30) @ R1; R2 = rot(ax, math.degrees(tw) * .68) @ R2; q = R @ R2.T
    return dict(R=(R1, R2, R), P=(sh, el, wr), reach=D / (l1 + l2), twist=math.degrees(tw), wrist=math.degrees(math.acos(np.clip((np.trace(q) - 1) / 2, -1, 1))), elbow=math.degrees(math.acos(np.clip(nrm(el - sh) @ ax, -1, 1))))
def arms(q, C):
    d, g = grips(q); base = nrm(-S.FWD - d * (-S.FWD @ d)); return {sd: arm(sd, C, g[sd], d, rot(d, q['sw' + sd]) @ base, q['pole' + sd]) for sd in 'LR'}
def leg(sd, H, q):
    """two straight bones of .30 to a planted ankle; the shoe stays flat"""
    s = 1 if sd == 'L' else -1; hh = ap(H, np.array([s * bb.LX, 0, .86])); aa = np.array([*q['foot' + sd], .26]); D = np.linalg.norm(aa - hh); l = .30; D2 = min(D, .5999); u = (aa - hh) / D
    p = rot(Z, q['toe' + sd]) @ np.array([0, -1, .35]); p = nrm(p - u * (p @ u)); kn = hh + u * D2 / 2 + p * math.sqrt(max(0, l * l - D2 * D2 / 4)); dn = np.array([0, 0, -1.]); b = rot(Z, q['toe' + sd] * .5)
    return dict(R=(S.swing_to(dn, nrm(kn - hh)) @ b, S.swing_to(dn, nrm(aa - kn)) @ b, rot(Z, q['toe' + sd])), P=(hh, kn, aa), reach=D / .6)

# ------------------------------------------------------------------ search
COAT = .05
def line(a, b, n): return a + (b - a) * np.linspace(0, 1, n)[:, None]
def seg(P, a, b):
    t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None]; return np.linalg.norm(P - a - t * (b - a), axis=1)
def parts(q, A):
    d, g = grips(q); return {sd: [(A[sd]['P'][0], A[sd]['P'][1], .15), (A[sd]['P'][1], A[sd]['P'][2], .135), (g[sd] - d * .10, g[sd] + d * .10, .17)] for sd in 'LR'}
def score(q, full=False):
    H, C, M = S.body(q); d, g = grips(q); A = arms(q, C); K = parts(q, A); s = 0.; info = {}; up = lambda P: P + 0
    for sd, o in (('L', 'R'), ('R', 'L')):
        a = A[sd]; sh, el, wr = a['P']; U, F, G = line(sh, el, 7)[3:], line(el, wr, 7), line(*K[sd][2][:2], 4)
        b = np.concatenate([S.off_body(U, H, C) - .13, S.off_body(F, H, C) - .13 - COAT, S.off_body(G, H, C) - .22 - COAT]); h = np.concatenate([S.off_head(U, M) - .15, S.off_head(F, M) - .15, S.off_head(G, M) - .235])
        P = np.vstack([line(sh, el, 7), F, G]); rP = np.r_[[.15] * 7, [.135] * 7, [.2] * 4]; x = min((seg(P, e0, e1) - r - rP).min() for e0, e1, r in K[o]) - .02
        # what the camera sees of this arm: march from each centre-line point (its near surface) to the lens
        P = np.vstack([line(sh, el, 9)[2:], F, line(wr, g[sd], 4)]); t = np.linspace(.17, 2.6, 22); v = S.CAM - P; v /= np.linalg.norm(v, axis=1)[:, None]; Q = (P[:, None] + v[:, None] * t[None, :, None]).reshape(-1, 3)
        k = np.minimum(S.off_body(Q, H, C), S.off_head(Q, M))
        for e0, e1, r in K[o]: k = np.minimum(k, seg(Q, e0, e1) - r)
        k = k.reshape(len(P), -1).min(1); k[:13] = np.minimum(k[:13], (seg(Q, *K[sd][2][:2]) - .17).reshape(len(P), -1) .min(1)[:13]); k[:5] = np.minimum(k[:5], (seg(Q, el + .4 * (wr - el), wr) - .13).reshape(len(P), -1).min(1)[:5]); hid = np.clip(-k / .06 + .5, 0, 1).mean()        # its own fist hides an arm too
        p2 = S.screen(np.array([sh, el, wr])); lu, lf = np.linalg.norm(p2[1] - p2[0]), np.linalg.norm(p2[2] - p2[1]); s += 200 * max(0, .058 - lu) + 100 * max(0, .055 - lf)       # neither bone may point at the lens
        p3 = S.screen(np.vstack([line(sh, el, 7)[2:], F])); p4 = S.screen(np.vstack([line(*A[o]['P'][:2], 7)[2:], line(*A[o]['P'][1:], 7), line(*K[o][2][:2], 3)])); apart = np.linalg.norm(p3[:, None] - p4[None], axis=2).min(); s += 40 * max(0, .042 - apart)       # black on black merges
        s += 300 * max(0, a['reach'] - .96) + 160 * np.maximum(0, -b).max() + 160 * np.maximum(0, -h).max() + 60 * max(0, -x) + q.get('see', 40) * hid + max(0, a['wrist'] - 25) * .05 + max(0, a['wrist'] - 65) * .3 + max(0, abs(a['twist']) - 70) * .04 + max(0, abs(a['twist']) - 120) * .3 + max(0, a['elbow'] - 120) * .1
        info[sd] = {k_: round(float(v_), 2) for k_, v_ in dict(reach=a['reach'], wrist=a['wrist'], twist=a['twist'], elbow=a['elbow'], body=b.min(), head=h.min(), other=x, hidden=hid, up=lu, fore=lf, apart=apart).items()}
    p = np.asarray(q['hilt']); s += 60 * max(0, .10 - S.off_body(p + d * line(np.array([BUTT]), np.array([0.]), 4), H, C).min()); k = S.clear_head(p + d * np.linspace(GUARD - .1, TIP, 24)[:, None], M).min(); s += 400 * max(0, .02 - k)
    s -= q.get('wz', 6) * p[2]; info.update(hilt=p.round(2).tolist(), clear=round(float(k), 3), tip=S.screen(p + d * TIP).round(3).tolist(), butt=S.screen(p + d * BUTT).round(3).tolist(), cost=round(float(s), 2)); return (s, info) if full else s
def feet(q):
    """front foot (screen right) on a bent leg, rear leg nearly straight, for these hips"""
    H = S.body(q)[0]; hL, hR = (ap(H, np.array([s * bb.LX, 0, .86])) for s in (1, -1)); return {**q, 'footL': hL[:2] + q['stepL'] * nrm([1, -.12]), 'footR': hR[:2] + q['stepR'] * nrm([-1, .10])}
BASEQ = dict(hip=(0, 0, -.46), stepL=.42, stepR=.53, toeL=48., toeR=-24., ang=3.)
def q_of(x):
    yaw = 18 + 12 * x[0]; face = 22 + 8 * x[8]; hy = np.clip(yaw * .5, -10, 20); cp, cr = 3 + 5 * x[1], 5 * x[2]
    return feet({**BASEQ, 'hip_r': (hy, 3, 0), 'chest_r': (yaw - hy, cp, cr), 'head_r': (face - yaw, -8 + 5 * x[3], 3 + 4 * x[4]), 'hilt': np.array([.15, -1.0, 1.35]) + .3 * x[5:8], 'depth': 10 * x[9], 'swL': 60 * x[10], 'swR': 60 * x[11], 'poleL': (.5 + x[12], -.2 + x[13], -.7 + x[14]), 'poleR': (.5 + x[15], -.2 + x[16], -.7 + x[17])})
LIM = np.r_[1.6, 1.6, 1.5, 1.6, 1.5, [9] * 3, 1.3, 1.8, [3] * 2, [2] * 6]
def search(starts, tries, seed, wz):
    rng = np.random.default_rng(seed); res = []; cost = lambda x: score({**q_of(x), 'wz': wz}) + .3 * (x[[0, 1, 2, 3, 4, 8, 9]] ** 2).sum()
    for _ in range(starts):
        c, x = min(((cost(x), x) for x in (np.r_[rng.normal(size=10) * .8, rng.uniform(-3, 3, 2), rng.normal(size=6) * .7] for _ in range(150))), key=lambda r: r[0]); sig = .5; ok = 0
        for i in range(tries):
            y = np.clip(x + (rng.random(18) < rng.choice([.12, .4])) * rng.normal(size=18) * sig, -LIM, LIM); cc = cost(y)
            if cc < c: x, c = y, cc; ok += 1
            if i % 100 == 99: sig = max(.01, sig * (.75 if ok < 12 else 1.15)); ok = 0
        q = q_of(x); res.append((c, q)); i = score(q, True)[1]; print('START', round(c, 2), 'yaw', round(q['hip_r'][0] + q['chest_r'][0]), 'pitch/roll', [round(v) for v in q['chest_r'][1:]], 'head', [round(v) for v in q['head_r']], 'depth', round(q['depth'])); [print('    ', a, b) for a, b in i.items()]; sys.stdout.flush()
    return sorted(res, key=lambda r: r[0])
def refine(q, tries, seed=1):
    """small moves from a chosen pose: upper arms further off the body and head, everything else held close"""
    rng = np.random.default_rng(seed); u = dict(hilt=.05, hip_r=2., chest_r=2., head_r=2., depth=2., swL=5., swR=5., poleL=.15, poleR=.15); q0 = {k: np.asarray(v, float) for k, v in q.items()}
    def cost(q):
        H, C, M = S.body(q); A = arms(q, C); s = score({**q, 'wz': 8, 'see': 160})
        for sd in 'LR': U = line(*A[sd]['P'][:2], 9)[3:]; s += 200 * max(0, .175 - min(S.off_body(U, H, C).min(), S.off_head(U, M).min())) + 200 * max(0, .20 - S.off_head(line(*A[sd]['P'][1:], 7), M).min())
        return s + .15 * sum((((q[k] - q0[k]) / v) ** 2).sum() for k, v in u.items())
    x, c, sig = q0, cost(q0), 1.
    for i in range(tries):
        y = feet({k: v + (rng.normal(size=np.shape(v)) * u[k] * sig * (rng.random() < .3) if k in u else 0) for k, v in x.items()}); cc = cost(y)
        if cc < c: x, c = y, cc
        if i % 300 == 299: sig = max(.05, sig * .8)
    return x
def save(q, path): json.dump({k: np.round(np.asarray(v, float), 4).tolist() for k, v in q.items()}, open(path, 'w'), indent=1)
if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = opt('--out', os.path.join(HERE, 'pose.json'))
    if '--refine' in argv:
        q = refine(json.load(open(opt('--refine', ''))), int(opt('--tries', 5000))); print(*score(q, True)[1].items(), sep='\n'); save(q, out); sys.exit()
    r = search(int(opt('--starts', 6)), int(opt('--tries', 5000)), int(opt('--seed', 1)), float(opt('--wz', 6))); save(r[0][1], out); [save(q, out[:-5] + "-%d.json" % i) for i, (c, q) in enumerate(r) if "--all" in argv]
