"""Compare all matched poses, using the two saved cameras and evaluated meshes."""
import bpy
import sys,os
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from seven import *
from sweep import projection,image
import seven

def dimensions(path):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path),load_ui=False)
    sc=bpy.context.scene
    sc.frame_set(0)
    camera=projection(sc)
    D=bpy.data.objects
    result=[]
    for f in range(80):
        sc.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        def get(n):
            ob=D[n].evaluated_get(dg)
            return ap(np.array(ob.matrix_world),bee_rig.co(ob))
        def project(x):
            return image(np.c_[x,np.ones(len(x))]@camera.T)
        def span(names):
            uv=project(np.vstack([get(n) for n in names]))
            return np.ptp(uv[:,1])
        bee=span(['Shoe.L','Shoe.R','Antenna.L','Antenna.R','Head','Hair'])
        attacker=span(['Boot 0','Boot 1','Hat'])
        w=np.array(D['Katana hilt'].matrix_world)
        blade=ap(np.linalg.inv(w),get('Katana blade'))
        tip=blade[blade[:,1]>blade[:,1].max()-.0001].mean(0)
        butt=min(ap(np.linalg.inv(w),get('Katana '+n))[:,1].min() for n in ('guard','hilt'))
        projected=project(ap(w,[[0,butt,0],tip]))
        size=np.linalg.norm(projected[1]-projected[0])
        result.append([bee,size,size/bee,attacker,bee/sc.render.resolution_x])
    return np.array(result)

old=dimensions(os.path.join(ROOT,'..','loop-seven-v3','seven.blend'))
new=dimensions(os.path.join(ROOT,'seven.blend'))
for label,i in [('Bee height',0),('Overall sword',1),('Sword / bee',2),('Attacker height',3),('Bee height / width',4)]:
    ratios=new[:,i]/old[:,i]
    print(f'{label} F00 {old[0,i]:.4f} -> {new[0,i]:.4f}    ratios min {ratios.min():.5f}, '
          f'mean {ratios.mean():.5f}, max {ratios.max():.5f}',flush=True)
    if i==4:
        assert ratios[0]>=1.18 and new[0,4]>=.417
        assert new[0,3]>1.08*new[0,0]
    if i==0:assert np.all((ratios>1.15)&(ratios<1.25))
    if i==2:assert np.all(abs(ratios-.8)<.025)
# Test shortening the handle while retaining the original grip rolls and elbow poles.
# The guard, collar and pommel already fit closely against the two fists.
for space in (.96,.90,.78,.64):
    seven.SPACE=space
    w,arms=blade_fit(BEE_FIT,SWIVEL)
    degrees=[]
    for sd,arm in arms.items():
        normal=arm['R']@unit((bb.WR-bb.EL)*mirror(sd))
        degrees.append(math.degrees(math.acos(np.clip(normal@arm['v'],-1,1))))
    print('Fist spacing %.2f    wrist L %.2f   R %.2f'%(space,*degrees))
