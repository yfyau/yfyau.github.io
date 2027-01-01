"""Blender -b <scene> -t 2 --python-exit-code 1 -P hair/apply.py
Run before the scene's animation driver. Changes only the in-memory Hair mesh.
"""
from pathlib import Path
import bpy
import numpy as np

def apply_hair():
    target=bpy.data.objects['Hair']
    rig=bpy.data.objects['BeeRig']
    assert target.parent==rig and target.modifiers[0].object==rig
    assert list(target.vertex_groups.keys())==['head']
    source=Path(__file__).resolve().parents[1]/'coding/v9/typing.blend'
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        assert 'Hair' in src.objects
        dst.objects=['Hair']
    donor=dst.objects[0]
    assert donor.matrix_basis==target.matrix_basis
    assert len(donor.data.vertices)==len(target.data.vertices)==145441
    assert list(donor.vertex_groups.keys())==['head']
    assert all(len(v.groups)==1 and v.groups[0].group==0 and v.groups[0].weight==1 for v in donor.data.vertices)
    target.data=donor.data
    bpy.context.view_layer.update()
    print('v9 hair',target.active_material.name,flush=True)

def verify_hair():
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    h=bpy.data.objects['Hair']
    rig=h.parent.evaluated_get(dg)
    bone=rig.pose.bones['head']
    transform=rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted()
    ev=h.evaluated_get(dg)
    def positions(mesh,m):
        xyz=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',xyz.ravel())
        return xyz@np.array(m)[:3,:3].T+np.array(m)[:3,3]
    drift=np.abs(positions(ev.data,ev.matrix_world)-positions(h.data,transform)).max()
    print('head space check',bpy.context.scene.frame_current,drift,flush=True)
    assert drift<1e-5

if __name__=='__main__':
    apply_hair()
