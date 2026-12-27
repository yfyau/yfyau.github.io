"""Pack Blender renders. Run with Pillow in the v9 directory."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
def frame(f):
    with Image.open('frames/f%03d.png'%f) as im:return im.convert('RGB')
def pack(name,func):
    frames=[func(frame(f)) for f in range(212)]
    frames[0].save(name+'.webp',save_all=True,append_images=frames[1:],loop=0,duration=50,quality=89,method=4)
def label(im,text):
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((8,8,58,30),4,fill='#251931')
    d.text((15,12),text,fill='#ffdcad',font=ImageFont.load_default(14))
    return im
def sheet():
    im=Image.new('RGB',(7*506,788))
    for i,f in enumerate([19,36,51,78,106,129,159,26,42,58,95,114,136,167]):
        im.paste(label(frame(f),'F%03d'%f),(i%7*506,i//7*394))
    im.save('sheet.png')
    im=Image.new('RGB',(1600,800))
    for i,f in enumerate([72,78,87,95]):
        im.paste(label(frame(f).crop((235,160,435,360)).resize((400,400),Image.Resampling.LANCZOS),'F%03d'%f),(400*i,0))
        with Image.open('frames/reverse%d.png'%f) as reverse:
            im.paste(label(reverse.convert('RGB'),'F%03d'%f),(400*i,400))
    im.save('cut4.png')
sheet()
if Path('frames/f211.png').exists():
    pack('loop',lambda im:im)
    pack('face',lambda im:im.crop((49,126,241,318)).resize((480,480),Image.Resampling.LANCZOS))
