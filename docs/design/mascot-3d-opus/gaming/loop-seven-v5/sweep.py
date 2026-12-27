"""Screen-space audit over the entire loop, including the last interval.
The hulls enclose every face and cap. A positive support gap is a conservative
lower bound on silhouette distance, even for the curved blade profiles.
"""
import bpy,math
import numpy as np
from mathutils import Quaternion
from seven import HITS,LOADED,LAST,FLOOR

HERO=('Katana blade','Katana hilt','Katana guard','Katana honeycomb')
OTHER=('Night blade','Night handle','Night wrap','Night guard','Night guard edge','Night collar','Night pommel')
MIN_GAP=5.
phi=np.arange(128)*math.pi/64
NORMALS=np.array([np.cos(phi),np.sin(phi)])

def projection(sc):
    cam=sc.camera
    assert cam.data.type=='PERSP' and not cam.animation_data and not cam.data.animation_data
    assert not cam.constraints and not cam.parent and not sc.render.use_border
    assert sc.render.resolution_percentage==100
    w,h=sc.render.resolution_x,sc.render.resolution_y
    mat=cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=w,y=h,
        scale_x=sc.render.pixel_aspect_x,scale_y=sc.render.pixel_aspect_y)@cam.matrix_world.inverted()
    m=np.array(mat)
    return np.array([(m[3]+m[0])*w/2,(m[3]-m[1])*h/2,m[3]])

def image(points):
    assert points[...,2].min()>0
    return (points[...,:2]/points[...,2:]).reshape(-1,2)

def support(p,q,coarse=False):
    # Try broad directions first. Near contact refine the best direction.
    def gap(d):
        return (q@d).min(0)-(p@d).max(0)
    r=gap(NORMALS[:,::8])
    if coarse and r.max()>12:return r.max()
    centre=r.argmax()*8
    return gap(NORMALS[:,np.arange(centre-8,centre+9)%128]).max()

def cloud(names):
    dg=bpy.context.evaluated_depsgraph_get()
    points=[]
    for name in names:
        ob=bpy.data.objects[name]
        assert not ob.hide_render and ob.visible_camera and not ob.parent
        assert not ob.constraints and not ob.data.shape_keys
        assert not ob.data.animation_data and not ob.hide_viewport
        assert not ob.modifiers or (name=='Katana guard' and [x.type for x in ob.modifiers]==['BEVEL'])
        vert=ob.evaluated_get(dg).data.vertices
        co=np.empty(len(vert)*3,dtype='f')
        vert.foreach_get('co',co)
        points.append(co.reshape(-1,3))
    v=np.vstack(points)
    return np.c_[v,np.ones(len(v))]

def transform(names,frame,linear):
    # Each weapon's parts share the exact same animation.
    ref=None
    for name in names:
        ob=bpy.data.objects[name]
        ad=ob.animation_data
        assert not ad.drivers and not ad.nla_tracks and len(ad.action.layers)==1
        assert not getattr(ad.action.layers[0],'mute',False)
        assert len(ad.action.layers[0].strips)==1
        curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        assert len(curves)==7 and ob.rotation_mode=='QUATERNION'
        assert np.allclose(ob.delta_scale,(1,1,1)) and np.allclose(ob.delta_rotation_quaternion,(1,0,0,0))
        assert np.allclose(ob.scale,(1,1,1)) and np.allclose(ob.delta_location,(0,0,0))
        keys=np.zeros((len(frame),7))
        for c in curves:
            off={'location':0,'rotation_quaternion':3}[c.data_path]
            assert not c.modifiers and not c.mute
            if linear:
                expected=list(range(LAST+1))
                if names==OTHER:
                    from partner import MID
                    expected=sorted(expected+list(MID))
                assert len(c.keyframe_points)==len(expected) and all(
                    pt.interpolation=='LINEAR' and abs(pt.co.x-i)<1e-6
                    for i,pt in zip(expected,c.keyframe_points)),(name,'subframe curve')
            keys[:,off+c.array_index]=[c.evaluate(t) for t in frame]
        if ref is not None:assert np.allclose(keys,ref,atol=1e-6,rtol=0),name
        else:ref=keys
    return ref

def matrix(key):
    q=Quaternion(key[3:])
    m=np.eye(4)
    m[:3,:3]=q.normalized().to_matrix()
    m[:3,3]=key[:3]
    return m

def evaluate(v,m,key):
    return v@(m@matrix(key)).T

def split(c):
    p=(c[1:]+c[:-1])*.5
    r=(p[1:]+p[:-1])*.5
    mid=r.mean(0)
    return np.stack([c[0],p[0],r[0],mid]),np.stack([mid,r[1],p[2],c[3]])

def controls(v,m,a,b):
    # Linear quaternion channels are normalized before rotation. Multiplying
    # clip coordinates by ||q||² makes a cubic. Convert to Bernstein form.
    samples=[]
    for t in (0.,1/3,2/3,1.):
        k=(1-t)*a+t*b
        samples.append(evaluate(v,m,k)*(k[3:]@k[3:]))
    a,u,w,b=samples
    return np.stack([a,(18*u-9*w-5*a+2*b)/6,(18*w-9*u-5*b+2*a)/6,b])

def contact_point(P,second,hero,shifted,hits,verts):
    from mathutils import Vector
    contacts=[]
    for i,j in hits:
        for tri,target in ((P[verts[0][i]],shifted),(second[verts[1][j]],hero)):
            for start,end in zip(tri,np.roll(tri,1,axis=0)):
                ray=Vector(end-start)
                hit=target.ray_cast(Vector(start),ray.normalized(),ray.length)[0]
                if hit is not None:contacts.append(hit[:])
    assert contacts,'contact not localized'
    return np.mean(contacts,axis=0)

def front_blade(sc):
    """In every shared camera pixel the viewer sees the bee's steel first.
    Test the whole intersection, independent of glints, streaks and sparks.
    """
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    m=projection(sc)
    inv=np.linalg.inv(m[:,:3])
    eye=sc.camera.matrix_world.translation
    parts=(HERO[0],OTHER[0])
    shared=[]
    for k in LOADED:
        sc.frame_set(k)
        bvh=[]
        uv=[]
        for n in parts:
            ob=bpy.data.objects[n]
            pts=cloud([n])@np.array(ob.matrix_world).T
            bvh.append(BVHTree.FromPolygons(pts[:,:3],[p.vertices[:] for p in ob.data.polygons]))
            uv.append(image(pts@m.T))
        lo=np.floor(np.maximum(*[x.min(0) for x in uv])).astype(int)
        hi=np.ceil(np.minimum(*[x.max(0) for x in uv])).astype(int)
        grid=np.mgrid[lo[0]:hi[0],lo[1]:hi[1]].reshape(2,-1).T+.5
        count=0
        for d in np.c_[grid,np.ones(len(grid))]@inv.T:
            ray=Vector(d).normalized()
            a=bvh[0].ray_cast(eye,ray)[3]
            if a is None:continue
            b=bvh[1].ray_cast(eye,ray)[3]
            if b is None:continue
            assert a<b,(k,'enemy peeks through',a,b)
            count+=1
        assert count>20,(k,'missing visible X',count)
        shared.append(count)
    sc.frame_set(0)
    print('Bee blade in front at all shared pixels, minimum area',min(shared))

def block_check(sc):
    """Find the actual near-contact on each pair of triangulated blades.
    Also run on v4. Its impacts were intentionally on the tip.
    """
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    m=projection(sc)
    stamps=np.array(LOADED)
    v,w=cloud(HERO[:1]),cloud(OTHER[:1])
    a,b=[transform(parts,stamps,False) for parts in (HERO,OTHER)]
    verts=[np.array([p.vertices[:] for p in bpy.data.objects[n].data.loop_triangles])
           for n in (HERO[0],OTHER[0])]
    failed=[]
    for k,ka,kb in zip(stamps,a,b):
        sc.frame_set(int(k))
        A,B=matrix(ka),matrix(kb)
        P,Q=v@A[:3].T,w@B[:3].T
        normal=np.cross(A[:3,1],B[:3,1])
        normal/=np.linalg.norm(normal)
        if normal@m[2,:3]<0:normal=-normal
        def tree(x,i):return BVHTree.FromPolygons(x,verts[i],all_triangles=True)
        hero,enemy=tree(P,0),tree(Q,1)
        assert not hero.overlap(enemy),(k,'3D blade penetration')
        hits=hero.overlap(tree(Q-.0003*normal,1))
        front=bool(hits)
        if not front:hits=hero.overlap(tree(Q+.0003*normal,1))
        assert hits,(k,'no steel contact')
        # Intersect each edge with the other blade after closing the tiny clearance.
        second=Q+(-1 if front else 1)*.0003*normal
        shifted=tree(second,1)
        p=contact_point(P,second,hero,shifted,hits,verts)
        frac=((p-A[:3,3])@A[:3,1]-v[:,1].min())/np.ptp(v[:,1])
        def xy(x):return image(np.c_[x,np.ones(len(x))]@m.T)
        def tangent(x,T):
            t=xy(np.array([p,p+T[:3,1]]))
            return (t[1]-t[0])/np.linalg.norm(t[1]-t[0])
        deg=math.degrees(math.acos(np.clip(abs(tangent(P,A)@tangent(Q,B)),0,1)))
        delta=0
        if k in HITS:
            flash=bpy.data.objects['Flash centre'].matrix_world.translation
            delta=np.linalg.norm(np.diff(xy(np.array([p,flash[:]])),axis=0))
        print(f'F{k:02} contact {frac:.2%}, crossing {deg:.1f} deg, bee in front {front}, spark delta {delta:.2f} px')
        # The third stop is followed by two measured sliding contacts.
        # The facets approach the free end before the edge is released.
        station=(.71<=frac<=.85 if k==45 else .86<=frac<=.99 if k==46 else .45<=frac<=.7)
        if not (station and front and (k in (45,46) or deg>=26) and delta<.7):
            failed.append(int(k))
    if failed:raise RuntimeError(f'FAIL body of blade, angle, depth order or spark at {failed}')
    front_blade(sc)
    sc.frame_set(0)

def loaded_check(v,w,a,b):
    """The only intervals allowed to overlap in projection still cannot cut
    through each other in 3D. Test the triangulated blades at 1/64-frame steps.
    """
    from mathutils.bvhtree import BVHTree
    faces=[[p.vertices[:] for p in bpy.data.objects[name].data.polygons]
           for name in (HERO[0],OTHER[0])]
    for k in LOADED:
        for j in range(-32,33):
            i=k*8+j//8
            u=(j%8)/8
            def blade(x,t,index):
                m=matrix(t[i]*(1-u)+t[i+1]*u)
                return BVHTree.FromPolygons(x@m[:3].T,faces[index])
            assert not blade(v,a,0).overlap(blade(w,b,1)),('interpenetration',k+j/64)
    print('Loaded windows clear in 3D at 1/64 frame increments')

def projected_crossing(v,w):
    """A negative support test alone could be a false positive on curved steel.
    A pair of crossing projected mesh edges witnesses an actual overlap.
    """
    def edges(points,name):
        ids=np.array([tuple(e.vertices) for e in bpy.data.objects[name].data.edges])
        return points[ids[:,0]],points[ids[:,1]]
    a,b=edges(v,HERO[0])
    c,d=edges(w,OTHER[0])
    def side(x,y,p):
        return (y[...,0]-x[...,0])*(p[...,1]-x[...,1])-(y[...,1]-x[...,1])*(p[...,0]-x[...,0])
    for i in range(0,len(a),64):
        x,y=a[i:i+64,None,:],b[i:i+64,None,:]
        if ((side(x,y,c)*side(x,y,d)<0)&(side(c,d,x)*side(c,d,y)<0)).any():
            return True
    return False

def side_check(v,w,a,b,m):
    """If the opponent's point changes sides of the bee's extended blade
    line between hits, it must travel round the far end, never under the grip.
    The independent swept mesh test covers both curved edges between samples.
    """
    def ends(x):
        return np.vstack([x[np.abs(x[:,1]-s)<1e-5].mean(axis=0)
                          for s in (x[:,1].min(),x[:,1].max())])
    edge=ends(v)
    tip=ends(w)[1:]
    def section(i,u):
        g,t=image(evaluate(edge,m,(1-u)*a[i]+u*a[i+1]))
        p,=image(evaluate(tip,m,(1-u)*b[i]+u*b[i+1]))
        d=t-g
        s=p-g
        return d[0]*s[1]-d[1]*s[0],(s@d)/(d@d)
    beyond=[]
    for i in range(len(a)-1):
        t=(i+.5)/8
        if min(abs(k-t) for k in LOADED)<.5:continue
        start=section(i,0)[0]
        if start*section(i,1)[0]>0:continue
        lo,hi=0.,1.
        for _ in range(13):
            u=(lo+hi)/2
            signed,station=section(i,u)
            if start*signed>0:lo=u
            else:hi=u
        assert station>1,('point crossed guard',t,station)
        beyond.append(round((i+u)/8,3))
    print('Point passed beyond the free end at',beyond)

def audit(sc):
    # A contact owns its centred 50 ms frame. Slide F44..46 and bind F86..89.
    # Use Blender's actual F-curves. v3's Bezier curves use sampled diagnostics.
    sc.frame_set(0)
    m=projection(sc)
    v,w=cloud(HERO),cloud(OTHER)
    frames=np.linspace(0,LAST,LAST*8+1)
    a,b=[transform(names,frames,False) for names in (HERO,OTHER)]
    # Cross-check our interpolation against the actual evaluated saved scene
    # at both overhead keys, the closest release, old trouble spots and seam.
    for t in (17.5,27.25,43.5,47.625,51.5,53.75,56.5,58.75,71.5,85.5,88.25,119.875):
        sc.frame_set(int(t),subframe=t%1)
        for parts,curve in ((HERO,a),(OTHER,b)):
            expected=matrix(curve[round(8*t)])
            for name in parts:
                obj=bpy.data.objects[name]
                assert np.max(abs(np.array(obj.matrix_world)-expected))<2e-5,(t,name)
    sc.frame_set(0)
    minimum=(1e6,0)
    whole=(1e6,0)
    failed=[]
    for i,t in enumerate(frames):
        if 43.5<t<46.5 or 85.5<t<89.5 or min(abs(t-k) for k in HITS)<.5:continue
        d=support(image(evaluate(v,m,a[i])),image(evaluate(w,m,b[i])))
        if d<MIN_GAP:failed.append((t,d))
        minimum=min(minimum,(d,t))
        if t==int(t):whole=min(whole,(d,t))
    print('Sword gap at integer frames %.3f px at F%.0f'%whole,flush=True)
    print('Sword gap at sample points %.3f px at F%.3f'%minimum,flush=True)
    if failed:
        overlap=[int(t) for t,d in failed if t==int(t) and d<=0 and
                 projected_crossing(image(evaluate(v,m,a[int(t*8)])),image(evaluate(w,m,b[int(t*8)])))]
        print('Projected blade edges cross at',overlap)
        print('Failed whole frames',[(int(t),round(float(d),1)) for t,d in failed if t==int(t)])
        print('Failed samples',len(failed),'of',len(frames),'including the seam',flush=True)
        raise RuntimeError('Sword overlap or insufficient projected spacing')
    for names in (HERO,OTHER):transform(names,range(LAST+1),True)
    n=len(bpy.data.objects[HERO[0]].data.vertices)
    p=len(bpy.data.objects[OTHER[0]].data.vertices)

    side_check(v[:n],w[:p],a,b,m)
    loaded_check(v[:n],w[:p],a,b)
    # A positive gap between the two projected control hulls separates all
    # points on both moving meshes for the entire time interval.
    bounds=[]
    hilt_bounds=[]

    def certify(x,y,t,h,target,depth=0):
        gap=support(image(x),image(y),True)
        if gap>=MIN_GAP+.02:
            target.append((gap,t))
        elif depth<8:
            for i,(l,r) in enumerate(zip(split(x),split(y))):certify(l,r,t+h*i/2,h/2,target,depth+1)
        else:
            raise RuntimeError(f'Swept gap {gap:.3f} px near F{t:.4f}')
    margin=[]
    def framing(c,depth=0):
        uv=image(c)
        dim=[sc.render.resolution_x,sc.render.resolution_y]
        d=min(uv.min(),(dim-uv).min())
        if d>=2.02:margin.append(d)
        elif depth<8:
            for halves in split(c):framing(halves,depth+1)
        else:raise RuntimeError(f'Sword swept past frame {d:.3f}')
    for f in range(2*LAST):
        i=f*4
        x=controls(v,m,a[i],a[i+4])
        y=controls(w,m,b[i],b[i+4])
        # The minimum of the cubic control values bounds the entire
        # height above the floor after multiplying by ||q|| squared.
        plane=np.array([[0.,0.,1.,-FLOOR]])
        for verts,keys in ((v[:n],a),(w[:p],b)):
            assert controls(verts,plane,keys[i],keys[i+4]).min()>0,('below deck',f/2)
        framing(x)
        framing(y)
        if (f+1)//2 not in LOADED:
            certify(x,y,f/2,.5,bounds)
        else:

            # Even in the contact windows neither blade may touch the opposite hilt.
            certify(x[:,n:],y,f/2,.5,hilt_bounds)
            certify(x,y[:,p:],f/2,.5,hilt_bounds)

    print('Contact window hilt clearance >= %.3f px'%min(hilt_bounds)[0])
    print('Swept frame margin %.3f px'%min(margin))
    print('Conservative swept gap %.3f px from F%.4f'%min(bounds),'over',len(bounds),'intervals',flush=True)
