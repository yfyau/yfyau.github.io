"""python sheet.py poses FRAMES_DIR OUT.png | strip FRAMES_DIR OUT.png 0,4,8 [columns] | webp FRAMES_DIR OUT.webp [size]   (Pillow only)"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); how, src, out = sys.argv[1:4]; F = lambda f: Image.open(os.path.join(src, 'f%03d.png' % f)).convert('RGB'); font = ImageFont.truetype('arial.ttf', 20)
if how == 'poses':
    B = Image.open(os.path.join(HERE, '..', 'concept', 'storyboard.png')).convert('RGB'); s = 440; W = Image.new('RGB', (5 * (s + 8) + 8, 2 * s + 32), 'white'); d = ImageDraw.Draw(W)
    for i, (f, n) in enumerate(((0, 'READY'), (18, 'LOAD'), (32, 'CLASH'), (40, 'RELEASE'), (76, 'RETURN'))):
        x, y = 6 + 512 * (i % 3), 6 + 512 * (i // 3); p = B.crop((x, y, x + 500, y + 451)); p = p.resize((s, round(s * 451 / 500)), Image.LANCZOS); X = 8 + i * (s + 8); d.text((X, 6), 'F%02d %s  storyboard' % (f, n), 'black', font); W.paste(p, (X, 32)); d.text((X, s - 4), 'F%02d  blockout' % f, 'black', font); W.paste(F(f).resize((s, s), Image.LANCZOS), (X, s + 24))
    W.save(out)
elif how == 'strip':
    fr = [int(v) for v in sys.argv[4].split(',')]; c = int(sys.argv[5]) if len(sys.argv) > 5 else 6; s = 320; W = Image.new('RGB', (c * s, -(-len(fr) // c) * s)); d = ImageDraw.Draw(W)
    for i, f in enumerate(fr): p = (i % c * s, i // c * s); W.paste(F(f).resize((s, s), Image.LANCZOS), p); d.text((p[0] + 6, p[1] + 4), 'F%02d' % f, 'black', font)
    W.save(out)
else:
    s = int(sys.argv[4]) if len(sys.argv) > 4 else 480; I = [F(f).resize((s, s), Image.LANCZOS) for f in range(80)]; I[0].save(out, save_all=True, append_images=I[1:], duration=50, loop=0, quality=78, method=4); q = Image.open(out); print(out, q.n_frames, q.size, os.path.getsize(out))
