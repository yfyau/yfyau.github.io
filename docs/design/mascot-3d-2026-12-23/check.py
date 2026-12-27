"""Validate evaluated glove meshes, independent key locations and pose closure."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
scene=bpy.context.scene
objects=bpy.data.objects
deck=objects['03 • Notebook']
arms=[objects['07 • Wrist '+str(s)] for s in (-1,1)]
scene.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()

def coords(obj):
    data=obj.data.vertices
    pts=np.empty(len(data)*3,dtype=np.float32)
    data.foreach_get('co',pts)
    return pts.reshape((-1,3))

def positions(glove):
    obj=glove.evaluated_get(dg)
    mx=np.array(deck.matrix_world.inverted() @ obj.matrix_world)
    return coords(obj) @ mx[:3,:3].T+mx[:3,3]

def named(n):
    return [o for o in scene.objects if o.type in ('CURVE','MESH') and o.name.split('.')[0]==n]

def intersects(a,b):
    def tree(o):
        o=o.evaluated_get(dg)
        me=o.to_mesh()
        vertices=[o.matrix_world @ v.co for v in me.vertices]
        bv=BVHTree.FromPolygons(vertices,[p.vertices[:] for p in me.polygons])
        o.to_mesh_clear()
        return bv
    return len(tree(a).overlap(tree(b)))

for a,b in [('Jacket','Leg'),('Turned hem','Leg'),('Jacket','Maple top'),
            ('Rolled cuff','Maple top'),('Opal','Honey'),('Rolled cuff','Chassis')]:
    for obj in named(a):
        for other in named(b):
            n=intersects(obj,other)
            print(obj.name,other.name,'intersections',n)
            assert n==0,(obj.name,other.name,n)

assert objects['Trackpad'].location.y>objects['Space bar'].location.y==max(k.location.y for k in named('Key'))
assert objects['Space bar'].location.y>min(k.location.y for k in named('Key'))>objects['Hinge'].location.y
assert len(named('Opal'))==4
for a,b in zip(sorted(named('Opal'),key=lambda o:o.name)[:2],sorted(named('Opal'),key=lambda o:o.name)[2:]):
    assert np.allclose(coords(a)*[-1,1,1],coords(b))
for o in named('Opal'):
    assert any(intersects(o,s) for s in named('Wing socket'))
for name in ('Steel leg','Splayed leg','Support'):
    xyz=np.array([o.location[:] for o in named(name)])
    for p in xyz: assert np.min(np.linalg.norm(xyz-p*[-1,1,1],axis=1))<.001

def snapshot(f):
    scene.frame_set(f)
    values=[a for o in scene.objects for row in o.matrix_world for a in row]
    values.extend(k.value for keys in bpy.data.shape_keys for k in keys.key_blocks)
    return np.array(values)
assert np.allclose(snapshot(61),snapshot(1),rtol=0,atol=1e-5)
parts=[]
for arm in arms:
    glove=next(o for o in arm.children if o.name.startswith('Glove'))
    P=positions(glove)
    patches=[]
    for x,y in [(125,13),(100,-8),(75,-8),(50,-8),(33,34)]:
        cap=next(o for o in named('Key')+named('Space bar')
                 if abs(abs(o.location.x)-x)<o.dimensions.x/2 and abs(o.location.y-y)<.01)
        assert abs(cap.location.z+cap.dimensions.z/2-22)<.001
        hits=(abs(abs(P[:,0])-x)<9)&(abs(P[:,1]-y)<8)&(abs(P[:,2]-22)<.001)
        print(glove.name,x,y,'touch vertices',hits.sum())
        assert hits.any()
        patches.append(hits)
    parts.append((glove,patches))
for f in range(1,61):
    scene.frame_set(f)
    for i,(glove,patches) in enumerate(parts):
        P=positions(glove)
        gap=P[:,2].min()-22
        assert gap>=-.001,(f,i,gap)
        tips=[P[p,2].min()-22 for p in patches]
        phase=(f-1)%30+1
        up=(1<phase<7 or 15<phase<23) if i==0 else (7<phase<15 or 23<phase<31)
        assert all((v>.01)==up for v in tips),(f,i,tips)
        if f in (1,4,11,19,27): print(f,glove.name,[round(float(v),2) for v in tips])
print('PASS: evaluated contact and clearance across 60 frames, geometry checks and endpoint 61=1')
