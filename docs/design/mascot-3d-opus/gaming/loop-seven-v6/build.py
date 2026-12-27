import sys,os,bpy,math
OUT=os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(OUT,'../loop-seven-v5'))
o=OUT
sys.dont_write_bytecode=True
sys.path[:0]=[o,os.getcwd(),os.path.abspath('../f18-test-v2')]
from seven import *
import seven as s
import partner as p
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from armlook import angle,roll
from sweep import support,HERO,OTHER
from collections import defaultdict
bpy.ops.wm.open_mainfile(filepath=os.path.abspath("seven.blend"),load_ui=False)
D=bpy.data.objects
sc=bpy.context.scene
sc.frame_set(0)
rig=D['BeeRig']
P=rig.pose.bones
rest={b.name:np.array(b.bone.matrix_local) for b in P}
dg=bpy.context.evaluated_depsgraph_get()
def mesh(n):
    obj=D[n].evaluated_get(dg)
    return ap(np.array(obj.matrix_world),bee_rig.co(obj))
def uv(v):return S.screen(v)*RES
def bbcentre(v):return (v.max(0)+v.min(0))*.5
q,H,C,M,legs,W0,A0=action(0)
def co(n):return bee_rig.co(D[n])

C0=C.copy();M0=M.copy()
eyelocal=ap(np.linalg.inv(M0),np.vstack([bbcentre(mesh("Eye.pupil."+sd)) for sd in AX]))
skull=ap(np.linalg.inv(M0),mesh('Head'))
def body(stance):
    global C,M,eye,Mc,ew,face,headparts
    if stance is None:C=C0.copy();M=M0.copy()
    else:
        yaw,roll,tilt,turn,look,bank=stance
        C=S.about(rot(Z,yaw)@rot(Y,roll)@rot(X,tilt),S.CHEST,ap(H,S.CHEST)-S.CHEST)
        M=C@S.about(rot(Z,turn)@rot(X,look)@rot(Y,bank),S.NECK)
    Mc=np.linalg.inv(C)@M
    ew=ap(M,eyelocal)
    eye=uv(ew).mean(0)
    face=uv(ap(M,skull))
body(None)
def norm(v):return np.linalg.norm(v,axis=-1)
def dot(a,b):return (a*b).sum(-1)
def unu(x):return x/np.maximum(1.e-10,norm(x)[...,None])
sgn=np.array([1.,-1.])
mirs=np.array([[i,1,1] for i in sgn])
deltaSh=np.array([[-.014,-.182,-.076],[0,-.125,.075]])
sh=bb.SH*mirs+deltaSh
def solve_arm(v):
    g=v[:,:3]
    el,az=np.deg2rad(v[:,3:5]).T
    ce,se,ca,sa=np.cos(el),np.sin(el),np.cos(az),np.sin(az)
    d=np.stack([ce*ca,ce*sa,se],1)
    x=np.stack([-sa,ca,az*0],1)
    z=np.stack([se*ca,se*sa,-ce],1)
    palm=np.deg2rad(v[:,5:7,None])
    rx=-sgn[None,:,None]*(np.cos(palm)*x[:,None]-np.sin(palm)*z[:,None])
    rz=sgn[None,:,None]*(np.sin(palm)*x[:,None]+np.cos(palm)*z[:,None])
    ry=-np.broadcast_to(d[:,None],rx.shape)
    R=np.stack([rx,ry,rz],-1)
    G=g[:,None]+d[:,None]*(sgn*SPACE*.5)[None,:,None]
    wr=G-(R@((S.BAR-bb.WR)*mirs)[...,None])[...,0]
    D=norm(wr-sh)
    a=unu(wr-sh)
    cs=(L1*L1+D*D-L2*L2)/(2*D*L1)
    pl=np.deg2rad(v[:,7:9])
    pole=np.stack([sgn*np.cos(pl),0*pl,-np.sin(pl)],-1)
    off=unu(pole-a*(pole*a).sum(-1)[...,None])
    u=cs[...,None]*a+np.sqrt(np.maximum(1e-8,1.-cs*cs))[...,None]*off
    elb=sh+u*L1
    fore=unu(wr-elb)
    neutral=(R@unu(((bb.WR-bb.EL)*mirs))[...,None])[...,0]
    return G,wr,D,u,elb,fore,off,neutral,d,R
def skull_dist(pts):
    p=(pts-Mc[:3,3])@Mc[:3,:3]-bb.HC
    h=p[...,2]/bb.C_LO
    m=p/[bb.HA,bb.HB,bb.C_LO]
    m[...,1]+=.13/bb.HB*np.maximum(-h,0)**1.5
    return (norm(m)-1)*1.11
def matrices(x,roll=0.,tws=(-41.,42.)):
    G,wr,D,u,el,F,off,neutral,d,R=solve_arm(np.array([x]))
    W=np.eye(4); W[:3,3]=x[:3]; W[:3,:3]=S.hilt_frame(d[0],-Z)@rot(Y,roll)
    A={sd:arm(sd,u[0,k],F[0,k],R[0,k],tws[k]) for k,sd in enumerate(AX)}
    return C@W,A
def angles(v):return np.degrees(np.arccos(np.clip(v,-1.,1.)))
def place(ob,mat,f=0):
    ob.location=mat[:3,3]
    ob.rotation_mode='QUATERNION'
    ob.rotation_quaternion=Matrix(mat[:3,:3]).to_quaternion()
def key(ob,name,val,f=0):setattr(ob,name,val)
def put(n,rt,parent):
    r=rest[n][:3,:3]
    P[n].rotation_mode='QUATERNION'
    P[n].rotation_quaternion=Matrix(r.T@parent.T@rt@r).to_quaternion()
def pose(x,roll=0,tws=(-41,42)):
    W,A=matrices(x,roll,tws)
    put('chest',C[:3,:3],H[:3,:3])
    put('head',M[:3,:3],C[:3,:3])
    for sd,a in A.items():
        P['upperarm.'+sd].location=rest['upperarm.'+sd][:3,:3].T@deltaSh[list(AX).index(sd)]
        prev=np.eye(3)
        for name,r in zip(('upperarm','forearm','hand'),joint(sd,a['u'],a['v'],a['R'],a['twist'])):
            put(name+'.'+sd,r,prev)
            prev=r
    for n in HERO:place(D[n],W)
    bpy.context.view_layer.update()
    return W
for obj in [rig]+[D[n] for n in HERO]:obj.animation_data_clear()
def coords(obj,vs):
    obj.data.vertices.foreach_set('co',np.asarray(vs,'f').ravel())
    obj.data.update()
def sculpt():
    ob=D["Head"]
    bb.BVH['head']=BVHTree.FromPolygons(co("Head"),[f.vertices[:] for f in ob.data.polygons])
    for n in ('Brow.L','Brow.R','Mouth'):
        obj=D[n]
        if 'Brow' in n:
            q=bb.spline(np.array(bb.T.BROW,float),1.5)
            a=(q[:,0]-45)/39
            r=q[:,2]/100
            path=bb.face_pt(q[:,0]*AX[n[-1]],q[:,1]+5.5+12*(1-a),.004)
            pts,_=bb.sweep(path,r,bb.skull_nrm(bb.skull_dir(path)),20,.62)
        else:
            q=bb.spline(np.array(bb.T.MOUTH,float),1.5)
            a=q[:,0]/19
            path=bb.face_pt(15*a,395+3.*a*a,.002)
            pts,_=bb.sweep(path,.0265,bb.skull_nrm(bb.skull_dir(path)),16,.7)
        assert pts.shape==co(n).shape
        coords(obj,pts)
    bpy.context.view_layer.update()

# eye-line and reach measured on the fixed camera, from the posed mesh
def head(r):
    global M,Mc,ew,eye,face
    M=C@S.about(r,S.NECK)
    Mc=np.linalg.inv(C)@M
    ew=ap(M,eyelocal);eye=uv(ew).mean(0);face=uv(ap(M,skull))
def gaze(dx,dy):
    global eyelocal
    for sd in AX:
        o=D["Eye.pupil."+sd]
        sk=o.data.shape_keys
        sk.animation_data_clear()
        for k in list(sk.key_blocks)[1:]:k.value=0.
        part=bb.build_eye(shift=(dx*AX[sd],dy))[0]["pupil"]
        pts=part[0]*mirror(sd)
        assert pts.shape==co(o.name).shape
        sk.key_blocks["side"].data.foreach_set("co",np.asarray(pts,'f').ravel())
        sk.key_blocks["side"].value=1.
        o.data.update()
    bpy.context.view_layer.update()
    m=np.array(P["head"].matrix)@np.linalg.inv(rest["head"])
    eyelocal=np.vstack([bbcentre(ap(np.linalg.inv(m),mesh("Eye.pupil."+sd))) for sd in AX])
    print('GAZE',eyelocal.round(3).tolist())

sculpt();gaze(12,-3)
def stance():
    global H
    delta=np.array([0,0,-.118])
    H[:3,3]+=delta
    P["hips"].location=rest['hips'][:3,:3].T@(np.array(q["hip"])+delta)
    for j,sd in enumerate(AX):
        req=q.copy()
        req['step'+sd]=q['step'+sd]+np.array([AX[sd]*.096,-.025*AX[sd]])
        L=ps.leg(sd,H,req)
        print('stance',sd,L['reach'])
        prev=H[:3,:3]
        for n,r in zip(['thigh','shin','foot'],L['R']):
            put(n+'.'+sd,r,prev);prev=r
        D['Sash tail '+str(j)].location=delta
    bpy.context.view_layer.update()
stance()

mx=np.maximum
def lim(a,lo,hi):return np.minimum(a-lo,0)+mx(a-hi,0)

z9=np.array([-23.2874,18.6412,3.5964,-22.1384,10.5717,77.469,-.1069,-1.122,2.6793,.0943,-.4379,-31.5965,-64.6129,77.1549,86.1255])
body(z9[:6])
head(rot(X,z9[3])@rot(Y,z9[4])@rot(Z,z9[5]))
Ceye=ap(M,bb.HC)
step_size=np.array([.35,.35,.35,20,24,56,56,53,53.])
x=np.array([-.03233,-1.18622,2.0794,67.14713,5.51176,-35.62186,21.43893,72.64482,-19.45682])
def bvh(n):
    obj=D[n].evaluated_get(dg)
    return BVHTree.FromPolygons(ap(np.array(obj.matrix_world),bee_rig.co(obj)),[p.vertices[:] for p in obj.data.polygons])
def err(v,t=0,stage=1,dbg=False):
    G,wr,D,u,el,F,off,neutral,d,R=solve_arm(v)
    pts=np.concatenate([sh[None,:,None]+u[:,:,None]*np.array([.21,.31])[:,None],sh[None,:,None]+u[:,:,None]*s.L1*np.array([.6,.80,1.])[:,None],el[:,:,None]+F[:,:,None]*s.L2*np.array([.2,.41,.6,.80,1.])[:,None],(G*.55+wr*.45)[:,:,None],G[:,:,None]],axis=2)
    ds=skull_dist(pts)
    bd=(np.hypot(pts[...,0],(pts[...,1]-bb.BY)/bb.BR)-S.radius(pts[...,2]))*.93
    g=v[:,:3]
    axis=d@C[:3,:3].T
    H0=ap(C,g)
    mid=uv(H0)
    W=uv(H0+axis)-mid
    ang=np.degrees(np.arctan2(-W[:,1],W[:,0]))
    verts=g[:,None]+d[:,None]*np.arange(-.62,4.68,.125)[:,None]
    blade=skull_dist(verts)
    fir=uv(ap(C,G))
    joints=uv(ap(C,el))
    elgap=joints[:,:,1]-fir[:,:,1]
    need=np.array([.134,.15,.15,.168,.17,.17,.17,.177,.18,.18,.224,.27])
    above=H0+axis*((Ceye[2]+1.53-H0[:,2])/np.maximum(.15,axis[:,2]))[:,None]
    goal=np.repeat(seed,len(v)//len(seed),axis=0)
    out=list(((v-goal)/step_size*[.035,.035,.035,.21,.064,.025,.025,.019,.019]).T)
    out+=[mx(.16-blade.min(1),0)*3,mx(.225-blade[:,10:13].min(1),0)*3,(mid[:,1]-356)*.0015]
    for i in range(2):
        reach=D[:,i]/(s.L1+s.L2)
        out.extend([mx(0,reach-.95)*5,mx(0,.693-reach)*3.,
            mx(.883-dot(neutral[:,i],F[:,i]),0)*2.7,
            mx(-.28-off[:,i,0]*sgn[i],0)*.04,mx(-.1+off[:,i,2],0)*.09,
            mx(0,.103-bd[:,i,0])*1.6, mx(0,.142-bd[:,i,2:].min(1))*2.9,
            mx(0,(need-ds[:,i]).max(1))*3.5,
            mx(0,6-elgap[:,i])*.0005, mx(0,-32-elgap[:,i])*.0005,
            mx(0,.03-wr[:,i,2]+el[:,i,2])*.025])
    return np.stack(out,axis=1)
def fit(starts,t=.081,stage=1,steps=72):
    z=np.atleast_2d(np.array(starts,float))
    n=len(z);d0=len(step_size)
    grid=np.vstack([np.zeros(d0),np.eye(d0)])*step_size*.0001
    damping=np.full((n,1,1),.001)
    for i in range(steps):
        y=err((z[:,None,:]+grid[None]).reshape(-1,d0),t,stage).reshape(n,d0+1,-1)
        J=(y[:,1:]-y[:,:1])/.0001
        f=y[:,:1].transpose(0,2,1)
        step=np.linalg.solve(J@J.transpose(0,2,1)+np.eye(d0)*(damping+1e-8),-J@f)[...,0]
        test=z+step*step_size/np.maximum(1.,norm(step)[:,None]*.5)
        
        cost=err(test,t,stage)
        ok=(cost**2).sum(-1)<(y[:,0,:]**2).sum(-1)
        z[ok]=test[ok]
        damping=np.clip(np.where(ok[:,None,None],damping*.53,damping*4.),1e-8,1)
    return z



seed=np.linspace(z9[6:],x,17)
grid=fit(seed,steps=54)

N=172
size=.858
hits=[18,28,39,66,73,80,112]
# Contact and slide stations, attack elevation, depth and edge roll.
rides={18:(.71,2.78,21,33,27),19:(.77,2.57,18,35,26),
28:(.68,2.85,8,28,17),29:(.77,2.65,12,29,18),
39:(.71,2.88,-10,26,12),40:(.79,2.58,-17,26,9),
66:(.49,2.74,-16,17,-10),67:(.59,2.63,-17,21,-9),
73:(.55,3.52,-43,14,5),74:(.59,2.85,-36,15,7),
80:(.735,3.58,-15,12,6),81:(.674,3.55,-21,14,6)}
for i in range(11):
    t=smooth(i/10)
    rides[112+i]=(.687+.047*t,2.83-.22*t,14-12*t,28-5*t,20-13*t)
guard_keys={0:-24,9:-24,13:4,17:52,18:52,20:43,23:19,27:47,28:47,30:52,33:18,38:43,39:43,41:27,48:-18,59:-22,65:-16,66:-16,68:-25,72:-20,73:-20,75:-25,79:-21,80:-21,83:4,89:-17,102:-19,106:5,111:52,112:52,122:36,125:52,132:-25,152:-25,167:-24,172:-24}
guard_at=track({k:[a] for k,a in guard_keys.items()})
angles0=[projected(matrices(v)[0]) for v in grid]
def arm_at(f):
    # Turn through the eye line between exposures. Keep both holds clear
    # of the pupils and carry the elbow on the same continuous IK branch.
    transit={12:-13,13:-7,14:29,15:39,
             22:34,23:30,24:32,25:36,32:34,33:30,34:31,35:34,
             41:27,42:29,43:-7,44:-11,45:-14,
             66:-20,81:-20,82:-11,83:-7,84:-8,85:-10,86:-12,
             105:-12,106:-7,107:29,108:36,109:43,
             128:30,129:-7,130:-15}
    theta=transit.get(f,guard_at(f)[0])
    if theta<0:theta=min(-15,theta)
    if 61<=f<=87:
        theta=np.interp(f,[61,64,66,67,69,72,73,74,76,79,80,81,83,87],[-19,-22,-25,-25,-18,-16,-19,-21,-16,-15,-25,-21,-15,-17])
    if f in (13,42,106,129):theta=5
    if f in (14,41,107,128):theta=26
    return np.array([np.interp(theta,angles0,col) for col in grid.T])
def bake(ob,f,props):
    for prop in props:
        if prop=='rotation_quaternion':
            if f and ob.rotation_quaternion.dot(previous[ob.name])<0:ob.rotation_quaternion.negate()
            previous[ob.name]=ob.rotation_quaternion.copy()
        ob.keyframe_insert(data_path=prop,frame=f)
previous={}
for ob in bpy.data.objects:
    ob.animation_data_clear()
    if ob.type=='MESH' and ob.data.shape_keys:ob.data.shape_keys.animation_data_clear()
for act in list(bpy.data.actions):
    if not act.users:bpy.data.actions.remove(act)
for ob in bpy.data.collections['Nightfall'].objects:ob.hide_render=False
for ob in D:
    if ob.name.startswith(('Contact','Impact','Flash','Spark','Trail','After','Blade trail')):ob.hide_render=True
sc.frame_end=N-1
sc.render.fps=20
sc.render.fps_base=1
sc.timeline_markers.clear()
for i,f in enumerate(hits):sc.timeline_markers.new('Parry '+str(i+1),frame=f)
def attack(W,k=.67,station=2.15,ang=15,dep=36,r=-15,size=.71,side=1):
    u=GUARD+EDGE*k
    hit=ap(W,[0,u,-.245*k*k])
    R=p.frame(ang,dep)@rot(Y,r)
    offset=R@np.array([0,station,-p.N_SAG*((station-p.N_GUARD)/p.N_EDGE)**2.23])
    base=hit-size*offset
    verts=co('Night blade')@R.T*size+base
    normal=unit(np.cross(W[:3,1],R[:,1]))
    if normal[1]>0:normal=-normal
    a=BVHTree.FromPolygons(ap(W,co("Katana blade")),[f.vertices[:] for f in D["Katana blade"].data.polygons])
    faces=[f.vertices[:] for f in D['Night blade'].data.polygons]
    def collides(gap):return a.overlap(BVHTree.FromPolygons(verts+normal*gap,faces))
    lo,hi=0,.4
    assert collides(lo) and not collides(hi)
    for j in range(17):
        gap=(lo+hi)/2
        if collides(gap):lo=gap
        else:hi=gap
    NW=np.eye(4)
    NW[:3,:3]=R
    NW[:3,3]=base+normal*(hi+.000007)
    return NW,hit,normal,hi

A=[]
points={}
for f in range(N+1):
    v=arm_at(f)
    # Roll onto the narrow edge for the passage between the pupils.
    dt=min(abs(f-k) for k in [13,42,106,129])
    edge=(-94,-53,-28,-18)[min(3,dt)]
    W=pose(v,edge,(-16,16))
    for n in HERO:bake(D[n],f,['location','rotation_quaternion'])
    for sd in AX:
        for part in ['upperarm.','forearm.','hand.']:
            bake(P[part+sd],f,['rotation_quaternion','location'])
    if f==72:
        pose((v+arm_at(73))*.5,edge,(-16,16))
        for n in HERO:bake(D[n],72.5,['location','rotation_quaternion'])
        for sd in AX:
            for part in ['upperarm.','forearm.','hand.']:
                bake(P[part+sd],72.5,['rotation_quaternion','location'])
    A.append(W)
    if f in rides:
        T,h,_,_=attack(W,*rides[f],size=size)
        points[f]=np.r_[T[:3,3],rides[f][2:]]
        print('CONTACT',f,points[f].round(3))

# Grip centre and angular channels. The rear sweep passes through camera depth.
rest0=[6.14,-4.13,2.84,15,4,0]
arc={0:rest0,6:rest0,11:[6.04,-4.1,4.21,77,11,6],14:[5.85,-4,5.02,132,12,18],
16:[5.01,-4.41,4.49,83,16,24],21:[5.1,-4.62,4.08,64,16,24],
24:[5.76,-4.18,4.46,109,16,14],26:[5.28,-4.51,4.07,65,19,14],
32:[5.48,-4.42,4.27,77,12,2],35:[5.74,-4.17,4.5,95,10,4],
37:[5.36,-4.57,4.33,49,16,9],43:[5.65,-4.9,2.9,-53,-26,2],
47:[6.16,-4.51,2.26,-107,-60,-6],54:[6.63,-4.31,2.20,-154,-26,-12],
60:[6.68,-4.36,2.18,-180,-7,-18],63:[6.11,-4.7,1.91,-180,-76,-18],
65:[5.45,-4.88,1.72,0,-12,-18],69:[5.82,-4.83,2.95,50,-30,-10],
70.5:[5.97,-4.56,3.52,84,-5,2],72:[5.51,-4.69,2.5,37,9,6],
76:[6.21,-4.51,2.32,19,4,4],78:[6.41,-4.30,2.06,2,2,4],
84:[5.0,-4.76,3.4,45,8,7],90:[5.95,-4.36,4.82,116,4,14],
97:[6.15,-4.12,5.28,139,5,11],106:[5.97,-4.16,5.46,135,8,17],
109:[5.46,-4.48,5.31,98,11,19],111:[4.48,-4.78,4.23,46,18,19],
125:[5.41,-4.8,4.02,63,6,10],128:[6.0,-4.61,3.6,32,-12,4],
133:[6.16,-4.32,2.49,-32,55,0],152:[6.16,-4.32,2.49,-32,55,0],
159:[6.14,-4.15,2.88,16,35,1],166:rest0,172:rest0,**points}
sample=track(arc)
def enemy(f):
    a=sample(f)
    if f in (20,27,30,38,123):
        a[0]+={20:.27,27:.43,30:.35,38:.28,123:.76}[f]
        a[2]+={20:.18,27:.24,30:.15,38:.16,123:.34}[f]
    if f==124:a[:3]+=[.47,0,.18]
    if f==125:a[0]+=.20
    if f==41:a[:]=[5.26,-4.82,4.42,-3,-26,5]
    offsets={
        42:[5.83,-4.79,3.98,-19,-50,3],
        43:[6.06,-4.74,3.24,-80,-55,0],
        44:[6.18,-4.61,2.82,-105,-45,-3],
        45:[6.24,-4.56,2.45,-111,-48,-4],
        62:[6.54,-4.58,2.23,-139,-42,-18],
        63:[6.38,-4.77,2.27,-99,-54,-18],
        64:[6.15,-4.93,2.10,-57,-59,-19],
        65:[5.75,-4.89,1.48,-34,-46,-18],
        68:[5.79,-4.78,1.28,-45,-52,-9],
        69:[6.46,-4.50,2.43,52,-66,-4],
        70:[6.43,-4.41,3.64,92,-24,4],
        71:[6.17,-4.45,4.01,69,5,5],
        72:[5.99,-4.41,3.76,-41,69,5],
        75:[5.93,-4.52,2.04,-62,-49,6],
        76:[6.87,-4.50,1.93,-28,-70,6],
        77:[7.62,-4.41,1.54,-23,-40,6],
        78:[7.46,-4.39,1.57,-20,-22,6],
        79:[6.98,-4.46,1.72,-19,-3,6],
        82:[6.83,-4.78,2.66,46,-67,5],
        83:[6.13,-4.77,3.13,36,-37,6]}
    if f in offsets:a=np.array(offsets[f],float)
    T=p.weapon(0,a)
    T[:3,3]=a[:3]
    # Withdraw towards camera before changing bearing at parry two.
    T[1,3]-={26:.14,27:.56,30:.48,31:.18}.get(f,0)
    return T
path=[enemy(f) for f in range(N+1)]
# Keep the outgoing sweep on the near side. Lift any low sweep above the deck.
steel=co('Night blade')*size
for f,T in enumerate(path):
    T[2,3]+=max(0,.07-ap(T,steel)[:,2].min())
# Fit the larger partner's stance jointly to both reach spheres, smoothed in time.
p.SHOULDERS=([.025,-.60,.90],[-.025,.65,.90])
weight=track({0:[7.36,-3.56,2.65,5,29],10:[7.35,-3.55,2.66,3,30],
14:[6.98,-3.54,2.72,1,24],18:[5.85,-3.82,2.43,14,32],
24:[6.95,-3.58,2.67,1,26],28:[6.08,-3.85,2.47,13,35],
35:[7.12,-3.6,2.67,2,25],39:[6.45,-3.85,2.53,11,32],
49:[7.21,-3.6,2.46,7,56],60:[7.52,-3.63,2.54,4,66],
66:[6.59,-3.79,2.31,17,41],70:[7.01,-3.65,2.56,8,32],
73:[6.65,-3.79,2.38,13,32],78:[7.62,-3.6,2.45,5,24],
80:[6.53,-3.88,2.32,19,31],85:[6.83,-3.7,2.54,8,29],
96:[7.25,-3.55,2.72,-2,23],106:[7.21,-3.64,2.78,-3,24],
112:[5.93,-3.9,2.45,14,32],122:[6.31,-3.92,2.28,20,36],
126:[6.96,-3.6,2.57,6,30],133:[7.31,-3.59,2.54,8,31],152:[7.31,-3.59,2.54,8,31],
166:[7.36,-3.56,2.65,5,29],172:[7.36,-3.56,2.65,5,29]})
guide=np.array([weight(f) for f in range(N+1)])
spines=np.array([rot(Z,yaw)@rot(Y,-lean) for lean,yaw in guide[:,3:]])
guide[:,2]=(guide[:,2]-FLOOR)*size+FLOOR
jump=np.array([curve(f,(103,0),(107,.27),(109,.31),(112,0)) for f in range(N+1)])
guide[:,2]+=jump
bases=guide[:,:3].copy()
anchors=np.array([ap(T,[[0,size*g,0] for g in p.GRIPS]) for T in path])-size*np.array(p.SHOULDERS)*[1,1,1.86]@spines.transpose(0,2,1)
for j in range(50):
    if j<38:bases[1:-1]=.16*guide[1:-1,:3]+.42*(bases[2:]+bases[:-2])
    for i in [1,0]:
        v=bases-anchors[:,i]
        l=norm(v)
        bases+=v*((np.clip(l,1.03,2.51*size)-l)/l)[:,None]
    bases[:,2]=np.clip(bases[:,2],1.71+jump,2.44+jump)
feet=bases.copy()
for j in range(14):feet[1:-1]=.25*(feet[2:]+feet[:-2])+.5*feet[1:-1]
# After fitting the trunk, bring the thrust in front of the leading knee.
# Carry the return stroke over the shoulder in depth while keeping its edge visible.
for f,ang,dep in [(71,43,45),(72,29,14)]:
    path[f][:3,:3]=p.frame(ang,dep)@rot(Y,5)
for f,amount in [(77,.41),(78,.68),(79,.59)]:
    path[f][1,3]-=amount
    bases[f,1]-=amount
def animate(f,sub=0.):
    base=bases[f]
    origin=np.zeros(3)
    p.stance[f]=(origin,spines[f],*guide[f,3:])
    move=path[f].copy()
    move[:3,3]=(move[:3,3]-base)/size
    parts=[]
    def send(ob,m,frame):
        parts.append(ob)
        m=m.copy()
        m[:3,3]=base+size*m[:3,3]
        place(ob,m)
        ob.scale=(size,)*3
    def alter(ob,n,val,frame):setattr(ob,n,np.array(val)*size)
    def steps(k):
        a,b,h=(feet[f]-base)/size
        z=(FLOOR+jump[f]-base[2])/size-FLOOR
        return [(a+.91,b+.34,z,-14,28),(a-.97,b-.38,z,0,18)]
    p.footwork=steps
    # Track the leading knee over the foot, clear of the thrust.
    chain=p.chain
    def bend(a,b,l1,l2,pole):
        if l1==1.55 and pole[0]==-.68:
            pole=pole.copy()
            pole[1]+={77:.16,78:.42,79:.66,80:.72}.get(f,0)
        return chain(a,b,l1,l2,pole)
    p.chain=bend
    try:p.pose_partner(f,move,send,alter)
    finally:p.chain=chain
    for ob in parts:bake(ob,f+sub,['location','rotation_quaternion','scale'])
for f in range(N+1):
    try:
        animate(f)
        if f==72:
            # Route the point around the guard in depth before the impact.
            saved=path[f].copy()
            path[f][:3,:3]=p.frame(-66,52)@rot(Y,5)
            animate(f,.5)
            path[f]=saved
    except Exception:print('UNREACHABLE',f,bases[f]);raise
cam=sc.camera
cam.data.shift_x=cam.data.shift_y=0
facing=unit(np.array([-.123,1.,-.008]))
target=np.array([4.76,-2.38,4.5])
dist=98.
cam.location=target-dist*facing
cam.rotation_mode='QUATERNION'
cam.rotation_quaternion=Vector(facing).to_track_quat('-Z','Y')
cam.data.lens=dist*36./616*48
cam.data.clip_end=300.
cam.data.dof.use_dof=False
bpy.context.view_layer.update()

# Reuse the four ages of each spray, retimed to this cut and its actual ridge.
for ob in D:
    if ' arc ' in ob.name or ob.name.startswith(('Skid.','Spray ')):ob.hide_render=True
for i,(old,h) in enumerate(zip(HITS,hits)):
    for age in range(4):
        ob=D['Spray %02d.%d'%(old,age)]
        k=rides[h][0]
        ob.location=ap(A[h],[0,GUARD+EDGE*k,-.245*k*k])+[0,-.15,0]
        ob.scale=(.71,)*3
        ob.hide_viewport=False
        ob.animation_data_clear()
        for time in (0,N):ob.keyframe_insert(data_path='location',frame=time)
        for frame in (0,h+age,h+age+1,N):
            ob.hide_render=frame!=h+age
            ob.keyframe_insert(data_path='hide_render',frame=frame)
D['December sun'].location.x+=1.02
for ob in sc.objects:
    ad=ob.animation_data
    if ad and ad.action:
        for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            for pt in fc.keyframe_points:pt.interpolation='CONSTANT' if fc.data_path=='hide_render' else 'LINEAR'
sc.frame_set(0)
for h,old in zip(hits,HITS):
    sc.frame_set(h)
    assert np.linalg.norm(np.array(D['Spray %02d.0'%old].matrix_world.translation)-ap(A[h],[0,GUARD+EDGE*rides[h][0],-.245*rides[h][0]**2]))<.16
sc.frame_set(0)
sc.cycles.samples=2
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'seven.blend'),compress=True)

