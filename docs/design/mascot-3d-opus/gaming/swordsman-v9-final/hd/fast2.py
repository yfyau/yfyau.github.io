"""Retime the rendered HD frames: shorter exposures during the seven strikes. No re-render."""
from pathlib import Path
from PIL import Image, ImageChops, ImageStat, _webp

root=Path(__file__).resolve().parent
strikes=[(21,26),(38,42),(54,58),(86,95),(110,114),(133,136),(163,167)]  # REPORT.md attack intervals
STRIKE_MS,BASE_MS=30,50
# Second speed-up (owner): everything 1.5x again, the cut 4 wind-up (F063-085) a further 1.5x.
exact=[(STRIKE_MS if any(a<=f<b for a,b in strikes) else BASE_MS)/1.5/(1.5 if 63<=f<86 else 1) for f in range(212)]
stamp=[round(sum(exact[:f])) for f in range(213)]
dur=[b-a for a,b in zip(stamp,stamp[1:])]

def encode(size,name,quality):
    enc=_webp.WebPAnimEncoder(size,0,0,False,3,5,False,False)
    refs=[];t=0
    for f in range(212):
        with Image.open(root/'frames'/f'F{f:03}.png') as im:
            frame=im.convert('RGB') if size==im.size else im.convert('RGB').resize(size,Image.Resampling.LANCZOS)
        refs.append(frame.resize((154,120),Image.Resampling.BOX))
        enc.add(frame.getim(),t,False,quality,100,5);t+=dur[f]
    enc.add(None,t,False,quality,100,0)
    (root/name).write_bytes(enc.assemble('','',''))
    with Image.open(root/name) as a:
        assert a.n_frames==212 and a.info['loop']==0
        for f in range(212):
            a.seek(f);thumb=a.convert('RGB').resize((154,120),Image.Resampling.BOX)
            assert a.info['duration']==dur[f] and a.info['timestamp']==sum(dur[:f]),f
            assert sum(ImageStat.Stat(ImageChops.difference(thumb,refs[f])).mean)/3<5,f
    print(name,212,'frames',t,'ms',(root/name).stat().st_size,'bytes')

encode((616,480),'loop-616-fast2.webp',85)
encode((1232,960),'loop-hd-fast2.webp',93)
print('cut4 wind-up ms',stamp[86]-stamp[63],'strike ms',sorted({dur[f] for a,b in strikes for f in range(a,b)}))
