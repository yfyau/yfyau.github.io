"""Render the animation from the saved scene, sharing exactly repeated poses."""
from pathlib import Path
import bpy, json, time
start=time.perf_counter()
out=Path(__file__).resolve().parents[3]/'.local'/'bee23'
out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for d in prefs.devices: d.use=d.type=='OPTIX'
scene.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
scene.cycles.samples=36
scene.render.use_persistent_data=True
scene.render.resolution_x=scene.render.resolution_y=960
poses={}
timeline=[]
for f in range(1,61):
    scene.frame_set(f)
    pose=tuple(round(x,6) for obj in scene.objects if obj.animation_data
               for row in obj.matrix_basis for x in row)
    pose+=tuple(round(k.value,6) for keys in bpy.data.shape_keys for k in keys.key_blocks)
    if pose not in poses:
        poses[pose]=f
        scene.render.filepath=str(out/f'f{f}.png')
        bpy.ops.render.render(write_still=True)
    timeline.append(poses[pose])
(out/'timeline.json').write_text(json.dumps(timeline))
print('Frames',timeline,'Unique poses',len(poses),'Seconds',time.perf_counter()-start)
