import sys, bpy, runpy
from pathlib import Path
folder=Path(__file__).resolve().parent
base=folder.parent
hair=runpy.run_path(str(folder/'apply.py'))
sc=bpy.context.scene
def latte():
    driver=base/'barista/barista_render.py'
    for state in ('before','after'):
        if state=='after':
            hair['apply_hair']()
            for f in (0,32,64,94,99):
                sc.frame_set(f)
                hair['verify_hair']()
        sys.argv=['blender','--',str(folder),'--frames','94','--samples','80','--name','latte-'+state]
        runpy.run_path(str(driver))
if Path(bpy.data.filepath).name=='barista.blend': latte()

def boss():
    plaid=base/'gaming/swordsman-v11-plaid/plaid.py'
    sys.argv=['blender','--','hd']
    ns={'__file__':str(plaid),'__name__':'__main__'}
    exec(plaid.read_text().split('sequence=[51,137]')[0],ns)
    def save(f):
        assert ns['results'][f]['seat'] and not ns['results'][f]['bad']
        assert all(ns['results'][f]['clearEyeRays'])
        for state in (('before','after') if f==0 else ('after',)):
            if state=='after':
                if f==0: hair['apply_hair']()
                hair['verify_hair']()
            if f==0:
                sc.render.filepath=str(folder/f'boss-{state}.png')
                bpy.ops.render.render(write_still=True)
    ns.update(sequence=[0,51,137,211],savehd=save)
    driver=ns['driver11']
    exec(driver[driver.index('tail=motion_source10'):],ns)

if Path(bpy.data.filepath).name=='seven.blend': boss()

def snow():
    driver=base/'snowboard/carve/final5-backdrop/alpine.py'
    exec(driver.read_text().split('for i in ([21]')[0],{'__file__':str(driver)})
    assert sc.render.resolution_x==924 and sc.render.resolution_y==720
    for state in ('before','after'):
        if state=='after':
            hair['apply_hair']()
            for f in (0,21,40,60,79):
                sc.frame_set(f)
                hair['verify_hair']()
        sc.frame_set(21)
        sc.render.filepath=str(folder/f'snow-{state}.png')
        bpy.ops.render.render(write_still=True)

if Path(bpy.data.filepath).name=='carve_ride.blend': snow()
