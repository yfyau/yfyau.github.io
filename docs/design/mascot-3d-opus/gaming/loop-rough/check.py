"""Measure the saved scene, including its evaluated deformers. Never write a blend."""
import os,sys,math,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from motion import *
from reference import read
from collections import defaultdict
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0,os.path.join(ROOT,'..','f18-test-v2'))
from armlook import angle,roll

T,feet,shoe=read()
path=sys.argv[sys.argv.index('--file')+1] if '--file' in sys.argv else os.path.join(ROOT,'loop.blend')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path),load_ui=False)
sc=bpy.context.scene
D=bpy.data.objects
P=D['BeeRig'].pose.bones
rest={p.name:np.array(p.bone.matrix_local) for p in P}
bad=defaultdict(list)
metrics=defaultdict(list)
def test(tag,value,limit):
    metrics[tag].append((float(value),f))
    if not np.isfinite(value) or value>=limit:
        bad[tag].append(f)
def mesh(n):
    o=D[n].evaluated_get(dg)
    m=o.data
    co=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',co)
    return ap(np.array(o.matrix_world),co.reshape(-1,3))

theta=np.linspace(0,2*math.pi,96,endpoint=False)
axes=np.array([np.cos(theta),np.sin(theta)])
prior={}
notes=defaultdict(list)
wings=[n+s for n in ['WingUp.','WingLo.'] for s in AX]
assert (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)==(0,79,20,1)
with bpy.data.libraries.load(os.path.abspath(os.path.join(ROOT,'..','..','bee-base.blend'))) as (_,lib):
    lib.objects=['BeeRig']+wings
source=lib.objects
assert all(np.allclose(rest[b.name],b.matrix_local,atol=1e-6) for b in source[0].data.bones)
wingMesh={n:bee_rig.co(o) for n,o in zip(wings,source[1:])}

def measure(f):
    global dg
    sc.frame_set(f)
    if '--bad' in sys.argv and f==26:
        D['Katana hilt'].location.x+=.31
        P['WingUp.L'].location.z+=.21
        P['hand.L'].rotation_quaternion.rotate(Matrix.Rotation(1.4,4,'X'))
        bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    W=np.array(D['Katana hilt'].matrix_world)
    M={p.name:np.array(p.matrix) for p in P}
    A={n:m@np.linalg.inv(rest[n]) for n,m in M.items()}
    for n in wings:
        test('wings',np.max(abs(mesh(n)-ap(A[n],wingMesh[n]))),1e-4)
    test('camera',max(np.max(abs(np.array(sc.camera.matrix_world)-T[32]['camera'])),abs(sc.camera.data.lens-T[32]['lens'])),1e-5)
    if f in (0,80):
        for n in ['Sash tail 0','Sash tail 1','Ginkgo leaf','Ginkgo leaf.001','Open.R','Arm.L','Head']:
            points=mesh(n)
            if f==0:prior[n]=points
            else:test('wrap',np.max(abs(prior[n]-points)),1e-5)
    if f in T:
        eye=np.array([D['Eye.pupil.L'].data.shape_keys.key_blocks[n].value for n in ('side','foe')])
        test('eyes',np.max(abs(eye-T[f]['eye'])),1e-5)
        test('handAtKey',float(D['Arm.R'].hide_render!=(f in (0,56,80))),1)

        v=max(np.max(abs(M[n]-p)) for n,p in T[f]['pose'].items())
        test('keys',max(v,np.max(abs(W-T[f]['sword']))),1e-5)
    test('boneScale',max(abs(np.linalg.norm(m[:3,:3],axis=0)-1).max() for m in M.values()),1e-4)
    test('root',max(np.linalg.norm(M[n][:3,3]-ap(A['chest'],rest[n][:3,3])) for n in wings+['upperarm.L','upperarm.R']),1e-4)
    test('length',max(np.linalg.norm(p.location) for p in P if p.name!='hips'),.0001)
    test('rigid',max(np.max(abs(W-np.array(D['Katana '+part].matrix_world))) for part in ('blade','guard','honeycomb')),1e-5)
    reference_palm=np.linalg.inv(T[18]['pose']['hand.L'])@T[18]['sword']
    test('palmFrame',np.max(abs(np.linalg.inv(M['hand.L'])@W-reference_palm)),1e-5)
    test('enemyVisibility',float(D['Enemy blade'].hide_render!=(f<19 or f>45)),1)
    for n in ('Contact glow','Impact star','Sparks','Embers','Spark light'):
        test('flashTiming',float(D[n].hide_render!=(f<32 or f>36)),1)
    if f in (19,45):
        enemy=S.screen(mesh('Enemy blade'))
        test('offscreen',float(np.any((enemy[:,0]<1)&(enemy[:,1]>0))),1)
    if f in [32,40]:
        test('enemyKey',np.max(abs(T[f]['enemy']-np.array(D['Enemy blade'].matrix_world))),1e-5)
    test('handVisibility',int(D['Open.R'].hide_render==D['Arm.R'].hide_render),1)
    report=[]
    for sd in AX:
        hand=A['hand.'+sd]
        g=ap(hand,S.BAR*mirror(sd))
        grip=ap(np.linalg.inv(W),g)-np.array([0,.525*AX[sd],0])
        if sd=='L' or 18<=f<=40:
            test('grip'+sd,max(np.linalg.norm(grip),np.linalg.norm(hand[:3,1]+W[:3,1])),1e-4)
        foot=M['foot.'+sd]
        v=mesh('Shoe.'+sd)
        sole=v[:,2].min()-FLOOR
        test('deck'+sd,-sole,.01)
        if not any(a<f<b for a,b in STEPS[sd]) and not (sd=='R' and f==40):
            test('plant'+sd,abs(sole),.01)
        if any(a<f<b for a,b in STEPS[sd]):
            test('lift'+sd,-sole,-.01)
        if f>0 and max(sole,prior['sole'+sd])<.01:
            test('slide'+sd,np.max(np.linalg.norm(v-prior['shoe'+sd],axis=1)),.001)
        prior['sole'+sd],prior['shoe'+sd]=sole,v
        sh,el,wr=[M[n+'.'+sd][:3,3] for n in ('upperarm','forearm','hand')]
        U,F,R=[A[n+'.'+sd][:3,:3] for n in ('upperarm','forearm','hand')]
        axis=nrm(wr-sh)
        pole=A['chest'][:3,:3].T@(el-sh-axis*(axis@(el-sh)))
        wrist=angle(R@((bb.WR-bb.EL)*mirror(sd)),wr-el)
        test('in'+sd,-pole[0]*AX[sd],0)
        test('up'+sd,pole[2],0)
        test('elbow'+sd,angle(wr-el,el-sh),60)
        test('wrist'+sd,wrist,30)
        tw=roll(U,F,nrm(wr-el))+roll(F,R,nrm(wr-el))
        test('twist'+sd,abs(tw),60)
        jump=spin_angle=0.
        if f:
            jump=np.linalg.norm(g-prior['g'+sd])
            spin_angle=math.degrees(Matrix(hand[:3,:3]@prior['R'+sd].T).to_quaternion().angle)
            test('jump'+sd,jump,.55)
            test('spin'+sd,spin_angle,50)
        prior['g'+sd]=g
        prior['R'+sd]=hand[:3,:3]
        report+=[sole,jump,spin_angle,wrist,tw,np.linalg.norm(grip)]
    tips=S.screen(np.vstack([mesh('Antenna.'+sd) for sd in AX]))
    test('antennaFrame',max(-tips.min(),tips.max()-1),-.005)
    kat=mesh('Katana blade')
    face=S.screen(np.vstack([mesh(n) for n in ('Head','Hair','Glasses.rims','Glasses.metal')]))
    hull=(face@axes).max(0)
    def gap(v):
        return (S.screen(v)@axes-hull).max(1).min()
    guard=mesh('Katana guard')
    test('blade',-gap(np.vstack((kat,guard[ap(np.linalg.inv(W),guard)[:,1]>0]))),0)
    palm=np.vstack([mesh(n) for n in ('Katana guard','Katana hilt')]+[mesh(n)[np.abs(bee_rig.co(D[n])[:,0])>bb.WR[0]][::4] for n in ('Arm.L','Open.R' if D['Arm.R'].hide_render else 'Arm.R')])
    for n in ('Nose','Mouth','Glasses.rims'):
        feature=(S.screen(mesh(n))@axes).max(0)
        test('hand vs '+n,-(S.screen(palm)@axes-feature).max(1).min(),0)
    test('floorBlade',FLOOR-kat[:,2].min(),0)
    if not D['Enemy blade'].hide_render:
        test('enemy',-gap(mesh('Enemy blade')),0)
    if '--quick' not in sys.argv:
        surface(f,M,A,W)
    print('%02d'%f,*['%.3f'%i for i in report],flush=True)
# Same rest slices, directions and edge pairs as f18-test-v2/armlook.py.
topology={}
samples=np.arange(.80,1.70,.03)
ang=np.linspace(0,np.pi,24,endpoint=False)
def widths(vertices,bands):
    centers=np.array([vertices[i].mean(0) for i in bands])
    axis=np.gradient(centers,axis=0)
    axis/=np.linalg.norm(axis,axis=1)[:,None]
    a=np.cross(axis,[.31,.52,.79])
    a/=np.linalg.norm(a,axis=1)[:,None]
    dirs=a[:,:,None]*np.cos(ang)+np.cross(axis,a)[:,:,None]*np.sin(ang)
    widths=np.array([np.ptp((vertices[i]-c)@d,axis=0).min() for i,c,d in zip(bands,centers,dirs)])
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(centers,axis=0),axis=1))]
    turn=math.degrees(math.acos(np.clip((axis@axis.T)[abs(arc[:,None]-arc)<=.20].min(),-1,1)))
    return widths,turn

def sections(name):
    obj=D[name]
    m=obj.evaluated_get(dg).data
    if name not in topology:
        v=bee_rig.co(obj)*mirror(name[-1])
        x=v[:,0]
        bands=[np.where(abs(x-a)<.022)[0] for a in samples]
        ref=widths(v,bands)[0]
        def data(collection,prop,n=1):
            values=np.empty(len(collection)*n,np.int32)
            collection.foreach_get(prop,values)
            return values
        edge=data(m.loops,'edge_index')
        faces=np.repeat(np.arange(len(m.polygons)),data(m.polygons,'loop_total'))
        first=data(m.edges,'vertices',2).reshape(-1,2).min(1)
        mask=(np.bincount(edge,minlength=len(first))==2)&(x[first]>.8)&(x[first]<1.70)
        pairs=faces[np.argsort(edge)[np.repeat(mask,np.bincount(edge,minlength=len(mask)))]].reshape(-1,2)
        topology[name]=(x,bands,ref,pairs)
    x,bands,ref,pairs=topology[name]
    norm=np.empty(len(m.polygons)*3,'f')
    m.polygons.foreach_get('normal',norm)
    a,b=norm.reshape(-1,3)[pairs.T]
    crease=math.degrees(math.acos(np.clip((a*b).sum(1).min(),-1,1)))
    v=mesh(name)
    w,turn=widths(v,bands)
    sd=name[-1]
    test('crease'+sd,crease,20)
    test('turn'+sd,turn,50)
    test('thin'+sd,-(w/ref).min(),-.94)
    test('fat'+sd,(w/ref).max(),1.06)
    return x,v

def tree(n):
    obj=D[n].evaluated_get(dg)
    if np.allclose(np.array(obj.matrix_world),np.eye(4)):
        return BVHTree.FromObject(D[n],dg)
    return BVHTree.FromPolygons(mesh(n),[p.vertices[:] for p in obj.data.polygons])

def surface(f,M,A,W):
    arms={'L':'Arm.L','R':'Open.R' if D['Arm.R'].hide_render else 'Arm.R'}
    trees={n:tree(n) for n in (*arms.values(),'Shoe.L','Shoe.R','Head','Hair','Body',
           'Katana blade','Katana hilt','Katana guard','Sash tail 0','Sash tail 1')}
    def cross(a,b):
        return bool(trees[a].overlap(trees[b]))
    def penetration(vertices,n):
        k=[]
        for v in vertices:
            v=Vector(v)
            point,normal,_,d=trees[n].find_nearest(v)
            if (v-point).dot(normal)<0:
                k.append(d)
        return max(k or [0])
    for n in wings:
        u=tree(n)
        for b in ('Head','Hair',*arms.values()):
            if u.overlap(trees[b]):
                notes[n+' vs '+b].append(f)
    if f in (32,33):
        dist=min(trees['Katana blade'].find_nearest(Vector(v))[3] for v in mesh('Enemy blade'))
        test('contact',dist,.01)
    test('armsTouch',cross(*arms.values()),1)
    for sd,arm in arms.items():
        x,v=sections(arm)
        hem=mesh('Haori sleeve trim.'+sd)
        test('sleeve'+sd,max(trees[arm].find_nearest(Vector(p))[3] for p in hem),.08)
        for n in ('Head','Hair','Body'):
            if cross(arm,n):
                test('arm'+sd+n,penetration(v[x>bb.SH[0]+.20][::3],n),.03)
        if sd=='L' or 18<=f<=40:
            points=ap(np.linalg.inv(W),v[x>1.755])
            theta=np.arctan2(points[:,0],points[:,2])
            r=np.hypot(points[:,0],points[:,2])-.052
            sectors=[np.min(r[(theta>t)&(theta<=t+math.pi/4)],initial=9) for t in np.arange(-math.pi,math.pi-.01,math.pi/4)]
            test('gap'+sd,sorted(sectors)[4],.012)
            test('press'+sd,-r.min(),.04)
    for n in ('Katana blade','Katana hilt','Katana guard'):
        for b in ['Head','Body','Hair','Shoe.L','Shoe.R']:
            test(n+' vs '+b,cross(n,b),1)
        if f<16 or f>44:
            test(n+' vs free',cross(n,arms['R']),1)
    for n in ('Sash tail 0','Sash tail 1'):
        test('clothFloor',FLOOR-mesh(n)[:,2].min(),0)
        for b in [*arms.values(),'Head','Shoe.L','Shoe.R','Katana blade','Katana hilt']:
            test('cloth vs '+b,cross(n,b),1)


for f in range(81):
    measure(f)
    if '--bad' in sys.argv and bad:
        break
for tag,v in metrics.items():
    print(tag,'%.6f at %02d'%max(v),bad.get(tag,''))
for n,frames in notes.items():
    print('NOTE',n,frames)
    unexpected=[f for f in frames if f!=18 or n not in ('WingUp.L vs Head','WingUp.R vs Head')]
    if unexpected:bad[n]+=unexpected
if bad:
    raise RuntimeError('FAIL '+str(dict(bad)))
print('PASS checked all 80 frames plus seam')
