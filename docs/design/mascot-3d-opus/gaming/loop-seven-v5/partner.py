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
                # Offset the pads to opposite sides of the wrap. The shaft
                # still passes through both gloves, fixed rigidly to the hilt.
                x=1.16*v.co.x+(.185 if o==thumb else 0)+(.033 if i else -.066)
                z=-1.16*v.co.y+(.086 if o==thumb else 0)+(-.078 if i else .148)
                v.co=Vector([x,v.co.z,z])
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
    tsuba()

def tsuba():
    """Open iron tsuba. Retain the mounting, outer diameter and gold rim.
    Four radial ties let the leading hand show during the horizontal cut.
    """
    def update(name,parts):
        verts=[];faces=[]
        for ri,ro,a,b,start,end,steps in parts:
            base=len(verts)
            for t in np.linspace(start,end,steps+1):
                for y,r in ((a,ri),(a,ro),(b,ro),(b,ri)):
                    verts.append([r*math.cos(t),y,r*math.sin(t)])
            for i in range(steps):
                ix=base+4*i
                for k in range(4):
                    j=(k+1)%4
                    faces.append((ix+k,ix+j,ix+4+j,ix+4+k))
            faces.extend([tuple(range(base,base+4)),tuple(reversed(range(len(verts)-4,len(verts))))])
        m=bpy.data.objects[name].data
        m.clear_geometry()
        m.from_pydata(verts,[],faces)
        m.update()
    tau=2*math.pi
    def layer(y,depth,r):
        return [(.058,.115,y-depth,y+depth,0,tau,32),
                (.323,r,y-depth,y+depth,0,tau,36)]+[
                (.098,.333,y-depth,y+depth,k-.042,k+.042,1) for k in np.arange(4)*tau/4+.32]
    update('Night guard',layer(.485,.031,.338))
    update('Night guard edge',layer(.522,.017,.348))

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
    # Which part of each ridge receives the blow, attack altitude and depth.
    fraction,v,ang,dep,r=CONTACT[k]
    u=GUARD+EDGE*fraction
    R=frame(ang,dep)@rot(Y,r)
    point=ap(W,[0,u,-.248*fraction**2])
    base=point-R@np.array([0,v,-N_SAG*((v-N_GUARD)/N_EDGE)**2.23])
    a,b=[bpy.data.objects[name] for name in ['Katana blade','Night blade']]
    av,bv=ap(W,bee_rig.co(a)),bee_rig.co(b)@R.T+base
    tree=BVHTree.FromPolygons(av,[p.vertices[:] for p in a.data.polygons])
    faces=[p.vertices[:] for p in b.data.polygons]
    normal=unit(np.cross(W[:3,1],R[:,1]))
    if normal@FWD<0:normal=-normal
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
    # Place the flash at the intersecting metal facets, even when the
    # first touch lies partway along an edge rather than at a vertex.
    from sweep import contact_point
    verts=[np.array([p.vertices[:] for p in o.data.loop_triangles]) for o in (a,b)]
    hero=BVHTree.FromPolygons(av,verts[0],all_triangles=True)
    second=bv+(hi+.000025-.0003)*normal
    shifted=BVHTree.FromPolygons(second,verts[1],all_triangles=True)
    point=contact_point(av,second,hero,shifted,hero.overlap(shifted),verts)
    return np.r_[base+(hi+.000025)*normal,ang,dep,r],point


# Position on bee blade, opposing blade station, elevation, depth, bevel roll.
CONTACT={
    18:[.652,3.28,20,-15,0],
    30:[.618,3.76,5,-13,-34],
    44:[.636,3.52,-13,-13,8],
    # Shorten the opposing station as the contact moves out on the bee's
    # ridge. The guard can now descend while the steel slides under it.
    45:[.755,3.04,-18,-23,-23],
    46:[.931,2.15,-21,-14,-68],
    54:[.48,3.88,-4,-20,17],
    63:[.601,3.65,-10,-11,0],
    72:[.581,3.71,-5,-11,6],
    86:[.624,3.53,-5,-11,0],
    87:[.612,3.49,-5,-11,0],
    88:[.608,3.50,-5,-11,0],
    89:[.593,3.55,-5,-11,0],
}

# Staged from the approved flow, sampled at 1.5x its frame numbers.
# Each knot stores the grip centre and angles in degrees. Impacts come
# from the blade surfaces, so nothing is keyed to a pixel on the backdrop.
CUT={
    0:[7.13,.45,3.24,15,-6,0],
    4:[7.25,.55,3.52,32,-3,0],
    7:[6.76,.84,4.50,80,15,0],
    10:[6.60,.72,5.52,126,23,0],
    12:[6.47,.70,5.72,135,25,0],
    14:[6.22,.65,5.46,121,24,0],
    15:[6.08,.67,4.92,98,23,0],
    16:[5.95,.46,4.43,72,7,0],
    17:[5.85,.28,3.80,48,-7,0],
    19:[5.88,.13,3.62,44,-4,-3],
    21:[6.19,.47,4.37,66,7,-12],
    24:[6.48,.87,4.79,82,23,-25],
    25:[6.53,.93,4.84,83,26,-30],
    27:[6.47,1.04,4.73,66,24,-34],
    29:[6.16,.84,4.08,32,1,-35],
    31:[6.34,.98,3.85,33,3,-31],
    33:[6.47,.52,4.24,52,6,-20],
    37:[6.48,.55,4.59,95,14,-4],
    38:[6.49,.54,4.61,97,15,0],
    40:[6.51,.31,4.44,77,9,5],
    42:[6.32,-.19,4.36,37,-5,8],
    43:[6.29,-.10,4.38,19,-12,8],
    # Slip clear above the lowered guard, then carry the point around
    # its end. Roll through the slide so the bevel stays on the same
    # side of the blade as it comes back through F50 and F51.
    47:[7.235,-.29,3.14,-13,-26,-94],
    48:[7.37,-.34,2.98,-19,-37,-79],
    49:[7.48,-.28,2.86,-26,-35,-42],
    50:[6.85,.40,3.04,-29,-39,22],
    51:[6.52,-.36,3.25,8.8,-46,39],
    52:[6.26,-.41,3.43,18,-43,10],
    # Lift the point on either side of the fourth contact. The hands
    # stay level while the steel clears the tip on entry and release.
    53:[6.60,-.52,3.56,12.5,-23,20],
    55:[6.57,-.14,3.55,14,-23,11],
    56:[6.20,-.26,3.51,17,-37,19],
    57:[5.60,-.31,3.55,19,-47,6],
    58:[5.46,-.05,3.90,43,-40,45],
    59:[5.63,.63,4.42,68,-25,3],
    60:[6.03,.62,4.59,87,12,0],
    61:[6.23,.34,4.57,55,6,0],
    62:[6.45,.17,4.15,25,-5,0],
    64:[6.92,-.17,3.73,24,-4,0],
    65:[7.14,-.21,3.42,14,-8,1],
    67:[8.03,.1,3.18,1,-18,4],
    68:[8.23,.02,3.12,-3,-23,6],
    69:[8.11,-.13,3.11,-4,-21,6],
    70:[7.86,-.27,3.13,-4,-19,6],
    71:[7.51,-.41,3.12,-2.5,-17,6],
    73:[7.13,-.06,3.59,26,-8,5],
    74:[6.61,.13,4.06,35,-4,4],
    76:[6.20,.45,4.68,66,14,0],
    78:[6.39,.81,5.42,115,26,0],
    80:[6.57,.73,6.08,131,27,0],
    81:[6.54,.75,6.02,128,26,0],
    82:[6.38,.78,5.64,116,25,0],
    83:[6.25,.57,4.83,85,23,0],
    84:[6.26,-.04,4.54,51,1,0],
    85:[6.30,-.12,4.19,29,-4,0],
    90:[6.67,-.07,3.67,25,-2,0],
    92:[6.61,-.16,4.15,37,-6,0],
    95:[6.72,.12,4.28,55,1,0],
    99:[7.04,.34,3.69,33,-3,0],
    104:[7.16,.45,3.25,16,-6,0],
    110:[7.15,.45,3.21,14,-6,0],
    120:[7.13,.45,3.24,15,-6,0],
}
# A full turn out of the picture plane rather than shortening the blade.
YAW={47:49,47.5:63,48:70,49:86,50:118.5,51:112,52:85,53:64,
     55:59,56:70,57:87,58:113,59:160}
def weapon(f,par):
    x,y,z,a,d,r=par
    m=np.eye(4)
    if f in YAW:
        m[:3,:3]=rot(Z,YAW[f])@frame(a,0)@rot(Y,r)
    else:
        m[:3,:3]=frame(a,d)@rot(Y,r)
    m[:3,3]=[x,y,z]
    return m

def attack_path(poses):
    arc=dict(CUT)
    flashes={}
    for f in CONTACT:
        arc[f],flashes[f]=impact(f,poses[f][5])
    motion=track(arc)
    path=[weapon(f,motion(f)) for f in range(LAST+1)]
    return path,flashes

# The last half frame accelerates into the stop. The contact response
# leaves the crossing quickly, easing into the carry or the next wind-up.
MID={17.5:.19,18.5:.84,29.5:.18,30.5:.84,43.5:.033,44.5:.5,45.5:.5,46.5:.5,47.5:.5,
     53.5:.22,54.5:.80,62.5:.109,63.5:.93,71.5:.10,72.5:.93,
     85.5:.15,86.5:.5,87.5:.5,88.5:.5,89.5:.85}
def inbetweens(path):
    for f,t in MID.items():
        a,b=path[int(f):int(f)+2]
        m=np.eye(4)
        u,v=[Matrix(p[:3,:3]).to_quaternion() for p in (a,b)]
        m[:3,:3]=u.slerp(v,t).to_matrix()
        m[:3,3]=lerp(a[:3,3],b[:3,3],t)+Y*{44.5:.20,45.5:.62,86.5:.012,87.5:.026,88.5:.022}.get(f,0)
        if f==46.5:m=weapon(f,[7.14,.06,3.27,-18,-27,-83])
        if f==47.5:m=weapon(f,[7.30,-.31,3.08,-12,0,-81])
        if f in (53.5,54.5):m=weapon(f,[6.40,.83,3.55,-5,-38,15])
        if f==71.5:m=weapon(f,[7.39,.12,3.43,5,-11,6])
        yield f,m

# The planted foot guides the body through each strike. Only the shoulder
# centre is adjusted to keep both hands in reach of the fixed-length arms.
DRIVE={
    0:[8.29,1.80,2.71,3,26],
    9:[8.32,1.72,2.78,-1,25],
    13:[7.99,1.48,2.74,0,23],
    18:[7.39,1.01,2.48,7,31],
    24:[8.19,1.71,2.75,1,24],
    30:[8.10,1.95,2.49,10,54],
    38:[8.22,1.61,2.66,0,30],
    44:[8.33,.91,2.48,7,52],
    46:[8.15,1.18,2.35,6,40],
    47:[7.96,.83,2.37,7,44],
    50:[7.26,1.08,2.44,8,58],
    52:[8.29,1.24,2.55,6,39],
    54:[7.79,.49,2.46,10,74],
    56:[8.18,1.35,2.53,5,45],
    57:[7.38,.75,2.52,6,48],
    60:[7.77,1.36,2.73,0,32],
    63:[8.01,.79,2.54,9,43],
    68:[8.09,1.73,2.50,6,22],
    72:[8.37,1.00,2.16,13,60],
    76:[8.06,1.38,2.61,5,30],
    80:[8.06,1.64,2.90,-2,19],
    83:[7.99,1.31,2.74,1,24],
    86:[7.99,.78,2.24,5,54],
    89:[7.96,.7,2.18,12,53],
    95:[8.12,1.29,2.60,5,32],
    103:[8.31,1.8,2.73,2,26],
    120:[8.29,1.80,2.71,3,26],
}

stance={}
def fit(path):
    # Smoothing the whole body would pull neighbouring parries off their
    # marks. Keep the two original reach targets that set the torso path,
    # then splice in the local brace calculated with the new sword motion.
    base=list(path)
    for f,yaw,a in ((50,129,[5.78,-.44,3.08,-14]),(57,87,[5.60,-.31,3.55,17])):
        base[f]=np.eye(4)
        base[f][:3,3]=a[:3]
        base[f][:3,:3]=rot(Z,yaw)@frame(a[3],0)
    settle(base,track(DRIVE),range(LAST+1))
    brace=track({**DRIVE,50:[8.35,1.55,2.44,8,58]})
    settle(path,brace,(*range(45,53),57))

def settle(path,drive,frames):
    guide=np.array([drive(f) for f in range(LAST+1)])
    turns=np.array([rot(Z,yaw)@rot(Y,-lean) for lean,yaw in guide[:,3:]])
    centre=guide[:,:3].copy()
    anchors=np.array([ap(m,[[0,g,0] for g in GRIPS]) for m in path])-np.array(SHOULDERS)*[1,1,1.86]@turns.transpose(0,2,1)
    reach=np.zeros(len(path))
    reach[list((*HITS,87,88,89))]=2.345
    reach[72]=2.372
    for j in range(60):
        if j<46:
            centre[1:-1]=.22*guide[1:-1,:3]+.39*(centre[2:]+centre[:-2])
        for i in (1,0):
            arm=centre-anchors[:,i]
            n=np.linalg.norm(arm,axis=1)
            lower=reach if i else np.where(reach>2.47,2.40,1.)
            centre+=arm*((np.clip(n,lower,2.542)-n)/n)[:,None]
        centre[:,0]=np.minimum(centre[:,0],8.57)
        centre[:,2]=np.clip(centre[:,2],2.12,2.91)
    for f in frames:
        stance[f]=(centre[f],turns[f],*guide[f,3:])
def torso(f):
    if f in stance:return stance[f]
    a,b=stance[int(f)],stance[int(f)+1]
    lean,yaw=lerp(a[2:],b[2:],.5)
    return lerp(a[0],b[0],.5),rot(Z,yaw)@rot(Y,-lean),lean,yaw

def shoulders(f):
    base,spine,_,_=torso(f)
    return base+np.array(SHOULDERS)*[1,1,1.86]@spine.T

def footwork(f):
    front=rear=lift=trail=0.
    for k in HITS:
        t=f-k
        length={18:.88,30:.45,44:.51,54:.62,63:.59,72:.84,86:1.44}[k]
        front+=length*curve(t,(-4,0),(-2,.23),(-1,.63),(0,1),(1,1),(4 if k!=86 else 9,0))
        rear+=length*curve(t,(0,0),(2,.56),(3,.53),(6,0))
        lift+=curve(t,(-4,0),(-2,.13),(-1,.11),(0,0))
        trail+=curve(t,(0,0),(1,.027),(2,.023),(3,0))
    jump=curve(f,(77,0),(79,.086),(81,.18),(83,.035),(84,0))
    lift+=curve(f,(76,0),(80,.43),(82,.41),(85,.12),(86,0))
    back=curve(f,(0,8.79),(14,8.74),(18,8.62),(40,8.8),(49,8.46),(64,8.77),(72,9.1),(80,8.77),(86,9.29),(95,8.83),(120,8.79))
    return ((back-rear,1.71-.35*rear,trail+jump,-14.,28.),
            (7.48-front,.87-.34*front,lift,0.,18.))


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
    base,spine,lean,yaw=torso(f)
    tilt=-lean
    neck=base+spine[:,2]*1.86
    coat=np.eye(4)
    coat[:3,:3]=spine
    coat[:3,3]=base
    place(D['Coat'],coat,f)
    key(D['Coat'],'scale',[1,1,1.86],f)
    for name in ('Coat hem','Belt','Belt cord'):point(name,base,tilt*.33,yaw*.58)
    point('Shade collar',neck,tilt*.6)
    point('Knot',neck+[.47,-.18,.025],tilt*.55)
    head=neck+spine[:,2]*.44-X*.099
    point('Cowl',head,tilt*.41)
    point('Hat',head+Z*.195,-10+tilt*.23)
    point('Hat rim',head+Z*.195,-10+tilt*.23)
    point('Hat crown',head+Z*.195,-10+tilt*.23)
    for i in (0,1):
        wind=f*math.pi/12-i*.8
        turn=51+6*smooth((tilt+15)/12)-7*i
        def stream(t):
            return neck+[.45,.04,0]+rot(Z,turn)@np.array([(1.32-.31*i)*t,.20*t*i,
                        (.21-.48*i)*t+.136*math.sin(t*5-wind)*t])
        for j in range(5):link(f'Ribbon {i}.{j}',stream(.2*j),stream(.2*(j+1)))
        suf=' '+str(i)
        a=base+spine@np.array([.11,-.266,0] if not i else [-.11,.266,0])
        x,y,lift,pitch,toe=footwork(f)[i]
        bottom=np.array([-.601,0,-.145])
        foot=np.array([x,y,.06+lift])+rot(Z,toe)@(bottom-rot(Y,pitch)@bottom)
        knee=chain(a,foot,1.55,1.58,np.array([-.79,-.76,-.03] if not i else [-.68,-.65,.05]))
        link('Thigh'+suf,a,knee)
        for name in ('Shin','Gaiter','Ankle'):link(name+suf,knee,foot)
        for name in ('Boot','Sole'):point(name+suf,foot,pitch,toe)
        shoulder=shoulders(f)[i]
        hand=ap(W,[0,GRIPS[i],0])
        pole=np.array([.29,-.86,-1.] if not i else [-.55,.72,-1.])
        if not i:pole[1]+=1.45*curve(f,(39,0),(43,.6),(45,1),(47,1),(51,0))
        if not i:pole[1]+=.77*curve(f,(62,0),(65,.58),(68,1),(71,1),(75,0))
        elbow=chain(shoulder,hand,UPPER,LOWER,pole)
        for name in ('Upper','Pauldron','Braid'):link(name+suf,shoulder,elbow)
        for name in ('Lower','Cuff','Bracer','Binding'):link(name+suf,elbow,hand)
