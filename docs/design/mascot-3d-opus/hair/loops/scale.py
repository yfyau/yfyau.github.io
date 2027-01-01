"""Retain the original render pin. Check against the deformed Head itself under preserve-volume skinning."""
import bpy,numpy as np
from pathlib import Path
def verify_evaluated_head():
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    def coords(o):
        a=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',a.ravel())
        return a.astype(float)
    def pair(name):
        o=bpy.data.objects[name]
        assert o.parent==bpy.data.objects['BeeRig'] and list(o.vertex_groups.keys())==['head']
        assert o.modifiers[0].object==o.parent and o.modifiers[0].use_deform_preserve_volume
        ev=o.evaluated_get(dg)
        m=np.array(ev.matrix_world)
        return coords(o),coords(ev)@m[:3,:3].T+m[:3,3]
    a,b=pair('Head')
    x,y=pair('Hair')
    p,q=a.mean(0),b.mean(0)
    r=np.linalg.lstsq(a-p,b-q,rcond=None)[0]
    print('head scales',np.linalg.svd(r,compute_uv=False),flush=True)
    assert np.linalg.det(r)>0
    residuals=[np.abs((src-p)@r+q-dst).max() for src,dst in [(a,b),(x,y)]]
    print('evaluated Head and Hair affine errors',bpy.context.scene.frame_current,*residuals,flush=True)
    assert max(residuals)<1e-5
__file__=str(Path(__file__).with_name('boss.py'))
exec(Path(__file__).read_text().replace("hair_module['verify_hair']()","verify_evaluated_head()"))

