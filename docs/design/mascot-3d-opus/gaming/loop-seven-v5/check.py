"""Measure the saved scene, including its evaluated deformers. Never write a blend."""
import os,sys,math,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from seven import *
from collections import defaultdict
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0,os.path.join(ROOT,'..','f18-test-v2'))
from armlook import angle,roll

path=sys.argv[sys.argv.index('--file')+1] if '--file' in sys.argv else os.path.join(ROOT,'seven.blend')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path),load_ui=False)
sc=bpy.context.scene
from sweep import audit,support,block_check

def continuity(sc):
    """Measure the opponent's motion directly from the saved blade geometry."""
    sc.frame_set(0)
    from sweep import projection,image,transform,cloud,matrix,HERO,OTHER
    gate=projection(sc)
    def caps(parts):
        v=cloud(parts[:1])
        return np.array([v[abs(v[:,1]-s)<1e-5].mean(axis=0)
                         for s in (v[:,1].min(),v[:,1].max())])
    ends=caps(OTHER)
    transforms=[matrix(k) for k in transform(OTHER,range(LAST+1),False)]
    unit3=np.array([t[:3,1] for t in transforms])
    chords=np.array([image(ends@(gate@t).T) for t in transforms])
    # The subframe sweep cannot prove what the audience actually sees.
    # Include the loaded frames and the loop seam. Whenever the opponent's
    # tip changes side, at least one displayed pose must show it level
    # with or past the bee's free end along the projected blade.
    ends=caps(HERO)
    bee=np.array([image(ends@(gate@matrix(k)).T)
                  for k in transform(HERO,range(LAST),False)])
    axis=bee[:,1]-bee[:,0]
    axis/=np.linalg.norm(axis,axis=1)[:,None]
    offset=chords[:LAST,1]-bee[:,1]
    side=axis[:,0]*offset[:,1]-axis[:,1]*offset[:,0]
    beyond=(axis*offset).sum(axis=1)
    crossings=[]
    for i in range(LAST):
        j=(i+1)%LAST
        if side[i]*side[j]<=0:
            crossings.append((i,j,float(max(beyond[i],beyond[j]))))
    print('Displayed tip crossings (frames, best clearance px)',
          [(i,j,round(d,1)) for i,j,d in crossings])
    short=[(i,j,round(d,1)) for i,j,d in crossings if d<0]
    vector=chords[:,1]-chords[:,0]
    size=np.linalg.norm(vector,axis=1)
    unit2=vector/size[:,None]
    def delta(d):
        return np.degrees(np.arccos(np.clip((d[:-1]*d[1:]).sum(1),-1,1)))
    turn=delta(unit3)
    bearing=delta(unit2)
    change=abs(np.diff(size))
    ordinary=[i for i in range(LAST) if i not in HITS and i+1 not in HITS]
    fails=[]
    for i in ordinary:
        # A small screen vector near the camera axis can rotate faster than
        # the sword itself. A long silhouette cannot flip in a single frame.
        if turn[i]>45.1 or bearing[i]>75 or change[i]>105:
            fails.append((i,i+1,round(float(turn[i]),1),round(float(bearing[i]),1),round(float(change[i]),1)))
    print('Maximum non-impact step (3D degrees, bearing degrees, length px)',
          [round(float(max(x[ordinary])),2) for x in (turn,bearing,change)])
    for i in (range(47,55),range(54,61)):
        print('Projected blade length',i.start,list(np.round(size[i]).astype(int).tolist()))
    if fails:raise RuntimeError('FAIL blade direction or length '+str(fails))
    # Follow both grip stations and the guard on the saved sword. A fast
    # rebound is legitimate at impact, but a free swing cannot reverse a
    # substantial part of the grip's travel for just one frame.
    from partner import GRIPS,N_GUARD
    stations=np.array([[0,g,0,1] for g in (*GRIPS,N_GUARD)])
    grip=np.array([image(stations@(gate@t).T) for t in transforms])
    steps=np.diff(grip,axis=0)
    print('Guard F44–49 px',grip[44:50,-1].round(1).tolist())
    reversals=[]
    for i in range(1,LAST):
        if i-1 not in ordinary or i not in ordinary:continue
        a,b=steps[i-1:i+1]
        for name,u,v in zip(('rear','front','guard'),a,b):
            # Opposing components exceeding 20 px in each successive step.
            if np.any((u*v<0)&(np.minimum(abs(u),abs(v))>20)):
                reversals.append((i,name,u.round(1).tolist(),v.round(1).tolist()))
    if reversals:raise RuntimeError('FAIL one-frame hand reversal '+str(reversals))
    # After the third parry both hands must carry down and back together.
    assert (steps[44:49]>0).all(),('interrupted slide',steps[44:49].round(1))
    for start,low,end in ((50,52,54),(54,57,59)):
        # Both sweeps need a camera-facing foreshortened frame between
        # long silhouettes. The first should be shortest at the crown.
        assert size[low]<.46*size[54] and unit3[low]@FWD<-.94,(low,'foreshortening')
        assert np.all(np.diff(size[start:low+1])<0) and np.all(np.diff(size[low:end+1])>0),(low,'sweep')
        assert np.all(np.diff(chords[start:end+1,1,0])*(1 if start==54 else -1)>0),(start,'reversed')
    assert turn[53]>25 and turn[54]>20,'pushed to contact instead of turning'
    if short:raise RuntimeError('FAIL side change short of free end '+str(short))


if '--contacts' not in sys.argv:
    continuity(sc)
    if '--motion' in sys.argv:sys.exit(0)

if '--spacing' not in sys.argv:
    if '--contacts' in sys.argv and sc.frame_end==79:
        import sweep
        sweep.HITS=(12,20,29,36,42,48,57)
        sweep.LOADED=(*sweep.HITS,58,59)
    block_check(sc)
    if '--contacts' in sys.argv:sys.exit(0)
audit(sc)
if '--spacing' in sys.argv:sys.exit(0)
D=bpy.data.objects
P=D['BeeRig'].pose.bones
rest={p.name:np.array(p.bone.matrix_local) for p in P}
bad=defaultdict(list)
metrics=defaultdict(list)
def test(tag,value,limit):
    metrics[tag].append((float(value),f))
    if not np.isfinite(value) or value>=limit:
        bad[tag].append(f)
def mesh(n):
    o=D[n].evaluated_get(dg)
    m=o.data
    co=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',co)
    return ap(np.array(o.matrix_world),co.reshape(-1,3))

# Use the saved film gate, including lens shift, to assess a fixed-width page.
# Run this before asserting the expected width so an older shot gives a
# meaningful regression report rather than only a resolution mismatch.
from sweep import projection,image
gate=projection(sc)
def px(points):
    return image(np.c_[points,np.ones(len(points))]@gate.T)

def flash_shape(f):
    center=px([D['Flash centre'].matrix_world.translation])[0]
    radii=np.linalg.norm(px(mesh('Impact star'))-center,axis=1)
    test('white ray radius',radii.max(),13.)
    test('white core fill',-radii.min(),-5.)
    # Recover the final tangent from the blade itself. Check the direction
    # of every emitted hot spark on its first displayed frame.
    W=np.array(D['Katana blade'].matrix_world)
    blade=ap(np.linalg.inv(W),mesh('Katana blade'))
    stations=np.unique(blade[:,1].round(4))
    def section(y):
        t=stations[np.argmin(abs(stations-y))]
        return blade[abs(blade[:,1]-t)<.0001].mean(axis=0)
    a,b=px(ap(W,[section(stations[-1]-.38),section(stations[-1])]))
    streaks=px(mesh(f'Spray {f:02d}.0')).reshape(-1,4,2)
    rays=streaks[:,2]-streaks[:,0]
    cos=(rays@unit(b-a))/np.linalg.norm(rays,axis=1)
    deg=math.degrees(math.acos(np.clip(cos.max(),-1,1)))
    test('spark near tip',-deg,-25.)
    print(f'F{f:02d} white radius {radii.max():.2f} px, closest spark {deg:.1f} deg from point')

for f in (0,*HITS):
    sc.frame_set(f)
    if '--rays' in sys.argv and f==18:
        D['Impact star'].data.vertices[0].co*=6
        D['Impact star'].data.update()
        bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    if f:
        flash_shape(f)
    else:
        def height(*parts):
            return np.ptp(px(np.vstack([mesh(n) for n in parts]))[:,1])
        bee=height('Shoe.L','Shoe.R','Antenna.L','Antenna.R','Head','Hair')
        attacker=height('Boot 0','Boot 1','Hat')
        fraction=bee/sc.render.resolution_x
        print(f'F00 bee {bee:.2f} px / {sc.render.resolution_x} = {fraction:.3%}, opponent {attacker:.2f} px')
        test('bee at fixed width',-fraction,-.43)
        test('relative stature',abs(bee/attacker-1),.055)
if bad:raise RuntimeError('FAIL '+str(dict(bad)))
if '--presentation' in sys.argv:sys.exit(0)

from partner import FISTS
chest=('Coat','Coat hem','Belt','Belt cord','Shade collar','Knot','Cowl','Hat','Hat rim','Hat crown')
grips=((FISTS[0],'Thumb 0'),(FISTS[1],'Thumb 1'))
arm_parts=tuple(n+' '+str(i) for i in (0,1) for n in
                ('Upper','Pauldron','Braid','Lower','Cuff','Bracer','Binding'))
gear=('Night blade','Night handle','Night collar','Night guard','Night guard edge',
      'Night wrap','Night pommel')+arm_parts
triangles={}
def solid(parts,points):
    cloud=[]
    idx=[]
    off=0
    for name in parts:
        if name not in triangles:
            triangles[name]=np.array([p.vertices[:] for p in D[name].data.loop_triangles],dtype=np.int32)
        idx.append(triangles[name]+off)
        cloud.append(points[name])
        off+=len(points[name])
    return BVHTree.FromPolygons(np.vstack(cloud),np.vstack(idx),all_triangles=True)

def hand_coverage(points,spray):
    # Trace each camera pixel through the glove's projected bounding box.
    # Count the fist and thumb together. Separate occlusion by the coat/head
    # from the expected overlap of the wrist, fingers and guard.
    body=solid(chest,points)
    kit=solid(gear+spray,points)
    hands=[solid(pair,points) for pair in grips]
    eye=Vector(sc.camera.matrix_world.translation)
    inv=np.linalg.inv(gate[:,:3])
    def cast(obj,ray):
        hit=obj.ray_cast(eye,ray)[3]
        return 1e6 if hit is None else hit
    for i,pair in enumerate(grips):
        uv=px(np.vstack([points[n] for n in pair]))
        lo=np.floor(uv.min(0)).astype(int)
        hi=np.ceil(uv.max(0)).astype(int)
        assert np.all(lo>=0) and hi[0]<=WIDTH and hi[1]<=HEIGHT,(f,pair,lo,hi)
        grid=np.mgrid[lo[0]:hi[0],lo[1]:hi[1]].reshape(2,-1).T+.5
        rays=np.c_[grid,np.ones(len(grid))]@inv.T
        count=visible=blocked=0
        for direction in rays:
            ray=Vector(direction).normalized()
            dist=cast(hands[i],ray)
            if dist>=1e6:continue
            count+=1
            if cast(body,ray)<dist:blocked+=1
            elif cast(kit,ray)>dist and cast(hands[1-i],ray)>dist:visible+=1
        yield visible,visible/max(1,count),blocked,bool(hands[i].overlap(body))

def elbow_plane(i):
    # Transport the bend direction along the reach. This removes the hand's
    # swing, leaving any abrupt change in the side the elbow bends towards.
    s=np.array(D['Upper '+str(i)].matrix_world)[:3,3]
    l=np.array(D['Lower '+str(i)].matrix_world)
    e=l[:3,3]-s
    axis=unit(ap(l,Z)-s)
    return axis,unit(e-axis*(axis@e))

def check_grips():
    global f,dg
    previous=None
    for f in (LAST-1,*range(LAST)):
        sc.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        planes=[elbow_plane(i) for i in (0,1)]
        if previous is not None:
            spray=tuple(o.name for o in sc.objects if o.name.startswith('Spray ') and not o.hide_render)
            points={n:mesh(n) for n in chest+gear+grips[0]+grips[1]+spray}
            for i,(pixels,fraction,blocked,intersect) in enumerate(hand_coverage(points,spray)):
                name=FISTS[i]
                test(name+' hidden',any(D[n].hide_render or not D[n].visible_camera for n in grips[i]),1)
                test(name+' visible pixels',-pixels,-300)
                test(name+' visible fraction',-fraction,-.5)
                test(name+' torso pixels',blocked,1)
                test(name+' through torso',intersect,1)
                a,b=previous[i]
                c,d=planes[i]
                turn=math.degrees(math.acos(np.clip(d@(S.swing_to(a,c)@b),-1.,1.)))
                test(name+' elbow turn',turn,30.)
                if f in (*HITS,47,48,51,52,56,57,89):
                    print(f'F{f:02d} {name} {pixels} px ({fraction:.1%}), torso {blocked} px, elbow {turn:.1f} deg')
        previous=planes
    if bad:raise RuntimeError('FAIL '+str(dict(bad)))
    for name in FISTS:
        pixels,f1=max(metrics[name+' visible pixels'])
        fraction,f2=max(metrics[name+' visible fraction'])
        turn,f3=max(metrics[name+' elbow turn'])
        print(f'{name} minima {-pixels:.0f} px F{f1:02d}, {-fraction:.1%} F{f2:02d}, no torso occlusion or overlap, peak turn {turn:.1f} deg F{f3:02d}')

check_grips()
if '--hands' in sys.argv:sys.exit(0)
sc.frame_set(0)

theta=np.linspace(0,2*math.pi,96,endpoint=False)
axes=np.array([np.cos(theta),np.sin(theta)])
prior={}
notes=defaultdict(list)
wings=[n+s for n in ['WingUp.','WingLo.'] for s in AX]
assert (sc.render.resolution_x,sc.render.resolution_y)==(WIDTH,HEIGHT)
assert (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)==(0,LAST-1,20,1)
with bpy.data.libraries.load(os.path.abspath(os.path.join(ROOT,'..','..','bee-base.blend'))) as (_,lib):
    lib.objects=['BeeRig']+wings
source=lib.objects
assert all(np.allclose(rest[b.name],b.matrix_local,atol=1e-6) for b in source[0].data.bones)
wingMesh={n:bee_rig.co(o) for n,o in zip(wings,source[1:])}

def measure_sword(label,matrix):
    """Find actual end caps and the guard on the evaluated mesh, then project.
    Also test the conservative length starting beyond all gold metalwork.
    """
    inv=np.linalg.inv(matrix)
    def local(name):
        return ap(inv,mesh(name))
    blade=local(label+' blade')
    guard=local(label+' guard')
    if label=='Katana':
        lip=local('Katana honeycomb')[:,1].max()
        butt=min(guard[:,1].min(),local('Katana hilt')[:,1].min())
        collar=guard[:,1].max()
    else:
        lip=local('Night guard edge')[:,1].max()
        butt=local('Night pommel')[:,1].min()
        collar=local('Night collar')[:,1].max()
    tip=blade[blade[:,1]>blade[:,1].max()-.0001].mean(0)
    points=ap(matrix,[[0,butt,0],[0,lip,0],[0,collar,0],tip])
    px=RES*S.screen(points)
    test(label+' frame',max(-px.min(),(px-RES).max()),-2)
    for coords,system in ((points,'3D'),(px,'px')):
        for i,datum in [(1,'guard'),(2,'collar')]:
            r=np.linalg.norm(coords[3]-coords[i])/np.linalg.norm(coords[i]-coords[0])
            # Track physical and projected ratios separately.
            limit=3. if label=='Night' else (2.8 if system=='3D' else 2.45)
            test(label+' '+system+' '+datum+' ratio',-r,-limit)
    if label=='Night' and 47<=f<=58:
        test('sweep depth',abs(matrix[:3,1]@FWD),.999)
    else:test(label+' depth',abs(matrix[:3,1]@FWD),.5)
    return px[3]


# Incoming lifts, two yielding catches and a loaded bind have different
# response windows. Evaluate the actual tip path on both sides of each hit.
PARRY={18:(16,18),30:(28,30),44:(44,46),54:(51,54),63:(61,64),72:(70,73),86:(83,86)}
swings={}
def movement(f,W,N):
    tip=measure_sword('Katana',W)
    enemy=measure_sword('Night',N)
    grip=RES*S.screen(W[:3,3])
    fist=RES*S.screen(N[:3,3])
    hands=RES*S.screen(ap(W,[[0,SPACE*.5,0],[0,-SPACE*.5,0]]))
    swings[f]=dict(tip=tip,angle=projected(W),grip=grip,hands=hands,fist=fist,enemy=enemy,
                   axis=N[:3,1],hip=np.array(D['Coat'].matrix_world))
    if f in HITS:
        incoming=swings[f-2]
        test('attack reach',-sum(np.linalg.norm(swings[i]['fist']-swings[i-1]['fist'])
                                 for i in range(f-(4 if f==44 else 1),f+1)),-25.)
        test('attack arc',-np.linalg.norm(enemy-incoming['enemy']),-32.)
        for name in ('Gold','Night'):
            test('motion lines',not any(n in D and not D[n].hide_render and len(D[n].data.polygons)
                 for n in [f'{name} arc {f:02}']),1)
    for k,(start,end) in PARRY.items():
        if f!=end:continue
        sign=-1 if k in (44,63) else 1
        before=swings[start]
        arc=projected(W)-before['angle']
        dy=before['tip'][1]-tip[1]
        palms=np.linalg.norm(hands-before['hands'],axis=1)
        print(f'PARRY F{k:02} F{start:02}-{end:02} lift {dy:.1f} px, angle {arc:+.1f}, '
              f'palms {palms[0]:.1f} / {palms[1]:.1f} px')
        test('flick angle',-arc*sign,-15.)
        test('flick up',-dy*sign,-50.)
        speeds=sign*np.diff([swings[i]['angle'] for i in range(start,end+1)])
        test('commit',-speeds.min(),-1.)
        test('snap',-max(speeds),-8.)
        test('moving hands',-np.linalg.norm(grip-before['grip']),-4.)
        test('both hands move',-min(palms),-4.)
    if f-1 in HITS:
        test('carry through',-abs(swings[f-1]['angle']-projected(W)),-1.)
    if f-1 in (*HITS[:-1],89):
        k=86 if f==90 else f-1
        previous=swings[k-1]['enemy']-swings[k]['enemy']
        after=enemy-swings[f-1]['enemy']
        test('rebound distance',-np.linalg.norm(after),-22.)
        if k==44:
            test('continue down',-unit(after)[1],-.7)
        else:test('same side rebound',-unit(previous)@unit(after),-.39)
    if f==92:
        def path(a,b,d):
            return np.array([swings[t]['enemy'][d] for t in range(a,b+1)])
        # No arrest in the drag. The point makes a single bottom turn,
        # travels behind the hands and comes through in a flat yaw sweep.
        test('downward drag',-np.diff(path(43,47,1)).min(),0.)
        test('draw back',-np.diff(path(44,50,0)).min(),0.)
        test('sweep in',np.diff(path(51,54,0)).max(),0.)
        # From above the hand remains level while the tip traces an ellipse.
        test('sweep level',np.ptp([swings[i]['fist'][1] for i in range(51,55)]),32.)
        test('sweep arc',path(52,52,1)[0]-min(path(51,51,1)[0],path(53,53,1)[0]),-12.)
        test('sweep yaw',-angle(swings[50]['axis'],swings[54]['axis']),-95.)
        test('turn hips',-angle(swings[52]['hip'][:3,0],swings[54]['hip'][:3,0]),-25.)
        test('recoil back',-np.diff(path(54,57,0)).min(),0.)
        test('circle up',np.diff(path(54,60,1)).max(),0.)
        test('circle down',-np.diff(path(60,63,1)).min(),0.)
        test('draw to hip',-np.linalg.norm(swings[63]['fist']-swings[69]['fist']),-42.)
        test('thrust',path(72,72,0)[0]-path(69,69,0)[0],-35.)
        test('thrust level',np.ptp(path(68,72,1)),30.)
        test('thrust tip stall',np.diff(path(68,72,0)).max(),-4.)
        test('thrust hand stall',np.diff([swings[j]['fist'][0] for j in range(68,73)]).max(),-2.)
        test('high cut',swings[80]['fist'][1]-swings[86]['fist'][1],-88.)
        test('bind',swings[89]['angle']-swings[86]['angle'],-10.)
        test('push off',swings[89]['angle']-swings[92]['angle'],-15.)

def exposures(f):
    """Test actual visibility and opacity, including pre-load and idle frames."""
    if f in SWEEP_TRAIL:
        streak=D[f'Night arc {f:02d}']
        test('missing sweep trail',streak.hide_render or streak.hide_viewport,1)
    for ob in sc.objects:
        if ob.type!='MESH' or not (ob.name.startswith(('Gold arc ','Night arc ')) or
                'opacity' in ob.data.attributes):continue
        if ob.hide_render and ob.hide_viewport:continue
        sweep=f in SWEEP_TRAIL and ob.name.startswith('Night arc ')
        fast=f in HITS or f+1 in HITS or sweep
        test('trail on guard',not fast,1)
        if not fast:continue
        hero=ob.name.startswith('Gold arc ')
        label='Gold' if hero else 'Night'
        test('trail frame',ob.name!=f'{label} arc {f:02d}',1)
        if f not in HITS and not sweep:
            key='tip' if hero else 'enemy'
            speed=np.linalg.norm(swings[f][key]-swings[f-1][key])
            test('slow trail',-speed,-84.)
        m=ob.data
        attr=m.attributes.get('opacity')
        test('missing fade',attr is None,1)
        if attr is None:continue
        alpha=np.array([v.value for v in attr.data])
        # The exposure is a square grid with one opacity value per vertex.
        size=math.isqrt(len(alpha))
        grid=alpha.reshape(size,size)
        test('trail opacity',grid.max(),.20)
        test('trail invisible',-grid.max(),-.01)
        test('trail border',max(abs(grid[[0,-1]]).max(),abs(grid[:,[0,-1]]).max()),1e-6)
        nodes=ob.active_material.node_tree.nodes
        output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        shader=output.inputs['Surface'].links[0].from_node
        test('opaque trail',shader.type!='ADD_SHADER',1)
        if shader.type=='ADD_SHADER':
            through,light=[s.links[0].from_node for s in shader.inputs]
            test('transmission',through.type!='BSDF_TRANSPARENT' or light.type!='EMISSION',1)
            tint=through.inputs['Color'].links[0].from_node
            mask=light.inputs['Strength'].links[0].from_node
            test('unlinked fade',mask.type!='ATTRIBUTE' or mask.attribute_name!='opacity' or
                 tint.operation!='SUBTRACT' or tint.inputs[0].default_value!=1. or
                 tint.inputs[1].links[0].from_node!=mask,1)

def opposing(f,W,gap):
    from partner import WEAPON
    def mat(n):
        return np.array(D[n].matrix_world)
    N=mat('Night blade')
    movement(f,W,N)
    exposures(f)
    from partner import GRIPS,SHOULDERS,UPPER,LOWER,FISTS,N_EDGE
    test('attacker sword',max(np.abs(N-mat(n)).max() for n in WEAPON),1e-5)
    test('attacker scale',np.abs(N[:3,:3].T@N[:3,:3]-np.eye(3)).max(),1e-5)
    coat=mat('Coat')
    for i in (0,1):
        u,l=mat('Upper '+str(i)),mat('Lower '+str(i))
        test('attacker elbow',np.linalg.norm(ap(u,Z)-l[:3,3]),.0001)
        test('attacker grip',np.linalg.norm(ap(l,Z)-ap(N,[0,GRIPS[i],0])),.0001)
        test('attacker shoulder',np.linalg.norm(ap(coat,SHOULDERS[i])-u[:3,3]),.0001)
        for m,length in [(u,UPPER),(l,LOWER)]:
            test('attacker arm length',abs(np.linalg.norm(m[:3,2])-length),.0001)
        test('attacker elbow bend',-angle(u[:3,2],l[:3,2]),-19)
        test('attacker elbow compression',angle(u[:3,2],l[:3,2]),159)
    test('visibility',any(D[n].hide_render or not D[n].visible_camera for n in
        (*WEAPON,'Cowl','Hat','Coat','Upper 0','Lower 0','Upper 1','Lower 1',
         'Arm.L','Arm.R','Katana blade','Katana hilt','Katana guard')),1)
    night=mesh('Night blade')
    test('enemy',-gap(night),-.04)
    for sd in AX:
        antenna=RES*S.screen(mesh('Antenna.'+sd))
        space=support(antenna,RES*S.screen(night))
        test('enemy vs antenna '+sd,-space,-2.)
        if f==52:test('F52 tip vs antenna '+sd,-space,-12.)
    test('blade length',abs(np.ptp(bee_rig.co(D['Night blade'])[:,1])-N_EDGE),.001)
    test('trim',abs(np.ptp(bee_rig.co(D['Katana blade'])[:,1])-EDGE),.0001)
    steel=np.vstack([mesh(n) for n in WEAPON])
    for n in ('Cowl','Hat'):
        cowl=(S.screen(mesh(n))@axes).max(0)
        test(n+' vs sword',-(S.screen(steel)@axes-cowl).max(1).min(),0)
    body=['Cowl','Hat','Coat hem','Coat','Knot','Shade collar']
    for i in (0,1):
        body.extend(n+' '+str(i) for n in ('Boot','Gaiter','Thigh','Shin','Upper','Lower','Pauldron'))
        body.extend(f'Ribbon {i}.{j}' for j in range(5))
    extras=[o.name for o in sc.objects if not o.hide_render and o.type=='MESH' and
            o.name.startswith(('Ginkgo ','Spray ','Skid.','Sole ','Hat rim','Hat crown','Cuff ',
                               'Bracer ','Binding ','Braid ','Gaiter ','Ankle '))]
    extents=S.screen(np.vstack([steel]+[mesh(n) for n in (*body,*extras,'Sash tail 0','Sash tail 1',
               'Shoe.L','Shoe.R','Antenna.L','Antenna.R',*wings)]))
    test('crop',max(-extents.min(),extents.max()-1),-.005)
    for i in (0,1):
        sole=mesh('Boot '+str(i))[:,2].min()-FLOOR
        from partner import footwork
        expected=footwork(f)[i][2]
        test('stamp and slide',abs(sole-expected),.002)
        if i==0:test('upright torso',angle(coat[:3,2],Z),15.1)
        if f in HITS and i:
            test('cut extension',-np.linalg.norm(u[:3,3]-ap(l,Z)),-2.30)
        chain=('Coat','Upper '+str(i),'Lower '+str(i),FISTS[i],'Night handle',
               'Night guard','Night guard edge','Night blade')
        pieces=[tree(n) for n in chain]
        for a,b,n in zip(pieces,pieces[1:],chain[1:]):
            test('disconnected '+n,not a.overlap(b),1)
    hero=tree('Katana blade')
    foe=pieces[-1]
    test('blade intersection',bool(hero.overlap(foe)),1)
    edge=(S.screen(mesh('Katana blade'))@axes).min(0)
    for n in (*body,*[n for n in WEAPON if n!='Night blade']):
        test('katana vs '+n,bool(hero.overlap(tree(n))),1)
        separation=(edge-(S.screen(mesh(n))@axes).max(0)).max()
        test('katana silhouette '+n,-separation,0)
    # At a loaded contact, closing a 0.3 mm gap along the common normal must cause overlap.
    if f in LOADED:
        normal=unit(np.cross(W[:3,1],N[:3,1]))
        if normal@FWD<0:normal=-normal
        inset=BVHTree.FromPolygons(night-.0003*normal,[p.vertices[:] for p in D['Night blade'].data.polygons])
        test('missing contact',not hero.overlap(inset),1)
    for n in ('Flash centre','Impact star'):
        test('white core timing',D[n].hide_render != (f not in HITS),1)
    for k in HITS:
        for age in range(4):
            test('spray timing',D['Spray %02d.%d'%(k,age)].hide_render != (f!=k+age),1)
    if f in HITS:
        test('drive',np.linalg.norm(N[:3,3]-prior['fist'])*-1,-.18)
        for obj in (hero,foe):
            test('flash position',obj.find_nearest(Vector(D['Flash centre'].location))[3],.038)
        test('blade angle',abs(projected(W)-RISE[HITS.index(f)]),1.)
    prior['fist']=N[:3,3]
    if f==0:
        test('raised guard',-projected(W),-22.)
        a=(RES*S.screen(mesh('Katana blade'))@axes).max(0)
        b=(RES*S.screen(night)@axes).min(0)
        test('open guard',-(b-a).max(),-5)
    test('tip forward',-W[0,1],0)
    test('low guard',S.screen(mesh('Mouth'))[:,1].max()-S.screen(W[:3,3][None,:])[0,1],-.06)
    blink=D['Eye.pupil.L'].data.shape_keys.key_blocks['blink'].value
    if f not in (108,110,111):test('blink',abs(blink-float(f==109)),.001)

def wrap(f):
    # Also include the moving sky props, blink, cloth and partner. Ignore hidden effects' transforms.
    if f not in (0,LAST):return
    visible={o.name for o in sc.objects if not o.hide_render}
    if f==0:prior['visible']=visible
    test('visibility seam',visible!=prior['visible'],1)
    for n in visible:
        ob=D[n]
        m=mesh(n) if ob.type=='MESH' else np.array(ob.matrix_world)
        if not m.size:continue
        if f==0:prior['wrap'+n]=m
        else:test('wrap',np.max(abs(prior['wrap'+n]-m)),1e-5)

def measure(f):
    global dg
    sc.frame_set(f)
    if '--trail' in sys.argv and f==10:
        D['Gold arc 18'].hide_render=False
        bpy.context.view_layer.update()
    if '--bad' in sys.argv and f==26:
        D['Katana hilt'].location.x+=.31
        D['Night handle'].location.x+=.42
        P['WingUp.L'].location.z+=.21
        P['hand.L'].rotation_quaternion.rotate(Matrix.Rotation(1.4,4,'X'))
        bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    W=np.array(D['Katana hilt'].matrix_world)
    M={p.name:np.array(p.matrix) for p in P}
    A={n:m@np.linalg.inv(rest[n]) for n,m in M.items()}
    for n in wings:
        test('wings',np.max(abs(mesh(n)-ap(A[n],wingMesh[n]))),1e-4)
    test('camera',max(np.max(abs(np.array(sc.camera.location)-CAM)),abs(sc.camera.data.lens-S.LENS)),1e-5)
    test('orientation',np.abs(np.array(sc.camera.matrix_world)[:3,:3]-np.column_stack((RIGHT,UP,-FWD))).max(),1e-5)
    test('sensor',max(abs(sc.camera.data.sensor_width-36),abs(sc.camera.data.shift_x-SHIFT),abs(sc.camera.data.shift_y-LIFT)),1e-5)
    test('skid',abs(M['hips'][0,3]+.025-BEE_X-timing(f)[3]),.0001)
    wrap(f)
    test('boneScale',max(abs(np.linalg.norm(m[:3,:3],axis=0)-1).max() for m in M.values()),1e-4)
    test('root',max(np.linalg.norm(M[n][:3,3]-ap(A['chest'],rest[n][:3,3])) for n in wings+['upperarm.L','upperarm.R']),1e-4)
    test('length',max(np.linalg.norm(p.location) for p in P if p.name!='hips'),.0001)
    test('rigid',max(np.max(abs(W-np.array(D['Katana '+part].matrix_world))) for part in ('blade','guard','honeycomb')),1e-5)
    for sd in AX:
        relative=np.linalg.inv(M['hand.'+sd])@W
        if f==0:prior['palm'+sd]=relative
        test('locked'+sd,np.max(abs(relative-prior['palm'+sd])),1e-5)
    report=[]
    for sd in AX:
        hand=A['hand.'+sd]
        g=ap(hand,S.BAR*mirror(sd))
        grip=ap(np.linalg.inv(W),g)-np.array([0,SPACE*.5*AX[sd],0])
        test('grip'+sd,max(np.linalg.norm(grip),np.linalg.norm(hand[:3,1]+W[:3,1])),1e-4)
        v=mesh('Shoe.'+sd)
        sole=v[:,2].min()-FLOOR
        test('deck'+sd,-sole,.01)
        delta,lift=step(f,sd)
        test('deckHeight'+sd,abs(sole-lift),.001)
        if f==0:prior['shoe'+sd]=v
        test('foot'+sd,np.max(abs(v-prior['shoe'+sd]-[delta,0,lift])),.001)
        sh,el,wr=[M[n+'.'+sd][:3,3] for n in ('upperarm','forearm','hand')]
        U,F,R=[A[n+'.'+sd][:3,:3] for n in ('upperarm','forearm','hand')]
        axis=nrm(wr-sh)
        pole=A['chest'][:3,:3].T@(el-sh-axis*(axis@(el-sh)))
        wrist=angle(R@((bb.WR-bb.EL)*mirror(sd)),wr-el)
        test('in'+sd,-pole[0]*AX[sd],0)
        test('up'+sd,pole[2],0)
        test('elbow'+sd,angle(wr-el,el-sh),60)
        test('wrist'+sd,wrist,30)
        tw=roll(U,F,nrm(wr-el))+roll(F,R,nrm(wr-el))
        test('twist'+sd,abs(tw),60)
        jump=spin_angle=0.
        if f:
            jump=np.linalg.norm(g-prior['g'+sd])
            spin_angle=math.degrees(Matrix(hand[:3,:3]@prior['R'+sd].T).to_quaternion().angle)
            test('jump'+sd,jump,.55)
            test('spin'+sd,spin_angle,50)
        prior['g'+sd]=g
        prior['R'+sd]=hand[:3,:3]
        report+=[sole,jump,spin_angle,wrist,tw,np.linalg.norm(grip)]
    tips=S.screen(np.vstack([mesh('Antenna.'+sd) for sd in AX]))
    test('antennaFrame',max(-tips.min(),tips.max()-1),-.005)
    kat=mesh('Katana blade')
    face=S.screen(np.vstack([mesh(n) for n in ('Head','Hair','Glasses.rims','Glasses.metal')]))
    hull=(face@axes).max(0)
    def gap(v):
        return (S.screen(v)@axes-hull).max(1).min()
    guard=mesh('Katana guard')
    test('blade',-gap(np.vstack((kat,guard[ap(np.linalg.inv(W),guard)[:,1]>0]))),0)
    palm=np.vstack([mesh(n) for n in ('Katana guard','Katana hilt')]+[mesh(n)[np.abs(bee_rig.co(D[n])[:,0])>bb.WR[0]][::4] for n in ('Arm.L','Arm.R')])
    for n in ('Nose','Mouth','Glasses.rims'):
        feature=(S.screen(mesh(n))@axes).max(0)
        test('hand vs '+n,-(S.screen(palm)@axes-feature).max(1).min(),0)
    test('floorBlade',FLOOR-kat[:,2].min(),0)
    opposing(f,W,gap)
    surface(f,W)
    print('%02d'%f,*['%.3f'%i for i in report],flush=True)
# Same rest slices, directions and edge pairs as f18-test-v2/armlook.py.
topology={}
samples=np.arange(.80,1.70,.03)
ang=np.linspace(0,np.pi,24,endpoint=False)
def widths(vertices,bands):
    centers=np.array([vertices[i].mean(0) for i in bands])
    axis=np.gradient(centers,axis=0)
    axis/=np.linalg.norm(axis,axis=1)[:,None]
    a=np.cross(axis,[.31,.52,.79])
    a/=np.linalg.norm(a,axis=1)[:,None]
    dirs=a[:,:,None]*np.cos(ang)+np.cross(axis,a)[:,:,None]*np.sin(ang)
    widths=np.array([np.ptp((vertices[i]-c)@d,axis=0).min() for i,c,d in zip(bands,centers,dirs)])
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(centers,axis=0),axis=1))]
    turn=math.degrees(math.acos(np.clip((axis@axis.T)[abs(arc[:,None]-arc)<=.20].min(),-1,1)))
    return widths,turn

def sections(name):
    obj=D[name]
    m=obj.evaluated_get(dg).data
    if name not in topology:
        v=bee_rig.co(obj)*mirror(name[-1])
        x=v[:,0]
        bands=[np.where(abs(x-a)<.022)[0] for a in samples]
        ref=widths(v,bands)[0]
        def data(collection,prop,n=1):
            values=np.empty(len(collection)*n,np.int32)
            collection.foreach_get(prop,values)
            return values
        edge=data(m.loops,'edge_index')
        faces=np.repeat(np.arange(len(m.polygons)),data(m.polygons,'loop_total'))
        first=data(m.edges,'vertices',2).reshape(-1,2).min(1)
        mask=(np.bincount(edge,minlength=len(first))==2)&(x[first]>.8)&(x[first]<1.70)
        pairs=faces[np.argsort(edge)[np.repeat(mask,np.bincount(edge,minlength=len(mask)))]].reshape(-1,2)
        topology[name]=(x,bands,ref,pairs)
    x,bands,ref,pairs=topology[name]
    norm=np.empty(len(m.polygons)*3,'f')
    m.polygons.foreach_get('normal',norm)
    a,b=norm.reshape(-1,3)[pairs.T]
    crease=math.degrees(math.acos(np.clip((a*b).sum(1).min(),-1,1)))
    v=mesh(name)
    w,turn=widths(v,bands)
    sd=name[-1]
    test('crease'+sd,crease,20)
    test('turn'+sd,turn,50)
    test('thin'+sd,-(w/ref).min(),-.94)
    test('fat'+sd,(w/ref).max(),1.06)
    return x,v

def tree(n):
    obj=D[n].evaluated_get(dg)
    if np.allclose(np.array(obj.matrix_world),np.eye(4)):
        return BVHTree.FromObject(D[n],dg)
    return BVHTree.FromPolygons(mesh(n),[p.vertices[:] for p in obj.data.polygons])

def surface(f,W):
    arms={'L':'Arm.L','R':'Arm.R'}
    trees={n:tree(n) for n in (*arms.values(),'Shoe.L','Shoe.R','Head','Hair','Body',
           'Katana blade','Katana hilt','Katana guard','Sash tail 0','Sash tail 1')}
    def cross(a,b):
        return bool(trees[a].overlap(trees[b]))
    def penetration(vertices,n):
        k=[]
        for v in vertices:
            v=Vector(v)
            point,normal,_,d=trees[n].find_nearest(v)
            if (v-point).dot(normal)<0:
                k.append(d)
        return max(k or [0])
    for n in wings:
        u=tree(n)
        for b in ('Head','Hair',*arms.values()):
            if u.overlap(trees[b]):
                notes[n+' vs '+b].append(f)
    test('armsTouch',cross(*arms.values()),1)
    for sd,arm in arms.items():
        x,v=sections(arm)
        hem=mesh('Haori sleeve trim.'+sd)
        test('sleeve'+sd,max(trees[arm].find_nearest(Vector(p))[3] for p in hem),.08)
        for n in ('Head','Hair','Body'):
            if cross(arm,n):
                test('arm'+sd+n,penetration(v[x>bb.SH[0]+.20][::3],n),.03)
        points=ap(np.linalg.inv(W),v[x>1.755])
        theta=np.arctan2(points[:,0],points[:,2])
        r=np.hypot(points[:,0],points[:,2])-.052
        sectors=[np.min(r[(theta>t)&(theta<=t+math.pi/4)],initial=9) for t in np.arange(-math.pi,math.pi-.01,math.pi/4)]
        test('gap'+sd,sorted(sectors)[4],.012)
        test('press'+sd,-r.min(),.04)
    for n in ('Katana blade','Katana hilt','Katana guard'):
        for b in ['Head','Body','Hair','Shoe.L','Shoe.R']:
            test(n+' vs '+b,cross(n,b),1)
    for n in ('Sash tail 0','Sash tail 1'):
        test('clothFloor',FLOOR-mesh(n)[:,2].min(),0)
        for b in [*arms.values(),'Head','Shoe.L','Shoe.R','Katana blade','Katana hilt']:
            test('cloth vs '+b,cross(n,b),1)


if '--static' in sys.argv:
    sc.frame_set(0)
    for n in ('Katana blade','Katana hilt','Katana guard','Katana honeycomb'):
        D[n].animation_data_clear()
for f in range(LAST+1):
    measure(f)
    if '--static' in sys.argv and f==20:
        assert 'flick up' in bad and 'flick angle' in bad
        break
    if '--trail' in sys.argv and f==10:
        assert bad['trail on guard']==[10]
        break
    if '--bad' in sys.argv and bad:
        break
for tag,v in metrics.items():
    peak,frame=max(v)
    if tag.endswith(' ratio'):
        print(tag,'minimum %.6f at %02d'%(-peak,frame),bad.get(tag,''))
    else:
        print(tag,'%.6f at %02d'%(peak,frame),bad.get(tag,''))
for n,frames in notes.items():
    print('NOTE',n,frames)
    bad[n]+=frames
if bad:
    raise RuntimeError('FAIL '+str(dict(bad)))
print('PASS checked all 120 frames plus seam')
