"""Preview of rounder eye shapes on the barista bee. Reads barista.blend, never saves it. See README.md.

python -B eye_options.py [--samples 160] [--width 1000] [--blink 0..1] [--only A,B] [--out compare.png] [--keep-full]
"""
import sys, os, math, subprocess, tempfile, shutil
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE)
BLENDER = os.environ.get('BLENDER') or os.path.expandvars(r'%LOCALAPPDATA%\Programs\blender-portable\blender-5.2.6-windows-x64\blender.exe')
def opt(k, d): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d

# Sheet pixels, x outwards from the face axis, y down (the old eye: x 36..96, y 315..350, lens centre 70, 334).
# c centre, w half width, up/dn half heights, lift = outer side raised, lean = top moved towards the nose, lash = (nose end, outer end) in degrees from straight out,
# lr = lash radii nose/middle/outer (100 = one unit), iris = centre and radii, glints = (across, down, radius) in iris radii, x is screen right
OPTIONS = {
    'Now': None,
    'A': dict(c=(65.5, 333), w=28, up=21.5, dn=19, lift=.8, lean=0, lash=(160, 6), lr=(1.2, 1.8, 1.6), iris=(64, 330.5, 18, 19.5), glints=[(-.30, -.36, .25)]),
    'B': dict(c=(66, 333), w=27, up=26.5, dn=25, lift=0, lean=2.5, lash=(158, 18), lr=(1.3, 2.0, 1.6), iris=(64.3, 330.8, 21.5, 23.2), glints=[(-.32, -.36, .27)]),
    'C': dict(c=(65.5, 333), w=24.5, up=31, dn=29, lift=0, lean=4, lash=(150, 26), lr=(1.4, 2.3, 1.7), iris=(64.5, 331.5, 22.5, 22.5), glints=[(-.30, -.38, .30), (.34, .42, .15)]),
}

# ------------------------------------------------------------------ inside Blender
def setup(frame, samples):
    """open the scene at a frame, make the base's surface functions usable; returns bpy, bee_build, scene and the original eye objects"""
    import bpy; sys.path.insert(0, BASE); import bee_build as bb
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE, 'barista', 'barista.blend')); sc = bpy.context.scene; sc.frame_set(frame)
    bb.MATS.update({k: bpy.data.objects[n].data.materials[0] for k, n in dict(yellow='Head', eyewhite='Eye.white.L', ink='Eye.lash.L', pupil='Eye.pupil.L').items()})
    h = bb.build_head(); bpy.data.objects.remove(h)       # only for its surface, which face_pt() projects onto
    p = bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        if any(d.use for d in p.devices): sc.cycles.device = 'GPU'
    except TypeError: pass
    sc.cycles.samples = samples; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    return bpy, bb, sc, [o for o in bpy.data.objects if o.name.startswith('Eye.')]

def attach(bpy, ob):
    """make a new rest-pose object follow the head"""
    rig = bpy.data.objects['BeeRig']; ob.vertex_groups.new(name='head').add(list(range(len(ob.data.vertices))), 1., 'REPLACE'); ob.parent = rig
    m = ob.modifiers.new('BeeRig', 'ARMATURE'); m.object = rig; m.use_deform_preserve_volume = True; return ob

def eye(bpy, bb, name, o, blink=0., gaze=(0, 0)):
    """both eyes for one option; blink 0..1 moves every vertex in a straight line to its closed place, as a shape key would"""
    import numpy as np
    def disc(nr, na): r = np.linspace(0, 1, nr + 1)[1:]; a = np.linspace(0, 2 * math.pi, na, endpoint=False); R, A = np.meshgrid(r, a); return np.r_[R.ravel(), 0], np.r_[A.ravel(), 0], bb.grid_faces(na, nr, True) + [(na * nr, (i + 1) % na * nr, i * nr) for i in range(na)]
    (cx, cy), w, lean = o['c'], o['w'], o['lean']; half = lambda up: np.where(up, o['up'], o['dn'])
    def edge(a, r=1., grow=0.):
        x = np.cos(a) * r; y = np.sin(a) * r; return cx + (w + grow) * x - lean * y, cy - (half(y > 0) + grow) * y - o['lift'] * x
    def inside(X, Y, lim=.985):       # keep the iris under the lids
        y = -(Y - cy); y = y / half(y > 0); x = (X - cx + lean * y) / w; y = -(Y - cy + o['lift'] * x); y = y / half(y > 0); k = np.minimum(1, lim / np.maximum(np.hypot(x, y), 1e-6)); x, y = x * k, y * k
        return cx + w * x - lean * y, cy - half(y > 0) * y - o['lift'] * x
    def shut(X, Y):       # closed: everything folds onto one smile-shaped line low in the eye
        x = np.clip((X - cx) / w, -1, 1); return cy + o['dn'] * (.18 + .42 * np.sqrt(1 - .9 * x * x)) - o['lift'] * x + (Y - cy) * .03
    P = {}
    R, A, F = disc(24, 96); X, Y = edge(A, R); off = -.003 + .013 * (1 - R ** 14)
    P['white'] = (bb.face_pt(X, Y, off), F, bb.face_pt(X, shut(X, Y), off * 0 - .004), None)
    R, A, F = disc(48, 128); ix, iy, rx, ry = o['iris']; ix, iy = ix + gaze[0], iy + gaze[1]; X, Y = inside(ix + rx * R * np.cos(A) + lean * R * np.sin(A) * ry / o['up'], iy + ry * R * np.sin(A)); off = .006 + .030 * np.sqrt(1 - R ** 2.6)
    gl = {s: np.max([np.exp(-.55 * ((R * np.cos(A) * s - gx) ** 2 * (rx / ry) ** 2 + (R * np.sin(A) - gy) ** 2) / gr ** 2 * 1.0) for gx, gy, gr in o['glints']], axis=0) for s in (1, -1)}
    P['pupil'] = (bb.face_pt(X, Y, off), F, bb.face_pt(X, shut(X, Y), off * 0 - .008), gl)
    a = np.radians(np.linspace(*o['lash'], 60)); rad = np.interp(np.linspace(0, 1, 60), [0, .5, 1], o['lr']) / 100; rad = np.convolve(np.pad(rad, 6, 'edge'), np.ones(13) / 13, 'valid')
    X, Y = edge(a, 1., rad * 60); p = bb.face_pt(X, Y, .008); V, F = bb.sweep(p, rad, bb.skull_nrm(bb.skull_dir(p)), 16, .8)
    q = bb.face_pt(X, shut(X, Y), .008); P['lash'] = (V, F, bb.sweep(q, rad, bb.skull_nrm(bb.skull_dir(q)), 16, .8)[0], None)
    new = []
    for s, sd in ((1, 'L'), (-1, 'R')):
        for part, (V, F, C, gl) in P.items():
            V = V + (C - V) * blink; at = {'glint': gl[s], 'rad': R} if gl else None
            if s < 0: V, F = bb.mirror(V, F)
            new.append(attach(bpy, bb.make_obj(f'Eye {name} {part}.{sd}', V, F, {'white': 'eyewhite', 'lash': 'ink'}.get(part, part), attrs=at)))
    return new

def blender_main():
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    out, width, blink = opt('--tmp', ''), int(opt('--width', 1000)), float(opt('--blink', 0))
    bpy, bb, sc, old = setup(0, int(opt('--samples', 160)))       # frame 0: gaze at the viewer, eyes open
    K = bpy.data.objects['Eye.pupil.L'].data.shape_keys.key_blocks; assert K['viewer'].value > .99 and K['blink'].value < .01, 'frame 0 no longer looks at the viewer'
    # the hero camera, cropped to brows..mouth
    dg = bpy.context.evaluated_depsgraph_get(); B = []
    for o in bpy.data.objects:
        if o.name.startswith(('Brow', 'Mouth', 'Glasses.rims')):
            e = o.evaluated_get(dg); B += [world_to_camera_view(sc, sc.camera, e.matrix_world @ v.co)[:2] for v in e.data.vertices]
    B = np.array(B); (x0, y0), (x1, y1) = B.min(0), B.max(0); m = .04 * (x1 - x0); x0, x1, y0, y1 = x0 - m, x1 + m, y0 - m, y1 + m
    full = round(width / (x1 - x0)); r = sc.render; views = [('face', full, (x0, x1, y0, y1))] + ([('full', 640, (0, 1, 0, 1))] if '--keep-full' in sys.argv else [])
    for n, o in OPTIONS.items():
        if n not in opt('--only', ','.join(OPTIONS)).split(','): continue
        new = eye(bpy, bb, n, o, blink) if o else []
        for e in old: e.hide_render = bool(o)
        for v, size, (a, b, c, d) in views:
            r.resolution_x = r.resolution_y = size; r.use_border = r.use_crop_to_border = v == 'face'; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = a, b, c, d
            r.filepath = os.path.join(out, f'{v}-{n}.png'); bpy.ops.render.render(write_still=True)
        for e in new: bpy.data.objects.remove(e)

# ------------------------------------------------------------------ outside: run Blender, then assemble the grid
def run(script, sheets):
    """render with Blender into a temp folder, then put each (file prefix, names, output) on one labelled sheet, two to a row"""
    from PIL import Image, ImageDraw, ImageFont
    tmp = tempfile.mkdtemp(prefix='bee-eyes-')
    try:
        subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.abspath(script), '--', '--tmp', tmp] + sys.argv[1:], check=True, stdout=subprocess.DEVNULL)
        for v, names, out in sheets:
            I = [(n, Image.open(p).convert('RGB')) for n in names if os.path.exists(p := os.path.join(tmp, v + n + '.png'))]
            if not I: continue
            w, h = I[0][1].size; g, t = w // 40, w // 9 if v else w // 14; cols = min(2, len(I)); rows = -(-len(I) // cols)
            S = Image.new('RGB', (cols * w + (cols + 1) * g, rows * (h + t) + g), (250, 246, 240)); d = ImageDraw.Draw(S); f = ImageFont.truetype('segoeuib.ttf', int(t * .62))
            for i, (n, im) in enumerate(I):
                x, y = g + i % cols * (w + g), i // cols * (h + t); d.text((x + w / 2, y + t / 2), n, fill=(35, 60, 50), font=f, anchor='mm'); S.paste(im, (x, y + t))
            S.save(out, optimize=True); print(out, S.size)
    finally: shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__': blender_main() if '--tmp' in sys.argv else run(__file__, [('face-', OPTIONS, opt('--out', os.path.join(HERE, 'compare.png'))), ('full-', OPTIONS, os.path.join(HERE, 'compare-full.png'))])
