"""blender -b bee-base.blend --python-exit-code 1 -P check.py : reopen checks on the saved file."""
import bpy, os, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import bee_rig
ro = bpy.data.objects['BeeRig']; M = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == ro]
I = np.eye(4); bad = [b.name for b in ro.pose.bones if np.abs(np.array(b.matrix_basis) - I).max() > 1e-5]; assert not bad, bad
bee = set(bpy.data.collections['Bee'].objects); assert bee == {ro, *M} and len(M) == 30 and not bpy.context.scene.collection.objects, 'collections'
ext = [i.filepath for i in bpy.data.images if i.source == 'FILE'] + [l.filepath for l in bpy.data.libraries]; assert not ext, ext
print('OK Bee collection holds the rig and every mesh; rest T-pose, %d bones, %d skinned meshes, %d verts, no external files' % (len(ro.data.bones), len(M), sum(len(o.data.vertices) for o in M)))
for o in M:
    for v in o.data.vertices:
        s = sum(g.weight for g in v.groups); assert abs(s - 1) < .02, (o.name, v.index, s)
    if o.data.shape_keys: assert o.data.shape_keys.key_blocks['blink'].value == 0, o.name
print('OK weights sum to 1 on every vertex, blink off')
def ev():
    dg = bpy.context.evaluated_depsgraph_get(); R = {}
    for o in M:
        me = o.evaluated_get(dg).to_mesh(); a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); R[o.name] = (a.reshape(-1, 3), e.reshape(-1, 2), [tuple(p.vertices) for p in me.polygons] if o.name in ('Head', 'Body') else None)
    return R
def L(r): return np.linalg.norm(r[0][r[1][:, 0]] - r[0][r[1][:, 1]], axis=1)
rest = ev()
def reset():
    for b in ro.pose.bones: b.matrix_basis.identity()
    bpy.context.view_layer.update()
for name in ('wave', 'test'):
    reset(); bee_rig.pose(name); P = ev(); worst = []
    for n in P:
        q = L(P[n]) / np.maximum(L(rest[n]), 1e-6); m = L(rest[n]) > .004; worst.append((float(q[m].max()), n)) if m.any() else None
    print(name, 'largest edge stretch', [(round(a, 2), n) for a, n in sorted(worst, reverse=True)[:3]])
    for tgt in ('Head', 'Body'):
        T = BVHTree.FromPolygons([tuple(v) for v in P[tgt][0]], P[tgt][2])
        for s in 'LR':
            V, R0 = P['Arm.' + s][0], np.abs(rest['Arm.' + s][0][:, 0]); d = 0.
            for v in V[(R0 > 1.05)][::7]:       # forearm and hand only; the shoulder sits inside the body by design
                c, nn, _, _ = T.find_nearest(Vector(v)); d = max(d, -(Vector(v) - c).dot(nn))
            print('  %s Arm.%s deepest forearm/hand overlap with %s: %.3f' % (name, s, tgt, d))
