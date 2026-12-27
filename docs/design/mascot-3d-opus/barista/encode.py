"""python -B encode.py FRAMES_DIR OUT.webp [--quality 74] : packs f000.png... into the loop, then reopens it and tests the seam. Needs Pillow."""
import sys, glob, os
from PIL import Image, ImageChops, ImageStat
MS = 50; a = sys.argv; q = int(a[a.index('--quality') + 1]) if '--quality' in a else 74
F = sorted(glob.glob(os.path.join(a[1], 'f[0-9][0-9][0-9].png'))); I = [Image.open(f).convert('RGB') for f in F]; assert len(I) == 100, len(I)
I[0].save(a[2], save_all=True, append_images=I[1:], duration=MS, loop=0, quality=q, method=6)
d = lambda x, y: sum(ImageStat.Stat(ImageChops.difference(x, y)).mean) / 3
s = [d(I[i], I[(i + 1) % len(I)]) for i in range(len(I))]; inner = sorted(s[:-1]); w = Image.open(a[2])
print('%s: %d frames, %s, %.1f s, loop %s, %.0f KB' % (a[2], w.n_frames, w.size, len(I) * MS / 1000, w.info.get('loop'), os.path.getsize(a[2]) / 1024))
print('frame-to-frame change: median %.2f, max %.2f (after frame %d); last to first %.2f' % (inner[len(inner) // 2], inner[-1], s.index(inner[-1]), s[-1])); assert s[-1] <= inner[-1], 'the loop jumps at the seam'
