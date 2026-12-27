"""Pillow only. make_sheets.py RENDERDIR : turntable.png, side-by-side.png and posed.png from the raw renders."""
import sys, os
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont
import bee_traces as T, compare as C
src = sys.argv[1]; ref = Image.open(C.REF).convert('RGB'); V = ['front', 'left', 'back', 'tq']; NAME = dict(front='Front', left='Left profile', back='Back', tq='Three-quarter')
im = {v: C.flat(os.path.join(src, v + '.png')) for v in V}; w, h = im['front'].size
def font(s):
    try: return ImageFont.truetype('segoeui.ttf', s)
    except OSError: return ImageFont.load_default(s)
def text(d, x, y, t, s): d.text((x, y), t, fill=(35, 60, 50), font=font(s), anchor='mm')
t = Image.new('RGB', (4 * w, h + 90), C.BG); d = ImageDraw.Draw(t)
for i, v in enumerate(V): t.paste(im[v], (i * w, 0)); text(d, i * w + w // 2, h + 40, NAME[v], 40)
t.save(os.path.join(HERE, 'turntable.png'), optimize=True)
# same sheet pixels, same scale: sheet on top, model below
s = Image.new('RGB', (4 * w + 90, 2 * h + 80), 'white'); d = ImageDraw.Draw(s)
for i, v in enumerate(V):
    s.paste(ref.crop(T.VIEWS[v]['box']).resize((w, h), 3), (90 + i * w, 0)); s.paste(im[v], (90 + i * w, h)); text(d, 90 + i * w + w // 2, 2 * h + 40, NAME[v], 38)
for y, l in ((h // 2, 'Canonical sheet'), (h + h // 2, 'Blender model')):
    b = Image.new('RGB', (500, 90), 'white'); text(ImageDraw.Draw(b), 250, 45, l, 40); s.paste(b.rotate(90, expand=True), (0, y - 250))
s.save(os.path.join(HERE, 'side-by-side.png'), optimize=True)
p = os.path.join(src, 'posed.png')
if os.path.exists(p): C.flat(p).save(os.path.join(HERE, 'posed.png'), optimize=True)
