import bpy,sys,time
from mathutils import Vector
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parent
sc=bpy.context.scene
D=bpy.data.objects
cam=sc.camera
sc.render.resolution_x,sc.render.resolution_y=1232,960
sc.render.resolution_percentage=100
cam.data.lens=265
target=Vector((4.55,-2.38,4.18))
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
import json,os
dest=out
frames=dest/'frames'
frames.mkdir(exist_ok=True)
hits=[26,42,58,95,114,136,167]
effects={}
limits=[]
# Broaden the dying sparks about each shard centre, retaining the approved timing.
for o in fighters:
    if not o.name.startswith('Fleck'):continue
    for poly in o.data.polygons:
        vs=[o.data.vertices[i] for i in poly.vertices]
        centre=sum((v.co for v in vs),Vector())/len(vs)
        for v in vs:v.co=centre+(v.co-centre)*1.30
for f in range(212):
    sc.frame_set(f)
    pts=[]
    for o in fighters:
        if o.hide_render:continue
        xy=project(o)
        pts.append(xy)
        if o.name.startswith('Fleck'):
            px=xy*[1,-1]+[616,480]
            effects[str(f)]=[o.name,*np.floor(px.min(0)).astype(int).tolist(),*np.ceil(px.max(0)).astype(int).tolist()]
    xy=np.vstack(pts)
    limits.append(np.r_[xy.min(0)+[616,480],[616,480]-xy.max(0)])
print("Margins L B R T",np.min(limits,0),"at",np.argmin(limits,0),flush=True)
assert np.min(limits)>10
assert set(map(int,effects))=={h+i for h in hits for i in range(4)}
(dest/'effects.json').write_text(json.dumps(effects,indent=2))
p=bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type='OPTIX'
    p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in p.devices):sc.cycles.device='GPU'
except TypeError:pass
assert sc.cycles.device=='GPU' and any(d.use and d.type=='OPTIX' for d in p.devices)
sc.cycles.use_denoising=True
sc.cycles.samples=8;print("DEVICE",sc.cycles.device,"DENOISE",sc.cycles.use_denoising)
sc.render.resolution_percentage=100
sc.cycles.max_bounces=3
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.01
sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'

if '--bounds' in sys.argv:sys.exit(0)
for f in list(dict.fromkeys(hits+[h+i for h in hits for i in (1,2,3)]+[0,211]+list(range(212)))):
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
