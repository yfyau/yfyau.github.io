"""Render the saved Blender scenes and assemble the five stills with Pillow.

Blender -- OUTDIR [--samples 16] [--size 960] [--poses F00,F18,F32,F40,F56] [--views still,sil,top]
Python  -B poses_render.py OUTDIR sheet.png
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = dict(F00='READY', F18='GUARD', F32='CLASH', F40='FLICK-UP', F56='FOLLOW-THROUGH')


def render(out, name, samples, size, views, folder):
    import bpy
    from mathutils import Vector

    path = os.path.join(folder, name + '.blend')
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path), load_ui=False)
    sc = bpy.context.scene
    cam = sc.camera
    start = cam.matrix_world.copy(), cam.data.lens
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == 'OPTIX'
        if any(d.use for d in prefs.devices):
            sc.cycles.device = 'GPU'
    except TypeError:
        pass
    r = sc.render
    r.image_settings.file_format = 'PNG'
    sc.cycles.use_adaptive_sampling = True
    bee = bpy.data.collections['Bee'].objects
    # Body and own sword only. Opaque coverage keeps the translucent wings intact.
    mask = bpy.data.materials.new('Mask')
    mask.use_nodes = True
    tree = mask.node_tree
    tree.nodes.clear()
    emit = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(emit.outputs[0], tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    for v in ('still', 'top', 'sil'):
        if v not in views:
            continue
        cam.matrix_world, cam.data.lens = start
        cam.data.dof.use_dof = v == 'still'
        r.film_transparent = v == 'sil'
        r.image_settings.color_mode = 'RGBA' if v == 'sil' else 'RGB'
        r.resolution_x = r.resolution_y = size if v == 'still' else min(600, size)
        sc.cycles.samples = min(samples, 4) if v != 'still' else samples
        sc.cycles.use_denoising = v != 'sil'
        if v == 'top':
            # Inspection only. Neither this lens nor the visibility changes are saved.
            at = bpy.data.objects['BeeRig'].pose.bones['chest'].tail.copy() + Vector((0, -.55, 0))
            direction = Vector((0, -.3, 1)).normalized()
            cam.location = at + direction * 9
            cam.rotation_euler = direction.to_track_quat('Z', 'Y').to_euler()
            cam.data.lens = 36 * 9 / 5.2
            for o in bee:
                o.visible_camera = not o.name.startswith(('Head', 'Hair', 'Eye', 'Brow', 'Mouth',
                                                            'Nose', 'Glasses', 'Antenna', 'Wing'))
        if v == 'sil':
            for o in bee:
                o.visible_camera = True
            for o in sc.objects:
                if o.type == 'MESH' and o.name not in bee and not o.name.startswith(('Katana', 'Sash')):
                    o.hide_render = True
            bpy.context.view_layer.material_override = mask
        r.filepath = os.path.join(out, name + ('' if v == 'still' else '-' + v) + '.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', name, v, flush=True)


def sheet(folder, target):
    from PIL import Image, ImageDraw, ImageFont

    n, gap, strip = 560, 12, 366
    result = Image.new('RGB', (5 * n + 6 * gap, n + 68 + strip), '#fffaf4')
    draw = ImageDraw.Draw(result)
    font = ImageFont.truetype('arialbd.ttf', 27)
    for i, (key, caption) in enumerate(NAMES.items()):
        x = gap + i * (n + gap)
        path = os.path.join(folder, key + '.png')
        with Image.open(path) as frame:
            assert frame.size == (960, 960)
            result.paste(frame.convert('RGB').resize((n, n), Image.Resampling.LANCZOS), (x, gap))
        draw.text((x + n // 2, n + 42), key + '   /   ' + caption,
                  anchor='mm', fill='#8d3d26', font=font)
        with Image.open(os.path.join(folder, key + '-sil.png')) as silhouette:
            alpha = silhouette.getchannel('A')
            assert alpha.getextrema() == (0, 255)
            alpha = alpha.resize((strip, strip), Image.Resampling.LANCZOS)
            result.paste('black', (x + (n - strip) // 2, n + 68), alpha)
    result.save(target)


def consistency(folder, target):
    from PIL import Image, ImageDraw, ImageFont
    side, gap = 680, 12
    board = Image.new('RGB', (4 * side + 5 * gap, side + 80), '#fffaf4')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('arialbd.ttf', 28)
    base = os.path.join(HERE, '..', '..')
    for i, (path, label, frame) in enumerate([
            (os.path.join(base, 'barista', 'still.png'), 'BARISTA', 0),
            (os.path.join(base, 'snowboard', 'carve', 'final4', 'carve.webp'), 'CARVE    /    26', 26),
            (os.path.join(folder, 'F18.png'), 'F18    /    GUARD', 0),
            (os.path.join(folder, 'F32.png'), 'F32    /    CLASH', 0)]):
        x = gap + i * (side + gap)
        with Image.open(path) as image:
            image.seek(frame)
            board.paste(image.convert('RGB').resize((side, side), Image.Resampling.LANCZOS), (x, gap))
        draw.text((x + side // 2, side + 44), label, anchor='mm', fill='#8d3d26', font=font)
    board.save(target)


if __name__ == '__main__':
    if '--' not in sys.argv:
        sheet(*sys.argv[1:])
        consistency(sys.argv[1], os.path.join(os.path.dirname(sys.argv[2]), 'consistency.png'))
    else:
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument('out')
        parser.add_argument('--dir', default=HERE)
        parser.add_argument('--samples', type=int, default=16)
        parser.add_argument('--size', type=int, default=960)
        parser.add_argument('--poses', default=','.join(NAMES))
        parser.add_argument('--views', default='still,sil')
        args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
        out = os.path.abspath(args.out)
        os.makedirs(out, exist_ok=True)
        for name in args.poses.split(','):
            render(out, name, args.samples, args.size, args.views.split(','), args.dir)
