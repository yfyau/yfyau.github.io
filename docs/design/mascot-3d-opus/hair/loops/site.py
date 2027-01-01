"""Run from repo root with python -B. Stage and check before replacing the four local files."""
from pathlib import Path
from hashlib import sha256
import json,struct,sys,runpy,shutil
from PIL import Image,ImageSequence
out=Path(__file__).resolve().parent
base=out.parents[1]
dest=Path('public/v2/mascot').resolve()
stage=out/'site'
stage.mkdir(exist_ok=True)
paths={'latte':('barista/pour.webp','hair/loops/pour.webp'),'parry':('gaming/swordsman-v11-plaid/hd/loop-hd.webp','hair/loops/boss/loop-hd.webp')}
loops=base/'site_loops.py'
video=base/'site_videos.py'
def timing(path):
    im=Image.open(path)
    times=[]
    for f in ImageSequence.Iterator(im):
        f.load()
        times.append((f.info['timestamp'],f.info['duration']))
    return im.size,im.info['loop'],times
def mp4(path):
    data=path.read_bytes()
    top={k:(at,h,n) for k,at,h,n in boxes(data,0,len(data))}
    assert top[b'moov'][0]<top[b'mdat'][0]
    at,h,n=top[b'moov']
    moov=data[at:at+n]
    assert moov.count(b'trak')==1 and b'vide' in moov and b'soun' not in moov
    assert b'avc1' in moov and moov[moov.index(b'avcC')+4:][:2]==bytes([1,100])
    def u32(k,i):return struct.unpack_from('>I',moov,moov.index(k)+i)[0]
    size=struct.unpack_from('>HH',moov,moov.index(b'avc1')+28)
    assert size==(924,692) and moov[moov.index(b'mdhd')+4]==0
    return size,u32(b'stsz',12),u32(b'mdhd',20)/u32(b'mdhd',16)
def check():
    for key,(old,new) in paths.items():
        a=timing(base/old)
        assert a==timing(base/new)
        print(key,a[0],len(a[2]),sum(x[1] for x in a[2]),flush=True)
        name=f'bee-{key}-loop.mp4'
        info=mp4(dest/name)
        print(name,info,flush=True)
        if (stage/name).exists(): assert info==mp4(stage/name)
        still=stage/f'bee-{key}-still.webp'
        if still.exists():assert Image.open(still).size==(924,693)
def build():
    raw=loops.read_bytes()
    changed=raw
    for key,(old,new) in paths.items():
        assert changed.count(old.encode())+changed.count(new.encode())==1
        changed=changed.replace(old.encode(),new.encode())
    code=changed.decode()
    split=code.index('\nfor name')
    select="\nLOOPS.pop('snowboard-carve')\n"
    ns={}
    exec(code[:split]+select,ns)
    ns['OUT']=stage.as_posix()+'/'
    exec(code[split:],ns)
    assert loops.read_bytes()==raw
    if raw!=changed: loops.write_bytes(changed)
    v=video.read_text()
    assert v.count('exec(code[:code.index')==1
    vns={'__file__':str(video),'__name__':'filtered'}
    exec(v.replace('], site)',"], site)\n    site['LOOPS'].pop('snowboard-carve')"),vns)
    vns['build_videos'](str(stage))
boxes=runpy.run_path(str(video))['boxes']
if sys.argv[-1]=='probe':
    for k in paths:print(k,mp4(dest/f'bee-{k}-loop.mp4'))
    sys.exit()
build()
check()
original={Path(x['Path']):x['Hash'].lower() for x in json.loads((out/'baseline.json').read_text())}
def digest(p):return sha256(p.read_bytes()).hexdigest()
for key in paths:
    for suffix in ('loop.mp4','still.webp'):
        name=f'bee-{key}-{suffix}'
        target=dest/name
        assert digest(target) in (original[target],digest(stage/name))
        shutil.copyfile(stage/name,target)
        original[target]=digest(stage/name)
        print(name,target.stat().st_size,original[target])
for path,value in original.items():
    if path.name.startswith(('bee-snowboard','bee-coding','bee-latte','bee-parry')):
        assert digest(path)==value,path

