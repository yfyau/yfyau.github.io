"""Wing options for the owner to choose from: thin flat wings on frames 0, 10 and 63. Renders stills only, saves no scene; the wings are not animated yet.

blender -b carve_ride.blend --python-exit-code 1 -P wing_options.py -- OUTDIR [--option A,B,C] [--frames 0,10,63] [--samples 128] [--size 1600]
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
D = bpy.data; sc = bpy.context.scene; RIG = D.objects['BeeRig']; nrm = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True); ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# length, greatest half width, fullness near the root (lower = fuller), roundness of the tip (higher = blunter), share of the width in front of the axis
SHAPE = {
 'A': dict(up=(2.40, .52, 1.05, 4.5, .50), lo=(1.75, .39, 1.00, 4.5, .50), veins=False, fan=(0, 0)),          # the teardrops of the reference sheet
 'B': dict(up=(2.65, .38, .62, 5.0, .36), lo=(1.85, .28, .62, 4.5, .40), veins=True, fan=(-2, 4)),             # a real bee: long fore wing with a straight front edge, small hind wing, veins
 'C': dict(up=(2.10, .60, .72, 3.2, .50), lo=(1.55, .46, .72, 3.2, .50), veins=False, fan=(5, -6)),           # short round petals, wide apart
}
# by frame and side: swept back, upper wing raised, lower wing raised; degrees against the chest
AIM = {0: dict(L=(20, 25, -5), R=(6, 25, -5)), 10: dict(L=(30, 4, -33), R=(44, 14, -26)), 63: dict(L=(36, 57, 32), R=(20, 20, -14))}
ROOT = dict(up=(.26, .90, 1.50), lo=(.26, .93, 1.33))

def wing(o):
    """a thin closed blade along +X, front edge up (+Z), a little cambered"""
    L, W, a, k, lead = o; u = np.r_[0, .5 - .5 * np.cos(np.linspace(.12, 1, 260) * np.pi)]; prof = lambda u: np.maximum(u, 1e-6) ** a * np.sqrt(np.clip(1 - u ** k, 0, 1)); top = prof(np.linspace(0, 1, 2001)).max(); w = W * prof(u) / top + .045 * np.exp(-(u / .10) ** 2); w[-1] = 0
    th = np.linspace(0, 2 * np.pi, 160, endpoint=False); v = np.cos(th); half = np.where(v > 0, 2 * lead, 2 * (1 - lead)); z = w[:, None] * v * half; x = np.repeat(u[:, None] * L, 160, 1); thick = .013 + .022 * np.exp(-(u / .16) ** 2); thick[-1] = 0
    y = thick[:, None] * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .6 + .10 * u[:, None] ** 2 * L / 2 - .10 * (z / W) ** 2 * W
    V = np.stack([x, y, z], -1).reshape(-1, 3); n = len(u); i = np.arange(n - 1)[:, None] * 160; j = np.arange(160); j2 = (j + 1) % 160; F = np.stack([i + j, i + j2, i + 160 + j2, i + 160 + j], -1).reshape(-1, 4); F = np.vstack([F])
    rim = np.concatenate([np.stack([u * L, w * 2 * lead], 1), np.stack([u * L, -w * 2 * (1 - lead)], 1)]); fine = np.concatenate([np.stack([np.interp(np.linspace(0, 1, 500), np.linspace(0, 1, n), r[:, c]) for c in (0, 1)], 1) for r in (rim[:n], rim[n:])]); q = V[:, [0, 2]]; d = np.array([np.sqrt(((fine - p) ** 2).sum(1).min()) for p in q]); return V, F, d, V[:, 0] / L, V[:, 2] / np.maximum(np.repeat(w, 160) * np.where(V[:, 2] > 0, 2 * lead, 2 * (1 - lead)), 1e-4)
def material(veins):
    m = D.materials.new('Bee wing flat'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new; o = N('ShaderNodeOutputMaterial'); at = {}
    for a in ('rim', 'shine', 'vein'): at[a] = N('ShaderNodeAttribute'); at[a].attribute_name = a
    srgb = lambda h: tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + (1.,)
    def mix(f, a, b): x = N('ShaderNodeMix'); x.data_type = 'RGBA'; K(f, x.inputs['Factor']); [K(c, x.inputs[n]) if hasattr(c, 'links') else setattr(x.inputs[n], 'default_value', c) for n, c in (('A', a), ('B', b))]; return x.outputs['Result']
    def math_(op, a, b): x = N('ShaderNodeMath'); x.operation = op; [K(c, x.inputs[i]) if hasattr(c, 'links') else setattr(x.inputs[i], 'default_value', c) for i, c in enumerate((a, b))]; return x.outputs[0]
    line = math_('MAXIMUM', at['rim'].outputs['Fac'], at['vein'].outputs['Fac']); col = mix(at['shine'].outputs['Fac'], mix(line, srgb('CFE5FA'), srgb('5E9FDC')), (1, 1, 1, 1))
    p = N('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = .22; p.inputs['Specular IOR Level'].default_value = .45; K(col, p.inputs['Base Color']); K(col, p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = .12
    t = N('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = srgb('E2F0FD'); x = N('ShaderNodeMixShader'); K(math_('ADD', .50, math_('MULTIPLY', math_('MAXIMUM', line, at['shine'].outputs['Fac']), .42)), x.inputs[0]); K(t.outputs[0], x.inputs[1]); K(p.outputs[0], x.inputs[2]); K(x.outputs[0], o.inputs[0]); return m
VEIN = [[(.03, .1), (.35, .45), (.70, .62), (.90, .55)], [(.03, 0), (.35, .05), (.65, .10), (.93, .05)], [(.05, -.1), (.35, -.35), (.60, -.55), (.80, -.62)], [(.42, .46), (.50, .06)], [(.66, .60), (.70, .10)], [(.50, .06), (.55, -.50)]]          # along the wing, across it (-1 to 1)
def make(k):
    made = {}; mat = material(k)
    for n, o in (('up', SHAPE[k]['up']), ('lo', SHAPE[k]['lo'])):
        V, F, d, u, v = wing(o); rim = 1 - ss(d, .012, .055); shine = .85 * np.exp(-(((u - .66) / .20) ** 6 + ((v - (.60 - .45 * (u - .66))) / .10) ** 4)); vein = np.zeros(len(V))
        if SHAPE[k]['veins']:
            W = o[1]; P = np.stack([u * o[0], v * W], 1); shine = shine * .5
            for l in VEIN:
                l = np.array(l) * [o[0], W]; s = np.linspace(0, 1, 60); s0 = np.linspace(0, 1, len(l)); l = np.stack([np.polyval(np.polyfit(s0, l[:, i], len(l) - 1), s) for i in (0, 1)], 1); e = np.array([np.sqrt(((l - p) ** 2).sum(1).min()) for p in P]); vein = np.maximum(vein, .75 * (1 - ss(e, .008, .026)))
        for s, sd in ((1, 'L'), (-1, 'R')):
            me = D.meshes.new('Wing %s %s' % (n, sd)); me.from_pydata((V * [1, 1, 1]).tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.append(mat)
            for a, x in (('rim', rim), ('shine', shine), ('vein', vein)): me.attributes.new(a, 'FLOAT', 'POINT').data.foreach_set('value', x.astype(np.float32))
            ob = D.objects.new(me.name, me); D.collections['Bee'].objects.link(ob); made[n, sd] = ob
    return made
def place(made, k, f):
    P = RIG.pose.bones; C = np.array(RIG.matrix_world @ P['chest'].matrix @ P['chest'].bone.matrix_local.inverted())
    for (n, sd), ob in made.items():
        s = 1 if sd == 'L' else -1; sw, up, lo = AIM[f][sd]; e = math.radians((up if n == 'up' else lo) + SHAPE[k]['fan'][0 if n == 'up' else 1]); a = math.radians(sw); x = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)]); y = np.array([-math.sin(a), math.cos(a), 0]); z = np.cross(x, y); M = np.eye(4); M[:3, :3] = np.stack([x, y, z], 1); M[:3, 3] = ROOT[n]; ob.matrix_world = Matrix(C @ np.diag([s, 1, 1, 1.]) @ M)
def depth(ob, other):
    """how deep the blade lies inside another object, away from its root"""
    dg = bpy.context.evaluated_depsgraph_get(); e = other.evaluated_get(dg); me = e.to_mesh(); M = np.array(e.matrix_world); X = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]; t = BVHTree.FromPolygons(X.tolist(), [p.vertices[:] for p in me.polygons]); e.to_mesh_clear(); r = 0.
    for v in list(ob.data.vertices)[::23]:
        if v.co.x < .35: continue
        w = ob.matrix_world @ v.co; q, n, _, g = t.find_nearest(w)
        if g <= r: continue
        inside = True
        for way in (Vector((.13, .21, .97)), Vector((-.71, .67, .2)), Vector((.4, -.9, -.17))):
            odd = 0; a = w.copy(); way.normalize()
            while (h := t.ray_cast(a, way))[0] is not None and odd < 60: odd += 1; a = h[0] + way * 1e-4
            inside &= odd % 2 == 1
        if inside: r = g
    return r
if __name__ == '__main__':
    for o in D.objects:
        if o.name.startswith(('WingUp', 'WingLo')): o.hide_render = o.hide_viewport = True
    keep = sys.argv; frames = [int(i) for i in opt('--frames', '0,10,63').split(',')]; sys.argv = ['', '--', OUT, '--samples', opt('--samples', '128'), '--size', opt('--size', '1600'), '--frames', str(frames[0]), '--name', 'warm']
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'; sc.cycles.samples = int(opt('--samples', '128')); sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .01; sc.render.use_persistent_data = True; sc.render.resolution_x = sc.render.resolution_y = int(opt('--size', '1600')); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; os.makedirs(OUT, exist_ok=True)
    for k in opt('--option', 'A,B,C').split(','):
        made = make(k)
        for f in frames:
            sc.frame_set(f); place(made, k, f); bpy.context.view_layer.update(); print('WING %s f%d: ' % (k, f) + ', '.join('%s %s in %s %.3f' % (*i, n, x) for i, ob in made.items() for n in ('Helmet', 'Head', 'Jacket', 'Trousers', 'Mitt.L', 'Mitt.R') if (x := depth(ob, D.objects[n])) > .01) + ' | lowest over the snow %.2f' % min((ob.matrix_world @ v.co).z for ob in made.values() for v in list(ob.data.vertices)[::9]), flush=True)
            sc.render.filepath = os.path.join(OUT, 'wing-%s-f%03d.png' % (k, f)); bpy.ops.render.render(write_still=True)
        for ob in made.values(): D.objects.remove(ob)
