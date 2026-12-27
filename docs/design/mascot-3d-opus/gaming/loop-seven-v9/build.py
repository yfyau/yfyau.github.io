"""Build the 212-frame loop from the approved splines and the existing bee rig."""
import bpy,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
out=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(out),str(out.parent/'loop-seven-v5'),str(out.parent/'f18-test-v2')]
from retarget import *
bpy.ops.wm.open_mainfile(filepath=str(out.parent/'loop-seven-v8/seven.blend'))
D=bpy.data.objects
from mathutils import Matrix,Vector
sc=bpy.context.scene
sc.frame_end=N-1
rig=D['BeeRig']
P=rig.pose.bones
hero=[D[k] for k in ['Katana blade','Katana guard','Katana hilt','Katana honeycomb','Sash tail 0','Sash tail 1']]
B=hero[0]
A=D['Night blade']
def verts(o):return np.array([v.co[:] for v in o.data.vertices])
def cloud(o):
    v=verts(o)
    return v,[a.vertices[:] for a in o.data.polygons]
av,af=cloud(A)
bv,bf=cloud(B)
def tree(v,faces):return BVHTree.FromPolygons(v,faces)
def apply(M,v):return v@M[:3,:3].T+M[:3,3]
def raw_ring(v,y):
    yy=v[:,1]
    stations=np.unique(yy)
    return np.array([np.interp(y,stations,[v[yy==a,i].mean() for a in stations]) for i in range(3)])
from functools import lru_cache
@lru_cache(None)
def station(enemy,y):return raw_ring(av if enemy else bv,y)
def ring(v,y):return station(v is av,y)
print('blade dimensions',bv.min(0),bv.max(0))

# Sample only the bee and its props. Use the rising guard for the fifth cut.
timeline=np.interp(F,[0,*hits,178,212],[0,18,28,39,66,73,80,112,122,172])
mask=(F>=105)&(F<=123)
timeline[mask]=10+3.8*window(105,113,114,123)[mask]
# Original quaternion keys can be antipodal. Never evaluate their component
# splines between frames. Interpolate the aligned rotations on the unit sphere.
def interpolate(a,b,x):
    l,q,s=a.decompose()
    m,r,t=b.decompose()
    if q.dot(r)<0:r.negate()
    return Matrix.LocRotScale(l.lerp(m,x),q.slerp(r,x),s.lerp(t,x))
@lru_cache(None)
def source_pose(frame):
    sc.frame_set(frame)
    return {b.name:b.matrix_basis.copy() for b in P},[o.matrix_basis.copy() for o in hero]
poses=[]
for t0 in timeline:
    i=int(t0)
    bones,items=source_pose(i)
    other,props=source_pose(min(i+1,172))
    poses.append(({k:interpolate(v,other[k],t0-i) for k,v in bones.items()},
                  [interpolate(a,b,t0-i) for a,b in zip(items,props)]))
# Seat the hilt slightly farther through the fist during the guard change.
# The first blade ring otherwise grazes the glove at the heel.
seat=.032*(window(13,16,22,25)+window(58,59,65,68)+window(105,108,119,123)+window(147,150,161,165)+window(179,182,194,200))
for f,(_,parts) in enumerate(poses):
    for m in parts[:4]:m.translation+=m.to_3x3().col[1]*seat[f]
# Smooth the existing recoil step without touching the upper-body timing.
for name in [b.name for b in P if b.name.startswith(('thigh.','shin.','foot.'))]:
    original=[bones[name] for bones,_ in poses]
    for f,(bones,_) in enumerate(poses):
        neighbours=interpolate(original[(f-1)%N],original[(f+1)%N],.5)
        bones[name]=interpolate(original[f],neighbours,.36)
targets={}
points={}
binding=list(range(167,179))
contacts=hits[:-1]+binding
# Choose interior stations, then find first surface contact along depth.
for f in contacts:
    M=np.array(poses[f][1][0])
    v=apply(M,bv)
    best=1e9
    for g in np.arange(2.72,4.04,.045):
        pos=base[f]+H[f]+size*axes[f]@ring(av,g)
        for h in np.arange(2.54,4.15,.045):
            target=apply(M,ring(bv,h))
            delta=target-pos
            cost=np.linalg.norm(delta*[1,.18,6])+.22*abs(g-3.51)+.1*abs(h-3.54)
            if cost<best:best=cost;off=delta;here=target
    bvh=tree(v,bf)
    def overlap(y):
        points=av@axes[f].T*size+base[f]+H[f]+off+[0,y,0]
        return bool(bvh.overlap(tree(points,af)))
    lo,hi=0.,1.
    assert overlap(lo) and not overlap(hi),f
    for _ in range(22):
        mid=(lo+hi)/2
        if overlap(mid):lo=mid
        else:hi=mid
    off[1]+=hi+.000015
    points[f]=here
    targets[f]=off
    print('target',f,here.round(2),off.round(3))
for f in [0,14,36,51,70,86,106,125,151,194,212]:targets[f]=np.zeros(3)
knots=sorted(targets)
for l,r0 in zip(knots,knots[1:]):
    x=smooth((F[l:r0]-l)/(r0-l))
    base[l:r0]+=targets[l]+x[:,None]*(targets[r0]-targets[l])
for strike in [*hits[:-1],178]:
    base[:,1]+=.7*window(strike,strike+1,strike+2,strike+7)
base[:,1]+=1.05*window(95,98,100,105)
base[:,1]+=.52*window(108,112,113,114)
base[:,1]+=.85*window(128,132,135,136)
feet=feet()
for f in F:
    for i in (0,1):
        socket=base[f]+size*spine[f]@np.array([.11,-.266,0] if not i else [-.11,.266,0])
        d=np.linalg.norm(feet[i,f]-socket)
        assert d<size*3.13,("leg out of range",f,i,d)

def blade(f):
    m=np.eye(4)
    m[:3,:3]=axes[f]*size
    m[:3,3]=base[f]+H[f]
    return Matrix(m)
sc.frame_set(0)
night=bpy.data.collections['Nightfall']
for o in [*hero,rig,*night.objects]:
    o.animation_data_clear()
    if o.name.startswith(('Gold arc','Night arc','Flash','Skid','Spray')):o.hide_render=True
for k in ('Contact glow','Impact star','Spark light'):
    D[k].hide_render=True
exec((out/'dusk.py').read_text(encoding='utf-8-sig'))
cam=sc.camera
cam.location=(4.42,-98,4.22)
cam.rotation_quaternion=Vector((0,1,0)).to_track_quat('-Z','Y')
cam.data.lens=242
sc.render.resolution_x=506
sc.render.resolution_y=394
sc.render.resolution_percentage=100
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
def key(o,k,t):o.keyframe_insert(data_path=k,frame=float(t))
def transform(o,m,t):
    loc,rot,scale=m.decompose()
    if rot.dot(o.rotation_quaternion)<0:rot.negate()
    o.rotation_mode='QUATERNION'
    o.location=loc
    o.rotation_quaternion=rot
    o.scale=scale
    for k in ('location','rotation_quaternion','scale'):key(o,k,t)
# Transport sleeve frames along the limb instead of rebuilding roll from a
# fixed world axis, which is singular when a limb points straight down.
def transport(directions):
    result=[Matrix(p.S.swing_to(p.Z,directions[0])).to_quaternion()]
    for a,b in zip(directions,directions[1:]):
        result.append(Vector(a).rotation_difference(Vector(b))@result[-1])
    gap=result[-1].rotation_difference(result[0])
    if gap.w<0:gap.negate()
    correction=gap.angle*np.sign(gap.z)
    return [np.array(q.to_matrix()@Matrix.Rotation(correction*f/N,3,'Z')) for f,q in enumerate(result)]
frames={}
for i,g in enumerate(p.GRIPS):
    for names,dir0 in [(('Upper','Pauldron','Braid'),E[:,i]-sockets[:,i]),
                       (('Lower','Cuff','Binding','Bracer'),H+size*g*u-E[:,i])]:
        rotations=transport(unit(dir0))
        for name in names:frames[name+' '+str(i)]=rotations
def send(o,m,f):
    a0=m.copy()
    if o.name in frames:a0[:3,:3]=frames[o.name][f]
    a0[:3]*=size
    a0[:3,3]+=base[f]
    transform(o,Matrix(a0),f)
def scale(o,k,v,f):
    o.scale=np.array(v)*size
    key(o,k,f)
# Breathing, pre-contact eye tension and a damped double antenna response.
beat=sum(window(h-4,h-1,h+2,h+5) for h in hits)
breath=np.sin(F*6*np.pi/N)
aim=base+tip
look=np.interp(aim[:,2],[0,3.4,5.9,9.2],[-1,-.4,.25,1])
look=np.convolve(np.pad(look,2,mode='edge'),[.12,.2,.36,.2,.12],'valid')
look[-1]=look[0]
blink=window(69,71,72,74)+window(193,195,196,198)
relax=window(179,192,199,212)
def shape(o,name,delta,values):
    if not o.data.shape_keys:o.shape_key_add(name='Basis')
    k=o.shape_key_add(name=name,from_mix=False)
    k.slider_min=-1
    k.data.foreach_set('co',np.ascontiguousarray(verts(o)+delta,dtype='f').ravel())
    for f in F:
        k.value=values[f]
        key(k,'value',f)
for side in 'LR':
    for part in ['lash','white','pupil']:
        o=D['Eye.'+part+'.'+side]
        o.data.shape_keys.animation_data_clear()
        v=verts(o)
        z=np.zeros_like(v)
        z[:,2]=-(v[:,2]-3.41)
        shape(o,'Focus',z,.59*beat+.94*blink-.045*relax)
        if part=='pupil':
            shape(o,'Track',np.array([0,-.015,.124]),look*(1-blink)*(1-.45*beat))
            shape(o,'Depth',np.array([.043,0,0]),np.clip((aim[:,0]-6)/6,-1,1)*(1-blink))
    shape(D['Brow.'+side],'Set',np.array([0,-.012,-.067]),beat-.5*relax)
v=verts(D['Mouth'])
shape(D['Mouth'],'Press',np.column_stack((-.54*v[:,0],np.full(len(v),-.015),-.76*(v[:,2]-2.81))),beat-.32*relax)
spring=[]
x=vel=0
for j in range(N*2):
    f=j%N
    vel=.71*vel+.26*(.21*beat[f]+.047*look[f]+.032*breath[f]-x)
    x+=vel
    if j>=N:spring.append(x)
spring.append(spring[0])
coat=D['Coat']
coat.shape_key_add(name='Basis')
fabric=verts(coat)
def yield_coat(f):
    world=fabric*[size,size,1.86*size]@spine[f].T
    pressure=np.zeros(len(world))
    for i,g in enumerate(p.GRIPS):
        fist=H[f]+size*g*u[f]
        for t0 in np.linspace(0,1,9):
            d=np.linalg.norm(world-((1-t0)*E[f,i]+t0*fist),axis=1)
            pressure=np.maximum(pressure,smooth((.40-d)/.30))
    return pressure
load=np.array([yield_coat(f) for f in F])
load=.5*load+.25*(np.roll(load,1,axis=0)+np.roll(load,-1,axis=0))
for f in F:
    pose(f,feet,send,scale)
    if load[f].max()>.01:
        k=coat.shape_key_add(name='Fold',from_mix=False)
        v=fabric.copy()
        v[:,:2]*=1-.29*load[f,:,None]
        k.data.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
        for j in (f-1,f,f+1):
            k.value=float(j==f)
            key(k,'value',j)
    bones,items=poses[f]
    for b in P:
        if b.name.startswith(('pinky','ring','middle','index','thumb')):continue
        M=bones[b.name].copy()
        if b.name=='head':
            M.translation.z+=.074*breath[f]
            M=M@Matrix.Rotation(.07*look[(f-2)%N]-.045*beat[f],4,'X')
        if b.name.startswith('antenna'):
            M=M@Matrix.Rotation(spring[(f-(2 if '2' in b.name else 0))%N],4,'X')
        transform(b,M,f)
    for o,m in zip(hero,items):transform(o,m,f)
# Subdivide the bind and seat each blade against the curved opposing mesh.
for f in binding[:-1]:
    for j in range(1,64):
        t0=j/64
        ma=blade(f).lerp(blade(f+1),t0)
        mb=poses[f][1][0].lerp(poses[f+1][1][0],t0)
        v=apply(np.array(ma),av)
        bvh=tree(apply(np.array(mb),bv),bf)
        lo,hi=-.08,.11
        if not bvh.overlap(tree(v+[0,lo,0],af)):
            lo=next(y for y in np.arange(.1,-.15,-.005) if bvh.overlap(tree(v+[0,y,0],af)))
        for _ in range(17):
            mid=(lo+hi)/2
            if bvh.overlap(tree(v+[0,mid,0],af)):lo=mid
            else:hi=mid
        ma.translation.y+=hi+.0002
        for k in p.WEAPON:transform(D[k],ma,f+t0)
        for o in hero[:4]:transform(o,mb,f+t0)
# Brief tapered spray and the trailing edge of each incoming cut.
mat=p.make_material('Dusk sparks','ffca68',3.5)
def effect(name,v,faces,material,f):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],faces)
    mesh.materials.append(material)
    o=bpy.data.objects.new(name,mesh)
    night.objects.link(o)
    for k in [f-1,f,f+1]:
        o.hide_render=k!=f
        key(o,'hide_render',k)
for h in hits:
    for j in range(4):
        v=[];faces=[]
        for i in range(13):
            angle=i*2.4+h
            axis=np.array([np.cos(angle),0,np.sin(angle)])
            center=points[h]+axis*(.11+.18*j)*(1+.38*np.sin(i*4))-[0,.2,.044*j*j]
            dx=axis*(.19-.045*j)
            dz=np.cross(axis,p.Y)*(.028-.005*j)
            l=len(v)
            v.extend([center-dx,center+dz,center+dx,center-dz])
            faces.append(tuple(range(l,l+4)))
        effect('Fleck',v,faces,mat,h+j)
    for f in range(h-2,h+1):
        now=base[f]+tip[f]
        prev=base[f-1]+tip[f-1]
        effect('Trace',[prev,now,now-u[f]*.059],[(0,1,2)],mat,f)
# Existing animation defaults in the template can otherwise ease into contact.
for o in [*hero,*night.objects,rig]:
    ad=o.animation_data
    if not ad or not ad.action:continue
    for c in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        for pt in c.keyframe_points:pt.interpolation='LINEAR'
        c.update()
sc.frame_set(0)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'seven.blend'),compress=True)
