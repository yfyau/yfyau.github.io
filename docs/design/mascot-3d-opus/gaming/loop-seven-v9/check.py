"""Run on the saved seven.blend. --spoil exercises the negative control in memory."""
import bpy,sys,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Matrix,Quaternion
import numpy as np
out=Path(__file__).resolve().parent
for path,digest in [('../../bee-base.blend','30B8A48467FA2059D1DFA0A0F49647486A1F27A4D939037E29248B37C576FEA4'),('../blockout/blockout.blend','FA777FB75EEBEDE53476586B5F547AEFCDB764B80ECEB2880E101AB9B35557F7')]:
    assert hashlib.sha256((out/path).read_bytes()).hexdigest().upper()==digest
sc=bpy.context.scene
D=bpy.data.objects
dg=bpy.context.evaluated_depsgraph_get()
if '--spoil' in sys.argv:D['Night blade'].delta_location.x=.4
assert (sc.frame_start,sc.frame_end,sc.render.fps)==(0,211,20)
def ev(k):return D[k].evaluated_get(dg)
def verts(o):
    v=np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3)
def mesh(k):
    o=ev(k)
    return verts(o),[p.vertices[:] for p in o.data.polygons]
def mat(k):return np.array(ev(k).matrix_world)
def world(m,v):return v@m[:3,:3].T+m[:3,3]
def tree(v,faces):return BVHTree.FromPolygons(v,faces)
def unit(v):return v/np.linalg.norm(v)
A,B='Night blade','Katana blade'
hits=[26,42,58,95,114,136,*range(167,179)]
bends=[]
wrist=[];turn=[];twist=[];ang=[];errors={};roll=[]
pole_frames=[[],[]]
folds=[]
def ranges(values):
    groups=[]
    for i in values:
        if groups and groups[-1][-1]==i-1:groups[-1].append(i)
        else:groups.append([i])
    return ' '.join(str(g[0]) if len(g)==1 else f'{g[0]}-{g[-1]}' for g in groups)
def snapshot():
    rest={b.name:np.array(b.matrix_local) for b in D['BeeRig'].data.bones}
    rest.update({o.name:verts(o) for o in D if o.name.startswith('Wing') and o.type=='MESH'})
    return rest
rest=snapshot()
# Evaluate the stored location, quaternion and scale curves at fractional times.
# This includes the extra keys of the bind and Blender's normalized quaternion lerp.
def curves(name):
    o=D[name]
    ad=o.animation_data
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    fc={(c.data_path,c.array_index):c for c in bag.fcurves}
    assert not o.parent and not o.constraints and o.rotation_mode=='QUATERNION'
    def evaluate(frame):
        def sample(k,n):return [fc[k,j].evaluate(frame) for j in range(n)]
        return np.array(Matrix.LocRotScale(sample('location',3),Quaternion(sample('rotation_quaternion',4)).normalized(),sample('scale',3)))
    return evaluate
get_a,get_b=curves(A),curves(B)
def req(ok,why):
    if not ok:errors.setdefault(why,[]).append(f)
own=[o.name for o in bpy.data.collections['Nightfall'].objects if o.name.startswith(('Coat','Hat','Belt','Cowl','Thigh','Shin','Boot','Sole','Upper','Lower','Bracer','Binding','Cuff','Pauldron','Gaiter','Shade'))]
bee=[o.name for o in bpy.data.collections['Bee'].objects if o.type=='MESH']
data={k:mesh(k) for k in [*own,A,B,'Rear fist','Sword fist']}
def bladecheck(f,a,b):
    av=world(a,data[A][0]);bv=world(b,data[B][0])
    if (av.min(0)>bv.max(0)+.001).any() or (av.max(0)<bv.min(0)-.001).any():
        if f in hits or 167<f<178:errors.setdefault('miss',[]).append(f)
        return
    t=tree(bv,data[B][1])
    if t.overlap(tree(av,data[A][1])):errors.setdefault('pass',[]).append(f)
    if f in hits or 167<f<178:
        if not t.overlap(tree(av-[0,.0005,0],data[A][1])):errors.setdefault('gap',[]).append(f)
def angle(a,b):return np.degrees(np.arccos(np.clip(unit(a)@unit(b),-1,1)))
cam=sc.camera
gate=np.array(cam.calc_matrix_camera(dg,x=506,y=394)@cam.matrix_world.inverted())
def chord(k):
    v=data[k][0];y=v[:,1]
    pts=np.array([v[y==t].mean(0) for t in (y.min(),y.max())])
    p=world(mat(k),pts)@gate[:,:3].T+gate[:,3]
    xy=p[:,:2]/p[:,3:]*[506,394]
    return xy[1]-xy[0]
exec((out/'continuity.py').read_text(encoding='utf-8-sig'))
if '--motion-only' in sys.argv:
    assert not errors
    sys.exit(0)
for f in range(213):
    sc.frame_set(f)
    a,b=mat(A),mat(B)
    req(np.allclose(a,get_a(f),atol=.00001) and np.allclose(b,get_b(f),atol=.00001),"curve mismatch")
    bladecheck(f,a,b)
    if f in hits:
        c=angle(chord(A),chord(B))
        ang.append(min(c,180-c))
        print(f,'angle',round(ang[-1],2))
        req(ang[-1]>=25,'angle')
    if f:
        prev=lastA
        for j in range(1,129):
            q=f-1+j/128
            interp=get_a(q)
            if j<128:bladecheck(q,interp,get_b(q))
            req(angle(interp[:3,2],prev[:3,2])<6,'subframe flip')
            prev=interp
        roll.append((angle(a[:3,2],lastA[:3,2]),f))
        turn.append(angle(a[:3,1],lastA[:3,1]))
    lastA,lastB=a,b
    av=world(a,data[A][0])
    t=tree(av,data[A][1])
    if np.max(abs(verts(ev('Coat'))-verts(D['Coat'])))>.0001:folds.append(f)
    core=mat('Coat');core[:3,:2]*=.69
    ct=tree(world(core,data['Coat'][0]),data['Coat'][1])
    for k in own+['Rear fist','Sword fist']+bee:
        m=mat(k)
        bounds=world(m,np.array(ev(k).bound_box))
        hand=k.startswith(('Lower','Cuff','Rear fist','Sword fist','Bracer','Binding'))
        if not hand and ((bounds.min(0)>av.max(0)).any() or (bounds.max(0)<av.min(0)).any()):continue
        v,faces=data[k] if k in data and k!="Coat" else mesh(k)
        body=tree(world(m,v),faces)
        req(not t.overlap(body),k)
        if hand:req(not ct.overlap(body),'core '+k)
    for i,g in enumerate([-.283,.257]):
        up,lo=[mat(k+' '+str(i)) for k in ['Upper','Lower']]
        grip=a[:3,3]+a[:3,1]*g
        direction=unit(grip-up[:3,3])
        pole=np.array([.35,.8 if i else -.8,-.7])
        def radial(v):return v-direction*(direction@v)
        if angle(radial(up[:3,2]),radial(pole))>1:pole_frames[i].append(f)
        req(np.linalg.norm(lo[:3,3]+lo[:3,2]-grip)<.0001,'grip')
        req(np.linalg.norm(up[:3,3]+up[:3,2]-lo[:3,3])<.0001,'elbow')
        for k,l in [('Thigh',1.55),('Shin',1.58),('Upper',1.31),('Lower',1.28)]:
            req(abs(np.linalg.norm(mat(k+' '+str(i))[:3,2])-l*.858)<.0001,k+' length')
        w=angle(lo[:3,2],a[:3,1])
        bend=angle(-up[:3,2],lo[:3,2])
        bends.append((bend,f,i))
        req(bend>=35,"elbow interior")
        wrist.append(w)
        req(24<=w<=122,'wrist')
        n=unit(lo[:3,2])
        v=unit(np.cross(n,a[:3,1]))
        if f:twist.append((angle(v,prior[i]),f,i))
        elif i==0:prior=[None,None]
        prior[i]=v
    bones=ev('BeeRig').pose.bones
    for bone in bones:
        req(abs(bone.length-bone.bone.length)<.0001,'bone length')
        if bone.name.startswith('Wing'):req(bone.location.length<.00001 and np.allclose(bone.scale[:],1),'wing')
    if f in (0,212):
        state=np.array([mat(k) for k in ['Boot 0','Boot 1',A,B]]+[np.array(bones[k].matrix) for k in ['antenna1.L','antenna2.R','foot.L','foot.R']])
        if f:req(np.allclose(state,initial,atol=1e-4),'loop')
        else:initial=state
exec((out/'beecheck.py').read_text(encoding='utf-8-sig'))
print("min elbow",min(bends))
print('wrist',min(wrist),max(wrist),'turn',max(turn),'twist',sorted(twist,reverse=True)[:6])
print('roll',sorted(roll,reverse=True)[:5])
print('pole changes',*[ranges(r) for r in pole_frames],sep=' / ')
print('folds',ranges(folds))
bpy.ops.wm.open_mainfile(filepath=str(out.parent/'loop-seven-v8/seven.blend'))
D=bpy.data.objects
ref=snapshot()
assert ref.keys()==rest.keys() and all(np.allclose(rest[k],ref[k]) for k in ref)
print('faults',{k:(len(v),v[:130]) for k,v in errors.items()})
assert not errors and max(turn)<60 and max(twist)[0]<90 and max(roll)[0]<90
print('PASS')
