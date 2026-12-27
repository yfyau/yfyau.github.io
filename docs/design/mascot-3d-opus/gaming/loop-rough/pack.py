"""Assemble Blender's 480px frames with Pillow. Clip is four seconds long."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys

ROOT=Path(__file__).resolve().parent
frames=Path(sys.argv[1])
stills=[]
for f in range(80):
    with Image.open(frames/f'f{f:03d}.png') as im:
        assert im.size==(480,480)
        stills.append(im.convert('RGB'))
out=ROOT/'loop.webp'
stills[0].save(out,save_all=True,append_images=stills[1:],format='WEBP',
               duration=50,loop=0,quality=84,method=4,minimize_size=False)
assert out.stat().st_size<5_000_000
with Image.open(out) as im:
    assert im.n_frames==80 and im.info['loop']==0
    for f in range(80):
        im.seek(f)
        im.load()
        assert im.info['duration']==50
print('WebP',out.stat().st_size,'bytes, 80 x 50 ms, repeating')
paper='#271E21'
cols,rows=5,4
sheet=Image.new('RGB',(cols*480+12*(cols+1),rows*514+12*(rows+1)),paper)
draw=ImageDraw.Draw(sheet)
font=ImageFont.load_default(size=19)
beats={0:'READY',32:'CLASH',40:'FLICK UP',56:'FOLLOW-THROUGH',76:'SETTLE'}
for i,f in enumerate(range(0,80,4)):
    x,y=12+492*(i%5),12+526*(i//5)
    sheet.paste(stills[f],(x,y))
    draw.text((x+2,y+488),f'F{f:02d}   '+beats.get(f,''),font=font,fill='#FFCF65' if f in beats else '#FFECDC')
sheet.save(ROOT/'sheet.png')
