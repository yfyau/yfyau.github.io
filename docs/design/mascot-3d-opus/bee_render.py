"""Renders the sheet's four views (and extras) from a saved .blend.

blender -b bee-base.blend --python-exit-code 1 -P bee_render.py -- OUTDIR [--scale 2] [--samples 64] [--views front,left] [--pose NAME]
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import bee_traces as T
def opt(k, d): return argv[argv.index(k) + 1] if k in argv else d
argv = sys.argv[sys.argv.index('--') + 1:]; out = argv[0]; os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; cam = sc.camera
p = bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    if any(d.use for d in p.devices): sc.cycles.device = 'GPU'
except TypeError: pass
sc.cycles.samples = int(opt('--samples', 64)); k = float(opt('--scale', 2)); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
lights = bpy.data.objects['Studio lights']
floor = bpy.data.objects['Floor (shadow catcher)']; SHADOW = float(opt('--shadow', .28))
def load(path):
    im = bpy.data.images.load(path); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
    a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return im, a.reshape(-1, 4)
def render(path):
    """character without floor, then a cheap shadow pass laid under it at SHADOW strength (the sheet's contact shadow is pale)"""
    floor.hide_render = True; bpy.ops.render.render(write_still=True)
    if SHADOW <= 0: return
    n = sc.cycles.samples; sc.cycles.samples = min(n, 48); floor.hide_render = False; sc.render.filepath = path[:-4] + '~s.png'; bpy.ops.render.render(write_still=True); sc.cycles.samples = n
    a, A = load(path); b, S = load(sc.render.filepath); cov = A[:, 3].copy(); al = cov + SHADOW * np.clip(S[:, 3] - cov, 0, 1)
    A[:, :3] *= (cov / np.maximum(al, 1e-6))[:, None]; A[:, 3] = al; a.pixels.foreach_set(A.ravel()); a.save(); f = sc.render.filepath
    bpy.data.images.remove(a); bpy.data.images.remove(b); os.remove(f)
def shoot(name, yaw, cx, cz, w, h, elev=0.0, at=None):
    """perspective camera of the sheet; (cx, cz) = centre of the frame in the plane through the axis, w x h = frame size there"""
    y, m = math.radians(yaw), max(w, h); r = Vector((math.cos(y), math.sin(y), 0)); c = Vector((math.sin(y), -math.cos(y), 0))
    lights.rotation_euler = (0, 0, y); d = cam.data; d.type = 'PERSP'; d.sensor_fit = 'AUTO'; d.sensor_width = 36; d.lens = 36 * T.DIST / m; d.clip_end = 100
    if elev or at is not None:    # free inspection camera aimed at the frame centre
        e = math.radians(elev); t = Vector(at) if at is not None else r * cx + Vector((0, 0, cz)); f = c * math.cos(e) + Vector((0, 0, math.sin(e)))
        cam.location = t + f * T.DIST; cam.rotation_euler = (math.radians(90 - elev), 0, y); d.shift_x = d.shift_y = 0
    else:
        cam.location = c * T.DIST + Vector((0, 0, T.CAMH)); cam.rotation_euler = (math.radians(90), 0, y); d.shift_x, d.shift_y = cx / m, (cz - T.CAMH) / m
    sc.render.resolution_x, sc.render.resolution_y = round(w * 100 * k), round(h * 100 * k); sc.render.filepath = os.path.join(out, name + '.png')
    t = time.time(); render(sc.render.filepath); print('RENDER %s %.1fs' % (name, time.time() - t))
if '--pose' in argv:
    import bee_rig; bee_rig.pose(opt('--pose', 'wave'))
sc.render.use_persistent_data = True
if '--blink' in argv:
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.shape_keys: o.data.shape_keys.key_blocks['blink'].value = float(opt('--blink', 1))
if '--only' in argv:
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = not o.name.startswith(opt('--only', ''))
for v in opt('--views', 'front,left,back,tq').split(','):
    if v in T.VIEWS:
        d = T.VIEWS[v]; x0, y0, x1, y1 = d['box']; shoot(v, d['yaw'], ((x0 + x1) / 2 - d['cx']) / 100, (T.Y0 - (y0 + y1) / 2) / 100, (x1 - x0) / 100, (y1 - y0) / 100)
    elif v.startswith('@'):     # @bone:yaw:elev:size[:zoom]   close-up on a posed bone
        a = v[1:].split(':'); R = bpy.data.objects['BeeRig']; b = R.pose.bones[a[0]]; f = [float(x) for x in a[1:]]; k0 = k; k *= f[3] if len(f) > 3 else 1
        shoot(a[0], f[0], 0, 0, f[2], f[2], f[1], at=R.matrix_world @ b.tail); k = k0
    else:       # name:yaw:cx:cz:w:h[:elev[:zoom]]   free crop
        a = v.split(':'); f = [float(x) for x in a[1:]]; k0 = k; k *= f[6] if len(f) > 6 else 1; shoot(a[0], *f[:6]); k = k0
