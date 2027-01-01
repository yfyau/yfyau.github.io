"""Use v11's compositing, timing, WebP encoder and decoded frame checks."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageSequence,_webp
out=Path(__file__).resolve().parent
base=out.parents[1]
plaid=base/'gaming/swordsman-v11-plaid'
sys.path.insert(0,str(plaid))
from sparks import P,HITS,effect
root=out/'boss'
src=(plaid/'deliver.py').read_text()
exec(src[src.index('def composite'):src.index("if __name__")])
for i in range(212):
    f=root/'frames'/f'F{i:03}.png'
    a,b=[json.loads(x.with_suffix('.json').read_text()) for x in (f,plaid/'hd/frames'/f.name)]
    assert a['sha']==hashlib.sha256(f.read_bytes()).hexdigest()
    if i==0: signature=a['signature']
    assert signature==a['signature']!=b['signature']
    for k in ('uv','camera','seat','bad','clearEyeRays','motion_digest10','sash','box'):
        assert a[k]==b[k],(i,k,a[k],b[k])
exec(src[src.index(' src=(P.parent'):src.index(' original=timing')].replace('\n ','\n').lstrip())
assert timing(master,(1232,960))==timing(plaid/'hd/loop-hd.webp',(1232,960))
