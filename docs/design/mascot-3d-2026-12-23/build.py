"""Build the coding portrait. Coordinates in design units, +Y in helpers = forward."""
import numpy as np
import bpy, sys, math, time
from pathlib import Path
from math import sin, cos, pi, sqrt, atan2, radians, exp
from mathutils import Vector, Matrix
from contextlib import contextmanager

start=time.perf_counter()
b=bpy
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
here=Path(__file__).resolve().parent
scratch=here.parents[2]/'.local'/'bee23'
scratch.mkdir(parents=True,exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode=args[0] if args else 'build'
assert mode in ('build','still','test','views')
S.render.engine='CYCLES'
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices()
for d in p.devices: d.use=d.type=='OPTIX'
if any(d.use for d in p.devices): S.cycles.device='GPU'
S.cycles.use_denoising=True
S.cycles.max_bounces=5
S.cycles.diffuse_bounces=2
S.cycles.use_adaptive_sampling=False
S.cycles.use_animated_seed=False
S.render.use_persistent_data=True
S.render.film_transparent=True
S.render.image_settings.file_format='PNG'
S.render.image_settings.color_mode='RGBA'
S.render.fps=30
S.frame_start=1
S.frame_end=60
S.view_settings.view_transform='Khronos PBR Neutral'
S.render.resolution_percentage=100
S.world=b.data.worlds.new('Softbox room')

S.world.node_tree.nodes['Background'].inputs[0].default_value=(.69,.7,.74,1)
S.world.node_tree.nodes['Background'].inputs[1].default_value=.7
S.unit_settings.scale_length=.001
S.unit_settings.system='METRIC'

grain_origin=b.data.objects.new('Grain coordinates',None)
S.collection.objects.link(grain_origin)
def rgb(h):
    return tuple((int(h[i:i+2],16)/255+.055)**2.4/1.055**2.4 for i in (0,2,4))+(1,)
def mat(name,h,rough=.5,metal=0,grain=0,wood=False,alpha=1):
    m=b.data.materials.new(name)
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    a=bs.inputs
    a['Base Color'].default_value=rgb(h)
    a['Roughness'].default_value=rough
    a['Metallic'].default_value=metal
    a['Alpha'].default_value=alpha
    if grain or wood:
        coord=nt.nodes.new('ShaderNodeTexCoord')
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=grain or 6
        noise.inputs['Detail'].default_value=3.5
        noise.inputs['Roughness'].default_value=.65
        if wood:
            scale=nt.nodes.new('ShaderNodeVectorMath')
            scale.operation='MULTIPLY'
            scale.inputs[1].default_value=(1,11,6)
            nt.links.new(coord.outputs['Generated'],scale.inputs[0])
            nt.links.new(scale.outputs[0],noise.inputs[0])
            ramp=nt.nodes.new('ShaderNodeValToRGB')
            for e,pos,c in zip(ramp.color_ramp.elements,[.18,.8],['be7845','ffd49a']):
                e.position=pos
                e.color=rgb(c)
            nt.links.new(noise.outputs[0],ramp.inputs[0])
            nt.links.new(ramp.outputs[0],a['Base Color'])
        else:
            coord.object=grain_origin
            nt.links.new(coord.outputs['Object'],noise.inputs[0])
        if name in ('Stonewashed','Indigo twill'):
            tint=nt.nodes.new('ShaderNodeValToRGB')
            for e,t,x in zip(tint.color_ramp.elements,[.18,.82],[.64,1.42]):
                e.position=t
                e.color=tuple(c*x for c in rgb(h)[:3])+(1,)
            nt.links.new(noise.outputs[0],tint.inputs[0])
            nt.links.new(tint.outputs[0],a['Base Color'])
        bump=nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.3 if grain else .12
        bump.inputs['Distance'].default_value=.29 if grain else .45
        nt.links.new(noise.outputs[0],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],a['Normal'])
    return m
honey=mat('Wildflower honey','ffc436',.56)
ink=mat('Licorice','393535',.51,grain=.84)
hair=mat('Espresso clay','373335',.62,grain=.82)
black=mat('Piano black','160f10',.26,.32)
eye=mat('Warm porcelain','fff2df',.36)
pupil=mat('Roasted bean','201719',.3)
gold=mat('Rose gold','cb884d',.29,.58)
denim=mat('Indigo twill','3863a2',.63,grain=.45)
turn=mat('Stonewashed','5886c8',.63,grain=.51)
seam=mat('Seams','254676',.66)
brass=mat('Buttons','8a542c',.41,.32)
wing=mat('Frosted azure','97d5ff',.17,alpha=.72)
wing_bs=wing.node_tree.nodes['Principled BSDF'].inputs
wing_bs['Coat Weight'].default_value=.55
wing_bs['Coat Roughness'].default_value=.17
# A broad studio reflection rolls off with the surface normal on either side.
nt=wing.node_tree
normal=nt.nodes.new('ShaderNodeNewGeometry')
mirror=nt.nodes.new('ShaderNodeVectorMath')
mirror.operation='ABSOLUTE'
nt.links.new(normal.outputs['Normal'],mirror.inputs[0])
dot=nt.nodes.new('ShaderNodeVectorMath')
dot.operation='DOT_PRODUCT'
dot.inputs[1].default_value=Vector((.124,.96,.235)).normalized()
combine=nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(normal.outputs['Normal'],combine.inputs[0])
signed=nt.nodes.new('ShaderNodeCombineXYZ')
horizontal=nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(mirror.outputs[0],horizontal.inputs[0])
for i in range(3):
    nt.links.new((horizontal if i<2 else combine).outputs[i],signed.inputs[i])
nt.links.new(signed.outputs[0],dot.inputs[0])
soft=nt.nodes.new('ShaderNodeMapRange')
soft.interpolation_type='SMOOTHERSTEP'
soft.inputs['From Min'].default_value=.986
soft.inputs['From Max'].default_value=1
soft.inputs['To Max'].default_value=.68
nt.links.new(dot.outputs['Value'],soft.inputs[0])
wing_bs['Emission Color'].default_value=rgb('dcf4ff')
nt.links.new(soft.outputs[0],wing_bs['Emission Strength'])
edge=mat('Blue glass','52baf3',.21,alpha=.9)

maple=mat('Maple','ffcc99',.44,wood=True)
metal=mat('Powder coat','393638',.48,.19)
silver=mat('Aluminium','bbb3b3',.36, .52)
key=mat('Graphite','46454e',.5,.13)
screen=mat('Sleep','1e2534',.25,.25)
parent=None
def V(p): return Vector((p[0],-p[1],p[2]))
def put(o,pos,m=None):
    o.parent=parent
    o.location=V(pos)
    if m: o.data.materials.append(m)
    return o
def empty(name,pos=(0,0,0)):
    o=b.data.objects.new(name,None)
    S.collection.objects.link(o)
    o.empty_display_size=26
    return put(o,pos)
@contextmanager
def group(o):
    global parent
    old=parent
    parent=o
    yield o
    parent=old
def smooth(o):
    for f in o.data.polygons: f.use_smooth=True
    return o
def ball(n,pos,r,m):
    b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40)
    o=b.context.object
    o.name=n
    o.scale=(r,r,r) if isinstance(r,(float,int)) else r
    return put(smooth(o),pos,m)
def mesh(n,verts,faces,m):
    data=b.data.meshes.new(n)
    data.from_pydata([V(v) for v in verts],[],faces)
    data.update()
    o=b.data.objects.new(n,data)
    S.collection.objects.link(o)
    return put(smooth(o),(0,0,0),m)
def bevel(o,r):
    if r:
        mod=o.modifiers.new('Soft edges','BEVEL')
        mod.width=r
        mod.segments=5
        mod.harden_normals=True
        o.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return o
def plate(n,pos,w,h,t,corner,r,m):
    vs=[]
    for z in [-t/2,t/2]:
        for i in range(4):
            for j in range(11):
                a=pi/2*(i+j/10)
                vs.append(((w/2-corner)*(1 if i in (0,3) else -1)+corner*cos(a),
                           (h/2-corner)*(1 if i<2 else -1)+corner*sin(a),z))

    k=len(vs)//2
    fs=[list(range(k)),list(reversed(range(k,2*k)))]
    fs+=[(i,i+k,(i+1)%k+k,(i+1)%k) for i in range(k)]
    o=mesh(n,vs,fs,m)
    o.location=V(pos)
    return bevel(o,r)
def rod(n,a,c,r,m,soft=0):
    v=V(c)-V(a)
    b.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=v.length)
    o=b.context.object
    o.name=n
    o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    for f in o.data.polygons: f.use_smooth=len(f.vertices)==4
    return bevel(put(o,(Vector(a)+Vector(c))/2,m),soft)
def line(n,pts,r,m,loop=False):
    cu=b.data.curves.new(n,'CURVE')
    cu.dimensions='3D'
    cu.resolution_u=12
    cu.bevel_depth=r
    cu.bevel_resolution=5
    cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts)-1)
    sp.use_cyclic_u=loop
    for pt,p in zip(sp.bezier_points,pts):
        pt.co=V(p)
        pt.handle_left_type=pt.handle_right_type='AUTO'
        if len(p)==4: pt.radius=p[3]
    o=b.data.objects.new(n,cu)
    S.collection.objects.link(o)
    return put(o,(0,0,0),m)
def grid(n,U,W,fn,m,flip=False):
    vs=[fn(i/U,j/W) for j in range(W+1) for i in range(U+1)]
    fs=[]
    for j in range(W):
        for i in range(U):
            k=j*(U+1)+i
            face=(k,k+1,k+U+2,k+U+1)
            fs.append(face[::-1] if flip else face)
    return mesh(n,vs,fs,m)
def thick(o,t,r):
    md=o.modifiers.new('Lining','SOLIDIFY')
    md.thickness=t
    md.offset=0
    return bevel(o,r)

with group(empty('01 • Workbench')):
    plate('Maple top',(0,372,332),584,402,36,40,6,maple)
    for side in (-1,1):
        for end in (-1,1):
            x=side*247
            y=372+end*156
            rod('Steel leg',(x,y,0),(x,y,315),23,metal,5)
with group(empty('02 • Stool')):
    rod('Seat',(0,0,171),(0,0,211),145,maple,8)
    for side in [-1,1]:
        for end in [-1,1]:
            rod('Splayed leg',(side*116,end*83,0),(side*90,end*68,184),22,maple,6)
        rod('Support',(side*110,77,41),(side*110,165,41),16,maple,4)
    plate('Foot rail',(0,170,42),332,82,35,17,14,maple)

# Back row adjacent to hinge. Home row at f=308, space bar at f=266.
with group(empty('03 • Notebook',(0,300,350))) as notebook:
    plate('Chassis',(0,24,9),310,272,18,17,4,silver)
    plate('Inset',(0,29,18),289,151,2,9,.8,black)
    for j in range(7):
        for i in range(11):
            if j==0 and 4<=i<=7: continue
            space=j==0 and i==3
            plate('Space bar' if space else 'Key',
                  (0 if space else (i-5)*25,-34+j*21,20),
                  123 if space else 23.2,19.3,4,3,1.2,key)
    for j in range(3):
        plate('Vent',(0,115+j*6,18),233,3,1,1.4,.3,metal)
    plate('Trackpad',(0,-80,18),110,48,1,4,.4,metal)
    plate('Glass pad',(0,-80,18.6),108,46,1,4,.4,silver)
    with group(empty('Hinge',(0,157,7))) as lid:
        lid.rotation_euler.x=radians(-64)
        plate('Display shell',(0,113,0),306,226,12,21,4,silver)
        plate('Bezel',(0,113,6),297,216,2,18,.9,black)
        plate('Display',(0,113,7.1),281,198,1,11,.4,screen)


# Head and face. Shape the eye surfaces to follow the cheek, with a flatter upper lid.
lids=[]
def close_key(o,target):
    o.shape_key_add(name='Open')
    key=o.shape_key_add(name='Close')
    key.data.foreach_set('co',np.asarray([V(p) for p in target],dtype=np.float32).ravel())
    lids.append(key)
def changing(n,fn,m,cols=68,rows=16):
    o=grid(n,cols,rows,lambda u,v:fn(u,v,0),m)
    close_key(o,[fn(i/cols,j/rows,1) for j in range(rows+1) for i in range(cols+1)])
    return o
# Warm cheeks painted into the actual head shader with two radial falloffs.
skin=mat('Apricot','ffc436',.54)
nt=skin.node_tree
coord=nt.nodes.new('ShaderNodeTexCoord')
color=None
for s in (-1,1):
    dist=nt.nodes.new('ShaderNodeVectorMath')
    dist.operation='DISTANCE'
    dist.inputs[1].default_value=(s*.62,-.72,-.28)
    nt.links.new(coord.outputs['Object'],dist.inputs[0])
    ramp=nt.nodes.new('ShaderNodeMapRange')
    ramp.interpolation_type='SMOOTHERSTEP'
    ramp.inputs['From Max'].default_value=.44
    ramp.inputs['To Min'].default_value=.42
    ramp.inputs['To Max'].default_value=0
    nt.links.new(dist.outputs['Value'],ramp.inputs['Value'])
    tint=nt.nodes.new('ShaderNodeMixRGB')
    tint.inputs[1].default_value=rgb('ffc436')
    tint.inputs[2].default_value=rgb('ff8842')
    nt.links.new(ramp.outputs[0],tint.inputs[0])
    if color: nt.links.new(color,tint.inputs[1])
    color=tint.outputs[0]
nt.links.new(color,nt.nodes['Principled BSDF'].inputs['Base Color'])
lid_mat=mat('Honey lids','ffba37',.58)
def face(x,z):
    return 162*sqrt(max(.001,1-(x/202)**2-(z/165)**2))
with group(empty('04 • Portrait',(0,125,682))) as head:
    head.rotation_euler=( .081,.092,-.355)
    ball('Honey',(0,0,0),(202,162,165),skin)
    ball('Nose',(0,157,-49),16,mat('Pollen','ffbd22',.31))
    line('Smile',[(x,face(x,z)+1,z,r) for x,z,r in [
        (-32,-78,.17),(-30,-79,.91),(-27,-83,1),(-12,-91,1),(2,-93,.95),(19,-89,.85),(30,-81,.43),(31,-80,.1)]],3.9,ink)
    for s in [-1,1]:
        # Fixed eyes on the curved face. Two moving lids overlap along the lash.
        def surface(x,z,d):
            X=s*82+x
            swell=max(0,1-(x/42)**2-((z+6)/33)**2)
            return (X,face(X,z)+d+8*swell,z)
        def bounds(u):
            q=2*u-1
            k=sqrt(max(0,1-q*q))
            return (q*39,19*k-3,-33*k-3,-8*k-3)
        def white(u,v):
            x,top,low,_=bounds(u)
            return surface(x,low+v*(top-low),1)
        grid('Sclera',88,24,white,eye)
        def iris(u,v):
            r=20*v
            return surface(7+r*cos(2*pi*u),-13+r*sin(2*pi*u),1.5+3.2*(1-v*v))
        grid('Pupil',80,18,iris,pupil,True)
        for upper in (True,False):
            def lid(u,v,closed):
                x,top,low,meet=bounds(u)
                lim=top if upper else low
                k=sin(pi*u)**.6
                edge=lim+(meet-lim)*closed
                outer=lim+(1 if upper else -1)*(3+9*k)
                z=edge+(outer-edge)*v
                d=(3.0+closed*4.2+(.7 if upper else 0))*(1-v**4)-.8*v**4
                return surface(x*1.04,z,d)
            changing('Upper lid' if upper else 'Lower lid',lid,lid_mat)
        def lash(u,v,closed):
            x,top,_,meet=bounds(u)
            z=top+(meet-top)*closed
            r=1.1+2.2*sin(u*pi)**.6
            return surface(1.04*x,z+r*cos(v*2*pi),4.3+closed*4+r*sin(v*2*pi))
        changing('Lash',lash,black,68,18)
        line('Brow',[(s*x,face(x,z)+2,z,r) for x,z,r in
             [(51,71, .06),(54,72, .81),(78,75,1.03),(99,73,.83),(117,65,.44),(119,64,.12)]],7,hair)
        with group(empty('Frame '+str(s),(s*87,166,-3))) as ring:
            ring.rotation_euler.z=s*.18
            line('Round wire',[(62*cos(i*pi/8),0,60*sin(i*pi/8)) for i in range(16)],2.85,black,True)
            ball('Joint',(s*66,0,19),(11,5.5,6),gold)
            line('Temple',[(s*67,0,19),(s*100,-37,17),(s*135,-106,9),(s*140,-133,5)],3.5,gold)
            ball('Hinge',(s*140,-133,5),10,gold)
            ball('Nosepad',(-s*55,-7,-11),(5,5,9),gold)
    line('Bridge',[(-27,183,9),(-18,187,18),(0,190,23),(18,187,18),(27,183,9)],4,gold)
    # Individual locks swept along spherical quadratic arcs. Each has a plump
    # elliptical cross-section, curved spine and two rounded ends.
    def direction(t,h):
        return Vector((sin(t)*cos(h),cos(t)*cos(h),sin(h)))
    def scalp(u,v):
        t=2*pi*u-pi
        q=.22+.69*exp(-(t/1.06)**2)
        d=direction(t,q+v*(pi/2-q))
        return tuple(a*b for a,b in zip(d,(210,170,174)))
    grid('Undercoat',120,30,scalp,hair)
    def lock(n,a,b,c,w,h,raise_by):
        A,B,C=[direction(*k) for k in (a,b,c)]
        def spine(t):
            return (A*(1-t)**2+B*2*t*(1-t)+C*t*t).normalized()
        def point(u,v):
            t=(1-cos(pi*v))*.5
            d=spine(t)
            across=d.cross(spine(t+.001)-spine(t-.001)).normalized()
            width=w*sin(pi*v)**.66*(1.07-.15*t)*cos(2*pi*u)
            outer=(d+across*width/176).normalized()
            lift=raise_by-6+t*2+h*sin(pi*v)**.68*sin(2*pi*u)
            return tuple(x*(r+lift) for x,r in zip(outer,(202,162,165)))
        grid(n,26,38,point,hair,True)
    for side in (-1,1):
        # Two low parted waves, then shorter overlapping locks at the temples.
        for i,(begin,mid,end,r) in enumerate([
            ((-.022,.64),(.32,1.24),(.96,.40),32),
            ((.02,.92),(.6,1.24),(1.22,.27),36),
            ((.32,1.19),(1.03,1.04),(1.48,.19),37),
            ((.72,1.31),(1.42,1.02),(1.75,.15),37),
            ((1.34,1.35),(1.85,.97),(2.01,.13),39),
            ((1.78,1.37),(2.13,.86),(2.29,.11),39),
            ((2.27,1.31),(2.43,.83),(2.55,.10),39),
            ((2.64,1.28),(2.69,.86),(2.81,.11),38),
            ((2.94,1.24),(2.97,.8),(3.06,.12),36)
        ]):
            lock('Fringe' if i<3 else 'Nape',*[(side*t,z) for t,z in (begin,mid,end)],r,24,2)
        for i in range(6):
            t=.12+i*.5
            lock('Crown curl',(side*(t-.45),1.48),(side*(t+.14),1.27),
                 (side*(t+.47),.82+.19*exp(-t*t*3)),35,20,8)
    ball('Crown cushion',(0,-7,166),(65,51,19),hair)
    for s in [-1,1]:
        line('Feeler',[(s*41,21,162),(s*64,40,214),(s*101,52,248),(s*147,55,265)],17,ink)
        ball('Pom',(s*147,55,265),49,hair)

# A pear-shaped body and a lined, flared open jacket.
with group(empty('05 • Body')):
    def shape(z):
        return sqrt(max(.001,1-((z-369)/168)**2))
    def bodypoint(t,z,add=0):
        k=shape(z)
        return ((143*k+add)*sin(t),32+(z-364)*.21+(121*k+add)*cos(t),z)
    for lo,hi,m in [(201,236,honey),(236,271,ink),(271,315,honey),(315,392,ink),
                    (392,412,honey),(412,441,ink),(441,472,honey),(472,498,ink),(498,537,honey)]:
        grid('Bumble stripe',112,22,lambda u,v:bodypoint(2*pi*u,lo+(hi-lo)*v),m)
    # Lift the front and side hems above the seated thighs. Continuous folded edging.
    def coat(u,v):
        a=.34+.23*(1-v)**2+.07*v**8
        t=a+(2*pi-2*a)*u
        skirt=220+76/(1+exp(-12*(cos(t)-.26)))
        z=skirt+(516-skirt)*v
        fold=(3.5*sin(t*9+.8*sin(v*5))+2.5*sin(t*17-v*4))*(1-v)**1.3
        x,y,_=bodypoint(t,z,13+30*(1-v)**4+fold)
        return (x,y-30*(1-cos(t))*(1-v),z)
    thick(grid('Jacket',144,64,coat,denim),12,3)
    def edging(fn,n,m,r):
        pts=([fn(i/80,0) for i in range(80)]+[fn(1,i/32) for i in range(32)]
            +[fn(1-i/80,1) for i in range(80)]+[fn(0,1-i/32) for i in range(32)])
        line(n,pts,r,m,True)
    edging(coat,'Turned hem',denim,6.7)
    def collar(u,v):
        t=.35+u*(2*pi-.7)
        z=529-30*v-31*exp(-((min(u,1-u)-.077)/.05)**2)*v
        return bodypoint(t,z,14+13*v)
    thick(grid('Wrap collar',140,18,collar,denim,True),11,4)
    edging(collar,'Collar roll',denim,5.8)
    for v in [.30,.60,.766]:
        x,y,z=coat(.983,v)
        ball('Stud',(x-3,y+7,z),(9,5,9),brass)
        ball('Thread',(x-4,y+11,z),(3,2,3),ink)
    for s in (-1,1):
        line('Leg',[(s*75,27,245),(s*83,129,244),(s*88,168,220),(s*88,168,117)],38,ink)
        shoe=ball('Boot',(s*96,169,108),(65,86,54),ink)
        for v in shoe.data.vertices:
            if v.co.z<0: v.co.z=-sin(min(-v.co.z*1.68,pi/2))*.9

# Both pairs have mirrored sockets, spans, dihedrals and swept leading edges.
with group(empty('06 • Wings')):
    for s in (-1,1):
        for upper in (False,True):
            root=(s*38,-54 if upper else -87,474 if upper else 427)
            ball('Wing socket',root,(24,24,20),denim)
            L,H=(166,67) if upper else (125,47)
            def petal(u,v):
                x=cos(u)
                k=1+.28*x
                length=L*(1+x)
                lift=H*sin(u)*cos(v)*k
                a=.38 if upper else -.295
                return (root[0]+s*(length*cos(a)-lift*sin(a)),
                        root[1]-.15*length+19*sin(u)*sin(v)*k,
                        root[2]+length*sin(a)+lift*cos(a))
            grid('Opal',64,64,lambda u,v:petal(pi*u,2*pi*v),wing,s<0)
            line('Rim',[petal(i*pi/24,0) for i in range(48)],1.95,edge,True)

# Sleeves stay planted. Articulate at the cuff and curl the five contact pads
# by different amounts within each lift using a pair of sculpted shape keys.
def stroke(f,side,j):
    center=((4,19) if side<0 else (11,27))[j]
    delta=(f-center+15)%30-15
    half=(3,4)[j] if side<0 else (4,4)[j]
    return .5+.5*cos(pi*delta/half) if abs(delta)<half else 0
arms=[]
for s in (-1,1):
    line('Sleeve',[(s*107,61,475,.91),(s*147,71,445,1.02),
                   (s*159,101,416),(s*149,137,410,.84)],48,denim)
    rod('Rolled cuff',(s*158,118,410),(s*141,166,410),51,turn,12)
    rod('Cuff shadow',(s*142,164,410),(s*140,169,410),39,seam,2)
    with group(empty('07 • Wrist '+str(s),(s*141,163,410))) as arm:
        arms.append(arm)
        parts=[ball('Wrist',(-s*10,26,-3),(33,55,30),ink),
               ball('Palm',(-s*45,78,-2),(56,58,34),ink)]
        parts[1].rotation_euler.z=-s*.42
        for i in range(4):
            x=-s*(16+i*25)
            y=[125,143,149,142][i]
            parts.append(line('Finger',[(x+s*11,81,1,1.3),(x+s*5,y-30,9,1.09),
                         (x+s*1,y-10,-5,1.02),(x,y,-25.5,1)],12.5,ink))
            parts.append(ball('Pad',(x,y,-25.5),12.5,ink))
        parts.append(line('Thumb',[(-s*68,64,-3,1.35),(-s*95,79,-6),(-s*108,103,-22)],16,ink))
        parts.append(ball('Thumb pad',(-s*108,103,-22),16,ink))
        b.ops.object.select_all(action='DESELECT')
        for o in parts: o.select_set(True)
        b.context.view_layer.objects.active=parts[0]
        b.ops.object.convert(target='MESH')
        b.ops.object.join()
        hand=b.context.object
        hand.name='Glove • '+str(s)
        b.ops.object.transform_apply(location=True,rotation=False,scale=True)
        hand.data.remesh_voxel_size=1.5
        b.ops.object.voxel_remesh()
        mod=hand.modifiers.new('Knead','SMOOTH')
        mod.factor=.73
        mod.iterations=9
        b.ops.object.modifier_apply(modifier=mod.name)
        smooth(hand)
        xyz=np.empty(len(hand.data.vertices)*3,dtype=np.float32)
        hand.data.vertices.foreach_get('co',xyz)
        xyz[2::3]=np.maximum(-38,xyz[2::3]-1)
        hand.data.vertices.foreach_set('co',xyz)
        if not hand.data.materials: hand.data.materials.append(ink)
        hand.shape_key_add(name='Rest')
        for j in (0,1):
            curl=hand.shape_key_add(name=('Reach','Curl')[j])
            xyz=np.empty(3*len(curl.data),dtype=np.float32)
            curl.data.foreach_get('co',xyz)
            x,y,z=xyz.reshape((-1,3)).T
            finger=np.clip((-y-83)/44,0,1)
            finger=finger*finger*(3-2*finger)
            thumb=np.clip((-s*x-85)/20,0,1)
            fraction=(s*x+91)/75
            lift=(4+6*fraction if j==0 else 11-7*fraction)
            z+=finger*lift+thumb*(6 if j else 3)
            y+=finger*(.65 if j else -.6)*lift
            curl.data.foreach_set('co',xyz)
            for f in range(-29,92):
                val=stroke(f,s,j)
                curl.value=val
                curl.keyframe_insert('value',frame=f)
        for f in range(-29,92):
            arm.rotation_euler.x=-.058*stroke(f,s,0)-.04*stroke(f,s,1)
            arm.keyframe_insert('rotation_euler',frame=f,index=0)

for lid in lids:
    for f,w in [(1,0),(34,0),(37,1),(38,1),(42,0),(61,0)]:
        lid.value=w
        lid.keyframe_insert('value',frame=f)
S.frame_set(1)

def aim(o,to):
    o.rotation_euler=(V(to)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,size,power,color):
    data=b.data.lights.new(name,'AREA')
    data.shape='DISK'
    data.energy=power*10000
    data.size=size
    data.color=color
    o=b.data.objects.new(name,data)
    S.collection.objects.link(o)
    put(o,pos)
    aim(o,(0,110,510))
light('Key',(-740,550,1480),830,1420,(1,.96,.925))
light('Fill',(550,880,860),750,790,(1,.95,.91))
light('Edge',(330,-670,1290),640,1120,(.91,.94,1))
light('Soft strip',(-680,830,1210),330,218,(.9,.97,1))
light('Bounce',(-700,620,340),510,390,(1,.97,.94))
# World-space penumbrae. Every footprint has an opaque core and broad falloff.
b.ops.mesh.primitive_plane_add(size=3200,location=(0,0,-.3))
floor=b.context.object
floor.name='Contact shadows'
ground=mat('Contact','2b1a10',1)
nt=ground.node_tree
world=nt.nodes.new('ShaderNodeNewGeometry')
alpha=None
for cx,cy,radius,strength in ([(0,20,270,.17),(0,165,200,.09)] +
        [(x,y,r,w) for x,y in [(s*a,b+e*d) for s in (-1,1) for e in (-1,1)
         for a,b,d in [(247,372,156),(116,0,83)]] for r,w in [(51,.45),(102,.13)]]):
    dist=nt.nodes.new('ShaderNodeVectorMath')
    dist.operation='DISTANCE'
    dist.inputs[1].default_value=(cx,-cy,0)
    nt.links.new(world.outputs['Position'],dist.inputs[0])
    fade=nt.nodes.new('ShaderNodeMapRange')
    fade.interpolation_type='SMOOTHSTEP'
    fade.inputs['From Max'].default_value=radius
    fade.inputs['To Min'].default_value=strength
    fade.inputs['To Max'].default_value=0
    nt.links.new(dist.outputs['Value'],fade.inputs[0])
    add=nt.nodes.new('ShaderNodeMath')
    add.operation='ADD'
    add.inputs[0].default_value=0
    if alpha: nt.links.new(alpha,add.inputs[0])
    nt.links.new(fade.outputs[0],add.inputs[1])
    alpha=add.outputs[0]
nt.links.new(alpha,nt.nodes['Principled BSDF'].inputs['Alpha'])
floor.data.materials.append(ground)
floor.visible_shadow=False
floor.visible_diffuse=False
floor.visible_glossy=False
floor.display_type='WIRE'
camdata=b.data.cameras.new('Portrait')
camdata.type='ORTHO'
camdata.clip_end=9000
cam=b.data.objects.new('Camera',camdata)
S.collection.objects.link(cam)
S.camera=cam
def compose(angle,target,width,elev=10):
    a,e=radians(angle),radians(elev)
    cam.location=V(target)+V((-sin(a)*cos(e),cos(a)*cos(e),sin(e)))*3400
    aim(cam,target)
    camdata.ortho_scale=width
compose(49,(0,172,458),1125)
def quality(px,samples):
    S.render.resolution_x=S.render.resolution_y=px
    S.cycles.samples=samples
def render(path):
    S.render.filepath=str(path)+'.png'
    b.ops.render.render(write_still=True)
    print('Rendered',path,'total seconds',round(time.perf_counter()-start,2),flush=True)
quality(1792,80)
S.render.filepath='//still.png'
if mode=='test':
    quality(1088,12)
    S.frame_set(int(args[1]) if len(args)>1 else 1)
    render(scratch/'test')
elif mode=='views':
    quality(600,8) if len(args)>1 else quality(1000,32)
    for i,a in enumerate([0,90,180,47]):
        compose(a,(0,170,495),1340,14)
        render(scratch/f'view{i}')
else:
    S.render.use_persistent_data=False
    for area in b.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.clip_end=10000
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
    for m in b.data.materials:
        if m.node_tree and m.node_tree.nodes.get('Principled BSDF'):
            m.diffuse_color=m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
    maple.diffuse_color=rgb('edb77f')
    b.context.preferences.filepaths.save_version=0
    b.ops.object.select_all(action='DESELECT')
    b.ops.wm.save_as_mainfile(filepath=str(here/'jason-bee.blend'),compress=True)
    if mode=='still': render(here/'still')
print('Elapsed',time.perf_counter()-start)
