"""Renders the still and the grip close-ups, then puts the close-ups on one sheet.

As ../f18-test/f18_render.py, aimed wider so that both sleeves show.
blender -b f18.blend --python-exit-code 1 -P f18_render.py -- OUTDIR [--samples 96] [--size 960] [--views main,crop,top,left,right]
python -B f18_render.py OUTDIR grip.png          (Pillow; the sheet)
"""
import sys, os
try: import bpy
except ImportError: bpy = None
VIEWS = dict(main=None, crop=None, top=((0, -.25, 1), 3.0), right=((-1, -.35, .15), 3.0), left=((.95, -.75, .10), 3.0))       # direction from the hands to the lens, width shown
TITLE = dict(crop='Scene camera, close-up', top='From above (head, hair, glasses, wings hidden)', right='From his right', left='From his left')
if bpy:
    import numpy as np
    from mathutils import Vector
    argv = sys.argv[sys.argv.index('--') + 1:]; opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d; out = os.path.abspath(argv[0]); os.makedirs(out, exist_ok=True); sc = bpy.context.scene; cam = sc.camera; keep = cam.matrix_world.copy(), cam.data.lens, cam.data.clip_start
    p = bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        if any(d.use for d in p.devices): sc.cycles.device = 'GPU'
    except TypeError: pass
    sc.cycles.samples = int(opt('--samples', 96)); sc.cycles.use_adaptive_sampling = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; size = int(opt('--size', 960))
    at = bpy.data.objects['Katana hilt'].matrix_world @ Vector((0, -.1, 0)) + Vector((-.1, 0, -.30)); hide = [o for o in bpy.data.collections['Bee'].objects if o.name.split('.')[0] in ('Head', 'Hair', 'Eye', 'Brow', 'Mouth', 'Nose', 'Glasses', 'AntennaL', 'Antenna', 'WingUp', 'WingLo') or o.name.startswith('Antenna')]
    for v in opt('--views', ','.join(VIEWS)).split(','):
        cam.matrix_world, cam.data.lens, cam.data.clip_start = keep; sc.render.resolution_x = sc.render.resolution_y = size
        if v == 'crop': d = (cam.location - at); cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); cam.data.lens = 36 * d.length / 2.7
        elif v != 'main': d = Vector(VIEWS[v][0]).normalized(); cam.location = at + d * 7; cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); cam.data.lens = 36 * 7 / VIEWS[v][1]
        for o in hide: o.visible_camera = v != 'top'
        sc.render.filepath = os.path.join(out, v + '.png'); bpy.ops.render.render(write_still=True); print('RENDER', v, flush=True)
else:
    from PIL import Image, ImageDraw, ImageFont
    d, out = sys.argv[1:3]; n = 760; W = Image.new('RGB', (2 * n + 30, 2 * (n + 44) + 20), 'white'); g = ImageDraw.Draw(W); f = ImageFont.truetype('arial.ttf', 26)
    for i, v in enumerate(TITLE): x, y = 10 + i % 2 * (n + 10), 8 + i // 2 * (n + 48); g.text((x + 4, y), TITLE[v], fill='black', font=f); W.paste(Image.open(os.path.join(d, v + '.png')).resize((n, n), Image.LANCZOS), (x, y + 36))
    W.save(out)
