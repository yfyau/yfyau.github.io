"""Autumn bridge dressing for the five one-deflect stills. Values are in bee space."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import barista_build as ba
import bee_build as bb
import bee_rig
import blockout_build as B
import solve as S

D = bpy.data
rgb = ba.srgb


class Surface:
    """Build a small procedural material from scalar fields in mesh or screen space."""

    def __init__(self, mat):
        self.tree = mat.node_tree
        self.bsdf = self.tree.nodes.get('Principled BSDF')
        self.tex = self.node('TexCoord').outputs

    def node(self, kind, *inputs):
        node = self.tree.nodes.new('ShaderNode' + kind)
        for slot, value in zip(node.inputs, inputs):
            self.feed(slot, value)
        return node

    def feed(self, slot, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, slot)
        elif value is not None:
            slot.default_value = value

    def math(self, op, *inputs):
        m = self.node('Math', *inputs)
        m.operation = op
        return m.outputs[0]

    def scaled(self, coord, scale):
        v = self.node('VectorMath', coord, scale)
        v.operation = 'MULTIPLY'
        return v.outputs[0]

    def noise(self, coord, scale, detail=3, distortion=0):
        n = self.node('TexNoise', self.scaled(coord, scale))
        for slot, value in [('Scale', 1), ('Detail', detail), ('Distortion', distortion)]:
            n.inputs[slot].default_value = value
        return n.outputs[0]

    def ramp(self, field, stops):
        r = self.node('ValToRGB', field)
        elements = r.color_ramp.elements
        elements.remove(elements[1])
        for i, (pos, col) in enumerate(stops):
            e = elements.new(pos) if i else elements[0]
            e.position = pos
            e.color = rgb(col) if isinstance(col, str) else col
        return r.outputs[0]

    def colour(self, field, stops):
        self.feed(self.bsdf.inputs['Base Color'], self.ramp(field, stops))

    def radiance(self, field, stops):
        self.feed(self.tree.nodes['Emission'].inputs[0], self.ramp(field, stops))

    def bump(self, field, strength, distance):
        bump = self.node('Bump')
        self.feed(bump.inputs['Height'], field)
        bump.inputs['Strength'].default_value = strength
        bump.inputs['Distance'].default_value = distance
        self.feed(self.bsdf.inputs['Normal'], bump.outputs['Normal'])


def timber(name, low, high, vertical=False):
    mat = B.mat(name, high, .48, .34)
    g = Surface(mat)
    # The deck boards get individual offsets so their grain never repeats at the joints.
    origin = g.tex['Object']
    off = g.node('ObjectInfo').outputs['Random']
    coord = g.node('VectorMath', origin, g.math('MULTIPLY', off, 19)).outputs[0]
    def grain(frequency):
        return (frequency, frequency, frequency*.084) if vertical else (frequency*.054, frequency, frequency)
    rings = g.noise(coord, grain(10), 2.5, .16)
    pores = g.noise(coord, grain(50), 1.6, .07)
    tone = g.math('ADD', g.math('MULTIPLY', rings, .72), g.math('MULTIPLY', pores, .28))
    g.colour(tone, [(.27, low), (.72, high)])
    g.bump(pores, .28, .009)
    return mat


def bridge():
    oak = timber('honey oak', '9F5231', 'E6B37D')
    shade = timber('oak heart', '904324', 'DB995D')
    rail = timber('burnished rail', '803C24', 'D88D4E')
    post = timber('end grain', '8A4025', 'D29155', True)
    for ob in list(ba.PROPS.objects):
        if ob.name.startswith('Plank '):
            ob.data.materials[0] = shade if int(ob.name.split()[1]) % 3 == 0 else oak
        elif ob.name.startswith(('Rail','Post cap')):
            ob.data.materials[0] = rail
        elif ob.name.startswith(('Post','End post')):
            ob.data.materials[0] = post
    # Brass ferrules and inset pegs on the existing balustrade.
    bronze = B.mat('antique brass', 'B57B3D', .38, .4, Metallic=.55)
    end = D.objects['End post']
    pole = end.matrix_world @ Matrix.Translation(Vector(np.array(end.bound_box).mean(0)))
    for dz, half, width in [(-.675, .283, .052), (.567, .283, .034), (.685, .285, .015)]:
        collar = ba.rbox('Post collar', (-half,-.263,dz-width), (half,.263,dz+width), .012, bronze)
        bpy.context.view_layer.update()
        collar.matrix_world = pole @ collar.matrix_world
    sphere, faces = bb.cubesphere(6)
    for dz in (.605, -.118):
        peg = B.obj('Post peg', sphere*[.063, .031, .063] + [0, -.251, dz], faces, bronze)
        peg.matrix_world = pole
    g = Surface(D.materials['gb sky'])
    y = g.node('SeparateXYZ', g.tex['Window']).outputs[1]
    # Soft apricot light drifting in from the left.
    v = g.node('VectorMath', g.tex['Window'], (.18,.58,0))
    v.operation = 'DISTANCE'
    paper = g.noise(g.tex['Window'], (5,6,0), 4)
    sky = g.math('ADD', g.math('MULTIPLY', v.outputs['Value'], .63),
                 g.math('MULTIPLY_ADD', y, .54, g.math('MULTIPLY', paper, .17)))
    g.radiance(sky, [(.24,'FFEDD1'),(.56,'FFDCBE'),(.79,'F7C0A8'),(1,'EEAD9C')])
    for i, (high, low) in enumerate([('C4BCC7','F3D0BB'),('9CABC6','E6CDC9'),('758EB3','C1B6BE')]):
        g = Surface(D.materials['gb hill %d' % i])
        y = g.node('SeparateXYZ', g.tex['Window']).outputs[1]
        haze = g.math('MULTIPLY_ADD', g.noise(g.tex['Window'], (6,8,0)), .13, y)
        g.radiance(haze, [(.41-i*.05, low),(.705-i*.05, high)])


def studio():
    sc = bpy.context.scene
    ba.lights()
    # The same three softboxes as Barista, plus low grazing sunlight on the wood and bee.
    lamp = D.lights.new('Late sun', 'AREA')
    lamp.energy, lamp.color, lamp.shape, lamp.size, lamp.size_y = 405, (1,.57,.28), 'RECTANGLE', 3.4, 1.85
    obj = D.objects.new('Late sun', lamp)
    ba.PROPS.objects.link(obj)
    ba.aim(obj, (-4.8, 3.5, 4.8), (0, 0, 1.8))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    dof = sc.camera.data.dof
    dof.use_dof = True
    dof.focus_distance = 10.55
    dof.aperture_fstop = 1.18


def brocade():
    for name in ('indigo', 'indigo sleeve', 'red'):
        cloth = D.materials['Bee gb ' + name]
        g = Surface(cloth)
        body = name != 'red'
        g.bsdf.inputs['Sheen Weight'].default_value = .11
        g.bsdf.inputs['Sheen Tint'].default_value = rgb('849AEF' if body else 'FFA471')
        g.bsdf.inputs['Roughness'].default_value = .63
        low, high = ('090C1C','37446A') if body else ('820D1A','FC4631')
        grain = g.noise(g.tex['Object'], (86,86,86), 2)
        warp = g.noise(g.tex['Object'], (18,18,62), 2, .3)
        g.colour(g.math('ADD', g.math('MULTIPLY', warp, .48),
                        g.math('MULTIPLY', grain, .52)), [(.21, low), (.79, high)])
        g.bump(grain, .40, .007)
    braid = B.mat('gold braid', 'EDA63E', .46, .4, Metallic=.33, Sheen_Weight=.14)
    g = Surface(braid)
    g.bump(g.noise(g.tex['Object'],(113,113,113),1), .22, .005)
    for ob in ba.BEE.objects:
        if ob.name.startswith('Haori') and 'trim' in ob.name:
            ob.data.materials[0] = braid
    # A narrow second line of embroidery follows the open front and lower hem.
    stitch = B.mat('saffron thread','B57035',.56)
    pieces = []
    zz = np.linspace(1.06, 2.07, 42)
    gap = np.interp(zz, [.98,1.25,1.45,1.8,2.13], [.62,.40,.34,.38,.60]) + .073
    for sign in [-1,1]:
        pieces.append(bb.sweep(B.surf(zz, sign*gap, .0555), .006, None, 6))
    angle = np.linspace(gap[0], 2*math.pi-gap[0], 96)
    pieces.append(bb.sweep(B.surf(zz[0], angle, .0555), .006, None, 6))
    B.cloth(B.obj('Haori embroidery', *bb.join(pieces), stitch))
    # Two short raised wraps turn the plain sash button into an overhand knot.
    knot = D.objects['Sash knot']
    c = bee_rig.co(knot).mean(0)
    rings = []
    for dx, tilt in ((-.045, 29),(.049,-19)):
        t = np.linspace(0,2*math.pi,49)
        p = np.stack([t*0, .103*np.cos(t), .124*np.sin(t)], axis=1)
        p = (p @ S.rot(S.Y, tilt).T + [dx,0,0]) @ S.rot(S.Z, math.degrees(B.KNOT)).T
        rings.append(bb.sweep(p + c, .046, None, 10))
    wraps = B.obj('Sash wraps',*bb.join(rings),D.materials['Bee gb red'])
    B.cloth(wraps)
    # Use one transform for the knot so turns do not flatten its crossed loops.
    for o in (wraps, knot):
        ids = list(range(len(o.data.vertices)))
        for bone, weight in [('hips',.46),('chest',.54)]:
            o.vertex_groups[bone].add(ids,weight,'REPLACE')
    bpy.context.view_layer.update()


def ribbon(key):
    # Centreline in horizontal travel, height and drift away from the camera.
    # Each shot gets a different phase of the same two whipping fabric ends.
    paths = {
        'F00': [(1.19, [-.19,-.45,-.68,-.97], .13), (1.41,[.045,-.098,-.13,-.34], .31)],
        'F32': [(1.69, [.14,.26,.42,.36], .17), (1.54,[.28,.58,.73,.81], .18)],
        'F40': [(1.61, [-.08,-.07,.01,-.14], .14), (1.47,[.14,.25,.32,.27], -.15)],
        'F56': [(.83, [-.16,-.18,-.25,-.33], .35), (1.11,[.038,.12,.042,-.094], .67)]}
    knot = D.objects['Sash knot']
    start = np.array(knot.bound_box).mean(0)
    for k in (0,1):
        name = 'Sash tail %d' % k
        if key == 'F18':
            o = D.objects[name]
        else:
            width, heights, drift = paths[key][k]
            controls = [[0,0,-.012+.033*k]] + [[-u*width, u*drift-.095*math.sin(math.pi*u), z]
                for u,z in zip([.28,.56,.83,1.], heights)]
            p = bb.spline(np.array(controls), .04) + start
            t = np.linspace(0,1,len(p))[:,None]
            tangent = bb.nrm(np.gradient(p,axis=0))
            w = bb.nrm(np.cross(tangent,-S.Y))
            back = np.cross(w,tangent)
            roll = .5*np.sin(5.7*t+k*2.1+.1*int(key[1:]))
            axis = np.cos(roll)*w + np.sin(roll)*back
            normal = np.cos(roll)*back - np.sin(roll)*w
            axis *= .061+.076*np.sin(t*1.51)
            # Convex faces and a rounded, turned-under edge.
            profile = [(-1,0),(-.94,.023),(-.53,.035),(.06,.023),(.62,.036),(.96,.02),
                       (1,0),(.93,-.021),(.31,-.035),(-.59,-.026),(-.96,-.020)]
            v = np.stack([p+a*axis+b*normal for a,b in profile],axis=0)
            faces = bb.grid_faces(len(profile),len(p),True)
            cap = np.arange(len(profile))*len(p)
            faces += [tuple(cap), tuple(cap+len(p)-1)]
            o = B.obj(name,v.reshape(-1,3),faces,D.materials['Bee gb red'])
        # A burgundy band and a line of gold thread woven across each end.
        if key == 'F18':
            uv = np.repeat(np.linspace(0,1,15),4)
        else:
            uv = np.tile(t[:,0],len(profile))
        edge = o.data.attributes.new('end hem', 'FLOAT', 'POINT')
        edge.data.foreach_set('value', np.array(uv,dtype=np.float32))
        hem = o.modifiers.new('Rolled edges', 'BEVEL')
        hem.width, hem.segments = .012, 3
    g = Surface(D.materials['Bee gb red'])
    end = g.node('Attribute')
    end.attribute_name = 'end hem'
    band = g.ramp(end.outputs['Fac'], [(0,'FFFFFF'),(.871,'FFFFFF'),(.878,'94111D'),
                         (.921,'B75242'),(.924,'FFFFFF'),(.972,'FFFFFF'),(.98,'B73921')])
    socket = g.bsdf.inputs['Base Color']
    tint = g.node('MixRGB', .56, socket.links[0].from_socket, band)
    tint.blend_type = 'MULTIPLY'
    thread = g.ramp(end.outputs['Fac'],[(0,'000000'),(.89,'000000'),(.894,'FFFFFF'),
                                        (.90,'FFFFFF'),(.904,'000000')])
    g.feed(socket,g.node('MixRGB',thread,tint.outputs[0],rgb('F6B85F')).outputs[0])


def blade(ob, dark=False):
    # Material boundaries follow the original five vertices of each cross section.
    # The long reflection varies with the blade's orientation relative to the key.
    ob.data.materials.clear()
    for side in (0, 1, 2):
        mat = B.mat(('Damascus' if dark else 'Satin steel') + str(side), 'AAB5BD', .23, .48, Metallic=.78)
        g = Surface(mat)
        coord = g.node('SeparateXYZ', g.tex['Generated']).outputs
        along = g.math('MULTIPLY_ADD', coord[2], .175 if not dark else -.064, coord[1])
        streaks = g.noise(g.tex['Object'],(46,2,97),2)
        along = g.math('MULTIPLY_ADD', streaks, .021, along)
        if dark:
            stops = [(.0,'201E2B'),(.61,'322D35'),(.7,'665B57'),(.78,'372F36'),(.93,'281F28'),(1.,'584338')]
            if side == 0:
                stops = [(.0,'5E5364'),(.65,'807478'),(.76,'B0A297'),(.82,'62555D'),(1.,'A38770')]
        elif side == 1:
            stops = [(.0,'43587C'),(.23,'7187AB'),(.38,'43577B'),(.61,'C7E0F2'),(.635,'F5FBFF'),
                     (.65,'A7B9CF'),(.68,'ECFBFF'),(.74,'637D9F'),(.88,'374B69'),(1.,'ADC8DA')]
        elif side == 0:
            stops = [(.0,'F5E1CF'),(.22,'CAD5DD'),(.35,'FFF9E8'),(.52,'B9CBDE'),(.62,'EBF8FF'),
                     (.67,'FFFFFF'),(.78,'B3C1D6'),(.95,'FFEBCE'),(1.,'FFFFFF')]
        else:
            stops = [(0,'FFDBA6'),(1,'EAFDFF')]
        colour = g.ramp(along, stops)
        g.feed(g.bsdf.inputs['Base Color'], colour)
        g.feed(g.bsdf.inputs['Emission Color'], colour)
        g.bsdf.inputs['Emission Strength'].default_value = .48 if dark else (.44 if side == 1 else .59)
        g.bump(streaks, .10, .0013)
        ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.material_index = (0,1,2,1,0)[p.index%5] if p.index < 295 else 0
    # Polished leading edge and spine without displacing the contact surface.
    edge = ob.data.attributes.new('polish', 'FLOAT', 'POINT')
    for i, v in enumerate(edge.data):
        v.value = (1.,0.,.94,.94,0.)[i%5]
    for i, mat in enumerate(ob.data.materials):
        if i == 2:
            continue
        g = Surface(mat)
        edge = g.node('Attribute')
        edge.attribute_name = 'polish'
        ridge = g.ramp(edge.outputs['Fac'], [(.76 if i == 1 else .81, '000000'),(.96,'FFFFFF')])
        strength = g.bsdf.inputs['Emission Strength']
        g.feed(strength, g.math('MULTIPLY_ADD', ridge, .72 if dark else 1.55, strength.default_value))


def fittings():
    hilt = D.objects['Katana hilt']
    gold = D.materials['Bee gb gold']
    brass = gold.node_tree.nodes['Principled BSDF']
    brass.inputs['Base Color'].default_value = rgb('F4B047')
    brass.inputs['Roughness'].default_value = .24
    # Shader wrap follows the cylinder. No cords intrude on either closed grip.
    g = Surface(hilt.data.materials[0])
    x, y, z = g.node('SeparateXYZ', g.tex['Object']).outputs
    theta = g.math('ARCTAN2', z, x)
    a = g.math('MULTIPLY', theta, 2)
    b = g.math('MULTIPLY', y, 41)
    cords = [g.math('COSINE', g.math(op, a, b)) for op in ('ADD','SUBTRACT')]
    wrap = g.math('MAXIMUM', *cords)
    g.colour(wrap, [(.0,'665454'),(.08,'866550'),(.19,'0F1121'),(.32,'343449'),(.61,'201F32'),(.98,'39415B')])
    g.bump(wrap,.48,.002)
    # Six recessed lacquer cells around a raised hub, on each face of the brass guard.
    tsuba = D.objects['Katana guard']
    disc = bee_rig.co(tsuba)[:16,1].mean()
    cells = []
    for sign in (-1,1):
        for a in np.arange(6)*math.pi/3:
            t = np.arange(6)*math.pi/3+a+math.pi/6
            x = .129*math.cos(a) + .059*np.cos(t)
            z = .129*math.sin(a) + .059*np.sin(t)
            y = np.full(6, disc+sign*.026)
            cells.append((np.stack([x,y,z],axis=1),[tuple(range(6))]))
    inset = B.obj('Katana honeycomb', *bb.join(cells), B.mat('lacquer','5D301B',.27,.47,Metallic=.33), False)
    inset.matrix_world = tsuba.matrix_world
    blade(D.objects['Katana blade'])
    if 'Enemy blade' in D.objects:
        blade(D.objects['Enemy blade'], True)


def flare():
    # A radial, additive lens halo at the true contact. Transparent outside the hot core.
    mat = B.glow('hot honey', 'FF8B1A')
    g = Surface(mat)
    radius = g.node('VectorMath', g.tex['Object'])
    radius.operation = 'LENGTH'
    gain = g.math('EXPONENT', g.math('MULTIPLY', radius.outputs['Value'], -8))
    e = g.tree.nodes['Emission']
    g.feed(e.inputs[1], g.math('MULTIPLY', gain, 3.3))
    glow = g.node('AddShader', g.node('BsdfTransparent').outputs[0], e.outputs[0])
    g.feed(g.tree.nodes['Material Output'].inputs[0], glow.outputs[0])
    at = np.array(D.objects['Sparks'].location)
    halo = ba.obj('Contact glow', [x*S.RIGHT+z*S.UP for x,z in [(-.8,-.8),(.8,-.8),(.8,.8),(-.8,.8)]],
                  [(0,1,2,3)],mat)
    halo.location = at + .015*(S.CAM-at)
    for attr in ('visible_diffuse','visible_glossy','visible_shadow','visible_transmission'):
        setattr(halo, attr, False)
    # A sharp asymmetric four-point reflection cuts through the wider spray.
    pts = []
    for i in range(8):
        t = math.radians(66+45*i)
        pts.append((S.RIGHT*math.cos(t) + S.UP*math.sin(t)) * [.56,.032,.33,.036,.41,.029,.27,.031][i])
    star = ba.obj('Impact star', pts, [tuple(range(8))], B.glow('core','FFED9A',9.))
    star.location = at+.009*(S.CAM-at)


def leaves(key):
    # Original miniature ginkgo fans. Scalloped lobes and pleats catch the rim light.
    drift = {'F00': ((.113,.192,51),(.811,.312,-33)),
             'F18': ((.129,.232,18),(.848,.285,54)),
             'F32': ((.115,.186,-34),(.785,.17,228)),
             'F40': ((.068,.419,-51),(.629,.126,84)),
             'F56': ((.077,.454,-105),(.808,.208,6))}
    gold = B.mat('Ginkgo','F5A231', .51,.35,Emission_Color=rgb('FC9F1C'),Emission_Strength=.19)
    vein = B.mat('Ginkgo veins','FFD95F',.6)
    for i,(x,y,angle) in enumerate(drift[key]):
        center = S.CAM + (S.FWD + (.5-y)*S.UP*36/S.LENS + (x-.5)*S.RIGHT*36/S.LENS)*(13.15+1.5*i)
        t, u = np.meshgrid(np.linspace(-1,1,65),np.linspace(.015,1,11),indexing='ij')
        r = (.38-.09*np.exp(-np.abs(t)*17)+.013*np.cos(22*t)-.045*t*t)*u
        a = t*1.06
        w = .023*u*np.cos(22*t)+.1*u*t*t
        p = np.stack((r*np.sin(a),w,r*np.cos(a)),axis=-1)
        basis = S.rot(S.Y,angle) @ S.rot(S.X,12 if i else -23) @ S.rot(S.Z, 31 if i else -12)
        basis = basis * (.91 if i else .96)
        def place(v):
            return center + np.asarray(v) @ basis.T
        B.obj('Ginkgo leaf',place(p.reshape(-1,3)),bb.grid_faces(65,11),gold)
        stem = place([[0,0,.02],[0,0,-.065],[-.023,0,-.133],[-.082,0,-.21]])
        B.obj('Ginkgo stem', *bb.sweep(stem,.013,None,8),gold)
        ridges = [bb.sweep(place(row-[0,.004,0]),.004,None,5) for row in p[5::9]]
        ribs = B.obj('Ginkgo ribs',*bb.join(ridges),vein)
        ribs.visible_shadow = False


def dress(key):
    studio()
    bridge()
    brocade()
    ribbon(key)
    fittings()
    leaves(key)
    if key == 'F32':
        flare()
    bpy.context.view_layer.update()
