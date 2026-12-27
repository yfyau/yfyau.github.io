"""Screen-space audit over the entire loop, including the last interval.
The hulls enclose every face and cap. A positive support gap is a conservative
lower bound on silhouette distance, even for the curved blade profiles.
"""
import bpy,math
import numpy as np
from mathutils import Quaternion
from seven import HITS

HERO=('Katana blade','Katana hilt','Katana guard','Katana honeycomb')
OTHER=('Night blade','Night handle','Night wrap','Night guard','Night guard edge','Night collar','Night pommel')
LOADED=(*HITS,58,59)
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
                expected=list(range(81))
                if names==OTHER:expected=sorted(expected+[10.5,55.5])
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

def tip_clearance(v,w,a,b,m):
    """Positive distance means the bee point stops below the opposing spine.
    The six-vertex Night sections run guard to tip, index 3 is the far edge.
    Test the actual projected meshes independent of sparks and occlusion.
    """
    edges={tuple(sorted(e.vertices)) for e in bpy.data.objects[OTHER[0]].data.edges}
    assert len(w)%6==0 and all((i,i+6) in edges for i in range(3,len(w)-6,6))
    failures=[]
    held=[]
    for k in LOADED:
        samples=[]
        for j in range(-32,33):
            i=k*8+j//8
            u=(j%8)/8
            def project(x,t):
                return image(evaluate(x,m,t[i]*(1-u)+t[i+1]*u))
            hero,night=project(v,a),project(w,b)
            tip=hero[hero[:,1].argmin()]
            spine=night[3::6][::-1]
            assert (np.diff(spine[:,0])>0).all() and spine[0,0]<=tip[0]<=spine[-1,0],(k,j)
            samples.append(tip[1]-np.interp(tip[0],*spine.T))
            # During the sustained bind the point must keep touching the
            # opposing steel, including between the three displayed contacts.
            if 57<=k+j/64<=59:
                edge=night[::6][::-1]
                assert (np.diff(edge[:,0])>0).all() and edge[0,0]<=tip[0]<=edge[-1,0]
                held.append(np.interp(tip[0],*edge.T)-tip[1])
        print(f'F{k:02} bee point below spine {samples[32]:.3f} px, window min {min(samples):.3f} px')
        if min(samples)<0:failures.append(k)
    if failures:
        raise RuntimeError(f'Bee point protrudes above blade in contact windows {failures}')
    if min(held)<0:raise RuntimeError('Open gap during the F57-59 bind')
    print('F57-59 point inside near edge by at least %.3f px at 1/64 frame increments'%min(held))


def bound_contact(x,y,t,h,bounds,depth=0):
    """Enclose the entire bee blade below the opposing spine, even between
    test samples. Each projected spine edge stays in the convex hull of the
    two endpoint trajectories. Positive y goes down in image coordinates.
    """
    blade=image(x)
    spine=image(y[:,3::6]).reshape(4,-1,2)
    right=blade[:,0].max()
    # Ignore only segments lying entirely to the right of the bee blade.
    left=spine[:,:,0].min(axis=0)
    low=spine[:,:,1].max(axis=0)
    overlaps=np.minimum(left[1:],left[:-1])<=right
    if left[0]>right and spine[:,-1,0].max()<right:
        margin=blade[:,1].min()-np.maximum(low[1:],low[:-1])[overlaps].max()
        if margin>3.:
            bounds.append((margin,t))
            return
    if depth>=9:raise RuntimeError(f'Bee blade may cross spine near F{t:.4f}')
    for i,(l,r) in enumerate(zip(split(x),split(y))):
        bound_contact(l,r,t+h*i/2,h/2,bounds,depth+1)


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

def audit(sc):
    # A contact owns its centred 50 ms frame. The heavy bind spans F57..59.
    # Use Blender's actual F-curves. v3's Bezier curves use sampled diagnostics.
    sc.frame_set(0)
    m=projection(sc)
    v,w=cloud(HERO),cloud(OTHER)
    frames=np.linspace(0,80,641)
    a,b=[transform(names,frames,False) for names in (HERO,OTHER)]
    # Cross-check our interpolation against the actual evaluated saved scene
    # at both overhead keys, the closest release, old trouble spots and seam.
    for t in (10.5,12.5,15.25,16.75,32.5,45.75,55.5,60.5,79.875):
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
        if 56.5<t<59.5 or min(abs(t-k) for k in HITS)<.5:continue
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
        print('Failed samples',len(failed),'of 641 including the seam',flush=True)
        raise RuntimeError('Sword overlap or insufficient projected spacing')
    for names in (HERO,OTHER):transform(names,range(81),True)
    n=len(bpy.data.objects[HERO[0]].data.vertices)
    p=len(bpy.data.objects[OTHER[0]].data.vertices)
    tip_clearance(v[:n],w[:p],a,b,m)
    loaded_check(v[:n],w[:p],a,b)
    # A positive gap between the two projected control hulls separates all
    # points on both moving meshes for the entire time interval.
    bounds=[]
    hilt_bounds=[]
    contact_bounds=[]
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
    for f in range(160):
        i=f*4
        x=controls(v,m,a[i],a[i+4])
        y=controls(w,m,b[i],b[i+4])
        framing(x)
        framing(y)
        if (f+1)//2 not in LOADED:
            certify(x,y,f/2,.5,bounds)
        else:
            bound_contact(x[:,:n],y[:,:p],f/2,.5,contact_bounds)
            # Even in the contact windows neither blade may touch the opposite hilt.
            certify(x[:,n:],y,f/2,.5,hilt_bounds)
            certify(x,y[:,p:],f/2,.5,hilt_bounds)
    print('Swept bee blade below spine >= %.3f px from F%.4f'%min(contact_bounds))
    print('Contact window hilt clearance >= %.3f px'%min(hilt_bounds)[0])
    print('Swept frame margin %.3f px'%min(margin))
    print('Conservative swept gap %.3f px from F%.4f'%min(bounds),'over',len(bounds),'intervals',flush=True)
