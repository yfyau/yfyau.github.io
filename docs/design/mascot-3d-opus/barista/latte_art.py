"""The bee latte art, poured: one small picture per frame of the loop, packed in one atlas image.

The body is poured like a layered tulip: each piece swells as a drop under the stream and is pushed to its place by the next one. Each
wing is swept out from its root, then a second push at the root moves a thin fold outwards. The feelers are pulled out of the head. LAND and FLOW drive the pitcher in barista_build.py, so stream and foam agree.
<blender>/5.2/python/bin/python.exe -B latte_art.py OUT.png     flat top-down strip of the whole pour and the reset (needs numpy)
"""
import math
import numpy as np

ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def noise(X, Y, f, seed):
    """smooth value noise in about -1..1"""
    g = np.random.default_rng(seed).uniform(-1, 1, (64, 64)); x, y = (X + 1.5) * f, (Y + 1.5) * f; i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = ss(x - i, 0, 1), ss(y - j, 0, 1); a = lambda p, q: g[(i + p) % 64, (j + q) % 64]
    return (a(0, 0) * (1 - u) + a(1, 0) * u) * (1 - v) + (a(0, 1) * (1 - u) + a(1, 1) * u) * v
def blur(a, s):
    """gaussian blur by FFT, edges padded with their own value"""
    p = int(4 * s) + 1; q = np.pad(a, p, 'edge'); g = lambda n: np.exp(-2 * (math.pi * s * np.fft.fftfreq(n)) ** 2)
    f = np.fft.fft2(q) * g(q.shape[0])[:, None] * g(q.shape[1])[None]; return np.fft.ifft2(f).real[p:-p, p:-p]
def capsule(X, Y, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float); d = b - a; h = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
    return np.hypot(X - a[0] - h * d[0], Y - a[1] - h * d[1]) - (ra + (rb - ra) * h), h

# ------------------------------------------------------------------ the loop, in frames of story time
N = 100                         # frames in the loop
POUR, HOLD, SWIRL = 5, 63, 85   # the milk lands, the bee is finished, the cup starts to swirl; clear again at N
EDGE = 1.02                     # half width of one picture in disc units, so that the rim never touches the next picture

# disc units: x right, y up = away from the viewer. (name, first frame, last frame of its milk, where the milk lands at first and at last)
UP, LO = ((.17, .12), (.55, .36), .06, .24), ((.17, -.06), (.47, -.29), .05, .17)       # wings: root, tip, radius at each
FOLD = .64
BODY = [('tail', 5, 10, (0, -.17), (0, -.17)), ('band2', 10, 13, (0, -.09), (0, -.11)), ('band3', 13, 16, (0, 0), (0, -.02)), ('thorax', 16, 19.5, (0, .12), (0, .17))]
WINGS = [(1, UP, 20.5, 27), (1, LO, 28, 32.5), (-1, LO, 36.5, 41), (-1, UP, 42, 48.5)]
HEAD, FEEL, PULL = (50, 53.5), [(-1, 53.5, 56), (1, 57, 59.5)], (60, 63)

def wing_pt(w, s, h): a, b = w[:2]; return s * (a[0] + (b[0] - a[0]) * h), a[1] + (b[1] - a[1]) * h
def sweep(t, a, b): m = a + (b - a) * .62; return float(np.clip((t - a) / (m - a), 0, 1)) ** .85, float(np.clip((t - m - .3) / (b - m - .3), 0, 1))       # the way out, then the second push
def grow(t, a, b): return math.sqrt(min(max((t - a) / (b - a), 0.), 1.))       # an even flow fills area evenly, so the size grows as a root
def path():
    """landing point and strength of the milk for every frame: strong while a piece fills, a thread on the way to the next"""
    K = [(0, BODY[0][3], 0), (4.4, BODY[0][3], 0)]
    for _, a, b, p, q in BODY: K += [(a + .4, p, 1), (b - .4, q, 1)]
    for s, w, a, b in WINGS:
        m = a + (b - a) * .62; K += [(a, wing_pt(w, s, .05), .5)] + [(t, wing_pt(w, s, .05 + .75 * sweep(t, a, b)[0]), 1) for t in np.linspace(a + .7, m, 5)] + [(t, wing_pt(w, s, .15 + .10 * sweep(t, a, b)[1]), .9) for t in np.linspace(m + 1.2, b, 3)]
    K += [(HEAD[0], (0, .40), .5), (HEAD[0] + 1, (0, .44), .9), (HEAD[1] - .5, (0, .46), .9)]
    for s, a, b in FEEL: K += [(a, (s * .05, .55), .35), (b - .5, (s * .185, .745), .35), (b, (s * .185, .745), .35)]
    K += [(PULL[0], (0, .50), .2), (PULL[1], (0, -.18), .15), (PULL[1] + 1.5, (0, -.18), 0), (N - 12, (0, -.40), 0), (N, BODY[0][3], 0)]
    t = np.array([k[0] for k in K]); f = np.arange(N + 1.); P = np.stack([np.interp(f, t, [k[1][i] for k in K]) for i in (0, 1)], 1); F = np.interp(f, t, [k[2] for k in K])
    P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25; a, b = BODY[0][1], BODY[-1][2]; P[:, 0] += .045 * np.sin(2 * math.pi * (f - a) / 3.4) * ss(f, a, a + 3) * (1 - ss(f, b - 2, b)); return P, F       # a small side to side shake lays the stripes
LAND, FLOW = path()

# ------------------------------------------------------------------ the finished bee, piece by piece
def pieces(n):
    """signed distance (<0 inside) of every finished piece on an n x n picture, and of the whole bee"""
    c = ((np.arange(n) + .5) / n * 2 - 1) * EDGE; X, Y = np.meshgrid(c, c); px = n / 2 / EDGE; P = {}
    # a poured edge is never quite straight
    x = X + .013 * noise(X, Y, 4, 1) + .004 * noise(X, Y, 14, 2); y = Y + .013 * noise(X, Y, 4, 3) + .004 * noise(X, Y, 14, 4); ax = np.abs(x); gap = .038
    body = (np.hypot(ax / .245, (y + .17) / .47) - 1) * .245; head = np.hypot(ax, y - .455) - .15; whole = np.full(X.shape, 9.)
    for s, w, _, _ in WINGS:
        (a, b, ra, rb) = w; d, _ = capsule(x * s, y, a, b, ra, rb); d = np.where(x * s > -.1, d, 9.); L = math.hypot(b[0] - a[0], b[1] - a[1]) + rb; l = np.hypot(x * s - a[0], y - a[1]); f = l - (FOLD + .02 * noise(X, Y, 4, 11)) * L       # a thin tan fold where one push of milk meets the next
        d = np.maximum(d, -(body - gap)); d = np.maximum(d, -(head - gap)); P[s, w is UP] = np.maximum(d, (.012 - np.abs(f)) * ss(-d, 0, .05)); whole = np.minimum(whole, P[s, w is UP])
    body = np.maximum(body, -(head - gap)); bend = y + .32 * x ** 2; cut = [-9, -.40, -.185, .03, 9]      # stripes sag like poured layers
    for i, b in enumerate(BODY): P[b[0]] = np.maximum(body, np.maximum(cut[i] + .046 - bend, bend - cut[i + 1] + .046)); whole = np.minimum(whole, P[b[0]])
    P['head'] = head; whole = np.minimum(whole, head); f = smin(capsule(ax, y, (.07, .57), (.165, .71), .021, .019)[0], np.hypot(ax - .185, y - .745) - .05, .03); whole = np.minimum(whole, f)
    soft = lambda d: blur(np.clip(d, -.3, .5), .011 * px)       # surface tension: round every corner
    return X, Y, {k: soft(d) for k, d in P.items()}, blur(np.clip(whole, -.15, .15), .011 * px)

def sample(A, X, Y):
    n = len(A); u, v = ((q / EDGE + 1) * n / 2 - .5 for q in (X, Y)); u, v = np.clip(u, 0, n - 1.001), np.clip(v, 0, n - 1.001); i, j = u.astype(int), v.astype(int); u, v = u - i, v - j
    return (A[j, i] * (1 - u) + A[j, i + 1] * u) * (1 - v) + (A[j + 1, i] * (1 - u) + A[j + 1, i + 1] * u) * v

def frames(n):
    """for each frame of story time: milk 0..1 and the tan haze round it 0..1, n x n, first row nearest the viewer"""
    X, Y, P, whole = pieces(n); C = {}; out = []; haze = np.zeros_like(X); px = n / 2 / EDGE; r = np.hypot(X, Y)
    for k, d in P.items(): m = d < 0; C[k] = (float(X[m].mean()), float(Y[m].mean()), math.sqrt(m.sum() / px ** 2 / math.pi))
    def piece(k, x, y, s, at, w):
        """piece k at size s with its middle at `at`; w 0 = still a round drop, 1 = finished outline"""
        cx, cy, R = C[k]; a = sample(P[k], cx + (x - at[0]) / s, cy + (y - at[1]) / s) * s; return a * w + (np.hypot(x - at[0], y - at[1]) - R * s * (1.25 if k == 'tail' else 1)) * (1 - w)
    def mask(S, e): return ss(-S, -e, e)
    for t in range(SWIRL + 1):
        if t < POUR: out.append((0 * X, 0 * X)); continue
        set_ = float(ss(t, PULL[0], HOLD + 2)); flow = float(FLOW[t]); lx, ly = LAND[t]; near = np.exp(-((X - lx) ** 2 + (Y - ly) ** 2) / .3 ** 2)
        # the surface moves while milk runs in: a slow drift everywhere, stronger close to the stream
        amp = (1 - set_) * (.010 + .022 * near * flow); x = X + amp * noise(X + .021 * t, Y, 2.6, 21); y = Y + amp * noise(X, Y - .017 * t, 2.6, 22); L = []
        for i, (k, a, b, p, q) in enumerate(BODY):
            if t <= a: continue
            cx, cy, _ = C[k]; e = BODY[i + 1][2] if i < 3 else b + 1.5; push = float(ss(t, a + .4 * (b - a), e)); g = grow(t, a, b); L.append((piece(k, x, y, g, (cx, p[1] + (cy - p[1]) * push), float(ss(t, a + .5 * (b - a), e))), t - a))
        for s, w, a, b in WINGS:
            if t <= a: continue
            h, p = sweep(t, a, b); (ra, rb), g = w[2:], .30 + .56 * h ** .7 + .14 * p; tip = wing_pt(w, 1, (.05 + .95 * h) * (.93 + .07 * p)); d, _ = capsule(x * s, y, w[0], tip, ra * min(1, g * 1.2), rb * g); d = np.where(x * s > -.1, d, 9.)
            d = np.maximum(d, .038 - (np.hypot(x / .245, (y + .17) / .47) - 1) * .245); L_ = math.hypot(w[1][0] - w[0][0], w[1][1] - w[0][1]) + rb
            if p > 0: q = np.hypot(x * s - w[0][0], y - w[0][1]) - FOLD * L_ * p ** .6; d = np.maximum(d, (.013 * float(ss(p, 0, .3)) - np.abs(q + .012 * noise(x, y, 5, 12))) * ss(-d, 0, .05))
            k = float(ss(t, b - .5, b + 2)); L.append((d * (1 - k) + P[s, w is UP] * k, t - a))
        if t > HEAD[0]: g = grow(t, *HEAD); L.append((piece('head', x, y, g, (0, .42 + (C['head'][1] - .42) * g), 1.), t - HEAD[0]))
        S = np.full(X.shape, .5); M = 0 * X
        for d, age in L:       # fresh foam pushes older foam aside: a thin line of coffee stays between them
            gap = .030 * float(ss(age, 0, 3)); cut = 1 - mask(d - gap, .012); e = .014 + .030 * math.exp(-age / 2.5); M = np.maximum(M * cut, mask(d, e) * (1 - .25 * math.exp(-age / 1.5))); S = np.minimum(np.maximum(S, gap - d), d)
        for s, a, b in FEEL:       # drawn out of the head with a thread of milk, which leaves a dot where it stops
            if t <= a: continue
            h = min((t - a) / (b - .8 - a), 1); tip = .07 + .095 * h, .57 + .14 * h; d = capsule(x * s, y, (.07, .55), tip, .021, .019)[0]
            if h > .8: d = smin(d, np.hypot(x * s - .185, y - .745) - .05 * grow(t, a + .7 * (b - a), b + .5), .03)
            S = np.minimum(S, d); M = np.maximum(M, mask(d, .016))
        # the last thread runs down the middle and draws the tail out; a faint crease follows it and closes again
        M = M * (1 - set_) + mask(whole, .0144) * set_; S = S * (1 - set_) + whole * set_
        if PULL[0] <= t < PULL[1] + 3: k = float(1 - ss(t, PULL[1], PULL[1] + 2)); M = M * (1 - .45 * k * np.exp(-((X + .01 * np.sin(9 * Y)) / .014) ** 2) * ss(Y, ly - .02, ly + .03) * (1 - ss(Y, ly + .08, ly + .30)))
        if flow > 0 and t < PULL[0]: d = np.hypot(x - lx, y - ly) - .012 - .055 * flow; M = np.maximum(M, mask(d, .03)); S = np.minimum(S, d)
        haze = np.maximum(haze * .86, .8 * flow * np.exp(-((X - lx) ** 2 + (Y - ly) ** 2) / .11 ** 2)); out.append((M, np.clip(np.maximum(.45 * mask(S - .024, .024), .35 * haze), 0, 1)))
    # the reset: he swirls the cup, the bee is drawn out in a spiral, blends into the coffee and the coffee goes dark again
    M0, H0 = out[-1]; th = np.arctan2(Y, X)
    for t in range(SWIRL + 1, N):
        m = (t - SWIRL) / (N - SWIRL); a = th + 5.0 * m ** 1.6 * (1.25 - r); q = r * (1 + .03 * noise(X + m, Y, 3, 31)); sx, sy = q * np.cos(a), q * np.sin(a); keep = float(1 - ss(m, .30, .95)); s = (.002 + .085 * float(ss(m, .1, .9))) * px
        M = blur(sample(M0, sx, sy), s); out.append((M * keep ** 1.3, np.clip(blur(sample(H0, sx, sy), s) + .9 * M * float(ss(m, 0, .4)), 0, 1) * float(1 - ss(m, .45, 1.))))
    return [tuple(np.clip(a, 0, 1) for a in o) for o in out]

COLS = 10
def pack(n):
    """atlas, COLS pictures to a row, frame 0 at the lower left: R = milk, G = haze"""
    F = frames(n); A = np.zeros((n * -(-N // COLS), n * COLS, 4), np.float32); A[..., 3] = 1
    for t, (M, H) in enumerate(F): i, j = t % COLS, t // COLS; A[j * n:j * n + n, i * n:i * n + n, 0] = M; A[j * n:j * n + n, i * n:i * n + n, 1] = H
    return A

def shade(M, H):
    """flat preview, same colours as the coffee material"""
    n = len(M); c = ((np.arange(n) + .5) / n * 2 - 1) * EDGE; r = np.hypot(*np.meshgrid(c, c)); cof = np.array([150, 90, 46]) * (1 - .35 * ss(r, .75, 1))[..., None]; o = cof + (np.array([197, 142, 88]) - cof) * H[..., None]
    o = o + (np.array([250, 240, 220]) - o) * M[..., None]; o[r > 1] = 246; return o

def png(path, a):
    import zlib, struct
    a = np.asarray(a).clip(0, 255).astype(np.uint8); h, w = a.shape[:2]; k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    with open(path, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + k(b'IDAT', zlib.compress(raw)) + k(b'IEND', b''))

if __name__ == '__main__':
    import sys
    n = 200; F = frames(n); T = list(range(6, 62, 2)) + [62, 63, 64, 75] + list(range(86, 100, 2)) + [99]; W = np.full((-(-len(T) // 8) * (n + 6), 8 * (n + 6), 3), 246.)
    for i, t in enumerate(T):
        a = shade(*F[t]); c = ((np.arange(n) + .5) / n * 2 - 1) * EDGE; gx, gy = np.meshgrid(c, c)
        if FLOW[t] > 0: a[np.abs(np.hypot(gx - LAND[t][0], gy - LAND[t][1]) - .07) < .012] = (220, 40, 40)       # where the stream lands
        y, x = i // 8 * (n + 6), i % 8 * (n + 6); W[y:y + n, x:x + n] = a[::-1]
    png(sys.argv[1], W)
