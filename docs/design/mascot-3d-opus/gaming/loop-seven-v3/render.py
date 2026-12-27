"""Render all frames sequentially, or pass --frames 12,20,29. Use the saved framing."""
import bpy,sys,os,time
args=sys.argv[sys.argv.index('--')+1:]
out=os.path.abspath(args[0])
os.makedirs(out,exist_ok=True)
sc=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type='OPTIX'
    p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in p.devices):sc.cycles.device='GPU'
except TypeError:pass
sc.cycles.samples=3
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.01
sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
fr=map(int,args[args.index('--frames')+1].split(',')) if '--frames' in args else range(80)
if '--attacker' in args:
    # Isolate and enlarge the actual meshes from the same camera. No props or effects.
    names={o.name for o in bpy.data.collections['Nightfall'].objects}
    for ob in list(sc.objects):
        if ob is not sc.camera and (ob.name not in names or ob.name.startswith(
              ('Gold arc','Night arc','Skid.','Spray ','December sun','Flash centre'))):
            ob.visible_camera=False
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.cycles.samples=2
    sc.cycles.use_denoising=False
    sc.camera.data.dof.use_dof=False
    sc.camera.data.lens*=768/552
    sc.camera.data.shift_x=108/552
    sc.render.resolution_x,sc.render.resolution_y=736,640
    fr=[k+i for k in (12,20,29,36,42,48,57) for i in (-2,-1,0,1)]
for f in fr:
    start=time.time()
    sc.frame_set(f)
    sc.render.filepath=os.path.join(out,'f%03d.png'%f)
    bpy.ops.render.render(write_still=True)
    print('RENDER %d %.1fs'%(f,time.time()-start),flush=True)
