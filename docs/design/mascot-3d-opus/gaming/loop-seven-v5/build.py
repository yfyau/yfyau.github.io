"""Build the native camera-left guard and the seven-beat sparring partner."""
import os,sys,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from seven import *
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(STILLS,'F32.blend')),load_ui=False)
D=bpy.data.objects
sc=bpy.context.scene
rig=D['BeeRig']
P=rig.pose.bones
rest={p.name:np.array(p.bone.matrix_local)[:3,:3] for p in P}
sc.render.fps,sc.render.fps_base=20,1
sc.frame_start,sc.frame_end=0,LAST-1
sc.render.resolution_x,sc.render.resolution_y=WIDTH,HEIGHT
sc.render.resolution_percentage=100
sc.cycles.samples=3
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


sc.camera.location=CAM
sc.camera.data.lens=S.LENS
sc.camera.data.shift_x=SHIFT
sc.camera.data.shift_y=LIFT
sc.camera.data.dof.focus_distance=22.71
sc.camera.data.dof.aperture_fstop=3.2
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


def bee(f,pose):
    q,H,C,M,legs,W,A=pose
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

    i,t=impulse(f)
    _,lag=impulse((f-2)%LAST)
    for sd,s in AX.items():
        for n,pitch,azimuth,roll in [('WingUp.',35,14,39),('WingLo.',15,13,0)]:
            if n=='WingUp.' and s<0:pitch,azimuth,roll=36,24,66
            angle=math.sin(math.pi*f/12)*2.7+lag*3.8
            name=n+sd
            axis=np.array(P[name].bone.tail_local-P[name].bone.head_local)
            r=rot(Y,s*(pitch+angle))@rot(Z,s*azimuth)@rot(axis,s*roll)
            setrot(name,r,I)
        sway=math.sin(f*math.pi/20)*4.5+(lag-t)*10.+timing(f)[-1]*1.6
        for n,v in [('antenna1.',.42),('antenna2.',.58)]:
            setrot(n+sd,rot(Y,v*(s*8-sway))@rot(X,v*(-14+s*3+4*lag)),I)
    for n,p in P.items():
        if n in rotations:
            quat(p,rotations[n],f)
        if n=='hips':
            key(p,'location',rest[n].T@q['hip'],f)
        else:p.location=(0,0,0)
    blink=curve(f,(107,0),(108,.48),(109,1),(110,.66),(111,.15),(112,0))
    for ob in (o for o in D if o.type=='MESH' and o.name.startswith('Eye.') and o.data.shape_keys):
        for n,v in [('side',.88*(1-blink)),('foe',.12*(1-blink)),('blink',blink)]:
            key(ob.data.shape_keys.key_blocks[n],'value',v,f)
    for n in ('blade','hilt','guard','honeycomb'):
        place(D['Katana '+n],W,f)

def tails():
    # Existing rounded sash profiles, carried from the animated knot.
    anchors=[]
    for f in range(LAST+1):
        sc.frame_set(f)
        anchors.append(np.array(D['Sash knot'].bound_box).mean(0))
    for i in (0,1):
        ob=D['Sash tail %d'%i]
        v=bee_rig.co(ob).reshape(11,-1,3)
        u=np.linspace(0,1,v.shape[1])[None,:,None]
        profile=v-v.mean(axis=0)
        ob.shape_key_add(name='Basis')
        blocks=ob.data.shape_keys
        blocks.use_relative=False
        for f in range(LAST+1):
            _,lag=impulse((f-2)%LAST)
            trail=curve(f/1.5,(55,0),(59,1),(62,.7),(67,-.18),(72,0),(74,-.18),(79,0))
            width=1.28+.26*i
            z=(-.44+.34*i)*u+.12*np.sin(u*np.pi)*(i-.45)
            z+=u**1.5*(.31*lag+.28*trail+.08*np.sin(f*math.pi/10-4*u+i))
            center=np.concatenate([-u*width,.22*u+.18*u*i,z],axis=2)
            shape=ob.shape_key_add(name='F%02d'%f,from_mix=False)
            shape.data.foreach_set('co',np.asarray(anchors[f]+profile+center,'f').ravel())
            shape.interpolation='KEY_LINEAR'
            key(blocks,'eval_time',shape.frame,f)

def extend_bridge():
    # Continue the F32 deck and rail past both stances in the wider framing.
    for ob in list(D):
        if ob.name.startswith(('Plank ','Rail')):
            ob.scale.x*=1.51
            ob.location.x+=3.45
    def copy(ob,offset):
        obj=ob.copy()
        ob.users_collection[0].objects.link(obj)
        obj.location+=Vector(offset)
    for i in range(14):
        copy(D['Plank '+str(i)],[0,-.52*14,0])
    for n in ('End post','Post ball','Post cap'):
        copy(D[n],[5.64,.048,0])
    for x in (3.78,5.66):
        copy(D['Post.003'],[x,.0087*x,0])
    # Preserve the matte coordinates relative to the camera.
    for n in ('Sky','Hill 0','Hill 1','Hill 2'):
        D[n].location+=Vector(CAM-np.array([.49852916,-11.35619213,3.11357547]))

extend_bridge()

def katana():
    # Keep F32 blade section and grip diameter. Reduce guard radius for cheek clearance.
    # The metal collars and pommel translate with their ends of the new wrap.
    for n in ('guard','hilt','honeycomb','blade'):
        ob=D['Katana '+n]
        for point in ob.data.vertices:
            y=point.co.y
            if n=='blade':
                t=(y-.88)/2.
                point.co.y=GUARD+EDGE*t
                point.co.z-=.008*t*t
            elif n=='hilt':
                point.co.y=GUARD+(y-.88)*(GUARD-BUTT-.132)/1.655
            else:
                if y>0:
                    point.co.x*=.78
                    point.co.z*=.78
                    point.co.y=GUARD+(y-.88 if y<.905 else .025+(y-.905)*.13)
                else:
                    point.co.y+=BUTT+.907
        ob.data.update()

katana()

poses=[action(f) for f in range(LAST+1)]
for f,pose in enumerate(poses):
    bee(f,pose)
    W=pose[5]
    if f in [0,*HITS,89,109]:
        print('F',f,round(projected(W),1), 'midpoint',W[:3,3].round(3),'contact',ap(W,[0,GUARD+.6*EDGE,-.08]).round(3),'tip',ap(W,[0,TIP,-.31]).round(2))
tails()
bpy.data.objects.remove(D['Enemy blade'],do_unlink=True)
import partner
partner.create_partner()
path,flashes=partner.attack_path(poses)
partner.fit(path)
for f,W in sorted([*enumerate(path),*partner.inbetweens(path)]):
    partner.pose_partner(f,W,place,key)
import effects
effects.animate(flashes,poses,path,key,visible,place)
for i,f in enumerate(HITS):sc.timeline_markers.new('Parry %d'%(i+1),frame=f)
sc.timeline_markers.new('Exhale',frame=109)
# Set interpolation explicitly. Blender 5.2 can ignore the preference on insertion.
for ob in sc.objects:
    if ob.animation_data and ob.animation_data.action:
        ad=ob.animation_data
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
        for fc in bag.fcurves:
            for p in fc.keyframe_points:p.interpolation='LINEAR'
sc.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'seven.blend'),compress=True,copy=True)
