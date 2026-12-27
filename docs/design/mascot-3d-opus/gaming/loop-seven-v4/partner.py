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
    ang=(5,11,12,6,9,4,2)[n]
    # Pivot the two low stops around the bee blade to carry the grip in front of the coat.
    dep=(1,13,10,0,3,16,5)[n]
    # Catch the taper against the front of the opposing flat. The stop
    # slides along both blades during compression, keeping the point under the spine.
    u=4.94
    v=(1.55,1.41,1.55,1.34,1.34,1.53,1.50)[n]
    if k==58:v=1.48
    if k==59:v,dep=1.33,0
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
    # Bring the grip towards camera as the chest advances. This also keeps
    # the far elbow below the wrist as the hands pass in front of the coat.
    arc={
      0:[6.66,.46,3.25,55,4],4:[6.76,.42,3.28,49,6],
      7:[6.23,.22,3.04,68,23],8:[5.96,.17,3.22,98,24],
      9:[5.62,.14,4.88,142,22],10:[6.01,.14,5.25,143,29],11:[6.04,.13,3.86,40,18],
      13:[6.10,-.46,4.04,42,17],14:[6.53,.12,3.58,42,8],15:[6.65,.2,3.05,42,3],
      16:[6.78,-.04,2.93,39,-3],17:[6.92,-.24,2.83,34,-6],18:[6.99,-.32,2.56,32,-8],19:[6.71,-.24,2.74,33,-5],
      21:[6.40,-.15,3.37,46,3],22:[6.62,.35,3.35,47,10],23:[6.76,.32,3.37,51,13],
      25:[6.89,.16,3.27,55,-4],26:[6.97,.10,3.06,59,-13],27:[7.00,.03,3.06,63,-18],28:[6.18,.05,3.65,40,-6],
      30:[6.00,.07,3.99,44,17],31:[6.5,-.01,3.61,29,7],32:[6.64,-.18,3.4,22,5],
      33:[6.79,-.35,3.43,17,8],34:[6.85,-.45,3.4,10,18],35:[6.54,-.18,3.65,10,7],
      37:[6.15,-.07,3.77,43,15],38:[6.65,.09,3.44,44,10],
      39:[6.77,.20,3.28,56,22],40:[6.54,.14,3.13,83,24],41:[6.32,.13,3.78,40,22],
      43:[6.07,-.08,4.05,42,18],44:[6.52,.32,3.46,46,4],
      45:[6.77,.02,3.32,29,17],46:[6.87,-.25,2.99,13,23],47:[6.62,-.22,3.05,14,21],
      49:[6.63,-.23,3.3,42,-5],50:[6.69,-.06,3.43,46,1],
      51:[6.70,.16,3.12,59,23],52:[6.43,.17,3.03,78,24],53:[5.85,.11,3.15,99,23],
      54:[5.63,.09,5.116,143,24],55:[5.89,.09,5.44,147,29],56:[6.23,.11,4.02,38,18],
      60:[6.26,.18,3.36,31,7],61:[6.46,.08,3.27,31,9],62:[6.61,.14,3.26,42,10],
      63:[6.68,.3,3.2075,44.25,10.5],
      66:[6.89,.48,3.05,51,12],69:[6.87,.48,2.87,48,8],
      75:[6.62,.46,3.17,53,5],80:[6.66,.46,3.25,55,4]}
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

def overhand(path):
    # During the two fast overhead cuts the blade travels behind the plane of
    # the shoulders at the crown of its arc, keeping the point in the shot.
    for f in (10,55):
        m=np.eye(4)
        m[:3,:3]=frame(93,56)
        m[:3,3]=lerp(path[f][:3,3],path[f+1][:3,3],.5)
        m[2,3]=3.96 if f==10 else 3.94
        yield f+.5,m

# Pull the stance in from the rail. Keep the contact jigs in place,
# letting each overhand pass a little further in front of the hat.
def advance(f):
    return curve(f,(0,.43),(5,.65),(8,.80),(10,.82),(11,.41),(12,0),
        (14,.30),(18,.78),(20,.22),(21,.26),(25,.69),(27,.79),(29,.09),
        (31,.36),(34,.83),(36,.06),(38,.50),(40,.73),(42,.035),
        (44,.55),(46,.75),(48,.30),(50,.5),(53,.72),(54,.51),
        (55,.37),(56,.23),(57,.12),(58,0),(59,0),(62,.38),
        (66,.66),(70,.59),(76,.41),(80,.43))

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
    x-=.77
    x-=advance(f)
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
        # Swing the two unscaled tails away from camera at the top of the guard.
        turn=33+10*smooth((tilt+15)/12)-17*i
        def stream(t):
            return neck+[.45,.04,0]+rot(Z,turn)@np.array([(1.32-.31*i)*t,.20*t*i,
                        (.21-.48*i)*t+.136*math.sin(t*5-wind)*t-.36*t*jump])
        for j in range(5):link(f'Ribbon {i}.{j}',stream(.2*j),stream(.2*(j+1)))
        suf=' '+str(i)
        a=base+([-.19,-.266,0] if not i else [.19,.266,0])
        foot=np.array([6.35+.30*jump,.015,.06+.98*jump] if not i else [8.75+.10*jump,1.03,.06+1.36*jump])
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
