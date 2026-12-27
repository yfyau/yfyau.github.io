"""Bake recoil onto the approved v6 poses without retiming the partner."""
import bpy, numpy as np, math
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
out=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(out.parent/'loop-seven-v6/seven.blend'))
D=bpy.data.objects
sc=bpy.context.scene
P=D['BeeRig'].pose.bones
hero=['Katana '+k for k in ('blade','hilt','guard','honeycomb')]
tails=['Sash tail 0','Sash tail 1']
hits=[18,28,39,66,73,80,112]
# Exposure offsets on the warped v8 timeline. Out, hold, lift back, plant.
def motion(f):
    i=max([j for j,h in enumerate(hits) if h<=f],default=0)
    t=f-hits[i]
    bind=i==6
    if t<=0 or t>= (13 if bind else 6):return np.zeros(7)
    def sample(values):return np.interp(t,range(len(values)),values)
    pulse=sample([0,1,.89,.72,.57,.46,.37,.29,.25,.23,.1,0] if bind else [0,1,.76,.48,.23,.07,0])
    width=[.171,.18,.19,.18,.172,.157,.192][i]
    depth=[.154,.14,.17,.134,.15,.068,.24][i]
    angle=[6,6,6,9,6,10,8][i]
    step=[.173,.182,.186,.19,.18,.173,.201][i]
    rear=sample([0,.82,1,1,1,1,1,1,1,1,.48,0] if bind else [0,.83,1,1,.47,0])
    front=sample([0,0,.8,1,1,1,1,1,1,1,1,.5,0] if bind else [0,0,.8,1,1,.5,0])
    rz=sample([0,.17,0,0,0,0,0,0,0,0,.109,0] if bind else [0,.146,0,0,.095,0])
    fz=sample([0,0,.162,0,0,0,0,0,0,0,0,.105,0] if bind else [0,0,.13,0,0,.084,0])
    return np.array([width*pulse,depth*pulse,angle*pulse,step*rear,rz,.85*step*front,fz])
def surface(obj,R=np.eye(3),pivot=np.zeros(3)):
    pts=np.array([obj.matrix_world@v.co for v in obj.data.vertices])
    pts=(pts-pivot)@R.T+pivot
    faces=[p.vertices[:] for p in obj.data.polygons]
    return lambda d:BVHTree.FromPolygons(pts+d,faces)
def slide(delta,R,pivot):
    # Solve depth against the actual curved edges. Keep the original near/far order.
    blade=surface(D[hero[0]],R,pivot)
    other=surface(D['Night blade'])(0)
    high=.46
    for low in np.arange(.44,-.25,-.02):
        delta[1]=low
        if blade(delta).overlap(other):break
        high=low
    else:raise ValueError("no depth bracket")
    for _ in range(20):
        delta[1]=(low+high)/2
        if blade(delta).overlap(other):low=delta[1]
        else:high=delta[1]
    delta[1]=high+.000008
def unit(v):return v/np.linalg.norm(v)
def aim(a,b):
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
def key(b,prop,f):
    b.keyframe_insert(data_path=prop,frame=f)
def leg(side,f,delta,step):
    chain=[P[k+'.'+side] for k in ['thigh','shin','foot']]
    a,k,b=[np.array(o.head) for o in chain]
    target=b+step-delta-(hip-np.eye(3))@(a-pivot)
    v=unit(target-a)
    pole=k-a
    length=np.linalg.norm(target-a)
    assert length<.60001,(f,side,length)
    knee=a+v*length/2+unit(pole-v*(pole@v))*math.sqrt(max(0,.09-length**2/4))
    prev=hip
    for bone,R in zip(chain,[aim(k-a,knee-a),aim(b-k,target-knee),np.eye(3)]):
        m=np.array(bone.matrix)[:3,:3]
        bone.rotation_quaternion=bone.rotation_quaternion@Matrix(m.T@prev.T@R@m).to_quaternion()
        key(bone,'rotation_quaternion',f)
        prev=R
# Read all static channels from the original pose before keying.
sc.frame_set(0)
initial={k:P[k].matrix_basis.copy() for k in ['hips','chest','head']+[p+'.'+s for p in ('thigh','shin','foot') for s in 'LR']}
base={k:D[k].location.copy() for k in tails}
# Source weapon locations have dense keys. Sample before altering any curves.
frames=[*range(73),72.5,*range(73,173)]
original={}
for f in frames:
    sc.frame_set(int(f),subframe=f-int(f))
    original[f]=D[hero[0]].matrix_world.copy()
last=np.zeros(3)
for f in frames:
    sc.frame_set(int(f),subframe=f-int(f))
    for k,m in initial.items():P[k].matrix_basis=m
    bpy.context.view_layer.update()
    back,down,angle,rx,rz,fx,fz=motion(f)
    pivot=np.array(P['hips'].head)
    chest=np.array(P['chest'].head)
    def rot(deg,axis):return np.array(Matrix.Rotation(math.radians(deg),3,axis))
    lean=rot(-angle,'Y')
    hip=rot(-back*84,'Z')@lean
    pitch={19:-4.4,29:-4.7,40:-5.2,67:2,74:-3,81:2}.get(f,-angle*.68)
    if f in (41,42,43,44,75,76,77,78,82,83,84,85):pitch=0
    R=rot(-back*26 if f in [19,29,40,67,74,81,*range(113,123)] else 0,'X')@rot(pitch,'Y')
    delta=np.array([-back,.0,-down])
    correction=(hip-R)@(chest-pivot)
    if f in [19,29,40,67,74,81,*range(113,123)]:
        shift=delta+correction
        slide(shift,R,pivot)
        delta=shift-correction
    else:delta[1]=back*.09
    head=.47*last+.1*delta
    head[1]=delta[1]
    if f in hits:head[:]=0
    if f==int(f):last=delta.copy()
    leg('R',f,delta,np.array([-rx,0,rz]))
    leg('L',f,delta,np.array([-fx,0,fz]))
    for k,parent,turn,d in [('hips',np.eye(3),hip,delta),('chest',hip,R,np.zeros(3)),('head',R,np.eye(3),head-delta-correction-(R-np.eye(3))@(np.array(P['head'].head)-pivot))]:
        bone=P[k]
        m=np.array(bone.matrix)[:3,:3]
        bone.location+=Vector(np.array(bone.rotation_quaternion.to_matrix())@m.T@parent.T@d)
        bone.rotation_quaternion=bone.rotation_quaternion@Matrix(m.T@parent.T@turn@m).to_quaternion()
        key(bone,'location',f)
        key(bone,'rotation_quaternion',f)
    for k in hero:
        ob=D[k]
        ob.location=Vector(R@(np.array(original[f].translation)-pivot)+pivot+delta+correction)
        ob.rotation_quaternion=Matrix(R).to_quaternion()@original[f].to_quaternion()
        key(ob,'rotation_quaternion',f)
        key(ob,'location',f)
    for k in tails:
        D[k].location=base[k]+Vector(delta)
        key(D[k],'location',f)
sc.frame_set(0)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'seven.blend'),compress=True)
