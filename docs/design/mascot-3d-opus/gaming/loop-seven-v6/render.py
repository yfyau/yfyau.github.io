"""Render all frames sequentially, or pass --frames 18,30,44. Use the saved framing."""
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
sc.cycles.samples=1
sc.render.resolution_percentage=82
sc.cycles.max_bounces=3
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.01
sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
fr=list(map(int,args[args.index('--frames')+1].split(','))) if '--frames' in args else range(sc.frame_start,sc.frame_end+1)
first=[18,28,39,66,73,80,112,14,60,106,129,0,122]
for f in [i for i in first if i in fr]+[i for i in fr if i not in first]:
    start=time.time()
    sc.frame_set(f)
    sc.render.filepath=os.path.join(out,'f%03d.png'%f)
    bpy.ops.render.render(write_still=True)
    print('RENDER %d %.1fs'%(f,time.time()-start),flush=True)

