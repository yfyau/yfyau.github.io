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

# Hilt axis +Y in sword space. The lower hand is nearest to the camera.
N_GUARD=.52
N_EDGE=3.79
N_TIP=N_GUARD+N_EDGE
N_SAG=.36
GRIPS=(-.283,.257)
UPPER,LOWER=1.31,1.28
SHOULDERS=([.025,-.50,.90],[-.025,.50,.90])
FISTS=('Rear fist','Sword fist')
WEAPON=('Night handle','Night guard','Night guard edge','Night pommel','Night collar',
        *FISTS,'Thumb 0','Thumb 1','Night blade','Night wrap')

def create_partner():
    global collection
    collection=bpy.data.collections.new('Nightfall')
    bpy.context.scene.collection.children.link(collection)
    ink=make_material('Indigo ink','171426')
    shadow=make_material('Night indigo','211D34')
    fold=make_material('Satin fold','302A46')
    piping=make_material('Edge binding','53465E')
    silk=make_material('Burnt wine','892F45')
    knot=make_material('Cord','C15B44')
    brass=make_material('Old brass','CA8550')
    gold=make_material('Lit brass','FFCA7D',1.15)
    glove=make_material('Buckskin','884942')
    glove_lit=make_material('Finger','C87E57')
    bright=make_material('Bright steel','F2FAFF',2.05)
    dark=make_material('Blue steel','373550')
    mid=make_material('Tempered steel','767291')

    def pleats(name,profile,m,light):
        o=rings(name,profile,m,32)
        o.data.materials.append(light)
        for v in o.data.vertices:
            if v.index%4==1:
                v.co.x*=.86
                v.co.y*=.86
        for p in o.data.polygons:
            if p.index%4==1:p.material_index=1
    # Shallow swept brim and a wrapped, featureless head. Hat and scarf follow the neck.
    rings('Cowl',[(-.42,.20,.248),(-.32,.39,.365,-.085),(-.065,.455,.395,-.06),
          (.18,.42,.38),(.34,.30,.293),(.44,.13,.16)],ink,32)
    rings('Hat',[(-.075,1.044,.99),(-.014,1.11,1.01),(.51,.205,.18,.07),
                 (.56,.10,.093,.075)],shadow,48)
    rings('Hat rim',[(-.055,1.094,1.01),(-.025,1.114,1.027),(.014,1.085,1.007)],brass,48)
    rings('Hat crown',[(.32,.576,.51,.054),(.38,.475,.42,.064)],fold,48)
    for n in ('Hat','Hat rim','Hat crown'):
        for v in bpy.data.objects[n].data.vertices:v.co.x*=.879
    rings('Shade collar',[(-.20,.42,.47),(-.095,.56,.53,-.04),(.14,.556,.54),
                         (.24,.44,.46)],silk)
    rings('Knot',[(-.15,.14,.17),(-.05,.25,.22),(.17,.19,.18),(.22,.13,.11)],knot)
    rings('Coat',[(-.2,.36,.46),(.04,.396,.49),(.42,.47,.574),(.81,.583,.76),
                  (.946,.568,.76),(1,.395,.50)],shadow,24)
    rings('Belt',[(-.105,.461,.569),(.08,.472,.57),(.214,.46,.57)],ink)
    rings('Belt cord',[(.062,.482,.58),(.115,.48,.58)],knot)
    pleats('Coat hem',[(-.87,.841,.775,.30),(-.54,.689,.66,.15),(.05,.44,.54)],shadow,fold)
    for i in (0,1):
        suf=' '+str(i)
        m=shadow if i==0 else ink
        lit=fold if i==0 else shadow
        pleats('Thigh'+suf,[(-.15,.34,.34),(.06,.45,.465),(.52,.53,.524),
                            (.91,.494,.495),(1.16,.455,.436)],m,lit)
        pleats('Shin'+suf,[(-.2,.395,.424),(.16,.494,.50),(.49,.466,.428),
                          (.602,.52,.443),(.65,.298,.29)],m,lit)
        spindle('Gaiter'+suf,[(.48,.242),(.66,.215),(.84,.172),(1.06,.135)],ink)
        spindle('Ankle'+suf,[(.82,.183),(.88,.18)],piping)
        rings('Boot'+suf,[(-.145,.451,.212,-.145),(-.066,.472,.22,-.155),
                          (.039,.40,.211,-.15),(.11,.232,.186),(.268,.157,.169)],ink)
        rings('Sole'+suf,[(-.145,.452,.218,-.149),(-.10,.47,.223,-.15)],piping)
        spindle('Upper'+suf,[(-.234,.20),(-.1,.325),(.27,.36),(.62,.33),
                             (.97,.385),(1.1,.263)],lit)
        spindle('Pauldron'+suf,[(-.295,.205),(-.16,.36),(.18,.427),(.27,.407)],m)
        spindle('Braid'+suf,[(.212,.434),(.245,.435)],brass)
        spindle('Lower'+suf,[(-.158,.159),(.081,.295),(.44,.267),(.584,.256),
                             (.67,.19),(.95,.127),(1.05,.106)],m)
        spindle('Cuff'+suf,[(.544,.266),(.596,.268)],piping)
        spindle('Bracer'+suf,[(.63,.22),(.862,.182),(.91,.16)],fold)
        spindle('Binding'+suf,[(.833,.187),(.878,.183)],brass)
        y=GRIPS[i]
        fist=spindle(FISTS[i],[(y-.208,.127),(y-.155,.208),(y+.116,.218),
                               (y+.195,.164)],glove if not i else glove_lit)
        thumb=spindle('Thumb'+suf,[(y-.046,.069),(y+.032,.092),(y+.147,.065)],glove_lit if not i else glove)
        for o in [fist,thumb]:
            for v in o.data.vertices:
                v.co=Vector([v.co.x+(.159 if o==thumb else 0),v.co.z,-v.co.y+(.074 if o==thumb else 0)])
        # Cloth streamer articulated in short overlapping panels.
        for j in range(5):
            w=(.125-.023*i)*(1 if j<4 else .84)
            rings(f'Ribbon {i}.{j}',[(-.11,w,.051),(.61,w,.05),
                                     (1.08,(.024 if j==4 else w),.046)],silk if not i else knot,8)
    tube('Night handle',-.547,.492,.087,ink)
    tube('Night wrap',-.103,.085,.094,knot)
    tube('Night guard',.446,.514,.338,dark)
    tube('Night guard edge',.498,.539,.348,gold)
    tube('Night pommel',-.565,-.49,.131,brass)
    tube('Night collar',.521,.558,.149,brass)
    # Taper the point without narrowing the foible to a wire. The bright bevel faces down.
    verts=[]
    for t in [*np.linspace(0,.91,25),.952,.985,1.]:
        width=curve(t,(0,.146),(.73,.133),(.91,.119),(.952,.087),(.985,.038),(1,.002))
        z=-N_SAG*t**2.23-(.119-width if t>.91 else 0.)
        for x,a in [(0,1),(.049,.53),(.044,-.26),(0,-1),(-.044,-.26),(-.049,.53)]:
            verts.append([x*(width/.146),N_GUARD+t*N_EDGE,z+a*width])
    n=len(verts)-6
    faces=[(i+j,i+(j+1)%6,i+(j+1)%6+6,i+j+6) for i in range(0,n,6) for j in range(6)]
    blade=create('Night blade',verts,faces+[tuple(range(6)),tuple(range(n,n+6))],dark)
    blade.data.materials.append(bright)
    blade.data.materials.append(mid)
    for p in list(blade.data.polygons)[:-2]:p.material_index=(1,0,2,2,0,1)[p.index%6]

def chain(a,b,l1,l2,pole):
    ax=unit(b-a)
    dist=np.linalg.norm(a-b)
    if dist>=l1+l2 or dist<abs(l1-l2):raise ValueError(('unreachable',a,b,dist))
    along=(l1*l1-l2*l2+dist*dist)/(2*dist)
    return a+along*ax+math.sqrt(l1*l1-along*along)*unit(pole-ax*(pole@ax))

def frame(angle,depth):
    d=rot(Y,angle)@(-X)
    d=rot(nrm(np.cross(d,Y)),depth)@d
    return S.hilt_frame(d,nrm(np.cross(d,Y)))

def impact(k,W):
    """Move the opposing flat up to the blade along the crossing normal."""
    n=HITS.index(57 if k>=57 else k)
    # Slash, low sweep, overhead, thrust, diagonal, shallow drive, jumping cut.
    ang=(3,9,12,2,9,4,2)[n]
    dep=(1,-3,10,0,3,-6,5)[n]
    u=(4.76,4.58,4.61,4.23,4.73,4.40,4.66)[n]
    v=(2.34,2.43,2.58,2.31,2.38,2.52,2.31)[n]
    if k==59:v,dep=2.14,0
    R=frame(ang,dep)
    point=ap(W,[0,u,-.248*((u-GUARD)/EDGE)**2])
    base=point-R@np.array([0,v,-N_SAG*((v-N_GUARD)/N_EDGE)**2.23])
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
      0:[7.43,.46,3.25,55,4],4:[7.53,.42,3.28,49,6],
      7:[7.47,.22,4.10,76,9],8:[7.56,.17,4.19,96,16],
      9:[7.64,.14,5.12,125,22],10:[7.57,.14,5.42,139,21],11:[7.06,.13,4.38,62,13],
      13:[7.02,.04,3.98,27,8],14:[7.30,.12,3.58,42,8],15:[7.42,.20,3.05,42,3],
      17:[7.85,.09,2.83,34,-12],18:[7.98,.12,2.56,32,-19],19:[7.61,.10,2.57,27,-12],
      21:[7.17,-.15,2.42,26,3],22:[7.39,.35,3.35,47,10],23:[7.53,.32,3.85,61,13],
      25:[7.66,.16,3.79,63,-4],26:[7.74,.10,3.86,67,-13],27:[7.77,.03,3.91,70,-18],28:[7.18,.05,3.83,43,-6],
      30:[6.99,.07,3.96,17,1],31:[7.31,.37,3.61,29,7],32:[7.55,.36,3.40,22,5],
      33:[7.79,.34,3.39,12,3],34:[8.02,.26,3.40,4,-2],35:[7.38,.22,3.51,4,-1],
      37:[6.89,-.07,3.34,20,1],38:[7.46,.27,3.68,46,10],
      40:[7.64,.14,4.27,89,19],41:[7.19,.13,4.12,50,12],
      43:[7.02,-.08,3.49,28,1],44:[7.48,.32,3.46,46,4],
      45:[7.78,.63,3.32,29,20],46:[8.02,.56,2.99,6,25],47:[7.66,.53,2.98,6,18],
      49:[7.36,.14,2.89,25,-10],50:[7.55,.23,3.43,46,1],
      52:[7.65,.17,3.90,78,9],53:[7.41,.11,4.36,97,18],
      54:[7.22,.06,5.23,126,21],55:[7.21,.09,5.88,144,22],56:[7.12,.11,4.64,57,18],
      60:[6.95,.18,3.26,14,7],61:[7.29,.34,3.27,31,9],62:[7.42,.41,3.26,42,10],
      66:[7.66,.48,3.05,51,12],69:[7.64,.48,2.87,48,8],
      75:[7.39,.46,3.17,53,5],80:[7.43,.46,3.25,55,4]}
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
    def point(name,a,angle=0,yaw=0):
        m=np.eye(4)
        m[:3,:3]=rot(Z,yaw)@rot(Y,angle)
        m[:3,3]=a
        place(D[name],m,f)
    for n in WEAPON:place(D[n],W,f)
    # Pelvis x, height, forward hinge, shoulder turn. One foot leads throughout.
    keys=np.array([
        (0,9.00,2.43,-12,12),(5,9.21,2.54,-5,4),(8,9.22,2.63,1,-4),
        (10,9.15,2.67,4,-8),(11,8.89,2.57,-10,3),(12,8.71,2.34,-16,11),
        (14,8.76,2.41,-12,7),(18,9.36,2.13,-9,-24),(20,8.73,1.98,-25,17),
        (22,8.98,2.34,-11,14),(25,9.25,2.43,-3,-13),(27,9.43,2.37,-4,-24),
        (29,8.70,2.14,-18,21),(31,8.90,2.34,-15,13),
        (34,9.44,2.24,-7,-15),(36,8.66,2.14,-20,9),(38,9.02,2.25,-10,7),
        (40,9.24,2.53,-1,-6),(42,8.62,2.12,-18,13),(44,9.13,2.28,-8,-5),
        (46,9.36,2.19,-10,26),(48,8.73,2.07,-15,-14),(50,9.04,2.21,-7,-8),
        (52,9.22,1.97,-8,3),(53,9.13,2.50,-3,3),(54,8.95,2.86,0,-3),
        (55,8.82,3.20,2,-9),(56,8.65,3.26,-11,4),(57,8.54,2.99,-17,8),
        (58,8.55,2.57,-16,12),(59,8.55,2.04,-20,14),(60,8.65,1.85,-15,12),
        (62,8.93,2.15,-12,7),(66,9.23,2.40,-4,4),(70,9.20,2.43,-8,6),
        (76,8.97,2.42,-13,13),(80,9.00,2.43,-12,12)])
    x,z,tilt,yaw=[np.interp(f,keys[:,0],col) for col in keys.T[1:]]
    base=np.array([x,.54,z])
    axis=rot(Y,tilt)@Z
    spine=rot(Y,tilt)@rot(Z,yaw)
    neck=base+axis*1.86
    coat=np.eye(4)
    coat[:3,:3]=spine
    coat[:3,3]=base
    place(D['Coat'],coat,f)
    key(D['Coat'],'scale',[1,1,1.86],f)
    for name in ('Coat hem','Belt','Belt cord'):point(name,base,tilt*.33,yaw*.58)
    point('Shade collar',neck,tilt*.6)
    point('Knot',neck+[.47,-.18,.025],tilt*.55)
    head=neck+axis*.44-X*.099
    point('Cowl',head,tilt*.41)
    point('Hat',head+Z*.195,-10+tilt*.23)
    point('Hat rim',head+Z*.195,-10+tilt*.23)
    point('Hat crown',head+Z*.195,-10+tilt*.23)
    jump=math.sin(math.pi*max(0,min(1,(f-52)/7)))**1.32
    for i in (0,1):
        wind=f*math.pi/8-i*.8
        def stream(t):
            return neck+np.array([.45+(1.32-.31*i)*t,.04+.2*t*i,
                        (.21-.48*i)*t+.136*math.sin(t*5-wind)*t-.36*t*jump])
        for j in range(5):link(f'Ribbon {i}.{j}',stream(.2*j),stream(.2*(j+1)))
        suf=' '+str(i)
        a=base+([-.19,-.266,0] if not i else [.19,.266,0])
        foot=np.array([7.54+.30*jump,.015,.06+.98*jump] if not i else [10.20+.10*jump,1.03,.06+1.36*jump])
        knee=chain(a,foot,1.55,1.58,np.array([-.82,-.76,-.03] if not i else [-.61,1.,.095]))
        link('Thigh'+suf,a,knee)
        for name in ('Shin','Gaiter','Ankle'):link(name+suf,knee,foot)
        for name in ('Boot','Sole'):point(name+suf,foot,(-37 if i else 12)*jump,(5 if not i else -40))
        shoulder=base+spine@(np.array(SHOULDERS[i])*[1,1,1.86])
        hand=ap(W,[0,GRIPS[i],0])
        lift=np.clip(hand[2]-4.3,0,1)
        pole=np.array([.34+.38*lift,-.78-.7*lift,-1.] if not i else [-.63,.32,-1.])
        elbow=chain(shoulder,hand,UPPER,LOWER,pole)
        for name in ('Upper','Pauldron','Braid'):link(name+suf,shoulder,elbow)
        for name in ('Lower','Cuff','Bracer','Binding'):link(name+suf,elbow,hand)
