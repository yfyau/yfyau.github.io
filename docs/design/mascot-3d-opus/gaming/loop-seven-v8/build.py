"""Repose Nightfall over the seven locked contacts. Distances in scene units."""
import bpy,sys,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
out=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(out.parent/d) for d in ('loop-seven-v5','f18-test-v2')]
import partner as p
bpy.ops.wm.open_mainfile(filepath=str(out.parent/'loop-seven-v7/seven.blend'))
sc=bpy.context.scene
D=bpy.data.objects
size=.858
frames=[*range(73),72.5,*range(73,173)]
P=D['BeeRig'].pose.bones
hero=['Katana '+k for k in ('blade','guard','hilt','honeycomb')]
# Terminate the hidden gaiter caps inside each boot instead of below the sole.
for i in '01':
    for v in D['Gaiter '+i].data.vertices:
        if v.co.z>1:
            v.co.z=.985
            v.co.x*=.62
            v.co.y*=.62
source={}
def at(f):sc.frame_set(int(f),subframe=f-int(f))
for f in frames:
    at(f)
    source[f]={o.name:o.matrix_world.copy() for o in bpy.data.collections['Nightfall'].objects}
p.SHOULDERS=([.025,-.60,.90],[-.025,.65,.90])
# Each landing fixes a toe anchor until the next push. Lead foot is 1.
steps=[
 [(0,0,8.12,0),(17,21,7.25,.16),(21,24,7.73,.12),(28,31,7.34,.13),(31,35,7.93,.14),(39,42,7.61,.12),(43,48,8.23,.14),(65,68,7.82,.16),(72,74,7.56,.13),(76,78,8.14,.14),(80,84,7.76,.16),(86,91,8.1,.12),(104,112,7.08,1.36),(121,126,8.12,.19)],
 [(0,0,6.53,0),(11,17,5.18,.23),(24,26,5.7,.13),(26,28,5.09,.18),(34,37,5.98,.16),(37,39,5.34,.17),(47,53,6.48,.16),(60,65,5.78,.19),(68,70,6.05,.14),(70,72,5.63,.15),(74,76,6.18,.16),(78,80,5.69,.16),(91,94,6.53,.14),(104,111,4.99,1.57),(126,131,6.53,.16)]]
def step(i,f):
    x=steps[i][0][2]
    for a,b,end,height in steps[i][1:]:
        if f<=a:break
        if f<b:
            u=(f-a)/(b-a)
            s=u*u*(3-2*u)
            tuck=(.17 if i==0 else .11) if a==104 else 0
            return x+(end-x)*s+tuck*math.sin(math.pi*u),height*math.sin(math.pi*u)
        x=end
    return x,0
def foot(i,f):
    x,h=step(i,f)
    return np.array([x,(-3.35 if i==0 else -3.99)+.13*(x-(8.12 if i==0 else 6.53)),.145*size-.085+h])
links={60:(-176,-16),61:(-161,-29),62:(-139,-42),
       68:(-30,-37),69:(18,-64),70:(61,-24),71:(55,15),
       82:(9,54),83:(29,32)}
grips={68:(6.03,-4.78,1.86),69:(6.52,-4.52,2.69),83:(6.12,-5.07,3.02),82:(6.84,-5.26,2.61)}
jump={94:2.3,98:2.51,100:2.37,102:1.92,103:1.87,104:2.21,105:2.67,106:3.02,107:3.22,108:3.26,109:3.12,110:2.83,111:2.35,112:1.91,113:1.76,114:1.84,116:2.01}
def norm(v):return np.linalg.norm(v)
def key(obj,attr,f):obj.keyframe_insert(data_path=attr,frame=f)
def put(obj,M,f):
    obj.location=M[:3,3]
    q=Matrix(M[:3,:3]).to_quaternion()
    if q.dot(obj.rotation_quaternion)<0:q.negate()
    obj.rotation_quaternion=q
    key(obj,'location',f)
    key(obj,'rotation_quaternion',f)
cloth={part:np.array([v.co[:] for v in D[part+' 0'].data.vertices]) for part in ('Thigh','Shin')}
def bake(f):
    old=source[f]
    spine=np.array(old['Coat'].to_quaternion().to_matrix())
    base=np.array(old['Coat'].translation)
    # Recover the pelvis between the two cuts without straightening the rear leg.
    if f==68:base+=[.10,.30,.16]
    W=np.array(old['Night blade'])
    W[:3,:3]/=size
    if f in links:W[:3,:3]=p.frame(*links[f])@p.rot(p.Y,-10 if f<70 else 5)
    if f in grips:W[:3,3]=grips[f]
    if 94<=f<=116:
        base[1]-=np.interp(f,[98,103,105],[0,.34,0])
        base[2]=np.interp(f,list(jump),list(jump.values()))
        base[0]+=np.interp(f,[98,103,107,111,113,116],[0,-.43,.12,-.1,-.12,0])
    # Project the pelvis into both arm and leg reach volumes.
    targets=[]
    for i in (0,1):
        shoulder=spine@(np.array(p.SHOULDERS[i])*[1,1,1.86])
        socket=spine@np.array([.11,-.266,0] if not i else [-.11,.266,0])
        targets.extend([(W[:3,3]+size*(p.GRIPS[i]*W[:3,1]-shoulder),2.565*size),
                        (foot(i,f)-size*socket,3.11*size)])
    for _ in range(10):
        for centre,limit in targets:
            d=base-centre
            if norm(d)>limit:base=centre+limit*d/norm(d)
    lean=-np.degrees(math.asin(-spine[2,0]))
    yaw=np.degrees(math.atan2(spine[1,0],spine[0,0]))
    p.stance[f]=(np.zeros(3),spine,lean,yaw)
    W[:3,3]=(W[:3,3]-base)/size
    def feet(_):
        return [(*((foot(i,f)-base)/size-[0,0,.06]),0,28 if not i else 18) for i in (0,1)]
    p.footwork=feet
    def send(ob,m,_):
        m=m.copy()
        m[:3,3]=base+size*m[:3,3]
        put(ob,m,f)
        ob.scale=(size,)*3
        key(ob,'scale',f)
        if ob.name.startswith(('Sole ','Boot ')) and 104<f<111:
            # Point the toes on takeoff and unfold them before each landing.
            pitch=(-29 if ob.name.endswith('0') else -11)*math.sin(math.pi*(f-104)/7)
            ob.rotation_quaternion=ob.rotation_quaternion@Matrix.Rotation(math.radians(pitch),3,'Y').to_quaternion()
            key(ob,'rotation_quaternion',f)
    def scale(ob,k,v,_):
        ob.scale=np.array(v)*size
        key(ob,k,f)
    original=p.chain
    def bend(a,b,l1,l2,pole):
        if l1==1.55 and pole[0]==-.68:
            pole=pole.copy()
            pole[1]+={77:.16,78:.42,79:.66,80:.72}.get(f,0)
        # A deep lunge can put the pleated knee below the bridge even
        # with both toe anchors locked. Pivot it about the hip-ankle line.
        if l1==1.55:
            if pole[0]==-.79 and 64<=f<=70:
                pole=np.array([-.5,-1.,0.]) if f==68 else np.array([-.54,-1.2,-.03])
            for rise in np.arange(0,5.01,.05):
                knee=original(a,b,l1,l2,pole+[0,0,rise])
                def lowest(part,u,v):
                    row=p.S.swing_to(p.Z,p.unit(v-u))[2].copy()
                    row[2]*=norm(v-u)
                    return base[2]+size*(u[2]+(cloth[part]@row).min())
                if min(lowest('Thigh',a,knee),lowest('Shin',knee,b))>-.078:return knee
            raise ValueError('knee below deck')
        if l1==p.UPPER:
            if f==60 and pole[0]>0:pole=np.array([0.,-1.,-1.])
            if f==82 and pole[0]<0:pole=np.array([1.,.5,-.2])
        return original(a,b,l1,l2,pole)
    p.chain=bend
    try:p.pose_partner(f,W,send,scale)
    finally:p.chain=original
def offset(b,d,f):
    b.location+=b.rotation_quaternion.to_matrix()@b.matrix.to_3x3().transposed()@Vector(d)
    key(b,'location',f)
for f in frames:
    at(f)
    try:bake(f)
    except Exception:print('failed frame',f);raise
    if f in [13,42,106,129]:
        for sd in 'LR':offset(P['upperarm.'+sd],[0,0,-.041],f)
        for k in hero:
            ob=D[k]
            ob.location.z-=.041
            ob.rotation_quaternion=ob.rotation_quaternion@Matrix.Rotation(math.radians(22),3,'Y').to_quaternion()
            key(ob,'location',f)
            key(ob,'rotation_quaternion',f)
    if f==113:offset(P['head'],[-.046,0,-.082],f)
at(0)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'seven.blend'),compress=True)
