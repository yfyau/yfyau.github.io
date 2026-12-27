"""Compare loop dimensions at matching fractions of their duration, using the two saved cameras and evaluated meshes."""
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
    for f in range(LAST):
        sc.frame_set(round(f*(sc.frame_end+1)/LAST))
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
        lip=ap(np.linalg.inv(w),get('Katana honeycomb'))[:,1].max()
        hilt=np.linalg.norm(np.diff(project(ap(w,[[0,butt,0],[0,lip,0]])),axis=0))
        result.append([bee,size,size/bee,attacker,bee/sc.render.resolution_x,
                       bee/attacker,hilt/bee,size/hilt-1])
    return np.array(result)


old=dimensions(os.path.join(ROOT,'..','loop-seven-v4','seven.blend'))
new=dimensions(os.path.join(ROOT,'seven.blend'))
for i,label in enumerate(('Bee height','Sword length','Sword / bee','Opponent height',
                          'Bee / width','Bee / opponent','Hilt / bee','Blade / hilt')):
    ratios=new[:,i]/old[:,i]
    print(f'{label} F00 {old[0,i]:.5f} to {new[0,i]:.5f} ({ratios[0]:.4f}x), '
          f'ratios min {ratios.min():.5f}, mean {ratios.mean():.5f}, max {ratios.max():.5f}',flush=True)

assert new[0,4]>.43 and new[0,4]>old[0,4]
assert abs(new[0,5]-1)<.055 and new[0,5]>old[0,5]
for i,target in ((2,.90),(6,.80)):
    ratios=new[:,i]/old[:,i]
    assert abs(ratios.mean()-target)<.035 and abs(ratios[0]-target)<.04
