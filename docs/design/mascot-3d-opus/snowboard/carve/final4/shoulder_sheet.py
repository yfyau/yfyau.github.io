"""python shoulder_sheet.py BEFORE_DIR AFTER_DIR OUT.png: 1920 px stills of final3 (left) and final4 (right), cropped to the shoulders"""
import sys
from PIL import Image, ImageDraw, ImageFont
a, b, out = sys.argv[1:]; BOX = {0: (300, 320, 630, 567), 10: (335, 390, 665, 637), 24: (225, 450, 535, 682), 40: (300, 320, 630, 567), 63: (415, 430, 725, 662)}; w, h = 960, 719
s = Image.new('RGB', (2 * w + 12, 5 * (h + 12)), 'white'); d = ImageDraw.Draw(s); f = ImageFont.truetype('arialbd.ttf', 36)
for i, (n, c) in enumerate(BOX.items()):
    for j, (p, t) in enumerate(((a, 'before (final3)'), (b, 'after (final4)'))):
        s.paste(Image.open('%s/f%03d.png' % (p, n)).convert('RGB').crop([2 * v for v in c]).resize((w, h), Image.LANCZOS), (j * (w + 12), i * (h + 12))); d.text((j * (w + 12) + 14, i * (h + 12) + 10), 'f%d  %s' % (n, t), fill=(20, 60, 45), font=f, stroke_width=3, stroke_fill='white')
s.save(out)
