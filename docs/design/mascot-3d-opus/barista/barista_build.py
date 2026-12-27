"""Builds barista.blend: the base bee pouring a latte. Every frame is keyed, so the file plays without scripts.

blender -b --factory-startup --python-exit-code 1 -P barista_build.py -- [--out FILE.blend] [--draft] [--scan] [--gaze viewer]
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE); sys.path[:0] = [HERE, BASE]; sys.dont_write_bytecode = True
import bee_build as bb, bee_rig, latte_art as art

ss = lambda x, a, b: bee_rig.ss(np.asarray(x, float), a, b)
DRAFT = '--draft' in sys.argv      # coarser hands and art, for quick layout work
N, MS = art.N, 50              # frames in the loop, milliseconds each
# the eyes while he watches the cup: iris shift in sheet pixels (outwards, down), iris size, and how far the upper lid follows it down
CUP_GAZE = dict(shift=(-1.5, 7.4), size=.87, lid=4)
HEAD_DOWN, HEAD_TILT = 5., 2.5      # the head while he watches the cup, degrees: extra forward pitch, and a sideways tilt that keeps the chin off the right hand
TO_VIEWER = '--gaze' in sys.argv and sys.argv[sys.argv.index('--gaze') + 1] == 'viewer'      # --gaze viewer: the same pose, but the eyes stay on the viewer
START = 66                  # the file opens on the finished cup; story time t = frame + START, counted from the moment the pitcher starts to tilt
CUP_SHARE = .45             # how much of the drawing is done by moving the cup under the stream; the pitcher does the rest
def lerp(a, b, t): return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t

# ------------------------------------------------------------------ the story, t in frames; latte_art.py says when each part of the bee is poured
def bump(u, a, b, c, d): return float(ss(u, a, b) * (1 - ss(u, c, d)))
def story(t):
    """0 tilt in, 5 the milk lands and draws the bee, 63 finished, he looks up and blinks, 85 he swirls the cup until the coffee is plain again"""
    t = t % N; at = lambda a: np.array([np.interp(t, np.arange(N + 1), c) for c in np.atleast_2d(a.T)]); g = float(np.clip((t - art.POUR) / (art.HOLD - art.POUR), 0, 1))
    land = at(art.LAND); last = bump(t, 54, 58, 62, 68)
    # how the body follows the milk, averaged over a few frames so that head and chest never jerk
    L = np.stack([np.interp(t + np.arange(-4, 5), np.arange(N + 1), c) for c in art.LAND.T]); W = np.array([1, 3, 6, 9, 10, 9, 6, 3, 1.]); W /= W.sum(); on = (t + np.arange(-4, 5) > art.POUR) & (t + np.arange(-4, 5) < art.HOLD)
    right, near, far = (float(v @ W) for v in (ss(L[0], .02, .28) * (1 - ss(L[1], .30, .42)) * on, ss(-L[1], -.10, .15), ss(L[1], .05, .60)))       # milk on the pitcher hand's far side, close to the viewer, close to the bee
    return dict(t=t, grow=g, near=near, far=far, right=right, last=last, land=land, flow=float(at(art.FLOW)[0]), pour=float(1 - ss(t, 62, 71) + ss(t, N - 5, N + 4.5)) if t > 50 else float(ss(t, -5, 4.5)),
                head_s=float(np.clip((t - 3.2) / 1.8, 0, 1)), tail_s=float(np.clip((t - 62.4) / 2.6, 0, 1)), level=float(ss(g, 0, 1) * (1 - ss(t, art.SWIRL + 2, N - 1))),
                look=1 - bump(t, 62, 69, 80, 90), swirl=bump(t, art.SWIRL - 2, art.SWIRL + 4, N - 6, N), blink=bump(t, 72.5, 74, 74.7, 76.5), w=2 * math.pi * t / N)

# ------------------------------------------------------------------ layout (world units; the bee faces -Y, his left is +X)
CUP_AT = np.array([.16, -1.41, .94]); CUP_R, CUP_H, FILL = .54, .56, .475
CUP_AZ = 38                 # direction of the cup handle from +X towards his body, degrees
PIT_AZ = -11                # direction the spout points, from +X
COUNTER_Z = .82
PAPER = 'FCEEDB', 'F9E6D1', 'F5DBBE'       # disc, paper beside it, paper in the corners
CHECK = .27                 # one repeat of the apron check, world units
BAR = np.array([1.985, .03, 1.972])         # centre of the gripped bar in the rest pose of the left hand
CUP_BAR, PIT_BAR, BAR_Z, PIT_Z = .73, .505, .30, .285        # distance of the bar from the vessel axis, height of the grip on the cup and the pitcher

# ------------------------------------------------------------------ helpers
def srgb(h): return bb.srgb(*[int(h[i:i + 2], 16) for i in (0, 2, 4)])
def mat(name, col, rough, spec=.4, **kw): m, nt, b = bb.pbsdf(name, srgb(col), rough, spec, **kw); m.name = 'Barista ' + name; return m
def obj(name, V, F, m, uv=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update(); o = bpy.data.objects.new(name, me)
    PROPS.objects.link(o); me.materials.append(m); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    if uv is not None:
        l = me.uv_layers.new(name='uv'); i = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', i); l.data.foreach_set('uv', np.asarray(uv, np.float32)[i].ravel())
    return o
def recalc(o):
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o
def revolve(prof, step=.012, nu=128, warp=None):
    """closed or open (r, z) profile turned about z"""
    c = bb.spline(np.array(prof, float), step); a = np.linspace(0, 2 * math.pi, nu, endpoint=False); nv = len(c)
    V = np.stack([np.cos(a)[:, None] * c[:, 0], np.sin(a)[:, None] * c[:, 0], np.broadcast_to(c[:, 1], (nu, nv))], -1).reshape(-1, 3)
    if warp: V = warp(V)
    return V, bb.grid_faces(nu, nv, True)
def rotm(axis, deg): return np.array(Matrix.Rotation(math.radians(deg), 3, Vector(axis)))
def m4(R, p): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p; return M
def ap(M, p): p = np.asarray(p, float); return p @ M[:3, :3].T + M[:3, 3]
def bake(o, frames):
    """absolute shape keys: one mesh state per frame, played by eval_time"""
    for i, V in enumerate(frames):
        k = o.shape_key_add(name='f%02d' % i, from_mix=False); k.data.foreach_set('co', np.asarray(V, np.float32).ravel())
    K = o.data.shape_keys; K.use_relative = False
    for k in K.key_blocks: k.interpolation = 'KEY_LINEAR'
    fr = [k.frame for k in K.key_blocks]
    for i, f in enumerate(fr): K.eval_time = f; K.keyframe_insert('eval_time', frame=i)

# ------------------------------------------------------------------ props
def handle(d, zc, attach, r=.047):
    """D handle in the x-z plane: straight bar at x = d, both ends running into the vessel wall at attach = (x top, x bottom)"""
    t, b = attach; a = np.linspace(-1, 1, 41); z = zc + .012 + .238 * np.sign(a) * np.abs(a) ** .8; k = (1 - np.abs(a) ** 3.2) ** (1 / 2.4); x = lerp(b, t, (a + 1) / 2) * (1 - k) + d * k       # rounded D
    P = bb.spline(np.stack([x, 0 * x, z], -1), .012); return bb.sweep(P, r, np.array([[0, 1., 0]] * len(P)), 20, 1.0)
def build_cup():
    R = CUP_R; H = CUP_H; wall = .035
    out = [(0, .03), (.25, .03), (.272, .0), (.315, .0), (.332, .035), (.415, .10), (.480, .20), (.517, .32), (.534, .45), (R, H - .012), (R - .008, H + .004), (R - .022, H + .004)]
    inn = [(R - .032, H - .014), (.498, .45), (.481, .32), (.443, .205), (.375, .112), (.24, .06), (0, .055)]
    V, F = revolve(out + inn); H_ = handle(CUP_BAR, BAR_Z, (.555, .44)); m = bb.MATS['cup']
    o = obj('Cup', *bb.join([(V, F), H_]), m); recalc(o)
    Vi, Fi = revolve(inn, .02); return o, BVHTree.FromPolygons([tuple(v) for v in Vi], Fi)
SPOUT = np.array([.405, 0, .665])
def pitcher_warp(V):
    a = np.arctan2(V[:, 1], V[:, 0]); r = np.hypot(V[:, 0], V[:, 1]); t = ss(V[:, 2], .36, .66); k = np.exp(-(a / .42) ** 2) * t * np.minimum(1, r / .2)
    r2 = r + .155 * k; V = V.copy(); V[:, 0] = np.cos(a * (1 - .25 * k)) * r2; V[:, 1] = np.sin(a * (1 - .25 * k)) * r2; V[:, 2] += .025 * k; return V
def build_pitcher():
    out = [(0, .0), (.25, .0), (.268, .012), (.282, .05), (.284, .15), (.272, .30), (.246, .45), (.238, .54), (.250, .632), (.246, .640), (.238, .638)]
    inn = [(.232, .62), (.222, .54), (.230, .45), (.255, .30), (.266, .15), (.260, .05), (.23, .025), (0, .025)]
    V, F = revolve(out + inn, .012, 160, pitcher_warp); H_ = handle(PIT_BAR, PIT_Z, (.275, .325)); H_ = (H_[0] * [-1, 1, 1], H_[1])
    o = obj('Pitcher', *bb.join([(V, F), H_]), bb.MATS['steel']); recalc(o)
    Vi, Fi = revolve(inn, .02, 96, pitcher_warp); return o, BVHTree.FromPolygons([tuple(v) for v in Vi], Fi)
NA, NR = 96, 40
def level_rim(bvh, M, c, z):
    """outline of the level liquid surface: rays in the plane at height z from world point c out to the inner wall"""
    I = np.linalg.inv(M); o = ap(I, [c[0], c[1], z]); a = np.linspace(0, 2 * math.pi, NA, endpoint=False); D = np.stack([np.cos(a), np.sin(a), 0 * a], -1); R = []
    for d in D @ I[:3, :3].T:
        h = bvh.ray_cast(Vector(o), Vector(d)); R.append(h[3] if h[0] is not None else np.nan)
    R = np.array(R); bad = np.isnan(R); assert not bad.all(), 'liquid outside vessel'
    return D, R, bad
def disc_faces():
    F = [((i * NR + k), (i + 1) % NA * NR + k, (i + 1) % NA * NR + k + 1, i * NR + k + 1)[::-1] for i in range(NA) for k in range(NR - 1)]      # facing up, like the centre
    return F + [tuple(i * NR for i in range(NA))]
RR = np.r_[np.linspace(.0015, 1, NR - 1), 1.0]

# ------------------------------------------------------------------ hands: the base arm, re-meshed with the fingers closed
def grip_arms():
    """The base finger weights cross each other when fully curled, so the closed hand is meshed again from the base's own arm code: same joints and radii, bent round a bar."""
    px = lambda p: (1224 + (p[0] - .51) / bb.AS, 993 - (p[1] - bb.ARM_Y) / bb.AS, 1003 - (p[2] - bb.ARM_Z) / bb.AS)
    rest = {n: [bb.A(*j) for j in v[0]] for n, v in bb.FING.items()}; F = {}; bx, bz = BAR[0], BAR[2]; rc = .118
    for n, y in (('pinky', .186), ('ring', .097), ('middle', .006), ('index', -.086)):
        J, R = rest[n], bb.FING[n][1]; s = {'pinky': .93, 'ring': 1, 'middle': 1.02, 'index': 1}[n]
        on = lambda f: (bx + rc * s * math.sin(math.radians(f)), y, bz + rc * s * math.cos(math.radians(f)))
        F[n] = ([px(p) for p in (J[0], (J[1][0] - .01, y, J[1][2] - .004), on(72), on(142))], [R[0], R[1] * .93, R[2] * .98, R[3] * 1.06])
    J, R = rest['thumb'], bb.FING['thumb'][1]; F['thumb'] = ([px(p) for p in (J[0], (1.825, -.170, 1.995), (1.905, -.205, 1.885), (2.005, -.175, 1.838))], R)
    keep, mesh = dict(bb.FING), bb.sdf_mesh; bb.FING.update(F); bb.sdf_mesh = lambda fn, lo, hi, vox: mesh(fn, (.40, -.32, 1.72), (2.20, .32, 2.30), vox * (1.8 if DRAFT else 1))
    for sd in 'LR': o = bpy.data.objects['Arm.' + sd]; me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    try: arms = bb.build_arms()
    finally: bb.FING.update(keep); bb.sdf_mesh = mesh
    for o in arms:
        sd = o.name[-1]; o.name = 'Arm.' + sd; [c.objects.unlink(o) for c in list(o.users_collection)]; BEE.objects.link(o); V = bee_rig.co(o); x = np.abs(V[:, 0])
        # elbow and wrist weights as in bee_rig; everything past the wrist follows the hand bone
        el, wr = ss(x, bb.EL[0] - .27, bb.EL[0] + .27), ss(x, bb.WR[0] - .13, bb.WR[0] + .10)
        bind(o, {'upperarm.' + sd: 1 - el, 'forearm.' + sd: el * (1 - wr), 'hand.' + sd: el * wr})
def bind(o, W):
    for b, w in W.items():
        g = o.vertex_groups.new(name=b); w = np.round(w, 3)
        for v in np.unique(w[w > .001]): g.add(np.where(w == v)[0].tolist(), float(v), 'REPLACE')
    o.parent = RIG; md = o.modifiers.new('BeeRig', 'ARMATURE'); md.object = RIG; md.use_deform_preserve_volume = True
    with bpy.context.temp_override(object=o): bpy.ops.object.modifier_move_to_index(modifier='BeeRig', index=0)

def look_keys():
    """shape key 'cup': the iris moves down as one round disc, white shows above it and the upper lid follows a little. The base shape looks at the viewer"""
    h = bb.build_head(); me = h.data; bpy.data.objects.remove(h); bpy.data.meshes.remove(me); E0, E1 = bb.build_eye()[0], bb.build_eye(**CUP_GAZE)[0]
    for sd, s in (('L', 1), ('R', -1)):
        for p in E0:
            o = bpy.data.objects[f'Eye.{p}.{sd}']; assert np.abs(bee_rig.co(o) - E0[p][0] * [s, 1, 1]).max() < 1e-4, 'the eye changed in the base'
            k = o.shape_key_add(name='cup', from_mix=False); k.data.foreach_set('co', (E1[p][0] * [s, 1, 1]).astype(np.float32).ravel())

# ------------------------------------------------------------------ apron: an offset patch of the body surface, with the body's own weights
def build_apron():
    B = bee_rig.co(bpy.data.objects['Body']); B = B[np.argsort(B[:, 2])]; r = np.hypot(B[:, 0], (B[:, 1] - bb.BY) / bb.BR); zs, i = np.unique(B[:, 2].round(4), return_index=True); rad = lambda z: np.interp(z, zs, r[i])
    def surf(z, a, off):
        q = np.where(z < 1.45, np.maximum(rad(z), rad(1.45)) + (1.45 - z) * .05, rad(z)) + off; return np.stack([q * np.sin(a), bb.BY - bb.BR * q * np.cos(a), z], -1)
    zz = np.linspace(2.0, .70, 70); wide = np.interp(zz, [.70, 1.40, 1.50, 1.62, 1.80, 2.0], [1.12, 1.12, 1.06, .80, .60, .56]); wide = np.convolve(np.pad(wide, 4, 'edge'), np.ones(9) / 9, 'valid')
    nu = 61; s = np.linspace(-1, 1, nu); A = wide[None] * s[:, None]; Z = np.broadcast_to(zz, A.shape); parts = []
    for off in (.040, .012): parts.append(surf(Z, A, off).reshape(-1, 3))
    nv = len(zz); f = bb.grid_faces(nu, nv); V = np.vstack(parts); o2 = nu * nv; F = f + [tuple(o2 + k for k in q[::-1]) for q in f]
    ring = [i * nv for i in range(nu)] + [(nu - 1) * nv + k for k in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [k for k in range(nv - 2, 0, -1)]
    F += [(a, b, o2 + b, o2 + a) for a, b in zip(ring, ring[1:] + ring[:1])]
    hem = surf(Z, A, .028).reshape(-1, 3)[ring]; hem = np.vstack([hem, hem[:1]]); P = [(V, F), bb.sweep(hem, .021, None, 10)]
    # straps to the collar
    for sg in (-1, 1):
        t = np.linspace(0, 1, 20); z = lerp(1.95, 2.20, t); a = sg * lerp(.43, .62, t); p = surf(z, a, .032); n = bb.nrm(p - [0, bb.BY, 1.7]); P.append(bb.sweep(p, .062, n, 14, .30))
    V, F = bb.join(P); uv = np.stack([np.arctan2(V[:, 0], (bb.BY - V[:, 1]) / bb.BR), V[:, 2]], -1)       # one cloth: bib, hem and straps share the check
    o = recalc(obj('Apron', V, F, bb.MATS['plaid'], uv)); n, fs = bb.cubesphere(8); B2 = []
    for sg in (-1, 1): c = surf(np.array(1.955), np.array(sg * .435), .062); B2.append((c + n * [.062, .034, .062], fs))
    b = obj('Apron buttons', *bb.join(B2), bb.MATS['cup'])
    for q in (o, b):
        PROPS.objects.unlink(q); BEE.objects.link(q); t = ss(bee_rig.co(q)[:, 2], .95, 1.75); bind(q, {'hips': 1 - t, 'chest': t})

# ------------------------------------------------------------------ counter and saucer
def rbox(name, lo, hi, r, m):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name; lo, hi = np.array(lo), np.array(hi); o.scale = hi - lo; o.location = (lo + hi) / 2; bpy.ops.object.transform_apply(location=True, scale=True)
    b = o.modifiers.new('Bevel', 'BEVEL'); b.width = r; b.segments = 6; o.data.materials.append(m); bpy.ops.object.shade_smooth(); [c.objects.unlink(o) for c in list(o.users_collection)]; PROPS.objects.link(o); return o
def build_counter():
    q = [(0, .0), (.25, .0), (.27, .018), (.40, .055), (.475, .088), (.482, .098), (.47, .104), (.39, .076), (.27, .046), (.24, .040), (0, .040)]; V, F = revolve(q, .01); recalc(obj('Saucer', V + [1.13, -1.72, COUNTER_Z], F, bb.MATS['cup']))
    for name, r, z, h, m in (('Biscuit', .275, .915, .085, 'biscuit'), ('Honey', .175, .957, .034, 'honey')):       # a honeycomb biscuit
        a = np.radians(np.arange(6) * 60 + 12); V = [(r * math.cos(t), r * math.sin(t), k * h / 2) for k in (-1, 1) for t in a]; o = obj(name, V, [tuple(range(6))[::-1], tuple(range(6, 12))] + [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)], bb.MATS[m]); o.location = (1.13, -1.72, z)
        b = o.modifiers.new('Bevel', 'BEVEL'); b.width = h * .42; b.segments = 6
    m = bpy.data.materials.new('Barista paper'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, o_ = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs[0])
    tc, sp, rp = (nt.nodes.new('ShaderNode' + n) for n in ('TexCoord', 'VectorMath', 'ValToRGB')); sp.operation = 'DISTANCE'; sp.inputs[1].default_value = (.5, .575, 0); nt.links.new(tc.outputs['Window'], sp.inputs[0]); nt.links.new(sp.outputs['Value'], rp.inputs[0]); nt.links.new(rp.outputs[0], e.inputs[0])
    q = rp.color_ramp.elements; q[0].position, q[0].color = .365, srgb(PAPER[0]); q[1].position, q[1].color = .385, srgb(PAPER[1]); q.new(.80).color = srgb(PAPER[2])      # a faint pale disc behind the head
    o = obj('Backdrop', [(-20, 9, -12), (20, 9, -12), (20, 9, 16), (-20, 9, 16)], [(0, 1, 2, 3)], m)      # flat paper, seen by the camera only
    for a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(o, a, False)
    rbox('Counter', (-5, -3.2, COUNTER_Z - .22), (5, -.98, COUNTER_Z), .05, bb.MATS['wood']); rbox('Counter front', (-5, -3.05, -1), (5, -1.05, COUNTER_Z - .22), .01, bb.MATS['panel'])

def materials():
    bb.MATS.update({n: bpy.data.materials['Bee ' + n] for n in ('black', 'yellow', 'ink')})
    mat('cup', 'F4EFE6', .32, .45); mat('milk', 'FBF3E2', .35, .4, Subsurface_Weight=.2, Subsurface_Scale=.05); mat('steel', 'C9CCCB', .30, .5, Metallic=1.0); mat('panel', '2F4A40', .7, .3)
    m = mat('wood', 'D9A86C', .55, .35); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N_ = nt.nodes.new; K = nt.links.new      # soft long grain
    tc, mp, no, rp = N_('ShaderNodeTexCoord'), N_('ShaderNodeMapping'), N_('ShaderNodeTexNoise'), N_('ShaderNodeValToRGB'); mp.inputs['Scale'].default_value = (.35, 7, 7); no.inputs['Scale'].default_value = 1.6; no.inputs['Detail'].default_value = 3
    K(tc.outputs['Object'], mp.inputs[0]); K(mp.outputs[0], no.inputs['Vector']); K(no.outputs[0], rp.inputs[0]); e = rp.color_ramp.elements; e[0].position, e[1].position = .30, .72; e[0].color, e[1].color = srgb('CF9A5E'), srgb('E2B57C'); K(rp.outputs[0], b.inputs['Base Color'])
    plaid(); biscuit(); return coffee_material()

def nodes(nt):
    """small helpers for shader maths: M(op, a, b, c) and mix(factor, colour, colour)"""
    def put(s, v): nt.links.new(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v)
    def M(op, *a):
        q = nt.nodes.new('ShaderNodeMath'); q.operation = op; [put(q.inputs[i], v) for i, v in enumerate(a)]; return q.outputs[0]
    def mix(f, a, b): q = nt.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'; put(q.inputs['Factor'], f); put(q.inputs['A'], a); put(q.inputs['B'], b); return q.outputs['Result']
    return M, mix
def plaid():
    """red and black buffalo check: black where two dark bands cross, deep red where there is one"""
    m = mat('plaid', 'C4262B', .85, .2); nt = m.node_tree; M, mix = nodes(nt); uv, sp = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0], sp.inputs[0])
    a, b = (M('LESS_THAN', M('FRACT', M('ADD', M('DIVIDE', sp.outputs[i], CHECK), o)), .5) for i, o in ((0, 10.25), (1, .1)))
    one = mix(M('MAXIMUM', a, b), srgb('CF2A2E'), srgb('701A1D')); nt.links.new(mix(M('MULTIPLY', a, b), one, srgb('1E1919')), nt.nodes['Principled BSDF'].inputs['Base Color'])
def biscuit():
    """baked: pale in the middle, browner to the rim, mottled and slightly rough; honey on top"""
    mat('honey', 'F3A91C', .22); m = mat('biscuit', 'E3AE62', .8, .2); nt = m.node_tree; M, mix = nodes(nt); K = nt.links.new; N_ = nt.nodes.new; b = nt.nodes['Principled BSDF']
    tc, ln, n1, n2 = N_('ShaderNodeTexCoord'), N_('ShaderNodeVectorMath'), N_('ShaderNodeTexNoise'), N_('ShaderNodeTexNoise'); ln.operation = 'LENGTH'; K(tc.outputs['Object'], ln.inputs[0])
    for n, s_, d in ((n1, 14, 3), (n2, 55, 2)): n.inputs['Scale'].default_value = s_; n.inputs['Detail'].default_value = d; K(tc.outputs['Object'], n.inputs['Vector'])
    f = N_('ShaderNodeMapRange'); f.interpolation_type = 'SMOOTHSTEP'; f.inputs['From Min'].default_value, f.inputs['From Max'].default_value = .19, .30; K(M('ADD', ln.outputs['Value'], M('MULTIPLY', M('SUBTRACT', n1.outputs[0], .5), .16)), f.inputs['Value'])
    base = mix(f.outputs[0], srgb('E2A85A'), srgb('A8622A')); dark = M('MULTIPLY', M('GREATER_THAN', n2.outputs[0], .60), .35); K(mix(dark, base, srgb('8A4B1F')), b.inputs['Base Color'])
    bu = N_('ShaderNodeBump'); bu.inputs['Strength'].default_value = .7; bu.inputs['Distance'].default_value = .02; K(M('ADD', n2.outputs[0], n1.outputs[0]), bu.inputs['Height']); K(bu.outputs[0], b.inputs['Normal'])
def cup_band(o):
    """one sage band on the outside of the cup, by height and distance from the cup axis"""
    m = mat('cup band', 'F8F2E8', .32, .45); o.data.materials[0] = m; nt = m.node_tree; M, mix = nodes(nt); tc, sp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0]); x, y, z = sp.outputs
    r = M('SQRT', M('ADD', M('MULTIPLY', x, x), M('MULTIPLY', y, y))); f = M('MULTIPLY', M('MULTIPLY', M('LESS_THAN', r, .56), M('GREATER_THAN', r, .505)), M('COMPARE', z, .375, .045)); nt.links.new(mix(f, srgb('F8F2E8'), srgb('8FAE97')), nt.nodes['Principled BSDF'].inputs['Base Color'])

def coffee_material():
    A = art.pack(256 if DRAFT else 640); im = bpy.data.images.new('bee latte art', A.shape[1], A.shape[0], alpha=False, float_buffer=False, is_data=True); im.pixels.foreach_set(A.ravel()); im.update(); im.pack()
    m = bpy.data.materials.new('Barista coffee'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .34; b.inputs['Specular IOR Level'].default_value = .35; K = nt.links.new; bb.MATS['coffee'] = m
    val = {}
    def V(name, x=0.):
        q = nt.nodes.new('ShaderNodeValue'); q.name = q.label = name; q.outputs[0].default_value = x; val[name] = q.outputs[0]; return q.outputs[0]
    def put(s, x):
        if hasattr(x, 'links'): K(x, s)
        else: s.default_value = x
    def M(op, a, b_=0., c=0.):
        q = nt.nodes.new('ShaderNodeMath'); q.operation = op; put(q.inputs[0], a); put(q.inputs[1], b_)
        if op in ('MULTIPLY_ADD',): put(q.inputs[2], c)
        return q.outputs[0]
    def S(x, a, b_):
        q = nt.nodes.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; put(q.inputs['Value'], x); put(q.inputs['From Min'], a); put(q.inputs['From Max'], b_); return q.outputs[0]
    def mix(f, a, b_):
        q = nt.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'; put(q.inputs['Factor'], f); put(q.inputs['A'], a); put(q.inputs['B'], b_); return q.outputs['Result']
    uv = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); K(uv.outputs[0], sp.inputs[0]); X, Y = M('MULTIPLY_ADD', sp.outputs[0], 2, -1), M('MULTIPLY_ADD', sp.outputs[1], 2, -1)
    r = M('SQRT', M('ADD', M('MULTIPLY', X, X), M('MULTIPLY', Y, Y)))
    # one picture per frame: the two keyed values choose it
    rows = A.shape[0] * art.COLS // A.shape[1]; cb = nt.nodes.new('ShaderNodeCombineXYZ')
    for i, (c, k, name) in enumerate(((X, art.COLS, 'column'), (Y, rows, 'row'))): K(M('DIVIDE', M('ADD', V(name), M('MULTIPLY_ADD', c, .5 / art.EDGE, .5)), k), cb.inputs[i])
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.interpolation = 'Cubic'; tx.extension = 'EXTEND'; K(cb.outputs[0], tx.inputs[0]); sc = nt.nodes.new('ShaderNodeSeparateColor'); K(tx.outputs[0], sc.inputs[0]); mask, haze = sc.outputs[0], sc.outputs[1]
    no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 38; no.inputs['Detail'].default_value = 4; K(uv.outputs[0], no.inputs['Vector'])
    crema = mix(S(no.outputs[0], .42, .70), srgb('8E5529'), srgb('A3683A')); crema = mix(S(r, .74, 1.), crema, srgb('5E3418'))
    # tan where milk and crema meet or mix
    crema = mix(haze, crema, srgb('C58E58')); K(mix(mask, crema, srgb('FBF1DE')), b.inputs['Base Color'])
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .25; bu.inputs['Distance'].default_value = .012; K(mask, bu.inputs['Height']); K(bu.outputs[0], b.inputs['Normal']); return val

# ------------------------------------------------------------------ posing
def frame_of(up, out):
    """hand axes for a bar: rest -Y along the bar (thumb up), rest +Z away from the vessel"""
    y = -bb.nrm(np.asarray(up, float)); z = np.asarray(out, float); z = bb.nrm(z - y * (z @ y)); return np.stack([np.cross(y, z), y, z], 1)
def place_hand(sd, M, swing, out):
    """rigid transform rest -> world for a hand holding the bar of vessel matrix M; swing turns the hand round the bar"""
    s = 1 if sd == 'L' else -1; d, z = out; up = M[:3, 2]; o = M[:3, 0] * np.sign(d); o = rotm(up, swing) @ o; R = frame_of(up, o); return R, ap(M, [d, 0, z]) - R @ (BAR * [s, 1, 1])
def swing(a, b): return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
def twist_angle(R, ax):
    q = Matrix(R).to_quaternion(); return 2 * math.atan2(Vector(q[1:]).dot(Vector(ax)), q[0])
def set_world(b, R, head):
    """pose bone b so that its rest shape is turned by R with its head at `head`"""
    L = b.bone.matrix_local; M = Matrix(R).to_4x4() @ L.to_3x3().to_4x4(); M.translation = Vector(head); b.matrix = M; bpy.context.view_layer.update()
def arm_ik(sd, R, t, pole):
    s = 1 if sd == 'L' else -1; P = RIG.pose.bones; sh = np.array(P['upperarm.' + sd].head); m = np.array([s, 1, 1]); SH, EL, WR = bb.SH * m, bb.EL * m, bb.WR * m; l1, l2 = np.linalg.norm(EL - SH), np.linalg.norm(WR - EL)
    wr = R @ WR + t; d = wr - sh; D = np.linalg.norm(d); reach = D / (l1 + l2); D2 = min(D, .999 * (l1 + l2)); u = d / D; pole = np.asarray(pole, float) * m; p = bb.nrm(pole - u * (pole @ u))
    c = (l1 * l1 + D2 * D2 - l2 * l2) / (2 * l1 * D2); el = sh + l1 * (u * c + p * math.sqrt(max(0, 1 - c * c))); C = np.array((P['chest'].matrix @ P['chest'].bone.matrix_local.inverted()).to_3x3())
    a1, a2 = bb.nrm(C @ (EL - SH)), bb.nrm(WR - EL); R1 = swing(a1, bb.nrm(el - sh)) @ C; R2 = swing(bb.nrm(R1 @ a2), bb.nrm(wr - el)) @ R1; ax = bb.nrm(wr - el)
    tw = twist_angle(R @ R2.T, ax); tw = (tw + math.pi) % (2 * math.pi) - math.pi; R1t = rotm(bb.nrm(el - sh), math.degrees(tw) * .30) @ R1; R2t = rotm(ax, math.degrees(tw) * .68) @ R2
    set_world(P['upperarm.' + sd], R1t, sh); set_world(P['forearm.' + sd], R2t, el); set_world(P['hand.' + sd], R, wr)
    bend = math.degrees(math.acos(np.clip(bb.nrm(el - sh) @ ax, -1, 1))); q = Matrix(R @ R2t.T).to_quaternion(); return dict(reach=reach, err=float(np.linalg.norm(np.array(P['hand.' + sd].head) - wr)), twist=math.degrees(tw), elbow=bend, wrist=math.degrees(q.angle), el=el)
def pose_body(q):
    P = RIG.pose.bones; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); T = bee_rig.turn; w = q['w']; pour = q['pour']
    for b in P: b.matrix_basis.identity()
    bpy.context.view_layer.update()
    T('hips', X, 4.5); T('chest', X, 3.5 + .6 * math.sin(w)); T('chest', Y, -.5 * pour + .5 * math.sin(w)); near = pour * (3.4 * q['near'] - 4 * q['far']); T('chest', Z, -1.5 * pour + near)       # the right shoulder comes forward when the milk lands on the near side, the left one when it lands far
    T('head', X, -9.8 + (HEAD_DOWN - 2 * pour) * q['look']); lean = q['right'] + q['last']; T('head', X, -2 * lean); T('head', Y, 2 * lean + .4 + HEAD_TILT * q['look'] + 1.0 * pour + .6 * math.sin(w - .6)); T('head', Z, -3 - near + 1.0 * math.sin(w + .5))
    for sd, s in (('L', 1), ('R', -1)):
        T('antenna1.' + sd, X, 1.5 * math.sin(w - 1.2)); T('antenna2.' + sd, X, 3 * math.sin(w - 1.8)); T('antenna2.' + sd, Y, 2.5 * math.sin(2 * w - 1 + s * .5))
        T('WingUp.' + sd, Z, s * 3); T('WingUp.' + sd, Y, s * (15 + 3 * pour + 6 * lean + 5 * (1 - q['look']) + 2.0 * math.sin(3 * w + .4 * s))); T('WingLo.' + sd, Y, s * (5 + 1.6 * math.sin(3 * w - .7)))
        for n in ('WingUp.', 'WingLo.'): M = P[n + sd].matrix.copy(); M.translation += Vector((-s * .02, -.035, -.04)); P[n + sd].matrix = M      # seat the wing roots in the back; the base leaves a small gap
SWING = {'L': -42, 'R': 3}     # how far each hand is turned round its handle, degrees
POLE = {'L': (1.2, .15, -.35), 'R': (1.2, .15, -.35)}
def scan():
    """--scan: worst reach, wrist bend and twist for each hand turn, to choose SWING and PIT_AZ"""
    global PIT_AZ
    Q = [story(t) for t in (0, 12, 25, 38, 62, 75)]
    for sd, az in [('L', PIT_AZ)] + [('R', z) for z in (-5, -11, -16)]:
        PIT_AZ = az
        for pole in ((1.2, .15, -.35), (1., 0, .1), (1., .4, .3), (1., .2, -.7)):
            rows = []
            for a in range(-75, 31, 15):
                r = []
                for q in Q: pose_body(q); C, Pm = vessels(q)[:2]; r.append(arm_ik(sd, *place_hand(sd, C if sd == 'L' else Pm, a, (CUP_BAR, BAR_Z) if sd == 'L' else (-PIT_BAR, PIT_Z)), pole))
                rows.append((max(x['wrist'] for x in r) + max(0, max(x['reach'] for x in r) - .97) * 400 + max(0, max(x['elbow'] for x in r) - 100), a, {k: (round(float(min(x[k] for x in r)), 2), round(float(max(x[k] for x in r)), 2)) for k in ('reach', 'twist', 'elbow', 'wrist')}, [float(v) for v in r[2]['el'].round(2)]))
            for r in sorted(rows, key=lambda r: r[0])[:2]: print('SCAN', sd, az, pole, *r[1:])
def hands(q, C, Pm):
    return arm_ik('L', *place_hand('L', C, SWING['L'], (CUP_BAR, BAR_Z)), POLE['L']), arm_ik('R', *place_hand('R', Pm, SWING['R'], (-PIT_BAR, PIT_Z)), POLE['R'])
def reach_check():
    """both arms over the whole loop, before any modelling: an arm that is too short must fail here, not float in the render"""
    log = []
    for f in range(0, N, 3): q = story(f + START); pose_body(q); log.append(hands(q, *vessels(q)[:2]))
    for i, sd in enumerate('LR'):
        v = [l[i] for l in log]; print('ARM.%s' % sd, {k: (round(float(min(x[k] for x in v)), 2), round(float(max(x[k] for x in v)), 2)) for k in ('reach', 'err', 'twist', 'elbow', 'wrist')}, 'furthest at frame', 3 * int(np.argmax([x['reach'] for x in v])), 'shortest', 3 * int(np.argmin([x['reach'] for x in v])))
    assert max(x['err'] for l in log for x in l) < 1e-3, 'a hand cannot reach its handle'
def vessels(q):
    """cup and pitcher matrices, plus the landing point and spout tip"""
    w = q['w']; pour = q['pour']; tilt = 7 * pour * (1 - .7 * float(ss(q['grow'], .3, 1))); sw = q['swirl']; ph = 2 * math.pi * 1.5 * (q['t'] - art.SWIRL + 2) / 17; l = q['land'] * .49
    Rc = rotm((0, 1, 0), -tilt + 2.6 * sw * math.sin(ph)) @ rotm((1, 0, 0), 2.6 * sw * math.cos(ph)) @ rotm((0, 0, 1), CUP_AZ); back = .5 * (l[1] + math.hypot(l[1], .04)); off = -CUP_SHARE * pour * np.array([1.3 * l[0], .8 * back]) - [0, .05 * q['right']]       # never back into the apron
    C = m4(Rc, CUP_AT + [.035 * sw * math.cos(ph) + off[0], (.012 * math.sin(ph) - .022) * sw + off[1], (.012 * math.sin(w)) * (1 - pour) - .035 * pour]); surf = ap(C, [0, 0, FILL]) + [0, 0, .022 * q['level']]; land = surf + [*l, 0]
    # low over the surface while a piece fills, a little higher on the way to the next one and for the last thread; the rim is in the way when he draws on the far side
    low = float(ss(q['flow'], .1, .8)); far = q['far']; h = .17 + .05 * (1 - low) ; x, y = q['land']
    h += .055 + .095 * float(ss(x, .02, .28) * (1 + .12 * ss(-y, 0, .15))) + .080 * q['last'] + .055 * float(ss(y, .3, .45) * ss(x, -.12, -.03))
    az = PIT_AZ + 9 * pour * far; d = rotm((0, 0, 1), az) @ np.array([1., 0, 0]); th = 30 + pour * (28 - 4 * q['grow'] - 4 * far - 3 * q['right'] - 8 * q['last']); R = rotm((0, 0, 1), az) @ rotm((0, 1, 0), th)
    rest = 1 - pour; tip = lerp(surf + [0, .03, 0], land, pour) + [0, 0, h] - d * .06 - d * .27 * rest + [0, 0, .35 * rest]; return C, m4(R, tip - R @ SPOUT), surf, land, tip

def main():
    global PROPS, BEE, RIG
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'barista.blend'); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(os.path.join(BASE, 'bee-base.blend')) as (a, b): b.collections = ['Bee', 'Studio']; b.worlds = ['Studio']
    sc = bpy.context.scene; BEE, st = bpy.data.collections['Bee'], bpy.data.collections['Studio']; sc.collection.children.link(BEE); sc.collection.children.link(st); sc.world = bpy.data.worlds['Studio']
    RIG = bpy.data.objects['BeeRig']; PROPS = bpy.data.collections.new('Barista'); sc.collection.children.link(PROPS); bpy.data.objects.remove(bpy.data.objects['Floor (shadow catcher)'])
    skins = [(o, m) for o in BEE.objects if o.type == 'MESH' for m in o.modifiers]
    for o, m in skins: m.show_viewport = False       # do not re-deform 280k vertices for every bone that is set
    if '--scan' in argv: return scan()
    reach_check()
    for o, m in skins: m.show_viewport = True
    val = materials(); grip_arms(); look_keys(); lights(); build_apron(); build_counter(); cup, cup_in = build_cup(); cup_band(cup); pit, pit_in = build_pitcher(); cof_f, milk_f, str_f = [], [], []
    keyed = [b for b in RIG.pose.bones if b.name.split('.')[0].rstrip('12') in ('hips', 'chest', 'head', 'antenna', 'upperarm', 'forearm', 'hand', 'WingUp', 'WingLo')]
    prev = {}; warn = 0; print('models %.1fs' % (time.time() - t0)); skins = [(o, m) for o in BEE.objects if o.type == 'MESH' for m in o.modifiers if m.show_viewport]
    for o, m in skins: m.show_viewport = False       # do not re-deform 280k vertices for every bone that is set
    for f in range(N + 1):       # frame N repeats frame 0, so the timeline also closes inside Blender
        q = story(f + START); pose_body(q); C, Pm, surf, land, tip = vessels(q)
        for o, M in ((cup, C), (pit, Pm)):
            l, r, _ = Matrix(M).decompose(); o.rotation_mode = 'QUATERNION'; r = r if o.name not in prev or r.dot(prev[o.name]) > 0 else -r; prev[o.name] = r; o.location, o.rotation_quaternion = l, r; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        assert max(x['err'] for x in hands(q, C, Pm)) < 1e-3, 'a hand left its handle'
        for b in keyed:
            r = b.rotation_quaternion.copy(); r = r if b.name not in prev or r.dot(prev[b.name]) > 0 else -r; prev[b.name] = r; b.rotation_quaternion = r; b.keyframe_insert('rotation_quaternion', frame=f); b.keyframe_insert('location', frame=f)
        # liquids: always level, whatever the vessel does
        D, R, bad = level_rim(cup_in, C, surf, surf[2]); R = R + .012; ring = 1 - ss(np.abs(RR - 1), 0, .05)
        P = surf + D[:, None] * (R[:, None] * RR)[..., None]; dl = np.linalg.norm(P[..., :2] - land[:2], axis=-1); P[..., 2] += .006 * ring
        on = q['head_s'] >= 1 and q['tail_s'] < 1; P[..., 2] += (.007 * q['flow'] * np.cos(dl * 70 - f * 1.9) * np.exp(-dl / .09)) * (1 if on else 0); cof_f.append(P.reshape(-1, 3))
        z = tip[2] - .055 + .043 * float(ss(q['pour'], .3, .9)) - .022 * float(ss(.62 - Pm[2, 2], 0, .08)); c = ap(Pm, [.10, 0, (z - Pm[2, 3] - .10 * Pm[2, 0]) / Pm[2, 2]]); D, R, bad = level_rim(pit_in, Pm, c, z); warn += bad.sum(); R = np.where(bad, .2, R) + .004
        milk_f.append((np.array([c[0], c[1], z]) + D[:, None] * (R[:, None] * RR)[..., None]).reshape(-1, 3))
        # stream: a falling thread from the lip to the surface; its front falls first, its tail last
        s0, s1 = q['tail_s'], q['head_s']; k = np.linspace(0, 1, 28); live = s1 > 0 and s0 < 1; s = s0 + (s1 - s0) * k if live else 0 * k; d = Pm[:3, 0] * [1, 1, 0]; d = bb.nrm(d)
        a0 = tip - d * .035 + [0, 0, .004]; e0 = land - [0, 0, .02]; h = a0 + (e0 - a0) * s[:, None]; h[:, 2] = a0[2] + (e0[2] - a0[2]) * (.12 * s + .88 * s * s)
        thick = .32 + .68 * float(ss(q['flow'], 0, .9)); rad = thick * (.030 - .010 * ss(s, 0, .5) + .016 * ss(s, .9, 1)) * (np.sqrt(np.clip(1 - (2 * k - 1) ** 8, 0.0, 1)) + .001) if live else 0 * k + 1e-4
        if not live: h = np.repeat((Pm[:3, 3] + Pm[:3, 2] * .1)[None], 28, 0) + np.linspace(0, 1e-3, 28)[:, None]
        a = np.linspace(0, 2 * math.pi, 16, endpoint=False); side = np.cross(d, [0, 0, 1]); str_f.append((h[:, None] + rad[:, None, None] * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * d)[None]).reshape(-1, 3))
        t = round(q['t']) % N; [(setattr(val[n_], 'default_value', x), val[n_].keyframe_insert('default_value', frame=f)) for n_, x in (('column', t % art.COLS), ('row', t // art.COLS))]       # which picture of the atlas
        bl = q['blink']; g = 0. if TO_VIEWER else q['look']      # one slow blink when the cup is done
        for o in bpy.data.objects:
            if o.name.startswith('Eye.') and o.data.shape_keys:
                K_ = o.data.shape_keys.key_blocks       # the weights add up to 1, so a closing eye goes from its gaze straight to the closed shape; the base shape is the gaze at the viewer
                for n, v in (('blink', bl), ('cup', (1 - bl) * g)):
                    if n in K_: K_[n].value = v; K_[n].keyframe_insert('value', frame=f)
    for o, m in skins: m.show_viewport = True
    a = np.linspace(0, 2 * math.pi, NA, endpoint=False); uv = np.stack([.5 + .5 * np.cos(a)[:, None] * RR, .5 + .5 * np.sin(a)[:, None] * RR], -1).reshape(-1, 2)
    for nm, fr, m in (('Coffee', cof_f, 'coffee'), ('Milk in pitcher', milk_f, 'milk')): o = obj(nm, fr[0], disc_faces(), bb.MATS[m], uv); bake(o, fr)
    o = obj('Milk stream', str_f[0], [(i * 16 + j, i * 16 + (j + 1) % 16, (i + 1) * 16 + (j + 1) % 16, (i + 1) * 16 + j) for i in range(27) for j in range(16)] + [tuple(range(16))[::-1], tuple(27 * 16 + j for j in range(16))], bb.MATS['milk']); bake(o, str_f)
    print('open rays in pitcher', warn)
    for l in bb.MATS['coffee'].node_tree.animation_data.action.layers:
        for c in (c for st_ in l.strips for b_ in st_.channelbags for c in b_.fcurves):
            for k in c.keyframe_points: k.interpolation = 'CONSTANT'       # pictures jump, they do not slide
    camera(sc); sc.frame_start, sc.frame_end = 0, N - 1; sc.render.fps = round(1000 / MS); sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('built %.1fs -> %s' % (time.time() - t0, out))

def lights():
    """softer and warmer than the base studio, with more light from behind"""
    for n, e, size, c in (('Key', 590, 6.5, (1, .965, .91)), ('Fill', 250, 8, (1, .97, .95)), ('Rim', 320, 5, (1, .95, .88))): l = bpy.data.objects[n].data; l.energy, l.size, l.color = e, size, c
def aim(o, loc, at): o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
def camera(sc):
    """'Camera' is the hero and loop view; 'Camera top' looks straight down into the cup; barista_render.py --top hides the head from it"""
    c = sc.camera = bpy.data.objects['Camera']; c.data.shift_x = c.data.shift_y = 0; c.data.lens = 48.5; aim(c, (.06, -7.9, 5.1), (.06, -.55, 2.83))
    t = bpy.data.objects.new('Camera top', bpy.data.cameras.new('Camera top')); PROPS.objects.link(t); t.data.lens = 50; t.data.clip_start = .01; aim(t, CUP_AT + [0, -.001, 2.4], CUP_AT + [0, 0, .5])
    sc.render.resolution_x = sc.render.resolution_y = 960; sc.render.engine = 'CYCLES'; sc.cycles.seed = 7; sc.cycles.use_denoising = True; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'

if __name__ == '__main__': main()
