"""Preview of an art-direction pass on the barista scene, next to the current one. Reads barista.blend, never saves it. See README.md.

python -B polish.py [--eye B] [--drop blush,mouth,...] [--samples 200] [--size 1400] [--out polish.png] [--one]
"""
import sys, os, math, subprocess, tempfile, shutil
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eye_options as eo
from eye_options import opt

FRAME = 64       # same frame as barista/still.png
GAZE = (0, 1.2)    # the iris moves down to look at the cup, sheet pixels
CHANGES = ('eyes', 'blush', 'mouth', 'nose', 'brows', 'glasses', 'skin', 'light', 'backdrop', 'cup', 'biscuit', 'apron')       # each can be left out with --drop

def polish(bpy, bb, sc, old, on):
    import numpy as np
    O, M = bpy.data.objects, bpy.data.materials; srgb = lambda h: bb.srgb(*[int(h[i:i + 2], 16) for i in (0, 2, 4)])
    def hide(*names):
        for o in O:
            if o.name.startswith(names): o.hide_render = True
    def coat(name, col, rough, **kw): return bb.pbsdf(name, srgb(col), rough, .4, **kw)
    def tube(name, P, rad, flat, off=.002):
        q = bb.spline(np.array(P, float), 1.); p = bb.face_pt(q[:, 0], q[:, 1], off); V, F = bb.sweep(p, rad(np.linspace(0, 1, len(q))), bb.skull_nrm(bb.skull_dir(p)), 20, flat); eo.attach(bpy, bb.make_obj(name, V, F, 'ink'))
    if 'eyes' in on:
        for o in old: o.hide_render = True
        eo.eye(bpy, bb, 'polish', eo.OPTIONS[opt('--eye', 'B')], gaze=GAZE)
    if 'blush' in on:       # painted on the head as a soft colour, so it can never clip or slide
        h = O['Head']; m = h.data.materials[0].copy(); h.data.materials[0] = m; V = np.empty(len(h.data.vertices) * 3, np.float32); h.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); a = 0
        for s in (1, -1): d = V - bb.face_pt([s * 82], [393], 0)[0]; a = a + np.exp(-1.5 * (((d[:, 0] ** 2 + d[:, 1] ** 2) / .27 ** 2 + d[:, 2] ** 2 / .16 ** 2) ** 1.3))
        h.data.attributes.new('blush', 'FLOAT', 'POINT').data.foreach_set('value', a.astype(np.float32)); nt = m.node_tree; b = nt.nodes['Principled BSDF']
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'blush'; k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = .75; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'
        nt.links.new(at.outputs['Fac'], k.inputs[0]); nt.links.new(k.outputs[0], x.inputs['Factor']); x.inputs['A'].default_value = b.inputs['Base Color'].default_value; x.inputs['B'].default_value = srgb('FF7F62'); nt.links.new(x.outputs['Result'], b.inputs['Base Color'])
    if 'mouth' in on: hide('Mouth'); tube('Polish mouth', [(-19, 390), (-15.5, 396), (-8.5, 401), (0, 402.8), (8.5, 401), (15.5, 396), (19, 390)], lambda t: .0265 + 0 * t, .7)
    if 'nose' in on: hide('Nose'); n, F = bb.cubesphere(14); c = bb.face_pt([0], [367], .03)[0]; coat('polish nose', 'FFB042', .5, Subsurface_Weight=.12, Subsurface_Scale=.3); eo.attach(bpy, bb.make_obj('Polish nose', c + n * [.115, .09, .095], F, 'polish nose'))
    if 'brows' in on:
        hide('Brow')
        for s in (1, -1): tube('Polish brow', [(s * x, y) for x, y in ((45, 272), (55, 268.6), (65, 267.6), (75, 269.3), (84, 273.6))], lambda t: .034 + .008 * np.sin(np.pi * t), .62)
    if 'glasses' in on:       # thinner wire: every 12-point ring shrinks towards its own centre
        me = O['Glasses.rims'].data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 12, 3); c = V.mean(1, keepdims=True); me.vertices.foreach_set('co', (c + (V - c) * .80).ravel()); me.update()
    if 'skin' in on:
        for m in {o.data.materials[0] for o in O if o.name in ('Head', 'Nose')} | {M['Bee yellow']}:
            b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = srgb('FDC244'); b.inputs['Roughness'].default_value = .48
            for x in m.node_tree.nodes:
                if x.type == 'MIX': x.inputs['A'].default_value = srgb('FDC244')
        for n, c in (('Bee hair', None), ('Bee black', '2B2523')):
            b = M[n].node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .42
            if c: b.inputs['Base Color'].default_value = srgb(c)
            else: [setattr(e, 'color', srgb(k)) for e, k in zip(next(x for x in M[n].node_tree.nodes if x.type == 'VALTORGB').color_ramp.elements, ('3A2F2B', '0B0807'))]
    if 'light' in on:       # softer and lower key, warm; a stronger rim lifts the hair off the backdrop
        for n, e, s, c in (('Key', 590, 6.5, (1, .965, .91)), ('Fill', 250, 8, (1, .97, .95)), ('Rim', 320, 5, (1, .95, .88))): l = O[n].data; l.energy, l.size, l.color = e, s, c
    if 'backdrop' in on:       # a pale disc behind the head on warm paper, no hard scenery
        nt = O['Backdrop'].data.materials[0].node_tree; e = next(x for x in nt.nodes if x.type == 'EMISSION'); N = nt.nodes.new; K = nt.links.new
        tc, sp, r, x = N('ShaderNodeTexCoord'), N('ShaderNodeVectorMath'), N('ShaderNodeValToRGB'), None; sp.operation = 'DISTANCE'; sp.inputs[1].default_value = (.5, .575, 0); K(tc.outputs['Window'], sp.inputs[0]); K(sp.outputs['Value'], r.inputs[0])
        q = r.color_ramp.elements; q[0].position, q[0].color = .375, srgb('FFF6E6'); q[1].position, q[1].color = .377, srgb('F9E4CB'); z = q.new(.80); z.color = srgb('F5D9B9'); K(r.outputs[0], e.inputs[0])
    if 'cup' in on:       # one sage band under the rim, by height and distance from the cup axis
        o = O['Cup']; m = o.data.materials[0].copy(); o.data.materials[0] = m; nt = m.node_tree; N = nt.nodes.new; K = nt.links.new; tc, sp = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'); K(tc.outputs['Object'], sp.inputs[0])
        def mth(op, a, b=0., c=0.):
            q = N('ShaderNodeMath'); q.operation = op
            for i, v in enumerate((a, b, c)): K(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v)
            return q.outputs[0]
        r = mth('SQRT', mth('ADD', mth('MULTIPLY', sp.outputs[0], sp.outputs[0]), mth('MULTIPLY', sp.outputs[1], sp.outputs[1]))); wall = mth('MULTIPLY', mth('LESS_THAN', r, .56), mth('GREATER_THAN', r, .485))
        f = mth('MULTIPLY', wall, mth('COMPARE', sp.outputs[2], .375, .045)); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; K(f, x.inputs['Factor']); x.inputs['A'].default_value = srgb('F8F2E8'); x.inputs['B'].default_value = srgb('8FAE97'); K(x.outputs['Result'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    if 'biscuit' in on:       # a honeycomb biscuit fills the empty saucer
        coat('biscuit', 'E3AE62', .7); coat('honey', 'F7B51E', .22)
        for name, r, z, h, mat in (('Biscuit', .27, .915, .085, 'biscuit'), ('Honey', .185, .955, .035, 'honey')):
            a = np.radians(np.arange(6) * 60 + 12); V = np.array([(r * math.cos(t), r * math.sin(t), k * h / 2) for k in (-1, 1) for t in a]); F = [tuple(range(6))[::-1], tuple(range(6, 12))] + [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)]
            o = bb.make_obj('Polish ' + name, V, F, mat); o.location = (1.13, -1.72, z); b = o.modifiers.new('Bevel', 'BEVEL'); b.width = h * .42; b.segments = 6
    if 'apron' in on: M['Barista linen'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = srgb('7F9F8A')

def blender_main():
    out, size = opt('--tmp', ''), int(opt('--size', 1400)); on = [c for c in CHANGES if c not in opt('--drop', '').split(',')]
    for name in ('Polished',) if '--one' in sys.argv else ('Now', 'Polished'):
        bpy, bb, sc, old = eo.setup(FRAME, int(opt('--samples', 200)))
        if name == 'Polished': polish(bpy, bb, sc, old, on)
        sc.render.resolution_x = sc.render.resolution_y = size; sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)

if __name__ == '__main__': blender_main() if '--tmp' in sys.argv else eo.run(__file__, [('', ('Now', 'Polished'), opt('--out', os.path.join(HERE, 'polish.png')))])
