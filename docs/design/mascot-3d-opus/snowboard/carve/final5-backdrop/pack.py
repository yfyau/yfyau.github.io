from pathlib import Path
from PIL import Image,ImageDraw,ImageStat,ImageChops,ImageFont
import json,shutil
p=Path(__file__).resolve().parent
def stamps(im):
 out=[]
 for i in range(im.n_frames):
  im.seek(i);im.load();out.append((im.info['timestamp'],im.info['duration']))
 return out
with Image.open(p.parent/'final4'/'carve.webp') as src:
 timing=stamps(src)
 assert len(timing)==80 and sum(t for _,t in timing)==4000
 loop=src.info['loop']
frames=[]
for i in range(80):
 with Image.open(p/'frames'/f'{i:03}.png') as im:
  assert im.size==(924,720)
  frames.append(im.convert('RGB'))
shutil.copyfile(p/'frames/021.png',p/'still.png')
out=p/'carve-wide.webp'
frames[0].save(out,save_all=True,append_images=frames[1:],quality=95,method=5,duration=[t for _,t in timing],loop=loop)
sheet=Image.new('RGB',(1872,1512),'#14283d')
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',18)
errors=[]
with Image.open(out) as im:
 assert im.size==(924,720) and im.info['loop']==loop and stamps(im)==timing
 for i,ref in enumerate(frames):
  im.seek(i);rgb=im.convert('RGB')
  err=ImageStat.Stat(ImageChops.difference(rgb,ref)).mean
  assert max(err)<4,(i,err)
  errors.append(max(err))
  selected=[0,21,40,61]
  if i in selected:
   j=selected.index(i);x=8+(j%2)*932;y=6+(j//2)*752
   draw.text((x,y),f'F{i:03}',font=font,fill='white');sheet.paste(rgb,(x,y+22))
sheet.save(p/'sheet.png')
print('verified',len(timing),sum(t for _,t in timing),loop,max(errors),out.stat().st_size)
(p/'audit.json').write_text(json.dumps(dict(timing=timing,errors=errors,quality=95,loop=loop),indent=1))
