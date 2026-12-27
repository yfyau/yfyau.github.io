"""Sunset, drifting fans, white one-frame contact stars and fading sparks."""
from seven import *
from partner import create,make_material
import bpy

D=bpy.data.objects

def rgb(s):
    return tuple((x/255/12.92 if x<11 else ((x/255+.055)/1.055)**2.4) for x in bytes.fromhex(s))+(1.,)

def sky():
    # Window coordinates keep the distant sun and haze registered to the locked camera.
    for name,colors in [
        ('sky',[(.49,'FFA975'),(.635,'FFD28D'),(.75,'FFAD71'),(.86,'EE866B'),(1,'945373')]),
        ('hill 0',[(.38,'EF9C78'),(.70,'925873')]),
        ('hill 1',[(.35,'C88379'),(.65,'714C6C')]),
        ('hill 2',[(.30,'9F6C68'),(.58,'574464')])]:
        graph=bpy.data.materials['gb '+name].node_tree
        ramp=next(n for n in graph.nodes if n.type=='VALTORGB' and n.outputs[0].is_linked).color_ramp
        while len(ramp.elements)>1:ramp.elements.remove(ramp.elements[-1])
        for j,(u,color) in enumerate(colors):
            e=ramp.elements.new(u) if j else ramp.elements[0]
            e.position=u
            e.color=rgb(color)
        if name=='sky':
            r=next(n for n in graph.nodes if n.type=='VALTORGB' and n.outputs[0].is_linked)
            sep=next(n for n in graph.nodes if n.type=='SEPXYZ')
            graph.links.new(sep.outputs[1],r.inputs[0])
    a=np.arange(80)*2*math.pi/80
    points=[at(.136+.068*math.cos(x),.224+.068*math.sin(x),38) for x in a]
    sun=create('December sun',points,[tuple(range(len(a)))],make_material('Winter sun','FFEDB3',1.15))
    no_shadow(sun)

def at(x,y,d):
    return CAM+d*(FWD+((x-.5)*RIGHT+(.5-y)*UP)*36/S.LENS)

def no_shadow(ob):
    ob.visible_shadow=ob.visible_diffuse=ob.visible_glossy=ob.visible_transmission=False

def leaves(f,place):
    phase=2*math.pi*f/80
    for i,(x,y,r) in enumerate(((.115,.186,-34),(.785,.17,228))):
        # Reuse the approved modelled leaves in the new composition.
        d=13.15+1.5*i
        old=at(x,y,d)+np.array([.49852916,-11.35619213,3.11357547])-CAM
        if i==0:
            p=at(.262+.046*math.sin(phase),.175-.052*math.sin(2*phase-.2),24.)
        else:
            p=at(.899+.052*math.sin(phase+2),.207+.053*math.sin(3*phase+.5),24.)
        angle=math.sin(2*phase-i)*69
        m=S.about(rot(Y,angle),old,p-old)
        for n in ('leaf','stem','ribs'):
            place(D['Ginkgo '+n+('.001' if i else '')],m,f)

def mesh_streaks(name,segments,mats):
    vertices=[]
    faces=[]
    for a,b,width,j in segments:
        d=unit(b-a)
        perp=nrm(np.cross(d,FWD))*width
        c=a*.69+b*.31
        k=len(vertices)
        vertices.extend((a,c+perp,b,c-perp))
        faces.append(tuple(range(k,k+4)))
    ob=create(name,vertices,faces,mats[0])
    for m in mats[1:]:ob.data.materials.append(m)
    for p,segment in zip(ob.data.polygons,segments):p.material_index=int(segment[-1])
    no_shadow(ob)
    return ob

def blade_trails(poses,path,visible):
    """Two tapered lines describe the actual swept edge over part of an exposure.
    Sample rotations on the unit sphere so the smear curves with the swing.
    """
    mist=make_material('Mist highlight','FCE6C2',1.18)
    glint=make_material('Steel highlight','E4FBFF',1.38)
    ember=make_material('Backlight','FFA353',1.4)
    violet=make_material('Night highlight','B7A4C7',1.1)
    for name,seq,tip,edge,mats in [
            ('Gold', [p[5] for p in poses],TIP,-.31,[ember,mist,glint]),
            ('Night',path,3.383,-.136,[violet,mist,glint])]:
        for f in range(1,80):
            a,b=seq[f-1:f+1]
            delta=S.screen(ap(a,[0,tip,edge]))-S.screen(ap(b,[0,tip,edge]))
            speed=np.linalg.norm(delta)*480
            if speed<26:continue
            qa,qb=[Matrix(m[:3,:3]).to_quaternion() for m in (a,b)]
            v=[]
            faces=[]
            shades=[]
            for j,(fraction,wide,length) in enumerate(((.984,.026,.59),(.903,.014,.36))):
                pts=[]
                for t in np.linspace(.99-length,.99,12):
                    r=np.array(qa.slerp(qb,float(t)).to_matrix())
                    pts.append(lerp(a[:3,3],b[:3,3],t)+r@[0,fraction*tip,edge*fraction**2])
                for i,(point,d) in enumerate(zip(pts,np.gradient(pts,axis=0))):
                    thick=wide*(.04+math.sin((i/11)**1.6*math.pi)**.65)
                    offset=unit(np.cross(d,FWD))*thick
                    k=len(v)
                    v.extend((point-offset,point+offset))
                    if i:
                        faces.append((k-2,k-1,k+1,k))
                        shades.append(0 if i<5 or j else 1 if i<9 else 2)
            ob=create('%s arc %02d'%(name,f),v,faces,mats[0])
            for mat in mats[1:]:ob.data.materials.append(mat)
            for p,index in zip(ob.data.polygons,shades):p.material_index=index
            no_shadow(ob)
            for t,on in ((0,False),(f,True),(f+1,False)):visible(ob,on,t)

def animate(flashes,poses,path,key,visible,place):
    blade_trails(poses,path,visible)
    sky()
    for name in ('Sparks','Embers'):
        bpy.data.objects.remove(D[name],do_unlink=True)
    shades=[make_material('Ember '+str(j),c,e) for j,(c,e) in enumerate([
        ('FFBD4D',1.8),('FF9D37',1.6),('FF5D15',1.48),('EB4711',1.05)])]
    hot=make_material('Parry core','FFFBEF',14)
    D['Impact star'].data.materials[0]=hot
    sp,faces=bb.cubesphere(5)
    core=create('Flash centre',sp*.078,faces,hot)
    no_shadow(core)
    for i,k in enumerate(HITS):
        rng=np.random.default_rng(60+i)
        groups=[[] for _ in range(4)]
        last=k==57
        for j in range(78 if last else 47):
            # Longer plumes fly away from the cheek. Alternate rising and falling fans.
            a=rng.uniform(-math.pi,math.pi) if j<20 else rng.uniform(-1.27,1.38)+(.49 if i%2==0 else -.64)
            ray=math.cos(a)*RIGHT+math.sin(a)*UP
            l=rng.uniform(.36,1.92 if last else 1.47)
            if ray[0]<0:l=min(l,.46/-ray[0])
            w=rng.uniform(.014,.042)
            for age in range(4):
                h=l*(.67+.25*age)
                t=l*(.09,.58,.99,1.34)[age]
                drop=UP*(age**2*rng.uniform(.015,.041))
                if age>1 and j%3==1:continue
                groups[age].append((t*ray-drop,h*ray-drop,w*(1-.155*age),min(3,age+j%2)))
        for age,segments in enumerate(groups):
            ob=mesh_streaks('Spray %02d.%d'%(k,age),segments,shades)
            ob.location=flashes[k]+.049*(CAM-flashes[k])
            for f,on in ((0,False),(k+age,True),(k+age+1,False)):visible(ob,on,f)
    for sd in AX:
        trails=[]
        for j in range(9):
            p=np.array([.69 if sd=='L' else -.87,-.51,FLOOR+.022])+[.26*math.cos(j*5),.27*math.sin(j*3),0]
            trails.append((p,p+[.22+.20*math.sin(j)**2,0,.014+.067*math.sin(j*5)**2],.014,j%3))
        ob=mesh_streaks('Skid.'+sd,trails,shades)
        for f,on in ((0,False),(58,True),(62,False)):visible(ob,on,f)
        for f in range(58,62):key(ob,'location',[step(f,sd)[0],0,0],f)
    for f in range(81):
        leaves(f,place)
        k=max((k for k in HITS if k<=f),default=12)
        age=f-k
        p=flashes[k]
        for name in ('Flash centre','Impact star','Contact glow','Spark light'):
            ob=D[name]
            visible(ob,(0<=age<=2 if name in ('Contact glow','Spark light') else age==0),f)
            offset={'Flash centre':0,'Impact star':.038,'Contact glow':.057,'Spark light':.032}[name]
            key(ob,'location',p+(CAM-p)*offset,f)
            if name=='Spark light':
                key(ob.data,'energy',(146 if k==57 else 81)*(1,.33,.08)[max(0,min(age,2))],f)
            else:
                size=(1.75 if k==57 else 1.21)*(.57**max(age,0) if name=='Contact glow' else 1)
                key(ob,'scale',[size]*3,f)
            if name=='Impact star':
                key(ob,'rotation_euler',[0,.37*HITS.index(k),0],f)
