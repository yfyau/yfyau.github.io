"""Bake one four-second deflection study from the approved stills. Blender 5.2."""
import os,sys,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from motion import *
from reference import read

T,feet,shoe=read()
D=bpy.data.objects
sc=bpy.context.scene
rig=D['BeeRig']
P=rig.pose.bones
rest={p.name:np.array(p.bone.matrix_local)[:3,:3] for p in P}
sc.render.fps,sc.render.fps_base=20,1
sc.frame_start,sc.frame_end=0,79
sc.render.resolution_x=sc.render.resolution_y=480
sc.render.resolution_percentage=100
sc.cycles.samples=4
sc.render.threads_mode='FIXED'
sc.render.threads=2
sc.render.filepath='//frames/f'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'

def key(ob,name,value,f):
    setattr(ob,name,value)
    ob.keyframe_insert(data_path=name,frame=f)

def visible(ob,on,f):
    key(ob,'hide_render',not on,f)
    key(ob,'hide_viewport',not on,f)

def fingers():
    # The approved grip has different topology. On the free hand wrap the finger
    # centres round the shaft, then land the surface on the closed glove.
    with bpy.data.libraries.load(os.path.abspath(os.path.join(STILLS,'F00.blend'))) as (_,lib):
        lib.objects=['Arm.R']
    ob=lib.objects[0]
    ob.name='Open.R'
    ob.parent=rig
    ob.modifiers['BeeRig'].object=rig
    bpy.data.collections['Bee'].objects.link(ob)
    ob.shape_key_add(name='Basis')
    target=ob.shape_key_add(name='Grip')
    ref=D['Arm.R']
    tree=BVHTree.FromPolygons(bee_rig.co(ref),[p.vertices[:] for p in ref.data.polygons])
    v=bee_rig.co(ob)
    mask=v[:,0]<-1.73
    p=v[mask]*[-1,1,1]
    x,y,z=p.T
    a=np.clip((x-1.966)/.29,0,1)
    th=a*2.65
    radius=np.clip(z-1.972,.065,.181)
    dest=np.stack([1.966+.141*np.sin(th)+.026*a,
                   y*(1-.3*a),1.972+radius*np.cos(th)],1)
    thumb=(y<-.169)&(x<2.073)
    dest[thumb]=p[thumb]+[.004,.109,-.218]*smooth((x[thumb,None]-1.78)/.22)
    guess=lerp(p,dest,smooth((x[:,None]-1.83)/.13))
    goal=np.array([tree.find_nearest(Vector(w))[0] for w in guess*[-1,1,1]])
    v[mask]=lerp(v[mask],goal,smooth((x[:,None]-1.73)/.11))
    target.data.foreach_set('co',v.astype('f').ravel())
    return ob,target

free,close=fingers()
track={}
def quat(ob,r,f):
    value=r.copy() if isinstance(r,Quaternion) else Matrix(r).to_quaternion()
    if ob.name in track and value.dot(track[ob.name])<0:
        value.negate()
    track[ob.name]=value
    ob.rotation_mode='QUATERNION'
    key(ob,'rotation_quaternion',value,f)

def place(ob,M,f):
    key(ob,'location',M[:3,3],f)
    quat(ob,M[:3,:3],f)

def props(f,W):
    for n in ('blade','hilt','guard','honeycomb'):
        place(D['Katana '+n],W,f)
    enemy=D['Enemy blade']
    visible(enemy,19<=f<=45,f)
    start,end=T[32]['enemy'],T[40]['enemy']
    r=smooth((f-33)/7)
    m=np.eye(4)
    m[:3,:3]=qrot(start[:3,:3],end[:3,:3],r)
    m[:3,3]=lerp(start[:3,3],end[:3,3],r)
    if f<32:
        m[:3,3]+=(.89*S.RIGHT+5.25*S.UP)*(1-((max(19,f)-19)/13)**2.35)
    if 33<f<40:
        m[:3,3]+=(.6*S.RIGHT+.57*S.UP)*math.sin(r*math.pi)
    if f>40:
        m[:3,3]+=(.36*S.RIGHT+.49*S.UP)*min(6,f-40)
    place(enemy,m,f)
    for n in ('Contact glow','Impact star','Sparks','Embers','Spark light'):
        ob=D[n]
        visible(ob,32<=f<=36,f)
        decay=float(np.clip((37-f)/5,0,1))
        if n=='Spark light':
            key(ob.data,'energy',37*decay**2,f)
        else:
            streak=n in ('Sparks','Embers')
            size=(1+.09*(f-32)) if streak and 32<=f<=34 else decay**(1 if streak else 2)
            key(ob,'scale',[max(.001,size)]*3,f)
            if streak:
                key(ob,'rotation_euler',[0,-.069*max(0,f-32),0],f)

# Preserve both miniature ginkgo fans as rigid models between the stills.
DRIFT={0:((.113,.192,51),(.811,.312,-33)),18:((.129,.232,18),(.848,.285,54)),
       32:((.115,.186,-34),(.785,.17,228)),40:((.068,.419,-51),(.629,.126,84)),
       56:((.077,.454,-105),(.808,.208,6))}
def leaves(f):
    a,b,_=progress(f)
    t=smooth((f-a)/(b-a))
    for i in (0,1):
        x,y,angle=lerp(DRIFT[a][i],DRIFT[b%80][i],t)
        ox,oy,oa=DRIFT[32][i]
        def center(x,y):
            return S.CAM+(S.FWD+((.5-y)*S.UP+(x-.5)*S.RIGHT)*36/S.LENS)*(13.15+1.5*i)
        M=S.about(rot(Y,angle-oa),center(ox,oy),center(x,y)-center(ox,oy))
        for n in ('leaf','stem','ribs'):
            place(D['Ginkgo '+n+('.001' if i else '')],M,f)

def bake(f,x):
    a,b,t=progress(f)
    q,H,C,M,legs=bodies(f,feet,shoe)
    A=evaluate(f,poses(f),x)
    W=C@sword(A)
    rotations={}
    def setrot(n,R,parent):
        r=rest[n]
        rotations[n]=Matrix(r.T@parent.T@R@r).to_quaternion()
    I=np.eye(3)
    setrot('hips',H[:3,:3],I)
    setrot('chest',C[:3,:3],H[:3,:3])
    setrot('head',M[:3,:3],C[:3,:3])
    for sd,arm in A.items():
        prev=I
        for name,r in zip(['upperarm','forearm','hand'],joint(sd,arm['u'],arm['v'],arm['R'],arm['twist'])):
            setrot(name+'.'+sd,r,prev)
            prev=r
        prev=H[:3,:3]
        for name,r in zip(['thigh','shin','foot'],legs[sd]['R']):
            setrot(name+'.'+sd,r,prev)
            prev=r
    lock=next((k for k in KEYS if k==f),{7:0,19:18,33:32,41:40,57:56,78:0,79:0}.get(f))
    if lock is not None:
        W=T[lock]['sword']
    open_amount=1-float(smooth((f-12)/4)*smooth((47-f)/4))
    visible(free,f<17 or f>=43,f)
    visible(D['Arm.R'],17<=f<43,f)
    key(close,'value',1-open_amount,f)
    for n,p in P.items():
        u=float(t)
        if n.startswith('antenna'):
            u=float(t-.149*math.sin(t*math.pi)*(1 if '2.' in n else .68))
        value=T[a]['rot'][n].slerp(T[b]['rot'][n],u)
        if n in rotations:
            value=rotations[n]
        elif n.startswith(('thumb','index','middle','ring','pinky')) and n.endswith('.R'):
            value=T[32]['rot'][n].slerp(T[0]['rot'][n],open_amount)
        if lock is not None:
            value=T[lock]['rot'][n]
        if n.startswith('WingUp') and f not in KEYS:
            knots=[7,9,11,14,16,17,18,19,20,22,24,26,28,31,32]
            values=[0,6,11,9,16,15,0,18,19,19,19,12,5,0,0] if n.endswith('L') else [0,0,0,1,6,10,0,14,15,16,14,9,4,0,0]
            r=rest[n]
            value=Matrix(r.T@rot(Y,AX[n[-1]]*np.interp(f,knots,values))@r).to_quaternion()@value
        if n.startswith('antenna') and f not in KEYS:
            phase=math.sin(math.pi*(f-a)/(b-a))
            value=value@Quaternion((1,0,0),.076*phase*math.sin(.64*f-(.7 if '2.' in n else 0)))
        if (n=='antenna1.R' and 42<=f<=52) or (n=='antenna1.L' and 35<=f<=39):
            # On the deep counter-lean the near feeler trails the skull.
            # Keep it in the camera gate by swinging about its own socket.
            deflect=[6,17,26,18,6][f-35] if f<40 else [4,12,24,36,47,53,51,39,24,11,3][f-42]
            basis=M[:3,:3]@rest[n]
            value=Matrix(basis.T@rot(S.FWD,deflect)@basis).to_quaternion()@value
        quat(p,value,f)
        if n=='hips':
            key(p,'location',T[lock]['loc'][n] if lock is not None else rest[n].T@q['hip'],f)
        else:
            p.location=(0,0,0)
    for ob in (o for o in D if o.type=='MESH' and o.name.startswith('Eye.') and o.data.shape_keys):
        for n,v in zip(('side','foe'),lerp(T[a]['eye'],T[b]['eye'],t)):
            key(ob.data.shape_keys.key_blocks[n],'value',float(v),f)
    props(f,W)
    leaves(f)

def streamers():
    # Keep the source vertices at the five beats. At handover the next tail
    # samples the same profile and centreline on its own station grid.
    for i in (0,1):
        ob=D['Sash tail %d'%i]
        samples=len(T[32]['tails'][i][0])
        u=np.linspace(0,1,samples)
        shapes={}
        for k in KEYS:
            v=T[k]['tails'][i]
            if k==18:
                # Four corners expanded to the same rounded profile count.
                a,b,c,d=v
                v=np.array([(c+d)/2,c,lerp(c,b,.24),lerp(c,b,.54),lerp(c,b,.83),b,
                            (a+b)/2,a,lerp(a,d,.35),lerp(a,d,.8),d])
            stops=np.rint(np.linspace(0,samples-1,v.shape[1])).astype(int)
            v=np.array([[np.interp(np.arange(samples),stops,s) for s in r.T] for r in v]).transpose(0,2,1)
            shapes[k]=v-T[k]['knot']
        ob.shape_key_add(name='Basis')
        blocks=ob.data.shape_keys
        blocks.use_relative=False
        for f in range(81):
            a,b,t=progress(f)
            # Follow the moving knot exactly. Delay the tip and allow a small settling wave.
            phase=math.sin(math.pi*(f-a)/(b-a))
            lag=(t-.19*math.sin(math.pi*t)*u)[None,:,None]
            v=lerp(shapes[a],shapes[b],lag)+knots[f]
            v[:,:,2]+=u**1.6*.1*phase*np.sin(.59*f-3*u+i)
            if 8<f<18:
                v[:,:,2]+=u**.75*.385*math.sin((f-8)*math.pi/10)**2
            if 41<f<55:
                v[:,:,2]-=u**1.1*.33*math.sin((f-41)*math.pi/14)**2
                v[:,:,1]-=u**1.1*.24*math.sin((f-41)*math.pi/14)**2
            if 18<f<32:
                v[:,:,2]+=u**1.6*.21*math.sin((f-18)*math.pi/14)**2
            shape=ob.shape_key_add(name='F%02d'%f,from_mix=False)
            shape.data.foreach_set('co',np.asarray(v,'f').ravel())
            shape.interpolation='KEY_LINEAR'
            key(blocks,'eval_time',shape.frame,f)

with open(os.path.join(ROOT,'offsets.json')) as file:
    offsets=json.load(file)
for f in range(81):
    bake(f,np.array(offsets.get(str(f),np.zeros(18))))
knots=[]
for f in range(81):
    sc.frame_set(f)
    knots.append(np.array(D['Sash knot'].bound_box).mean(0))
streamers()
sc.frame_set(0)
for f,name in zip(KEYS,('Ready','Guard','Clash','Flick up','Follow-through','Wrap')):
    sc.timeline_markers.new(name,frame=f)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'loop.blend'),compress=True,copy=True)
