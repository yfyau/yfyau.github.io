"""Sunset, drifting fans, white one-frame contact stars and fading sparks."""
from seven import *
from partner import create,make_material,N_TIP,N_SAG,N_GUARD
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
    points=[at(.122+.058*math.cos(x),.171+.058*WIDTH/HEIGHT*math.sin(x),38) for x in a]
    sun=create('December sun',points,[tuple(range(len(a)))],make_material('Winter sun','FFEDB3',1.15))
    no_shadow(sun)

def at(x,y,d):
    return CAM+d*(FWD+((x-.5+SHIFT)*RIGHT+((.5-y)*HEIGHT/WIDTH+LIFT)*UP)*36/S.LENS)

def no_shadow(ob):
    ob.visible_shadow=ob.visible_diffuse=ob.visible_glossy=ob.visible_transmission=False

def leaves(f,place):
    phase=2*math.pi*f/LAST
    for i,(x,y,r) in enumerate(((.115,.186,-34),(.785,.17,228))):
        # Reuse the approved modelled leaves in the new composition.
        d=13.15+1.5*i
        old=np.array([.49852916,-11.35619213,3.11357547])+d*(FWD+((x-.5)*RIGHT+(.5-y)*UP)*36/60)
        if i==0:
            p=at(.262+.046*math.sin(phase),.175-.052*math.sin(2*phase-.2),24.)
        else:
            p=at(.915+.035*math.sin(phase+2),.128+.032*math.sin(3*phase+.5),24.)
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

def exposure_material(name,tint):
    """Premultiplied radiance plus transmission gives a continuous fade at low samples."""
    mat=make_material(name,tint)
    graph=mat.node_tree
    nodes=graph.nodes
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    emit=next(n for n in nodes if n.type=='EMISSION')
    alpha=nodes.new('ShaderNodeAttribute')
    alpha.attribute_name='opacity'
    transmission=nodes.new('ShaderNodeMath')
    transmission.operation='SUBTRACT'
    transmission.inputs[0].default_value=1.
    through=nodes.new('ShaderNodeBsdfTransparent')
    add=nodes.new('ShaderNodeAddShader')
    graph.links.new(alpha.outputs['Fac'],transmission.inputs[1])
    graph.links.new(transmission.outputs[0],through.inputs['Color'])
    graph.links.new(alpha.outputs['Fac'],emit.inputs['Strength'])
    graph.links.new(through.outputs[0],add.inputs[0])
    graph.links.new(emit.outputs[0],add.inputs[1])
    graph.links.new(add.outputs[0],out.inputs['Surface'])
    return mat

def blade_trails(poses,path,visible):
    """Integrate a short exposure from the previous pose into the cutting stroke.
    Fade to zero at both ends of the blade and both ends of the exposure.
    """
    gold=exposure_material('Warm shutter','FFE7AB')
    steel=exposure_material('Steel shutter','DFDBF2')
    count=37
    for name,seq,tip,edge,guard,mat in [
            ('Gold',[p[5] for p in poses],TIP,-.246,GUARD,gold),
            ('Night',path,N_TIP,-N_SAG-.117,N_GUARD,steel)]:
        frames={instant for k in HITS for instant in (k-1,k)}
        if name=='Night':frames.update(SWEEP_TRAIL)
        for f in sorted(frames):
            sweep=name=='Night' and f in SWEEP_TRAIL
            a,b=seq[f-1:f+1]
            delta=RES*(S.screen(ap(a,[0,tip,edge]))-S.screen(ap(b,[0,tip,edge])))
            speed=np.linalg.norm(delta)
            if not sweep and f not in HITS and speed<85:continue
            qa,qb=[Matrix(m[:3,:3]).to_quaternion() for m in (a,b)]
            v,faces,opacity=[],[],[]
            exposure=.86 if sweep else min(.68,88/max(1,speed))
            for i,u in enumerate(np.linspace(0,1,count)):
                t=1-exposure*(1-u)
                r=np.array(qa.slerp(qb,float(t)).to_matrix())
                p=lerp(a[:3,3],b[:3,3],t)
                fade=smooth(u)**1.45*smooth((1-u)/.19)
                for j,s in enumerate(np.linspace(0,1,count)):
                    y=guard+(tip-guard)*s
                    point=p+r@[0,y,edge*s**2]+.086*FWD
                    v.append(point)
                    feather=smooth((s-.13)/.57)*smooth((1-s)/.19)
                    strength=.19 if name=='Gold' else (.18 if sweep else .16)
                    opacity.append(strength*fade*feather*smooth(S.screen(point)[1]/.065))
                    if i and j:
                        k=len(v)-1
                        faces.append((k-count-1,k-count,k,k-1))
            ob=create(f'{name} arc {f:02d}',v,faces,mat)
            attr=ob.data.attributes.new('opacity','FLOAT','POINT')
            attr.data.foreach_set('value',np.asarray(opacity,dtype='f'))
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
    # A small, round white contact replaces the four long white rays.
    star=D['Impact star']
    star.rotation_euler=(0,0,0)
    star.data.clear_geometry()
    ring=[.097*(RIGHT*math.cos(t)+UP*math.sin(t)) for t in np.arange(24)*math.pi/12]
    star.data.from_pydata(ring,[],[tuple(range(len(ring)))])
    star.data.update()
    star.data.materials[0]=hot
    sp,faces=bb.cubesphere(5)
    core=create('Flash centre',sp*.078,faces,hot)
    no_shadow(core)
    for i,k in enumerate(HITS):
        rng=np.random.default_rng(60+i)
        groups=[[] for _ in range(4)]
        last=k==86
        # Keep the continuation of the curved point clear of streaks.
        W=poses[k][5]
        root,tip=RES*S.screen(ap(W,[[0,TIP-.38,-.199],[0,TIP,-.246]]))
        axis=math.atan2(root[1]-tip[1],tip[0]-root[0])
        for j in range(54 if last else 36):
            # Longer plumes fly away from the cheek. Alternate rising and falling fans.
            a=rng.uniform(-math.pi,math.pi) if j<20 else rng.uniform(-1.27,1.38)+(.49 if i%2==0 else -.64)
            delta=(a-axis+math.pi)%(2*math.pi)-math.pi
            if abs(delta)<.59:
                # Spread deflected embers instead of stacking at the rim of the cone.
                a=axis+math.copysign(.59+(.59-abs(delta))*.88,delta)
            ray=math.cos(a)*RIGHT+math.sin(a)*UP
            l=rng.uniform(.31,1.41 if last else 1.18)
            if ray[0]<0:l=min(l,.46/-ray[0])
            w=rng.uniform(.014,.042)
            for age in range(4):
                h=l*(.67+.25*age)
                t=l*(.09,.58,.99,1.34)[age]
                drop=UP*(age**2*rng.uniform(.015,.041))
                if age>1 and j%3==1:continue
                if last and age==3 and ray[0]>.12:continue
                groups[age].append((t*ray-drop,h*ray-drop,w*(1-.155*age),min(3,age+j%2)))
        for age,segments in enumerate(groups):
            ob=mesh_streaks('Spray %02d.%d'%(k,age),segments,shades)
            ob.location=flashes[k]+.049*(CAM-flashes[k])
            if age>0:
                # At full extension the spray crosses both gloves. Send the
                # ends past the guard behind the grip on the same camera rays.
                guard=ap(path[k+age],[0,N_GUARD,0])-CAM
                edge=(guard@RIGHT)/(guard@FWD)
                depth=(path[k+age][:3,3]-CAM)@FWD+.34
                origin=np.array(ob.location)-CAM
                for vertex in ob.data.vertices:
                    ray=origin+np.array(vertex.co)
                    if ray@RIGHT>edge*(ray@FWD):
                        vertex.co=ray*(depth/(ray@FWD))-origin
                ob.data.update()
            for f,on in ((0,False),(k+age,True),(k+age+1,False)):visible(ob,on,f)
    for sd in AX:
        trails=[]
        for j in range(9):
            p=np.array([BEE_X+(.60 if sd=='L' else -.79),BEE_Y-.51,FLOOR+.022])+[.26*math.cos(j*5),.27*math.sin(j*3),0]
            trails.append((p,p+[.22+.20*math.sin(j)**2,0,.014+.067*math.sin(j*5)**2],.014,j%3))
        ob=mesh_streaks('Skid.'+sd,trails,shades)
        for f,on in ((0,False),(87,True),(92,False)):visible(ob,on,f)
        for f in range(87,92):key(ob,'location',[step(f,sd)[0],0,0],f)
    for f in range(LAST+1):
        leaves(f,place)
        k=max((k for k in HITS if k<=f),default=HITS[0])
        age=f-k
        p=flashes.get(f,flashes[k])
        for name in ('Flash centre','Impact star','Contact glow','Spark light'):
            ob=D[name]
            visible(ob,(0<=age<=(3 if k==86 else 2) if name in ('Contact glow','Spark light') else age==0),f)
            offset={'Flash centre':0,'Impact star':.038,'Contact glow':.057,'Spark light':.032}[name]
            key(ob,'location',p+(CAM-p)*offset,f)
            if name=='Spark light':
                key(ob.data,'energy',(146 if k==86 else 81)*(1,.33,.08)[max(0,min(age,2))],f)
            else:
                size=(1.57 if k==86 else 1.27)*(.57**max(age,0) if name=='Contact glow' else 1)
                key(ob,'scale',[size]*3,f)
