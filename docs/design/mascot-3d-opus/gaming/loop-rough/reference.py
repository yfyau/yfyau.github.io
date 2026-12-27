"""Read numerical targets only. Leave the clash scene loaded, with its effects."""
import os,sys,bpy
sys.dont_write_bytecode=True
from motion import *

def read():
    targets,feet={},{}
    for k in [0,18,40,56,32]:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(STILLS,'F%02d.blend'%k)),load_ui=False)
        D=bpy.data.objects
        P=D['BeeRig'].pose.bones
        feet[k]={s:np.array(P['foot.'+s].head,dtype=float) for s in AX}
        tails=[]
        for i in range(2):
            v=bee_rig.co(D['Sash tail %d'%i])
            if k==18:
                v=v.reshape(15,4,3).transpose(1,0,2)
            else:
                v=v.reshape(11,-1,3)
            tails.append(v)
        targets[k]=dict(
            camera=np.array(bpy.context.scene.camera.matrix_world),
            lens=bpy.context.scene.camera.data.lens,
            pose={p.name:np.array(p.matrix) for p in P},
            rot={p.name:p.rotation_quaternion.copy() for p in P},
            loc={p.name:p.location.copy() for p in P},
            sword=np.array(D['Katana blade'].matrix_world),
            eye=[D['Eye.pupil.L'].data.shape_keys.key_blocks[n].value for n in ('side','foe')],
            enemy=np.array(D['Enemy blade'].matrix_world) if k in (32,40) else None,
            knot=np.array(D['Sash knot'].bound_box).mean(0),
            tails=tails)
    targets[80],feet[80]=targets[0],feet[0]
    shoe={s:bee_rig.co(D['Shoe.'+s])-np.array(P['foot.'+s].bone.head_local) for s in AX}
    return targets,feet,shoe
