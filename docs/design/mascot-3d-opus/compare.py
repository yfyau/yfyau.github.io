"""Pillow only. compare.py RENDERDIR OUTDIR : ref | render | overlay per view, plus head crops."""
import sys, os
from PIL import Image, ImageChops, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import bee_traces as T
BG = (250, 246, 242)
REF = os.path.join(HERE, '..', 'mascot-3d-2026-09-18', '01-structure-v8-t-pose.png')
HEAD = {'front': (145, 180, 453, 460), 'left': (640, 115, 950, 460), 'back': (1170, 115, 1485, 460), 'tq': (1725, 115, 2045, 460)}
def flat(p):
    r = Image.open(p).convert('RGBA'); b = Image.new('RGBA', r.size, BG + (255,)); return Image.alpha_composite(b, r).convert('RGB')
def edges(im): return im.convert('L').filter(ImageFilter.GaussianBlur(1.2)).filter(ImageFilter.FIND_EDGES).point(lambda v: min(255, v * 5))
def main(src, out):
    os.makedirs(out, exist_ok=True); s = Image.open(REF).convert('RGB')
    for v, d in T.VIEWS.items():
        p = os.path.join(src, v + '.png')
        if not os.path.exists(p): continue
        r = flat(p); k = r.width / (d['box'][2] - d['box'][0]); ref = s.crop(d['box']).resize(r.size, 3)
        def row(b, z):
            c = [round((b[i] - d['box'][i % 2]) * k) for i in range(4)]; a, q = ref.crop(c), r.crop(c)
            n = (round(a.width * z), round(a.height * z)); a, q = a.resize(n, 3), q.resize(n, 3)
            ea, eq = edges(a), edges(q); ov = Image.merge('RGB', (ImageChops.invert(eq), ImageChops.invert(ImageChops.lighter(ea, eq)), ImageChops.invert(ea)))
            im = Image.new('RGB', (n[0] * 3 + 16, n[1]), 'white'); [im.paste(x, (i * (n[0] + 8), 0)) for i, x in enumerate((a, q, ov))]; return im
        row(d['box'], 640 / r.width).save(os.path.join(out, v + '_cmp.png')); row(HEAD[v], 660 / ((HEAD[v][2] - HEAD[v][0]) * k)).save(os.path.join(out, v + '_head.png'))
if __name__ == '__main__': main(*sys.argv[1:3])
