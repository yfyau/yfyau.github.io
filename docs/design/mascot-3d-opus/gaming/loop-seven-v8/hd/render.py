"""Run in Blender on seven.blend. Final filenames are published only after a complete render."""
from pathlib import Path
import json, os
dest=Path(__file__).resolve().parent
look=dest.parent/'hd-test/dusk.py'
settings,sep,_=look.read_text(encoding='utf-8-sig').partition('for f in (18,73):')
assert sep
exec(compile(settings,str(look),'exec'),dict_:=dict(__file__=str(look),__name__='__main__'))
globals().update({k:v for k,v in dict_.items() if not k.startswith('__')})
frames=dest/'frames'
frames.mkdir(exist_ok=True)
hits=[18,28,39,66,73,80,112]
effects={}
for f in range(172):
    sc.frame_set(f)
    for obj in fighters:
        if obj.name.startswith('Spray ') and not obj.hide_render:
            xy=project(obj)*[1,-1]+[616,480]
            effects[str(f)]=[obj.name,*np.floor(xy.min(0)).astype(int).tolist(),*np.ceil(xy.max(0)).astype(int).tolist()]
print('Effects',effects,flush=True)
(dest/'effects.json').write_text(json.dumps(effects,indent=2))
for f in list(dict.fromkeys(hits+[h+i for h in hits for i in (1,2,3)]+[0,171]+list(range(172)))):
    final=frames/f'F{f:03}.png'
    if final.is_file():
        with final.open('rb') as fp:
            header=fp.read(24)
            fp.seek(-12,2)
            if header[16:24]==b'\x00\x00\x04\xd0\x00\x00\x03\xc0' and fp.read()[4:8]==b'IEND':
                print('SKIP',f,flush=True)
                continue
    sc.frame_set(f)
    tmp=frames/f'F{f:03}.part.png'
    sc.render.filepath=str(tmp)
    start=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp,final)
    print('HD',f,round(time.perf_counter()-start,2),flush=True)
