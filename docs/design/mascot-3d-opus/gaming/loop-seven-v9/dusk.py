def linear(hexcode):
    def convert(x):
        v=x/255
        return ((v+.055)/1.055)**2.4 if v>.04045 else v/12.92
    return tuple(convert(x) for x in bytes.fromhex(hexcode))+(1,)
def ramp(name,palettes):
    nodes=[n for n in bpy.data.materials[name].node_tree.nodes if n.type=='VALTORGB']
    for n,colors in zip(nodes,palettes,strict=True):
        for e,c in zip(n.color_ramp.elements,colors.split(),strict=True):
            e.color=linear(c)
ramp('gb sky',['a26172 593d68','d27058 ffa766 e3705e 87416a 222144'])
for i,colors in enumerate(['af6164 543955','854e63 423252','64415a 302944']):
    ramp('gb hill '+str(i),[colors])
for m in bpy.data.materials:
    if m.name.startswith('Bee gb ') and ('oak' in m.name or 'rail' in m.name):
        for n in m.node_tree.nodes:
            if n.type=='VALTORGB':
                for e in n.color_ramp.elements:
                    e.color=tuple(np.array(e.color)*[.49,.41,.62,1])
sun=bpy.data.materials['Winter sun'].node_tree.nodes.get('Emission')
if sun:sun.inputs[0].default_value=linear('ffce83')
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.36
for name,energy,rgb in [('Key',535,(1,.81,.62)),('Fill',230,(.64,.73,1)),('Rim',510,(.63,.74,1)),('Late sun',560,(1,.35,.14))]:
    light=D[name].data
    light.energy=energy
    light.color=rgb
