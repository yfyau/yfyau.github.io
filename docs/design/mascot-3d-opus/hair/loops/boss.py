"""Run on seven.blend with -- hd. Keep all v11 receipt and pose checks."""
import sys,runpy,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
output=Path(__file__).resolve().parent
master=output.parents[1]
source11=master/'gaming/swordsman-v11-plaid/render.py'
hair_module=runpy.run_path(str(output.parent/'apply.py'))
hair_pin=hashlib.sha256(b''.join(p.read_bytes() for p in
    [Path(__file__),output.parent/'apply.py',master/'coding/v9/typing.blend'])).digest()
script=source11.read_text()
def edit(old,new):
    global script
    assert script.count(old)==1
    script=script.replace(old,new)
edit("hd=out11/'hd'", "hd=output/'boss'\nhair_module['apply_hair']()")
edit('+render11.read_bytes()', '+hair_pin+render11.read_bytes()')
edit(' save10(i)',""" hair_module['verify_hair']()
 xyhair=project(bpy.data.objects['Hair'])
 results[i]['hair']=[xyhair.min(0).tolist(),xyhair.max(0).tolist()]
 save10(i)""")
__file__=str(source11)
exec(script)
