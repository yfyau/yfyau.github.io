"""Armature, hand-computed weights and test poses for the Jason Bee base character."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def co(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)

def rig(B, parts):
    P = {o.name: o for o in parts}
    ad = bpy.data.armatures.new('BeeRig'); ro = bpy.data.objects.new('BeeRig', ad); bpy.context.scene.collection.objects.link(ro)
    ad.display_type = 'STICK'; ro.show_in_front = True
    bpy.context.view_layer.objects.active = ro; bpy.ops.object.mode_set(mode='EDIT'); E = ad.edit_bones
    def bone(n, h, t, parent=None, connect=False, deform=True, z=(0, 0, 1)):
        b = E.new(n); b.head = h; b.tail = t; b.use_deform = deform
        if parent: b.parent = E[parent]; b.use_connect = connect
        b.align_roll(Vector(z)); return b
    neck = B.zside(452); by = B.BY
    bone('root', (0, 0, -.085), (0, .6, -.085), deform=False)
    bone('hips', (0, by, 1.0), (0, by, 1.35), 'root', z=(0, -1, 0)); bone('chest', (0, by, 1.35), (0, by, neck), 'hips', True, z=(0, -1, 0))
    bone('head', (0, by, neck), (0, by, 4.75), 'chest', z=(0, -1, 0)); bone('stinger', (0, .7, 1.06), (0, 1.14, .96), 'hips')
    J = {n: [B.A(*j) for j in v[0]] for n, v in B.FING.items()}
    for s, sd in ((1, 'L'), (-1, 'R')):
        m = lambda p: tuple(np.asarray(p, float) * [s, 1, 1])
        a0, a1 = B.ANT[sd]; mid = (a0 + a1) / 2 + np.array([-.14 * s, 0, .16])
        bone(f'antenna1.{sd}', a0, mid, 'head'); bone(f'antenna2.{sd}', mid, a1, f'antenna1.{sd}', True)
        bone(f'upperarm.{sd}', m(B.SH), m(B.EL), 'chest'); bone(f'forearm.{sd}', m(B.EL), m(B.WR), f'upperarm.{sd}', True)
        bone(f'hand.{sd}', m(B.WR), m(J['middle'][1]), f'forearm.{sd}', True)
        for n, j in J.items():
            for i in (1, 2): bone(f'{n}{i}.{sd}', m(j[i]) if i > 1 or n != 'thumb' else m(j[1]), m(j[i + 1]), f'hand.{sd}' if i == 1 else f'{n}1.{sd}', i == 2)
        bone(f'thigh.{sd}', (s * B.LX, 0, .86), (s * B.LX, 0, .56), 'hips', z=(0, -1, 0)); bone(f'shin.{sd}', (s * B.LX, 0, .56), (s * B.LX, 0, .26), f'thigh.{sd}', True, z=(0, -1, 0))
        f = B.SHOE + np.array([math.sin(B.TOE) * .5, -math.cos(B.TOE) * .5, .10]); bone(f'foot.{sd}', (s * B.LX, 0, .26), m(f), f'shin.{sd}', True)
        for w in ('WingUp', 'WingLo'): r, t = B.WINGS[f'{w}.{sd}']; bone(f'{w}.{sd}', r, t, 'chest')
    bpy.ops.object.mode_set(mode='OBJECT')

    def skin(o, W):
        """W: bone -> per-vertex weights (n,)"""
        n = len(o.data.vertices); tot = sum(np.broadcast_to(w, (n,)) for w in W.values()); tot = np.maximum(tot, 1e-9)
        for b, w in W.items():
            w = np.round(np.broadcast_to(w, (n,)) / tot, 3); g = o.vertex_groups.new(name=b)
            for v in np.unique(w[w > .001]): g.add(np.where(w == v)[0].tolist(), float(v), 'REPLACE')
        o.parent = ro; md = o.modifiers.new('BeeRig', 'ARMATURE'); md.object = ro; md.use_deform_preserve_volume = True
        # deform first, then the smoothing pass that belongs to the arms
        while o.modifiers.find('BeeRig') > 0: 
            with bpy.context.temp_override(object=o): bpy.ops.object.modifier_move_up(modifier='BeeRig')
    for n, o in P.items():
        if n.split('.')[0] in ('Head', 'Hair', 'Eye', 'Brow', 'Mouth', 'Nose', 'Glasses'): skin(o, {'head': 1.0})
        elif n == 'Collar': skin(o, {'chest': 1.0})
        elif n == 'Stinger': skin(o, {'stinger': 1.0})
        elif n == 'Body': t = ss(co(o)[:, 2], .95, 1.75); skin(o, {'hips': 1 - t, 'chest': t})
        elif n.startswith('Wing'): skin(o, {n: 1.0})
        elif n.startswith('Antenna'):
            sd = n[-1]; a0, a1 = B.ANT[sd]; d = (a1 - a0) / np.linalg.norm(a1 - a0); t = ss((co(o) - a0) @ d / np.linalg.norm(a1 - a0), .30, .62); skin(o, {f'antenna1.{sd}': 1 - t, f'antenna2.{sd}': t})
        elif n.startswith('Leg'):
            sd = n[-1]; z = co(o)[:, 2]; a, b = ss(z, .40, .72), ss(z, .20, .32); skin(o, {f'thigh.{sd}': a, f'shin.{sd}': (1 - a) * b, f'foot.{sd}': (1 - a) * (1 - b)})
        elif n.startswith('Shoe'): skin(o, {f'foot.{n[-1]}': 1.0})
        elif n.startswith('Arm'):
            sd = n[-1]; V = co(o) * [1 if sd == 'L' else -1, 1, 1]; x = V[:, 0]; W = {}
            el, wr = ss(x, B.EL[0] - .20, B.EL[0] + .20), ss(x, B.WR[0] - .13, B.WR[0] + .10)
            W[f'upperarm.{sd}'] = 1 - el; W[f'forearm.{sd}'] = el * (1 - wr); hand = el * wr; left = np.ones(len(V))
            # digit ownership from the distance to each finger's bone chain
            names = list(J); D = np.stack([np.min([B.rcone(V, j[i], j[i + 1], .01, .01) for i in (1, 2)], axis=0) for j in J.values()], 1)
            own = np.exp(-(D - D.min(1, keepdims=True)) / .008); own /= own.sum(1, keepdims=True)
            for k, nme in enumerate(names):
                j = J[nme]; r = .045 if nme != 'thumb' else .055
                a = (V - j[1]) @ B.nrm(j[2] - j[1]); b = (V - j[2]) @ B.nrm(j[3] - j[2]); s1, s2 = ss(a, -.01, .085), ss(b, -r, r)
                if nme == 'thumb': s1 = ss(a, -.05, .09)
                w = own[:, k] * s1; W[f'{nme}1.{sd}'] = hand * w * (1 - s2); W[f'{nme}2.{sd}'] = hand * w * s2; left = left - w
            W[f'hand.{sd}'] = hand * np.clip(left, 0, 1); skin(o, W)
    for b in ro.pose.bones: b.rotation_mode = 'QUATERNION'

def turn(name, axis, deg):
    """rotate a pose bone about a WORLD axis through its own head, keeping parents' pose"""
    ro = bpy.data.objects['BeeRig']; b = ro.pose.bones[name]; bpy.context.view_layer.update(); M = b.matrix.copy(); h = M.to_translation()
    b.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()
def local(name, x=0, y=0, z=0):
    """rotate in the bone's own frame: y = twist, x/z = bend"""
    b = bpy.data.objects['BeeRig'].pose.bones[name]; e = lambda a, d: Quaternion(a, math.radians(d))
    b.rotation_quaternion = b.rotation_quaternion @ e((0, 0, 1), z) @ e((1, 0, 0), x) @ e((0, 1, 0), y); bpy.context.view_layer.update()

def pose(name):
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    if name == 'wave':
        # his left arm (viewer's right): elbow out, forearm up, palm to the viewer
        turn('upperarm.L', Y, -4); turn('upperarm.L', Z, -22); turn('forearm.L', Y, -40); turn('hand.L', Y, -12)
        local('forearm.L', y=-45); local('hand.L', y=-45)
        # his right arm relaxed at the side
        turn('upperarm.R', Y, -40); turn('forearm.R', Y, -4); turn('forearm.R', X, -14)
        for f, a in (('index', 14), ('middle', 18), ('ring', 22), ('pinky', 26)): local(f + '1.R', x=-a); local(f + '2.R', x=-a)
        turn('head', Y, -3); turn('head', Z, 5); turn('chest', Y, -2)
        turn('antenna2.L', Y, 8); turn('antenna2.R', Y, 5)
        for w, a in (('WingUp', 10), ('WingLo', 6)): turn(w + '.L', Y, -a); turn(w + '.R', Y, a)
    elif name == 'test':     # exaggerated limits, for checking the skinning
        turn('upperarm.L', Y, 45); turn('forearm.L', Z, -80); turn('upperarm.R', Z, 50); turn('forearm.R', Y, 60)
        for f in ('index', 'middle', 'ring', 'pinky'):
            for i in '12': local(f + i + '.L', x=-50); local(f + i + '.R', x=-25)
        turn('thigh.L', X, -50); turn('shin.L', X, 60)
