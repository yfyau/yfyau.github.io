"""Assemble rendered frames in playback order and verify the decoded timeline."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

dest = Path(__file__).resolve().parent
source = Path(sys.argv[1])
images = []
for f in range(172):
    with Image.open(source / f'f{f:03}.png') as frame:
        assert frame.size == (505, 393), (f, frame.size)
        images.append(frame.convert('RGB'))
loop = dest / 'loop.webp'
images[0].save(loop, save_all=True, append_images=images[1:], duration=50,
               loop=0, quality=87, method=5, minimize_size=False)
with Image.open(loop) as movie:
    assert movie.info['loop'] == 0
    elapsed = 0
    for f in range(movie.n_frames):
        movie.seek(f)
        movie.load()
        duration = movie.info['duration']
        assert duration > 0 and duration % 50 == 0
        elapsed += duration
    assert elapsed == 8600
    print(movie.n_frames, 'encoded frames,', elapsed, 'ms,', loop.stat().st_size, 'bytes')

rows = [
    ('01   OVERHEAD',  14, 17, 18, 19, 21),
    ('02   HIGH SIDE', 24, 27, 28, 29, 32),
    ('03   DIAGONAL',  35, 38, 39, 40, 43),
    ('04   SWEEP',     60, 65, 66, 67, 69),
    ('05   CIRCLE',    71, 72, 73, 74, 76),
    ('06   THRUST',    78, 79, 80, 81, 84),
    ('07   BIND',     106,111,112,122,125),
    ('08   RESET',    128,133,152,166,171),
]
w,h = 333,259
g = 12
header = 69
background, ink, gold = '#201b2a', '#f6e6cb', '#ffc36c'
sheet = Image.new('RGB', (5*(w+g)+g, header+len(rows)*(h+42)+g), background)
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=17)
title = ImageFont.load_default(size=26)
draw.text((g,18), 'SEVEN PARRIES    /    06', font=title, fill=gold)
draw.text((sheet.width-g,26), '20 FPS    /    8.60 s    /    FIRST CONTACT IN GOLD', font=font, anchor='rt', fill=ink)
for i,(name,*frames) in enumerate(rows):
    for j,f in enumerate(frames):
        x,y = g+j*(w+g),header+i*(h+42)
        focus = i<7 and j==2
        if focus:
            draw.rectangle((x-3,y-3,x+w+2,y+h+2), fill=gold)
        sheet.paste(images[f].resize((w,h), Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+h+9), f'F{f:03}', font=font, fill=gold if focus else ink)
        if j==0:
            draw.text((x+w,y+h+9), name, anchor='rt', font=font, fill=ink)
sheet.save(dest / 'sheet.png')
