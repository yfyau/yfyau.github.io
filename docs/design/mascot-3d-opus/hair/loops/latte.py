import bpy,sys,hashlib,runpy
from pathlib import Path
out=Path(__file__).resolve().parent
base=out.parents[1]
sys.dont_write_bytecode=True
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
driver=base/'barista/barista_render.py'
signature=' '.join(map(digest,[Path(__file__),out.parent/'apply.py',base/'coding/v9/typing.blend',Path(bpy.data.filepath),driver]))
frames=out/'latte'
frames.mkdir(exist_ok=True)
hair=runpy.run_path(str(out.parent/'apply.py'))
hair['apply_hair']()
sys.argv=['blender','--',str(frames),'--samples','80']
ns={'__file__':str(driver)}
exec(driver.read_text().split('for f in fr:')[0],ns)
sc=bpy.context.scene
for f in range(100):
    dest=frames/f'f{f:03}.png'
    receipt=dest.with_suffix('.sha256')
    if receipt.exists():
        assert receipt.read_text()==signature+' '+digest(dest)
        continue
    sc.frame_set(f)
    hair['verify_hair']()
    sc.render.filepath=str(frames/'pending.png')
    bpy.ops.render.render(write_still=True)
    Path(sc.render.filepath).replace(dest)
    receipt.write_text(signature+' '+digest(dest))
    print('DONE',f,flush=True)
