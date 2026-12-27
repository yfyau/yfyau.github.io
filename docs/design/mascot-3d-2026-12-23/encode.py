"""Package the Blender renders using Pillow. Run with the system Python."""
import json
from pathlib import Path
from PIL import Image, ImageFilter, ImageDraw
from time import perf_counter
start=perf_counter()
root=Path(__file__).resolve().parent
tmp=root.parents[2]/'.local'/'bee23'
sheet=Image.new('RGBA',(2000,2000),'white')
for j in range(4):
    with Image.open(tmp/f'view{j}.png') as im:
        sheet.alpha_composite(im,(j%2*1000,j//2*1000))
sheet.convert('RGB').save(root/'turntable.png')
timeline=json.loads((tmp/'timeline.json').read_text())
assert len(timeline)==60
poses={f:Image.open(tmp/f'f{f}.png').convert('RGBA') for f in set(timeline)}
# Freeze stationary areas so that indirect-light noise never shimmers on the wings.
def mask(box):
    m=Image.new('L',(960,960))
    ImageDraw.Draw(m).rectangle(box,fill=255)
    return m.filter(ImageFilter.GaussianBlur(6))
hands=mask((296,422,659,628))
eyes=mask((349,248,647,386))
frames=[]
for f in timeline:
    frame=Image.composite(poses[f],poses[1],hands)
    if 35<=f<=41: frame=Image.composite(poses[f],frame,eyes)
    frames.append(frame)
target=root/'typing.webp'
times=[round(i*1000/30) for i in range(61)]
frames[0].save(target,save_all=True,append_images=frames[1:],duration=[b-a for a,b in zip(times,times[1:])],
               loop=0,quality=87,method=5,alpha_quality=100,kmin=100,kmax=190)
with Image.open(target) as im:
    assert im.n_frames==60 and im.info['loop']==0 and im.size==(960,960)
    ms=0
    for i in range(im.n_frames):
        im.seek(i)
        im.load()
        assert im.mode=='RGBA' and im.getpixel((0,0))[3]==0
        ms+=im.info['duration']
    assert ms==2000
print(target.name,target.stat().st_size,'bytes,',ms,'ms. Package seconds',round(perf_counter()-start,2))
