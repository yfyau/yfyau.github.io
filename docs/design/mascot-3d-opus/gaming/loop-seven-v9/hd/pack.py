"""Package 212 HD frames with Pillow 12.2. Stream to libwebp to limit memory."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat, _webp

root=Path(__file__).resolve().parent
src=root/'frames'
hits=[26,42,58,95,114,136,167]
effects=json.loads((root/'effects.json').read_text())
assert {int(k) for k in effects}=={h+i for h in hits for i in range(4)}
paths=[src/f'F{f:03}.png' for f in range(212)]
assert set(src.glob('*.png'))==set(paths)
hd=(1232,960)
small=(616,480)
def spark_pixels(frame,f):
    # The emission core is pale yellow (approximately 255,255,185).
    _, *box=effects[str(f)]
    patch=frame.crop(tuple(round(x*frame.width/hd[0]) for x in box))
    return sum(r>244 and g>205 and g-b>30 for r,g,b in patch.get_flattened_data())

def difference(a,b):
    return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3

# Compare the encoded exposures against the corresponding source, including
# the loop boundary. An exact hold may be coalesced by the WebP container.
def encode(size,name,quality):
    movie=root/name
    encoder=_webp.WebPAnimEncoder(size,0,0,False,3,5,False,False)
    references=[]
    for f,path in enumerate(paths):
        with Image.open(path) as frame:
            assert frame.size==hd and frame.mode=='RGB',(f,frame.size,frame.mode)
            frame.load()
            if size!=hd:frame=frame.resize(size,Image.Resampling.LANCZOS)
            thumb=frame.resize((154,120),Image.Resampling.BOX)
            references.append(thumb)
            stats=ImageStat.Stat(thumb.convert('L'))
            assert 55<stats.mean[0]<200 and stats.stddev[0]>25,(f,stats.mean,stats.stddev)
            if any(0 <= f-h < 3 for h in hits):
                count=spark_pixels(frame,f)
                assert count>20,(f,count)
            encoder.add(frame.getim(),50*f,False,quality,100,5)
    encoder.add(None,10600,False,quality,100,0)
    data=encoder.assemble('','','')
    tmp=movie.with_suffix('.part.webp')
    tmp.write_bytes(data)
    errors=[]; sparks=[]
    with Image.open(tmp) as anim:
        assert anim.size==size and anim.info['loop']==0
        elapsed=0
        for i in range(anim.n_frames):
            anim.seek(i)
            thumb=anim.convert('RGB').resize((154,120),Image.Resampling.BOX)
            if not i:first=thumb
            length=anim.info['duration']
            assert length>0 and length%50==0
            for j in range(length//50):
                f=elapsed//50+j
                if any(0 <= f-h < 3 for h in hits):
                    sparks.append((spark_pixels(anim.convert('RGB'),f),f))
                errors.append(difference(thumb,references[elapsed//50+j]))
            elapsed+=length
        print("Encoded spark minimum",min(sparks))
        assert len(sparks)==21 and min(sparks)[0]>20
        seam=difference(thumb,first)
        assert elapsed==10600 and len(errors)==212 and max(errors)<5 and seam<3
        print(name,anim.n_frames,elapsed,len(data),'max thumbnail error',max(errors),'seam',seam,flush=True)
    tmp.replace(movie)

def sheet():
    items=list(zip(hits,['01   OVERHEAD','02   HIGH SIDE','03   DIAGONAL','04   SWEEP','05   RISING GUARD','06   THRUST','07   BIND']))
    w,h=924,720
    g,head,label=24,96,56
    image=Image.new('RGB',(w*2+3*g,head+4*(h+label)+g),'#1d1628')
    draw=ImageDraw.Draw(image)
    font=ImageFont.load_default(size=24)
    draw.text((g,28),'SEVEN PARRIES   /   DUSK',fill='#ffcb84',font=ImageFont.load_default(size=36))
    draw.text((image.width-g,38),'1232 x 960     /     20 FPS     /     10.60 s',font=font,fill='#f6ddcf',anchor='rt')
    for i,(f,title) in enumerate(items):
        x,y=g+(w+g)*(i%2),head+(h+label)*(i//2)
        if i==6:x=(image.width-w)//2
        with Image.open(paths[f]) as frame:
            image.paste(frame.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+h+11),title,font=font,fill='#f9e5db')
        draw.text((x+w,y+h+11),f'F{f:03}',font=font,fill='#ffcb84',anchor='rt')
    image.save(root/'sheet-hd.png')

if __name__=='__main__':
    sheet()
    encode(small,'loop-616.webp',85)
    encode(hd,'loop-hd.webp',93)

