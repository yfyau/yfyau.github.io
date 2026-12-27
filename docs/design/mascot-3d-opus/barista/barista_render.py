"""Renders from barista.blend. --alpha drops the paper backdrop and writes a transparent PNG (wings are grainier, the denoiser ignores alpha).

blender -b barista.blend --python-exit-code 1 -P barista_render.py -- OUTDIR [--frames 0,10 | all] [--samples 128] [--size 960] [--name still] [--top] [--alpha] [--zoom x,y,z,width]
"""
import bpy, sys, os, time
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(argv[0]); os.makedirs(out, exist_ok=True)
def opt(k, d): return argv[argv.index(k) + 1] if k in argv else d
sc = bpy.context.scene; p = bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    if any(d.use for d in p.devices): sc.cycles.device = 'GPU'
except TypeError: pass
sc.cycles.samples = int(opt('--samples', 128)); sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(opt('--noise', .01)); sc.render.use_persistent_data = True
sc.render.resolution_x = sc.render.resolution_y = int(opt('--size', 960)); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
if '--alpha' in argv: bpy.data.objects['Backdrop'].hide_render = True; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
if '--top' in argv:      # the head and wings would block this view, so only the camera is told to ignore them
    sc.camera = bpy.data.objects['Camera top']
    for o in bpy.data.collections['Bee'].objects:
        if not o.name.startswith('Arm'): o.visible_camera = False
if '--zoom' in argv:
    x, y, z, w = map(float, opt('--zoom', '').split(',')); c = sc.camera; at = Vector((x, y, z)); d = (c.location - at).normalized()
    if '--from' in argv: d = Vector(map(float, opt('--from', '').split(','))).normalized()
    c.location = at + d * 6; c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 36 * 6 / w
fr = opt('--frames', '0'); fr = range(sc.frame_start, sc.frame_end + 1) if fr == 'all' else [int(x) for x in fr.split(',')]
for f in fr:
    t = time.time(); sc.frame_set(f); sc.render.filepath = os.path.join(out, opt('--name', 'f%03d' % f) + '.png'); bpy.ops.render.render(write_still=True); print('RENDER %d %.1fs' % (f, time.time() - t), flush=True)
