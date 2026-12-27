"""Inspect saved transforms and evaluated surfaces, including the duplicate closing key."""
import bpy,sys,os
import numpy as np
from mathutils.bvhtree import BVHTree
root=os.path.dirname(os.path.abspath(__file__))
D=bpy.data.objects
def verts(o):
    v=np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3)
def world(o):
    m=np.array(o.matrix_world)
    return verts(o)@m[:3,:3].T+m[:3,3]
def tree(o,shift=0):
    return BVHTree.FromPolygons(world(o)+shift,[f.vertices[:] for f in o.data.polygons])
wings=['Wing'+k+'.'+side for k in ('Lo','Up') for side in 'LR']
bpy.ops.wm.open_mainfile(filepath=os.path.join(root,'../loop-seven-v7/seven.blend'))
D=bpy.data.objects
ref={k:verts(D[k]) for k in wings}
def lengths():return np.array([b.length for b in D['BeeRig'].data.bones])
bones=lengths()
rest={b.name:np.array(b.matrix_local) for b in D['BeeRig'].data.bones}
# Preserve camera and every attack outside the three revised links.
samples=[*range(73),72.5,*range(73,173)]
partner=['Camera','Night blade']
def transforms():return np.array([D[name].matrix_world for name in partner])
baseline={}
for f in samples:
    bpy.context.scene.frame_set(int(f),subframe=f-int(f))
    baseline[f]=transforms()
# Explicit outgoing and return lifts on the warped contact timeline.
starts=(18,28,39,66,73,80,112)
air={'R':{h+d for h in starts for d in (1,10 if h==112 else 4)},
     'L':{h+d for h in starts for d in (2,11 if h==112 else 5)}}
torso={}
body_pixels={}
shoes={}
path=sys.argv[sys.argv.index('--file')+1] if '--file' in sys.argv else os.path.join(root,'seven.blend')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
D=bpy.data.objects
sc=bpy.context.scene
assert sc.render.fps==20 and sc.frame_start==0 and sc.frame_end==171
assert np.allclose(lengths(),bones)
assert all(np.allclose(b.matrix_local,rest[b.name]) for b in D['BeeRig'].data.bones)
if '--spoil' in sys.argv:
    # Damage one grip on the in-memory specimen. Never save this edit.
    D['Night blade'].delta_location.x=.4
dg=bpy.context.evaluated_depsgraph_get()
def ev(k):return D[k].evaluated_get(dg)
hits={18,19,28,29,39,40,66,67,73,74,80,81,*range(112,123)}
errors=[]
hands=[]
joints=[]
ratios=[]
blocked=[]
foe_eyes=[]
slides=[]
def require(ok,msg):
    if not ok:errors.append((f,msg))
# Evaluate the camera-space chord and curved silhouette independently.
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.join(root,'../loop-seven-v5'))
from sweep import support
cam=sc.camera
gate=np.array(cam.calc_matrix_camera(dg,x=616,y=480)@cam.matrix_world.inverted())
def project(o):
    P=world(o)@gate[:,:3].T+gate[:,3]
    return P[:,:2]/P[:,3:]*[308,240]
def chord(o,xy):
    y=verts(o)[:,1]
    return np.array([xy[abs(y-h)<.00001].mean(0) for h in [y.min(),y.max()]])
def screen_test(f,a,b):
    v,w=project(a),project(b)
    g,t=chord(a,v)
    tip=chord(b,w)[1]
    u=(t-g)/np.linalg.norm(t-g)
    d=tip-t
    return np.array([u[0]*d[1]-u[1]*d[0],u@d,support(v,w)])
trace={}
data={}
thrust=[]
cache={}
frozen={}
feet={}
heights={}
plants={}
knee_angles={}
def screen_point(name):
    clip=gate@np.r_[ev(name).matrix_world.translation[:],1.]
    return clip[:2]/clip[3]*[308,240]
for f in samples:
    sc.frame_set(int(f),subframe=f-int(f))
    require(np.max(abs(transforms()[0]-baseline[f][0]))<.00001,'camera changed')
    if f not in [60,61,62,68,69,70,71,82,83]:
        require(np.max(abs(transforms()[1]-baseline[f][1]))<.00001,'attack changed')
    a,b=ev('Katana blade'),ev('Night blade')
    side,beyond,gap=screen_test(f,a,b)
    previous=next(reversed(data)) if data else None
    data[f]=(side,beyond,gap)
    g,t=chord(a,project(a))
    h,p=chord(b,project(b))
    u=(t-g)/np.linalg.norm(t-g)
    v=(h-p)/np.linalg.norm(h-p)
    crossing=np.degrees(np.arccos(np.clip(abs(u@v),0,1)))
    if f in hits:
        print('Projected angle',f,round(crossing,1))
        require(crossing>=25,'screen angle')
        if f in (66,67,73,74,80,81):
            # The point must emerge well beyond the painted width of the other sword.
            enemy=project(b)
            require(support(t[None,:],enemy)>8,'hidden bee point')
    if f in (42,43,44,62,63,64,72):
        require(np.linalg.norm(h-p)>50,'end-on blade')
    if f==72:
        bearing=np.degrees(np.arctan2(*(p-h)[::-1]))
        print('Loop-over',bearing,np.linalg.norm(h-p))
        require(137<bearing<165 and np.linalg.norm(h-p)>120,'short or reversed loop-over')
    if f in (65,68,75,82):
        require(support(project(b),project(ev('Head')))>0,'blade on face')
    if 77<=f<=81:
        thrust.append(p)
    if f==82:
        require(p[1]>thrust[-1][1]+30,'no thrust deflection')
    if f and side*data[previous][0]<0:
        reach=max(beyond,data[previous][1])
        print('Side change',f,round(reach,2),'px past tip')
        require(reach>0,'crossed short of tip')
    if f not in hits:require(gap>0,'projected crossing')
    require(not a.hide_render and not b.hide_render,'missing blade')
    A,B=tree(a),tree(b)
    if f in (60,61,62,68,69,70,71,82,83):
        for part in ['Coat','Hat','Cowl','Thigh 0','Thigh 1','Shin 0','Shin 1','Lower 0','Lower 1','Upper 0','Upper 1']:
            require(not B.overlap(tree(ev(part))),'self '+part)
    for part in ('Thigh','Shin','Gaiter','Ankle','Boot','Sole'):
        for leg in '01':
            name=part+' '+leg
            require(not B.overlap(tree(ev(name))),'blade intersects '+name)
    # Extra front/back ordering check in world depth.
    for v in world(b):
        if A.ray_cast(v,(0,-1,0))[0] is not None:
            errors.append((f,'far side'));break
    for v in world(a):
        if B.ray_cast(v,(0,1,0))[0] is not None:
            errors.append((f,'reverse'));break
    require(not A.overlap(B),'cross')
    n=np.cross(np.array(a.matrix_world)[:3,1],np.array(b.matrix_world)[:3,1])
    n/=max(1e-8,np.linalg.norm(n))
    if n[1]>0:n=-n
    touch=bool(A.overlap(tree(b,-n*.0003)))
    require(touch==(f in hits),'contact')
    if f in hits:
        tangent=np.array(a.matrix_world)[:3,1]
        other=np.array(b.matrix_world)[:3,1]
        slides.append(np.degrees(np.arccos(np.clip(abs(tangent@other)/np.linalg.norm(other),0,1))))
    for k in ['Head','Hair','Body','Glasses.rims','Antenna.L','Antenna.R']:
        mesh=world(ev(k))
        if f==0:
            frozen[k]=mesh
            cache[k]=tree(ev(k))
        offset=mesh[0]-frozen[k][0]
        rigid=np.max(abs(mesh-frozen[k]-offset))<.00001
        body=cache[k] if rigid else tree(ev(k))
        for t,label in [(A,'bee'),(B,'cut')]:
            if rigid:t=tree(a if label=='bee' else b,-offset)
            require(not t.overlap(body),label+k)
    neck=len(cache['Head'].overlap(tree(ev('Body'),frozen['Head'][0]-world(ev('Head'))[0])))
    if f==113:print('neck',neck)
    require(neck>=40,'neck gap')
    if f in (13,42,106,129):
        y=verts(a)[:,1]
        xy=project(a)
        thick=np.ptp(xy[y==np.unique(y)[len(np.unique(y))//2]]@[-u[1],u[0]])*.82
        require(thick>=3,'edge')
    axis=np.array(b.matrix_world)[:3,1]/.858
    if f in [60,61,62,63,64,68,69,70,71,72,82,83,84]:
        turn=np.degrees(np.arccos(np.clip(axis@last,-1,1)))
        print('turn',f,round(turn,2))
        limit={62:30,69:42,82:50}.get(f,65)
        require(turn<limit,'snap')
    last=axis
    if 66<=f<=70:
        hip,knee,ankle=[screen_point(n+' 0') for n in ('Thigh','Shin','Boot')]
        upper=knee-hip
        lower=ankle-knee
        bend=np.degrees(np.arctan2(upper[0]*lower[1]-upper[1]*lower[0],upper@lower))
        knee_angles[f]=bend
        # Require exposed heel beyond the trouser silhouette in camera space.
        heel=max(project(ev('Boot 0'))[:,0])-max(project(ev('Shin 0'))[:,0])
        print('Knee',f,round(bend,2),'heel px',round(heel,2))
        if 67<=f<=69:
            require(abs(bend-knee_angles[f-1])<16,'rear knee pop')
            require(heel>5,'rear boot hidden')
    heights[f]=ev('Coat').matrix_world.translation.z
    for i in '01':
        sole=world(ev('Sole '+i))
        floor=sole[:,2].min()+.085
        plants[f,i]=[sole[:,0].mean(),floor]
        if f==108:
            ankle=ev('Boot '+i).matrix_world.translation
            hip=ev('Thigh '+i).matrix_world.translation
            require((hip-ankle).length<2.32,'leg not tucked')
        if f:require(abs(plants[f,i][0]-plants[previous,i][0])<.65,'foot jumped')
        if not 105<=f<=110 and i=='1':
            require(min(floor,plants[f,'0'][1])<.0001,'no support')
        require(floor>=-.0001,'sunk')
        for part in ('Thigh ','Shin ','Gaiter ','Boot '):
            require(world(ev(part+i))[:,2].min()>=-.0851,'cloth below deck '+part+i)
        if f and floor<.0001 and feet[i][:,2].min()+.085<.0001:
            require(abs(sole-feet[i]).max()<.0001,'skate')
        feet[i]=sole
        for part,len0 in [('Thigh',1.55),('Shin',1.58),('Upper',1.31),('Lower',1.28)]:
            require(abs(ev(part+' '+i).scale.z-.858*len0)<.0001,'stretch '+part)
    wing=np.vstack([world(ev(k)) for k in wings])
    if f==0:
        fixed=wing
        for k in wings:assert np.allclose(verts(D[k]),ref[k])

    pose=ev('BeeRig').pose.bones
    points=np.array([pose[k].head[:] for k in ('hips','head','foot.R','foot.L')])
    if f==0:
        origin=points
        deck=world(ev('Plank 0'))[:,2].max()
    trace[f]=points-origin
    chest=np.array(pose['chest'].matrix)
    if f==0:chest0=chest
    tr=chest@np.linalg.inv(chest0)
    centre=(np.array(pose['chest'].head)+np.array(pose['chest'].tail))*.5
    clip=gate@np.r_[centre,1.]
    torso[f]=clip[:2]/clip[3]*[308,240]
    body_pixels[f]=project(ev('Body')).mean(0)
    drift=world(ev('Head'))-frozen['Head']
    require(np.max(abs(drift-trace[f][1]))<.0001,'mesh motion Head')

    require(world(ev('Body'))[:,2].min()>=deck-.0001,'body through deck')
    require(np.max(abs(wing-fixed@tr[:3,:3].T-tr[:3,3]))<.0001,'wing drift')
    for sd in 'LR':
        for k in ('thigh','shin','foot'):
            bone=pose[k+'.'+sd]
            require(abs(bone.length-bone.bone.length)<.0001,'leg length')
        shoe=world(ev('Shoe.'+sd))
        floor=shoe[:,2].min()-deck
        if f and f not in air[sd] and previous not in air[sd]:
            require(np.max(abs(shoe[:,:2]-shoes[sd][:,:2]))<.0001,'shoe skated '+sd)
        shoes[sd]=shoe
        require(floor>=-.0001,'shoe through deck')
        require(world(ev('Leg.'+sd))[:,2].min()>=deck-.0001,'leg through deck')
        require(floor>.075 if f in air[sd] else abs(floor)<.0001,'plant '+sd)
        require(abs(floor-trace[f][2 if sd=='R' else 3,2])<.0001,'sole')
    for k in wings:
        tr=np.array(pose[k].matrix)@np.linalg.inv(rest[k])
        require(np.allclose(tr[:3,:3].T@tr[:3,:3],np.eye(3),atol=1e-5),'wing scale')
        require(np.max(abs(world(ev(k))-(ref[k]@tr[:3,:3].T+tr[:3,3])))<1e-4,'wing deformation')
        require(pose[k].location.length<1e-5 and not ev(k).hide_render,'wing root')
    for sd in 'LR':
        U,F,H=[pose[n+'.'+sd] for n in ('upperarm','forearm','hand')]
        for bone in (U,F,H):
            require(abs((bone.tail-bone.head).length-bone.bone.length)<.0001,'stretch')
        axis=(H.matrix.to_3x3()@H.bone.matrix_local.to_3x3().inverted())@(F.bone.tail_local-F.bone.head_local)
        wrist=np.degrees(axis.angle(F.tail-F.head))
        elbow=np.degrees((U.tail-U.head).angle(F.tail-F.head))
        joints.append([wrist,elbow])
        hand=np.array(H.matrix)@np.linalg.inv(rest[H.name])
        sign=1 if sd=='L' else -1
        grip=hand@np.array([1.985*sign,.03,1.972,1.])
        wrap=np.array(a.matrix_world)@np.array([0,.405*sign,0,1.])
        require(np.linalg.norm(grip-wrap)<.001,'grip '+sd)
        require(wrist<31 and elbow<100,'joint '+sd+' '+str((round(wrist,1),round(elbow,1))))
    hands.append(np.array([pose['hand.'+k].head[:] for k in 'LR']+[ev(k).matrix_world.translation[:] for k in ['Rear fist','Sword fist']]))
    if f:
        step=np.linalg.norm(hands[-1]-hands[-2],axis=1)
        require(step[:2].max()<.5 and step[2:].max()<1.38,'jump '+str(step.round(2)))
    for k in ['Rear fist','Sword fist','Night handle']:
        require(np.allclose(ev(k).matrix_world,b.matrix_world,atol=1e-5),'foe grip')
    for k in ['Katana hilt','Katana guard']:
        require(np.allclose(ev(k).matrix_world,a.matrix_world,atol=1e-5),'bee grip')
    if f<172:
        h=project(ev('Hair'))[:,1].max()-min(project(ev('Shoe.'+s))[:,1].min() for s in 'LR')
        opponent=project(ev('Hat'))[:,1].max()-min(project(ev('Sole '+s))[:,1].min() for s in '01')
        ratios.append(h/opponent)
        if min(support(project(a),project(ev('Eye.pupil.'+s))) for s in 'LR')<=0:blocked.append(f)
        if min(support(project(b),project(ev('Eye.pupil.'+s))) for s in 'LR')<=0:foe_eyes.append(f)
    state=np.vstack([world(ev(k)) for k in ['Body','Head','Shoe.L','Shoe.R','Leg.L','Leg.R','Katana blade','Night blade','Arm.L','Arm.R','Coat','Hat','Sole 0','Sole 1']])
    if f==0:start=state
    if f==172:require(np.max(abs(state-start))<.0001,'seam')
for f in starts:
    require(plants[f,'1'][0]<max(plants[t,'1'][0] for t in range(f-4,f))-.25,'lead step')
    require(min(plants[t,'0'][0] for t in range(f+1,f+5))<max(plants[t,'0'][0] for t in range(f-2,f+1))-.15,'trail step')
require(heights[98]-heights[103]>.3 and heights[108]-heights[103]>1,'anticipation')
require(min(plants[108,i][1] for i in '01')>.8,'jump height')
require(heights[111]-heights[113]>.5,'landing')
for f in (18,28,39,66,73,80,112,128,152,172):
    require(abs(trace[f]).max()<.0001,'return')
depths=[]
for h in (18,28,39,66,73,80,112):
    z=np.array([trace[i] for i in range(h,h+7)])
    f=h
    travel=torso[h]-torso[h+1]
    visible=body_pixels[h]-body_pixels[h+1]
    print('Travel',h,travel.round(2),'belly',visible.round(2))
    require(visible[0]>7 and visible[1]>1,'body mesh stayed behind')
    require(travel[0]>=9 and travel[1]>=(2 if h==80 else 5.5),'small torso recoil')
    require(z[:,0,0].argmin()==1 and z[:,0,2].argmin()==1,'slow impact')
    back=-z[:,:,0].min(0)
    depths.append(-z[:,0,2].min())
    require(back[0]>.09 and depths[-1]>.009,'no compression')
    require(.45*back[0]<back[1]<.85*back[0],'head excursion')
    require(z[:,1,0].argmin()==z[:,0,0].argmin()+1,'late head response')
    require(back[2]>.1 and back[3]>.075,'step back')
    require(z[:,2,2].argmax()<z[:,3,2].argmax(),'foot order')
    require(z[1,2,0]<-.02 and abs(z[1,3,0])<.001,'rear first')
    print('kick',h,z[:,:,0].min(0).round(3),z[:,:,2].min(0).round(3),z[:,:,2].max(0).round(3),z[:,:,0].argmin(0))
require(depths[-1]>max(depths[:-1]) and depths[-1]>.22,'bind strength')
print('Peak wrist / elbow (degrees)',np.max(joints,axis=0))
print('Standing height ratio F0',round(ratios[0],3),'frame range',np.round([min(ratios),max(ratios)],3))
print('Possible pupil silhouettes crossed by guard during rotations',blocked)
print('Minimum projected separation away from strikes',min(row[2] for f,row in data.items() if f not in hits))
print('Opponent projected near pupil',foe_eyes)
print('Angle between blade axes in 3D',round(min(slides),1),round(max(slides),1))
print('Largest hand steps',np.linalg.norm(np.diff(hands,axis=0),axis=-1).max(0))
require(not blocked and not foe_eyes,'pupil')
advance=-np.diff(np.array(thrust)[:,0])
print('Thrust advance F77–81',advance.round(2))
assert min(advance)>3 and max(advance)<40
print('errors',errors[:24],set(item[1] for item in errors))
assert not errors
print('PASS 172 frames + F72.5 + seam')

