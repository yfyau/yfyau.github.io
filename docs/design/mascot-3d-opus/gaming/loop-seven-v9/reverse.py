"""Optional reverse camera for the right hip detail. Run against the saved scene."""
import bpy
from pathlib import Path
from mathutils import Vector
sc=bpy.context.scene
sc.render.resolution_x=sc.render.resolution_y=400
cam=sc.camera
cam.data.lens=85
sc.render.use_persistent_data=True
sc.cycles.samples=1
sc.cycles.max_bounces=2
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
out=Path(__file__).resolve().parent/'frames'
for f in (72,78,87,95):
    sc.frame_set(f)
    center=bpy.data.objects['Coat'].matrix_world.translation+Vector((-.32,0,.53))
    cam.location=center+Vector((-6.2,10,2.3))
    cam.rotation_quaternion=(center-cam.location).to_track_quat('-Z','Y')
    sc.render.filepath=str(out/('reverse%d.png'%f))
    bpy.ops.render.render(write_still=True)
