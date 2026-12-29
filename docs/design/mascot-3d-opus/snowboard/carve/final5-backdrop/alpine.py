import bpy,sys,math,random
from mathutils import Vector
from pathlib import Path
from math import sin,cos,pi
p=Path(__file__).resolve().parent
sc=bpy.context.scene
cam=sc.camera
sc.frame_set(21)
assert sc.render.threads==2 and cam.data.lens==58 and cam.data.sensor_fit=='AUTO'
cam.data.lens*=720/924
sc.render.resolution_x=924
sc.render.resolution_y=720
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
assert any(d.use for d in prefs.devices)
sc.cycles.device='GPU';sc.cycles.samples=80;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.01
sc.render.use_persistent_data=True
D=bpy.data.objects
D['Backdrop'].visible_camera=False
def col(h):
 return tuple(((v/255+.055)/1.055)**2.4 for v in bytes.fromhex(h))+(1,)
def gradient(nt,stops):
 n=nt.nodes.new;l=nt.links.new
 xyz=n('ShaderNodeSeparateXYZ');l(n('ShaderNodeTexCoord').outputs['Window'],xyz.inputs[0])
 r=n('ShaderNodeValToRGB');l(xyz.outputs[1],r.inputs[0]);a=r.color_ramp;a.interpolation='EASE'
 a.elements.remove(a.elements[1])
 for i,(y,h) in enumerate(stops):
  e=a.elements.new(1-y/720) if i else a.elements[0]
  e.position=1-y/720;e.color=col(h)
 return r.outputs[0]
def ray(x,y):return cam.matrix_world.to_quaternion()@Vector(((x-462)/1160,(360-y)/1160,-1))
def mesh(name,vs,fs):
 m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update()
 o=bpy.data.objects.new(name,m);sc.collection.objects.link(o)
 for k in ('shadow','diffuse','glossy','transmission','volume_scatter'):setattr(o,'visible_'+k,False)
 return o
z=41
def layer(name,points,h):
 global z
 z-=.03
 o=mesh(name,[cam.location+ray(x,y)*z for x,y in points],[list(range(len(points)))])
 mat=bpy.data.materials.new(name);mat.use_nodes=True;o.data.materials.append(mat)
 nt=mat.node_tree;em=nt.nodes.new('ShaderNodeEmission')
 if isinstance(h,str):em.inputs[0].default_value=col(h)
 else:nt.links.new(gradient(nt,h),em.inputs[0])
 nt.links.new(em.outputs[0],nt.nodes['Material Output'].inputs[0])
def smooth(a,n=3):
 for _ in range(n):a=[(x*t+u*(1-t),y*t+v*(1-t)) for (x,y),(u,v) in zip(a,a[1:]+a[:1]) for t in (.75,.25)]
 return a
def disk(x,y,r):return [(x+r*cos(i*pi/64),y+r*sin(i*pi/64)) for i in range(128)]
layer('Bluebird sky',[(-5,-5),(930,-5),(930,730),(-5,730)],[(0,'4b9bdd'),(137,'90d4f6'),(300,'ffebd5')])
layer('Sun',disk(748,102,54),[(48,'fffbea'),(156,'ffe0a0')])
for x,y,w in [(116,85,1),(600,121,.57),(858,69,.43)]:
 layer('Cloud',smooth([(x+w*a,y+w*b) for a,b in [(-78,9),(-64,-4),(-41,-3),(-33,-20),(-14,-24),(5,-20),(15,-6),(33,-14),(49,-9),(54,0),(75,0),(87,10)]]),[(y-22,'fffdf4'),(y+10,'d8efff')])
def ridge(points,h):
 layer('Ridge',smooth([(-250,540),(-240,220)]+points+[(1200,230),(1200,540)],2),h)
ridge([(-50,155),(110,246),(230,125),(318,204),(383,162),(522,258),(631,153),(706,223),(843,143),(960,201)],[(140,'daefff'),(290,'91bde5')])
def peak(x,y,w,h,light,blue):
 def pts(a):return [(x+i*w,y+j*h) for i,j in a]
 outline=[(-1.2,1),(-.57,.4),(-.45,.39),(-.06,.023),(0,-.01),(.065,.016),(.38,.29),(.48,.30),(1.21,1)]
 layer('Alpine peak',smooth(pts(outline+[ (0,1.3)]),2),blue)
 layer('Snow cap',smooth(pts(outline[1:-1]+[(.70,.51),(.33,.42),(.22,.54),(.04,.35),(-.13,.48),(-.18,.36),(-.55,.53),(-.47,.41)]),2),light)
 layer('Sunlit flank',smooth(pts([(0,.018),(.08,.045),(.37,.30),(.47,.31),(.66,.49),(.33,.41),(.22,.51),(.07,.35),(.16,.29)]),1),'d4e8fb')
peak(92,144,260,225,'fff7ee',[(155,'8cbce4'),(340,'5993c8')])
peak(798,178,240,205,'fff9f1',[(180,'8cbce4'),(365,'518ab8')])
ridge([(-30,212),(230,322),(508,283),(659,330),(990,196)],[(215,'629cc2'),(340,'397bac')])
rng=random.Random(7)
for i in range(74):
 x=i*13+rng.uniform(-5,5)
 y=305+27*sin((x-60)/260)-.045*abs(x-460)
 h=rng.uniform(16,54)
 layer('Fir',smooth([(x+a*h,y+b*h) for a,b in [(-.24,.25),(-.31,-.09),(-.11,-.47),(-.24,-.4),(-.025,-1.04),(0,-1.08),(.025,-1.04),(.24,-.4),(.11,-.47),(.31,-.09),(.24,.25)]],1),'367496' if i%3 else '437fa5')
ridge([(-60,247),(295,356),(540,338),(980,248)],[(254,'ebfaff'),(355,'9fcaed')])
# Physical snow surface at the original z=0 with bounce light and contact shadows.
floor=D['Ground'];floor.hide_render=True
def floorpt(x,y):
 v=ray(x,y);return cam.location-v*(cam.location.z/v.z)
edge=[floorpt(x,306+32*sin((x-65)/260)-.035*abs(x-460)) for x in range(-30,980,5)]
near=[floorpt(x,800) for x in range(-30,980,5)]
nn=len(edge)
slope=mesh('Piste',edge+near,[(i,i+nn,i+nn+1,i+1) for i in range(nn-1)])
slope.visible_diffuse=slope.visible_glossy=slope.visible_shadow=slope.visible_transmission=True
mat=floor.active_material.copy();slope.data.materials.append(mat)
nt=mat.node_tree;b=nt.nodes['Principled BSDF']
nt.links.remove(b.inputs['Alpha'].links[0]);b.inputs['Alpha'].default_value=1
nt.links.new(gradient(nt,[(270,'c4ebff'),(465,'83b3df'),(720,'cceafd')]),b.inputs['Base Color'])
b.inputs['Emission Strength'].default_value=.045
b.inputs['Subsurface Weight'].default_value=0
track=D['Ground track'].active_material.node_tree.nodes['Principled BSDF']
mix=track.inputs['Base Color'].links[0].from_node
for socket in mix.inputs:
 if socket.type=='RGBA' and not socket.is_linked:socket.default_value=col('7baada' if socket.default_value[0]>.5 else '5d93c9')
for i in ([21] if sys.argv[-1]=='still' else [0] if sys.argv[-1]=='test' else range(80)):
 sc.frame_set(i)
 out=p/'still.png' if sys.argv[-1]=='still' else p/'frames'/f'{i:03}.png'
 if out.exists() and sys.argv[-1]!='still':continue
 sc.render.filepath=str(out)
 bpy.ops.render.render(write_still=True)
 print('DONE',i,flush=True)

