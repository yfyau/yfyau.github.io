"""A faceless cloth-and-shadow sparring partner. All dimensions in bridge units."""
import bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from seven import *

def make_material(name,hexcolor,strength=1):
    c=bytes.fromhex(hexcolor)
    rgb=tuple((x/255/12.92 if x<11 else ((x/255+.055)/1.055)**2.4) for x in c)+(1.,)
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=rgb
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    nodes.clear()
    e=nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value=rgb
    e.inputs['Strength'].default_value=strength
    mat.node_tree.links.new(e.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return mat

def create(name,v,faces,mat):
    assert name not in bpy.data.objects,name
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me)
    collection.objects.link(ob)
    me.materials.append(mat)
    return ob

def rings(name,profile,mat,n=20):
    """Cross sections normal to the local Z axis."""
    theta=np.arange(n)*2*math.pi/n
    v=[]
    for z,rx,ry,*dx in profile:
        v.extend(zip(rx*np.cos(theta)+sum(dx),ry*np.sin(theta),np.full(n,z)))
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(len(profile)-1) for j in range(n)]
    faces.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
    return create(name,v,faces,mat)

def spindle(name,radii,mat):
    return rings(name,[(t,r,r) for t,r in radii],mat)

def tube(name,start,end,radius,mat):
    obj=spindle(name,[(start,radius),(end,radius)],mat)
    # Model every sword part in common hilt space with the blade along +Y.
    for v in obj.data.vertices:
        v.co=Vector([v.co.x,v.co.z,-v.co.y])
    return obj

def create_partner():
    global collection
    collection=bpy.data.collections.new('Nightfall')
    bpy.context.scene.collection.children.link(collection)
    shadow=make_material('Aubergine','211B30')
    near=make_material('Fold','2C223B')
    far=make_material('Ink','171528')
    silk=make_material('Streamer','392339')
    bright=make_material('Bright steel','FFF1CB',1.45)
    dark=make_material('Blue steel','353149')
    gold=make_material('Oxide brass','DC9353')
    rings('Cowl',[(-.38,.19,.20),(-.31,.303,.30,-.025),(-.14,.374,.34,-.045),
          (.087,.381,.35,-.03),(.245,.327,.29),(.355,.218,.206,.032),(.405,.088,.088,.05),
          (.414,.018,.018,.064)],shadow,32)
    rings('Shade collar',[(-.18,.27,.26),(-.06,.421,.365),(.094,.354,.326),(.15,.241,.22)],near)
    rings('Coat',[(0,.247,.285),(.24,.25,.31),(.61,.352,.376),
                  (.84,.37,.408),(.93,.31,.371),(1,.235,.307)],shadow)
    rings('Coat hem',[(-.414,.565,.50,.135),(-.234,.466,.442,.058),(.19,.26,.308)],shadow)
    rings('Belt',[(-.09,.287,.33),(.11,.296,.336)],far)
    for i in (0,1):
        spindle('Ribbon '+str(i),[(0,.058),(.1,.093),(.55,.08),(.75,.09),(.99,.009)],silk)
        spindle('Thigh '+str(i),[(-.11,.147),(.18,.214),(.43,.204),(.82,.151),(1.12,.113)],shadow if i==0 else far)
        spindle('Shin '+str(i),[(-.10,.119),(.185,.158),(.34,.15),(.78,.087),(1.06,.084)],far)
        rings('Boot '+str(i),[(-.125,.284,.131,-.104),(-.049,.29,.132,-.115),(.028,.21,.122,-.065),
                        (.086,.132,.122),(.18,.096,.096)],far)
        spindle('Upper '+str(i),[(-.16,.112),(-.03,.189),(.25,.194),(.74,.167),(1.08,.126)],near if not i else far)
        spindle('Lower '+str(i),[(-.14,.095),(.044,.15),(.34,.146),(.44,.153),
                                 (.47,.105),(.88,.087),(1.04,.078)],near if not i else far)
    spindle('Rear fist',[(-.14,.055),(-.053,.115),(.081,.115),(.157,.07)],far)
    tube('Night handle',-.426,.28,.054,far)
    tube('Night guard',.247,.307,.191,near)
    tube('Night guard edge',.295,.319,.195,gold)
    tube('Night pommel',-.457,-.369,.084,gold)
    tube('Night collar',.31,.433,.089,gold)
    rings('Sword fist',[(-.14,.058,.084),(-.09,.122,.155),(.04,.146,.166),(.106,.131,.146),(.145,.071,.085)],near)
    # Short double-bevel sword. One bright edge and a blue-black flat.
    v=[]
    for y,w,z in [(.313,.092,0),(.475,.094,0),(1.33,.082,-.018),(1.88,.070,-.043),(2.12,.052,-.068),(2.29,.001,-.136)]:
        for x,a in [(0,1),(.035,.05),(.019,-.60),(0,-1),(-.019,-.60),(-.035,.05)]:
            v.append([x*(w/.094),.313+(y-.313)*3.07/1.977,z+a*w])
    faces=[(6*i+j,6*i+(j+1)%6,6*i+(j+1)%6+6,6*i+j+6) for i in range(5) for j in range(6)]
    blade=create('Night blade',v,faces+[tuple(range(6)),tuple(range(30,36))],dark)
    blade.data.materials.append(bright)
    for p in list(blade.data.polygons)[:30]:
        if p.index%6 in (2,3):p.material_index=1

WEAPON=('Night handle','Night guard','Night guard edge','Night pommel','Night collar','Sword fist','Night blade')

def chain(a,b,l1,l2,pole):
    ax=unit(b-a)
    dist=np.linalg.norm(a-b)
    if dist>=l1+l2 or dist<abs(l1-l2):raise ValueError(('unreachable',a,b,dist))
    along=(l1*l1-l2*l2+dist*dist)/(2*dist)
    return a+along*ax+math.sqrt(l1*l1-along*along)*unit(pole-ax*(pole@ax))

def frame(angle,depth):
    d=rot(Y,angle)@(-X)
    d=rot(nrm(np.cross(d,Y)),depth)@d
    return S.hilt_frame(d,nrm(np.cross(Y,d)))

def impact(k,W):
    """Move the opposing flat up to the blade along the crossing normal."""
    n=HITS.index(57 if k>=57 else k)
    # Slash, low sweep, overhead, thrust, diagonal, shallow drive, jumping cut.
    ang=(12,27,4,1,18,10,9)[n]
    dep=(10,9,6,8,11,10,4)[n]
    u=(4.30,4.37,4.28,3.99,4.29,4.46,4.51)[n]
    v=(2.56,2.59,2.77,2.38,2.61,2.48,2.85)[n]
    if k==59:v,dep=2.48,2
    R=frame(ang,dep)
    point=ap(W,[0,u,-.248*((u-GUARD)/EDGE)**2])
    base=point-R@np.array([0,v,-.035])
    a,b=[bpy.data.objects[name] for name in ['Katana blade','Night blade']]
    av,bv=ap(W,bee_rig.co(a)),bee_rig.co(b)@R.T+base
    tree=BVHTree.FromPolygons(av,[p.vertices[:] for p in a.data.polygons])
    faces=[p.vertices[:] for p in b.data.polygons]
    normal=unit(np.cross(W[:3,1],R[:,1]))
    if normal[1]>0:normal=-normal
    def test(t):
        other=BVHTree.FromPolygons(bv+t*normal,faces)
        overlap=tree.overlap(other)
        return overlap
    lo,hi=0.,.48
    assert test(lo) and not test(hi),(k,point)
    for _ in range(16):
        mid=(lo+hi)/2
        if test(mid):lo=mid
        else:hi=mid
    # The closest point lies on one of two narrow facets meeting at the stop.
    other=BVHTree.FromPolygons(bv+hi*normal,faces)
    line=av[0]
    best=(1.,line)
    for cloud,target in [(av,other),(bv+hi*normal,tree)]:
        for p in cloud:
            q,_,_,dist=target.find_nearest(Vector(p))
            if dist<best[0]:best=dist,(p+np.array(q))*.5
    return np.r_[base+(hi+.000025)*normal,ang,dep],best[1]

def attack_path(poses):
    stops={}
    flashes={}
    for f in (*HITS,58,59):
        stops[f],flashes[f]=impact(f,poses[f][5])
    # hilt xyz, rise from the leftward horizontal and depth
    # Move the fist behind the previous line of contact and sweep back in.
    # All angles are measured above the leftward horizontal.
    arc={
      0:[7.27,.20,3.33,61,9],4:[7.37,.25,3.41,64,11],
      8:[7.65,.14,3.55,74,12],10:[7.60,.15,4.03,85,12],11:[7.10,.08,3.63,55,11],
      13:[6.94,.06,3.04,34,10],14:[7.20,.13,3.49,45,8],15:[7.28,.19,3.20,49,9],
      17:[7.58,.21,2.92,65,13],18:[7.72,.26,2.88,66,13],19:[7.29,.11,2.93,46,9],
      21:[7.13,.22,2.83,42,10],22:[7.29,.18,3.46,49,10],23:[7.51,.26,3.26,52,11],
      25:[7.61,.22,3.58,76,10],27:[7.80,.08,4.16,84,9],28:[7.27,.04,4.05,41,9],
      30:[6.89,.15,3.59,10,9],31:[7.34,.22,3.58,25,10],32:[7.42,.15,3.32,27,10],
      33:[7.47,.11,3.08,23,10],34:[7.76,.08,2.69,21,11],35:[7.00,.09,3.48,10,10],
      37:[6.84,.15,3.04,15,7],38:[7.25,.08,3.51,41,9],
      40:[7.64,.16,4.07,88,12],41:[7.08,.09,3.43,54,10],
      43:[6.99,.03,2.93,35,12],44:[7.27,.12,3.45,55,10],
      46:[7.68,.12,3.14,55,9],47:[7.42,.19,2.85,38,8],
      49:[6.94,.19,2.89,32,8],50:[7.37,.27,3.37,43,10],
      52:[7.64,.18,3.39,69,11],54:[7.45,.12,3.96,86,10],
      55:[7.62,.10,4.68,94,8],56:[7.11,.11,4.50,49,9],
      60:[6.88,.10,2.80,24,10],61:[7.19,.28,3.24,38,12],62:[7.29,.25,3.19,43,11],
      66:[7.52,.19,3.02,63,13],69:[7.60,.25,2.90,60,11],
      75:[7.24,.19,3.29,59,9],80:[7.27,.20,3.33,61,9]}
    arc.update(stops)
    keys=sorted(arc)
    path=[]
    for f in range(81):
        x,y,z,a,d=[np.interp(f,keys,[arc[k][i] for k in keys]) for i in range(5)]
        M=np.eye(4)
        M[:3,:3]=frame(a,d)
        M[:3,3]=[x,y,z]
        path.append(M)
    return path,flashes

def pose_partner(f,W,place,key):
    D=bpy.data.objects
    def link(name,a,b):
        m=np.eye(4)
        m[:3,3]=a
        m[:3,:3]=S.swing_to(Z,unit(b-a))
        place(D[name],m,f)
        key(D[name],'scale',[1,1,float(np.linalg.norm(b-a))],f)
    def point(name,a,angle=0):
        m=np.eye(4)
        m[:3,:3]=rot(Y,angle)
        m[:3,3]=a
        place(D[name],m,f)
    for n in WEAPON:place(D[n],W,f)
    hand=W[:3,3]
    # Load the leading knee before dropping the weapon. Push off the rear foot on seven.
    weigh=np.array([
        [0,4.40,1.47,-10],[5,4.55,1.52,2],[9,4.57,1.57,-4],[12,4.20,1.25,-22],
        [14,4.25,1.35,-14],[18,4.47,1.58,-5],[20,4.24,1.55,-22],
        [23,4.55,1.44,-4],[26,4.55,1.58,-7],[29,4.18,1.57,-25],
        [32,4.49,1.44,-1],[34,4.44,1.63,-8],[36,4.18,1.50,-21],
        [38,4.52,1.49,-6],[40,4.48,1.58,-8],[42,4.21,1.26,-22],
        [45,4.48,1.43,-4],[48,4.21,1.56,-20],[50,4.53,1.33,-5],
        [52,4.66,1.17,1],[54,4.45,1.82,-14],[55,4.32,2.08,-13],
        [56,4.24,2.15,-20],[57,4.16,2.02,-26],[58,4.09,1.70,-25],[59,4.10,1.16,-22],
        [60,4.21,1.05,-21],[64,4.62,1.36,1],[68,4.53,1.55,-6],
        [74,4.38,1.45,-12],[80,4.40,1.47,-10]])
    x,z,tilt=[np.interp(f,weigh[:,0],col) for col in weigh.T[1:]]
    x+=4.04
    tilt+=curve(f,(8,0),(10,6),(11,4),(12,0),(24,0),(27,5),(28,0),(38,0),(40,7),(41,5),(42,0),(52,0),(54,6),(55,7),(56,5),(57,3),(58,0))
    tilt+=curve(f,(12,0),(14,10),(17,9),(18,6),(19,2),(20,0),(21,0),(22,6),(23,5),
                (24,0),(29,0),(31,4),(35,5),(36,0),(42,0),(44,8),(46,10),(47,5),(48,0),
                (49,0),(50,6),(51,4),(52,0),(59,0),(60,6),(61,12),(62,8),(63,4),(65,0))
    tilt=tilt*.74+3
    base=np.array([x,.87,z])
    axis=rot(Y,tilt)@Z
    neck=base+axis*1.25
    link('Coat',base,neck)
    point('Coat hem',base,tilt*.46)
    point('Belt',base,tilt*.74)
    point('Shade collar',neck,tilt)
    point('Cowl',neck+axis*.38-X*.04,tilt*.65)
    for i in range(2):
        wind=math.sin(f*math.pi/8-i*.8)
        link('Ribbon '+str(i),neck+[.1,.10,.02],neck+[.65-.11*i,.3+.23*i,.17*wind-.16*i-.10])
    for i in (0,1):
        front=not i
        a=base+([-0.13,-.105,.0] if front else [.14,.105,0])
        jump=math.sin(math.pi*max(0,min(1,(f-52)/7)))**1.34
        foot=np.array([7.29+1.02*jump,.67,.04+1.18*jump] if front else [8.95+.02*jump,1.18,.04+1.26*jump])
        knee=chain(a,foot,1.04,1.02,np.array([-1+.73*jump,-.44-.27*jump,-.23] if front else [-.3,.95,.08]))
        link('Thigh '+str(i),a,knee)
        link('Shin '+str(i),knee,foot)
        point('Boot '+str(i),foot,-31*jump if i else 12*jump)
        shoulder=neck-axis*.21+([-.052,-.304,0] if front else [.077,.298,0])
        if front:
            if np.linalg.norm(hand-shoulder)>1.82: print("reach",f,hand,shoulder,np.linalg.norm(hand-shoulder))
            elbow=chain(shoulder,hand,.91,.925,np.array([.24,-.42,-1.]))
            link('Upper 0',shoulder,elbow)
            link('Lower 0',elbow,hand)
        else:
            # Counterbalance in depth, behind the coat.
            sweep=np.clip((4.44-x)*3,-.3,1)
            elbow=shoulder+.86*unit(np.array([.94,.5,-.83+.62*sweep]))
            fist=elbow+.88*unit(np.array([-.54+.74*sweep,.96,-.58+.78*sweep]))
            link('Upper 1',shoulder,elbow)
            link('Lower 1',elbow,fist)
            point('Rear fist',fist,tilt)
