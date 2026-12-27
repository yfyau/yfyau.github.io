"""Run on seven.blend with -P hd-test/dusk.py. Only writes the two test PNGs."""
import bpy,sys,time
from mathutils import Vector
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parent
sc=bpy.context.scene
D=bpy.data.objects
cam=sc.camera
target=Vector((4.55,-2.38,4.37))
direction=Vector((-.123,1,.001)).normalized()
cam.location=target-94.8*direction
cam.rotation_quaternion=direction.to_track_quat('-Z','Y')
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
gate=np.array(cam.calc_matrix_camera(dg,x=1232,y=960)@cam.matrix_world.inverted())
def project(o):
    ob=o.evaluated_get(dg)
    v=np.empty(len(ob.data.vertices)*3,'f')
    ob.data.vertices.foreach_get('co',v)
    tr=gate@np.array(ob.matrix_world)
    pts=v.reshape(-1,3)@tr[:,:3].T+tr[:,3]
    return pts[:,:2]/pts[:,3:]*[616,480]
fighters=[o for c in ['Bee','Nightfall'] for o in bpy.data.collections[c].objects if o.type=='MESH']
fighters.extend(o for o in bpy.data.collections['Parry'].objects if o.name.startswith('Katana'))
fighters=[o for o in fighters if o.name!='December sun']+[D['Sash tail 0'],D['Sash tail 1']]
sys.dont_write_bytecode=True
sys.path.insert(0,str(out.parents[1]/'loop-seven-v5'))
from sweep import support
limits=[];covered=[]
for f in range(172):
    sc.frame_set(f)
    xy=np.vstack([project(o) for o in fighters if not o.hide_render])
    limits.append(np.r_[xy.min(0)+[616,480],[616,480]-xy.max(0)])
    for b in ['Night blade','Katana blade']:
        if min(support(project(D[b]),project(D['Eye.pupil.'+sd])) for sd in 'LR')<=0:covered.append((f,b))
print('Margins left bottom right top',np.min(limits,axis=0),'at',np.argmin(limits,axis=0),'pupils',covered)
print('Sun',project(D['December sun']).min(0),project(D['December sun']).max(0))
print('World',sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value)
assert np.min(limits)>10 and not covered
if '--bounds' in sys.argv:sys.exit(0)

def linear(hexcode):
    def convert(x):
        v=x/255
        return ((v+.055)/1.055)**2.4 if v>.04045 else v/12.92
    return tuple(convert(x) for x in bytes.fromhex(hexcode))+(1,)
def ramp(name,palettes):
    nodes=[n for n in bpy.data.materials[name].node_tree.nodes if n.type=='VALTORGB']
    for n,colors in zip(nodes,palettes,strict=True):
        for e,c in zip(n.color_ramp.elements,colors.split(),strict=True):
            e.color=linear(c)
ramp('gb sky',['a26172 593d68','d27058 ffa766 e3705e 87416a 222144'])
for i,colors in enumerate(['af6164 543955','854e63 423252','64415a 302944']):
    ramp('gb hill '+str(i),[colors])
for m in bpy.data.materials:
    if m.name.startswith('Bee gb ') and ('oak' in m.name or 'rail' in m.name):
        for n in m.node_tree.nodes:
            if n.type=='VALTORGB':
                for e in n.color_ramp.elements:
                    e.color=tuple(np.array(e.color)*[.49,.41,.62,1])
sun=bpy.data.materials['Winter sun'].node_tree.nodes.get('Emission')
if sun:sun.inputs[0].default_value=linear('ffce83')
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.36
for name,energy,rgb in [('Key',535,(1,.81,.62)),('Fill',230,(.64,.73,1)),('Rim',510,(.63,.74,1)),('Late sun',560,(1,.35,.14))]:
    light=D[name].data
    light.energy=energy
    light.color=rgb
p=bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type='OPTIX'
    p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in p.devices):sc.cycles.device='GPU'
except TypeError:pass
sc.cycles.samples=8;print("DEVICE",sc.cycles.device,"DENOISE",sc.cycles.use_denoising)
sc.render.resolution_percentage=200
sc.cycles.max_bounces=3
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.01
sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'

for f in (18,73):
    sc.frame_set(f)
    sc.render.filepath=str(out/f'F{f:03}.png')
    start=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print('HD',f,round(time.perf_counter()-start,2),flush=True)

