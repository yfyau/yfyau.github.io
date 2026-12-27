"""Assemble Blender's 480p frames with Pillow. Clip is four seconds long."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys

ROOT=Path(__file__).resolve().parent
frames=Path(sys.argv[1])
attacker=Path(sys.argv[2])
contacts=(12,20,29,36,42,48,57)
paper='#1E1929'
gap=12
font=ImageFont.load_default(size=20)
small=ImageFont.load_default(size=17)
stills=[]
for f in range(80):
    with Image.open(frames/f'f{f:03d}.png') as im:
        assert im.size==(768,480)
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
# A vertical timing chart. Every column uses the unmodified Blender frame.
sheet=Image.new('RGB',(5*768+6*gap,7*(480+48+gap)+gap),paper)
draw=ImageDraw.Draw(sheet)
for i,k in enumerate(contacts):
    for j,f in enumerate(range(k-2,k+3)):
        x=gap+(768+gap)*j
        y=gap+(480+48+gap)*i
        sheet.paste(stills[f],(x,y))
        tone='#FFCF73' if j==2 else '#F5DFC8'
        label=('SET','DRIVE','PARRY  %02d'%(i+1),'OVERSHOOT','PRESSURE' if k==57 else 'REBOUND')[j]
        draw.text((x+2,y+493),f'F{f:02d}',font=font,fill=tone)
        draw.text((x+92,y+495),label,font=small,fill=tone)
        draw.text((x+766,y+495),f'{f/20:.2f} s',anchor='rt',font=small,fill=tone)
        if j==2:
            draw.rectangle((x-2,y-2,x+769,y+481),outline=tone,width=2)
sheet.save(ROOT/'sheet.png')


# A fresh, closer render of just the Nightfall collection on a neutral stage.
attacks=('OVERHEAD CUT','SIDE CUT','DIAGONAL CUT','THRUST','HIGH CUT','LOW SWEEP','LEAPING CUT')
board=Image.new('RGB',(4*736+5*gap,7*(640+48+gap)+gap),paper)
d=ImageDraw.Draw(board)
for i,k in enumerate(contacts):
    for j,f in enumerate(range(k-2,k+2)):
        x=gap+(736+gap)*j
        y=gap+(640+48+gap)*i
        tile=Image.open(attacker/f'f{f:03d}.png').convert('RGBA')
        assert tile.size==(736,640)
        box=tile.getbbox()
        assert box[0]>0 and box[1]>0 and box[2]<736 and box[3]<640
        tone='#FFCF73' if j==2 else '#F5DFC8'
        d.rectangle((x,y,x+735,y+639),fill='#E6AD8B' if j==2 else '#D8BCA9')
        board.paste(tile,(x,y),tile)
        d.text((x+2,y+653),f'F{f:02d}',font=font,fill=tone)
        d.text((x+82,y+655),attacks[i],font=small,fill=tone)
        phase=('SET','DRIVE','PARRY','PRESSURE' if i==6 else 'RECOIL')[j]
        d.text((x+733,y+655),phase,anchor='rt',font=small,fill=tone)
board.save(ROOT/'attacker.png')
