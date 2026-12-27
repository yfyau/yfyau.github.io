"""F18 guard v2: search for a two-handed grip with NATURAL arms. Pose maths come from ../blockout and ../f18-test, unchanged; limits, camera and hilt length are new.

blender -b --factory-startup --python-exit-code 1 -P f18_solve.py -- [--starts 8] [--tries 6000] [--seed 1] [--refine FILE] [--out FILE]
"""
import sys, os, math, json, importlib.util
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(HERE, '..', 'blockout'))
sp = importlib.util.spec_from_file_location('f18_v1', os.path.join(HERE, '..', 'f18-test', 'f18_solve.py')); V1 = importlib.util.module_from_spec(sp); sp.loader.exec_module(V1)
import solve as S, bee_build as bb
from solve import ap, rot, nrm, X, Y, Z
line, seg, leg, feet, save = V1.line, V1.seg, V1.leg, V1.feet, V1.save
SHOULDER = 90.                             # the round upper arm may roll this far in its socket (nothing shows); the rest of the hand's turn is forearm twist
WRIST, TWIST, ELBOW = 30., 60., 60.        # limits from the brief; elbow limit from the accepted barista arms (24-54)
def view(q): S_ = q['cam']; V1.camera(S_[0], S_[1], (S_[2], 0, S_[3]), S_[4], 60.)
def grips(q): d = S.hilt_dir(q['ang'], q['depth']); p = np.asarray(q['hilt'], float); return d, {q['lead']: p + d * q['space'] / 2, 'R' if q['lead'] == 'L' else 'L': p - d * q['space'] / 2}
def turned(R, R2, ax): q = R @ R2.T; w = math.sqrt(max(1e-9, 1 + np.trace(q))); t = 2 * math.atan2(np.array([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) @ ax / (2 * w), .5 * w); return math.degrees((t + math.pi) % (2 * math.pi) - math.pi)
def arm(sd, C, p, d, out, pole):
    """as V1.arm, but the shoulder takes the first SHOULDER degrees of roll and the forearm half of the rest, so elbow and wrist share it evenly"""
    a = V1.arm(sd, C, p, d, out, pole); m = np.array([1 if sd == 'L' else -1, 1, 1]); sh, el, wr = a['P']; R = a['R'][2]; u, ax = nrm(el - sh), nrm(wr - el); R1 = S.swing_to(nrm(C[:3, :3] @ ((bb.EL - bb.SH) * m)), u) @ C[:3, :3]; a2 = nrm((bb.WR - bb.EL) * m)
    R2 = S.swing_to(nrm(R1 @ a2), ax) @ R1; tw = turned(R, R2, ax); k = float(np.clip(tw, -SHOULDER, SHOULDER)); R1 = rot(u, k) @ R1; R2 = S.swing_to(nrm(R1 @ a2), ax) @ R1; tw = turned(R, R2, ax); R2 = rot(ax, tw / 2) @ R2
    l = nrm(wr - sh); o = el - sh - l * ((el - sh) @ l); o = C[:3, :3].T @ o * m; a.update(R=(R1, R2, R), twist=tw, shoulder=k, wrist=math.degrees(math.acos(np.clip(nrm(R @ a2) @ ax, -1, 1))), out=o[0], down=-o[2]); return a
def arms(q, C): d, g = grips(q); base = nrm(-S.FWD - d * (-S.FWD @ d)); return {sd: arm(sd, C, g[sd], d, rot(d, q['sw' + sd]) @ base, q['pole' + sd]) for sd in 'LR'}
def score(q, full=False):
    view(q); H, C, M = S.body(q); d, g = grips(q); A = arms(q, C); s = 0.; info = {}; over = lambda x, k: k * max(0, x)
    K = {sd: [(A[sd]['P'][0], A[sd]['P'][1], .15), (A[sd]['P'][1], A[sd]['P'][2], .135), (g[sd] - d * .1, g[sd] + d * .1, .17)] for sd in 'LR'}
    for sd, o in ('LR', 'RL'):
        a = A[sd]; sh, el, wr = a['P']; U, F, G = line(sh, el, 9)[4:], line(el, wr, 7), line(*K[sd][2][:2], 4)
        b = min((S.off_body(U, H, C) - .16).min(), (S.off_body(F, H, C) - .17).min(), (S.off_body(G, H, C) - .25).min()); h = min((S.off_head(U, M) - .18).min(), (S.off_head(F, M) - .18).min(), (S.off_head(G, M) - .25).min())
        P = np.vstack([line(sh, el, 7), F, G]); x = min((seg(P, e0, e1) - r - np.r_[[.15] * 7, [.135] * 7, [.17] * 4]).min() for e0, e1, r in K[o]) - .02
        P = np.vstack([line(sh, el, 9)[2:], F, line(wr, g[sd], 4)]); t = np.linspace(.17, 2.6, 22); v = S.CAM - P; v /= np.linalg.norm(v, axis=1)[:, None]; Q = (P[:, None] + v[:, None] * t[None, :, None]).reshape(-1, 3); k = np.minimum(S.off_body(Q, H, C), S.off_head(Q, M))
        for e0, e1, r in K[o]: k = np.minimum(k, seg(Q, e0, e1) - r)
        k = k.reshape(len(P), -1).min(1); k[:13] = np.minimum(k[:13], (seg(Q, *K[sd][2][:2]) - .17).reshape(len(P), -1).min(1)[:13]); hid = np.clip(-k / .06 + .5, 0, 1).mean()
        s += over(a['reach'] - .975, 400) + over(-b, 160) + over(-h, 160) + over(-x, 80) + 14 * hid + over(a['wrist'] - WRIST + 3, 1.) + over(abs(a['twist']) - TWIST + 8, .5) + over(a['elbow'] - ELBOW + 5, .6) + over(.02 - a['down'], 120) + over(.03 - a['out'], 120)
        info[sd] = {n: round(float(v_), 2) for n, v_ in dict(reach=a['reach'], elbow=a['elbow'], wrist=a['wrist'], twist=a['twist'], shoulder=a['shoulder'], out=a['out'], down=a['down'], body=b, head=h, other=x, hidden=hid).items()}
    G0, G1, B0 = q['space'] / 2 + .355, q['space'] / 2 + 2.3, -q['space'] / 2 - .31; p = np.asarray(q['hilt']); s += over(.10 - S.off_body(p + d * line(np.array([B0]), np.array([0.]), 4), H, C).min(), 100); k = S.clear_head(p + d * np.linspace(G0 - .1, G1, 24)[:, None], M).min(); s += over(.02 - k, 400)
    s += q.get('kz', -2) * p[2]; info.update(hilt=p.round(2).tolist(), space=round(float(q['space']), 2), clear=round(float(k), 3), yaw=round(float(q['hip_r'][0] + q['chest_r'][0])), depth=round(float(q['depth'])), ang=round(float(q['ang'])), cam=np.round(q['cam'], 1).tolist(), cost=round(float(s), 2)); return (s, info) if full else s
N = 21; LIM = np.r_[1.8, 1.8, 1, 1.5, 1.2, 9, 9, 9, 1.4, 2, 4, 4, [2] * 6, 1.3, 1.6, 1.4]
def q_of(x, lead='L'):
    yaw = 15 + 18 * x[0]; face = 20 + 8 * x[8]; hy = float(np.clip(yaw * .5, -10, 25))
    return feet(dict(lead=lead, hip=(0, 0, -.44), stepL=.42, stepR=.53, toeL=48., toeR=-24., ang=3 + 5 * x[20], hip_r=(hy, 3, 0), chest_r=(yaw - hy, 2 + 7 * x[1], 5 * x[2]), head_r=(face - yaw, -7 + 5 * x[3], 4 * x[4]), hilt=np.array([.2, -1.1, 1.4]) + .3 * x[5:8], depth=14 * x[9], swL=60 * x[10], swR=60 * x[11], poleL=(1 + x[12], x[13], -.7 + x[14]), poleR=(1 + x[15], x[16], -.7 + x[17]), space=.86 + .18 * x[18], cam=(4 + 14 * x[19], 5., .40, 2.12, 11.4)))
def search(starts, tries, seed, lead='L'):
    rng = np.random.default_rng(seed); res = []; cost = lambda x: score(q_of(x, lead)) + .15 * (x[[0, 1, 2, 3, 4, 8, 9, 19, 20]] ** 2).sum()
    for _ in range(starts):
        c, x = min(((cost(x), x) for x in (np.clip(np.r_[rng.normal(size=10) * .8, rng.uniform(-3, 3, 2), rng.normal(size=9) * .7], -LIM, LIM) for _ in range(200))), key=lambda r: r[0]); sig = .5; ok = 0
        for i in range(tries):
            y = np.clip(x + (rng.random(N) < rng.choice([.1, .35])) * rng.normal(size=N) * sig, -LIM, LIM); cc = cost(y)
            if cc < c: x, c = y, cc; ok += 1
            if i % 100 == 99: sig = max(.01, sig * (.78 if ok < 10 else 1.15)); ok = 0
        res.append((c, q_of(x, lead)))
    return sorted(res, key=lambda r: r[0])
def refine(q0, tries, seed, short):
    """small moves from a found pose: inside every limit with some room, and as short a hilt as that allows (weight short)"""
    rng = np.random.default_rng(seed); u = dict(hilt=.05, hip_r=2., chest_r=2., head_r=2., depth=2., ang=1., swL=4., swR=4., poleL=.15, poleR=.15, space=.02); q0 = {k: v if k == 'lead' else np.asarray(v, float) for k, v in q0.items()}
    def cost(q):
        H, C, M = S.body(q); s, _ = score(q, True); A = arms(q, C); return s + sum(2 * max(0, abs(A[k]['twist']) - 55) + 3 * max(0, A[k]['wrist'] - 27) + 200 * max(0, .03 - A[k]['down']) for k in 'LR') + short * float(q['space']) + .5 * max(0, abs(float(q['ang'])) - 4) + .03 * sum((((q[k] - q0[k]) / v) ** 2).sum() for k, v in u.items())
    x, c, sig = q0, cost(q0), 1.
    for i in range(tries):
        y = feet({k: v + (rng.normal(size=np.shape(v)) * u[k] * sig * (rng.random() < .3) if k in u else 0) if k != 'lead' else v for k, v in x.items()}); cc = cost(y)
        if cc < c: x, c = y, cc
        if i % 400 == 399: sig = max(.05, sig * .85)
    return [(c, x)]
if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d; out = opt('--out', os.path.join(HERE, 'pose.json'))
    r = refine(json.load(open(opt('--refine', ''))), int(opt('--tries', 6000)), int(opt('--seed', 1)), float(opt('--short', 20))) if '--refine' in argv else search(int(opt('--starts', 8)), int(opt('--tries', 6000)), int(opt('--seed', 1)), opt('--lead', 'L'))
    for i, (c, q) in enumerate(r): json.dump({k: v if k == 'lead' else np.round(np.asarray(v, float), 4).tolist() for k, v in q.items()}, open(out if i == 0 else out[:-5] + '-%d.json' % i, 'w'), indent=1); print('RANK', i, round(c, 2)); [print('   ', a, b) for a, b in score(q, True)[1].items() if a in 'LR'] ; print('    ', {a: b for a, b in score(q, True)[1].items() if a not in 'LR'}); sys.stdout.flush()
