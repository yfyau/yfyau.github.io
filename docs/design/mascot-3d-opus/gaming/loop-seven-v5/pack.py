"""Assemble Blender's 480p frames with Pillow. Pass --30fps to write a 4 s review copy next to the source PNGs."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys

ROOT=Path(__file__).resolve().parent
frames=Path(sys.argv[1])

width,height=616,480
contacts=(18,30,44,54,63,72,86)
paper='#1E1929'
gap=12
font=ImageFont.load_default(size=20)
small=ImageFont.load_default(size=17)
stills=[]
for f in range(120):
    with Image.open(frames/f'f{f:03d}.png') as im:
        assert im.size==(width,height)
        stills.append(im.convert('RGB'))
fast='--30fps' in sys.argv
out=frames/'loop-30.webp' if fast else ROOT/'loop.webp'
durations=[33,34,33]*40 if fast else [50]*120
stills[0].save(out,save_all=True,append_images=stills[1:],format='WEBP',
               duration=durations,loop=0,quality=84,method=4,minimize_size=False)
assert out.stat().st_size<5_000_000
with Image.open(out) as im:
    assert im.n_frames==120 and im.info['loop']==0
    for f in range(120):
        im.seek(f)
        im.load()
        assert im.info['duration']==durations[f]
print('WebP',out.stat().st_size,'bytes, 120 frames,',sum(durations),'ms, repeating')
if fast:sys.exit(0)

# Include the drag, the horizontal sweep, the airborne finish and the release.
rows=[
    ('OVERHEAD',12,15,16,17,18,19,20,21,23),
    ('HIGH SIDE',24,26,28,29,30,31,32,33,34),
    ('DIAGONAL',38,41,42,43,44,45,46,47,48),
    ('SWEEP',50,51,52,53,54,55,56,57,58),
    ('CIRCLE',58,59,61,62,63,64,65,66,67),
    ('THRUST',68,69,70,71,72,73,74,75,76),
    ('BIND',80,83,84,85,86,87,88,89,92),
]
w,h=385,300
sheet=Image.new('RGB',(9*(w+gap)+gap,7*(h+46+gap)+gap),paper)
draw=ImageDraw.Draw(sheet)
for i,(label,*times) in enumerate(rows):
    assert times[4]==contacts[i]
    for j,f in enumerate(times):
        x=gap+(w+gap)*j
        y=gap+(h+46+gap)*i
        sheet.paste(stills[f].resize((w,h),Image.Resampling.LANCZOS),(x,y))
        tone='#FFCF73' if j==4 else '#F5DFC8'
        draw.text((x+2,y+h+10),f'F{f:02d}',font=font,fill=tone)
        if j==4:
            draw.text((x+90,y+h+12),f'0{i+1}    {label}',font=small,fill=tone)
            draw.rectangle((x-2,y-2,x+w+1,y+h+1),outline=tone,width=2)
        draw.text((x+w-2,y+h+12),f'{f/20:.2f} s',anchor='rt',font=small,fill=tone)
sheet.save(ROOT/'sheet.png')
