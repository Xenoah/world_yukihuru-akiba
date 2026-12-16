"""Editable Blender actions. No drivers or embedded Python are required on load."""
from math import pi
from mathutils import Vector
import mobility

def linear(ob,loop=False):
    for fc in ob.animation_data.action.fcurves:
        for point in fc.keyframe_points:point.interpolation='LINEAR'
        if loop:fc.modifiers.new('CYCLES')

def express(driver):
    start=driver.location.copy()
    # Analytical positions at full frame rate during braking and departure.
    for frame in (1,*range(481,866),*range(1057,1442)):
        dx=mobility.offset((frame-1)/24) if frame<1441 else (504,-51.912,0)
        driver.location=start+Vector(dx)
        driver.keyframe_insert(data_path='location',frame=frame)
    linear(driver,True)
    driver['operation']='Cruise 0-20 s | Brake 20-36 | Platform 36-44 | Depart 44-60'

def commuters(data,parents,empty):
    # Rotate the whole figure at each stop. Articulate arms and legs in the local frame.
    for spec in data['walkers']:
        name=spec['name']
        root=empty('Patrol • '+name,7,spec['start'])
        root.rotation_euler.z=spec['heading']
        root['end_m']=spec['end']
        root['pause_s']=spec['pause']
        parts=[]
        from mathutils import Matrix
        for part,level,swing in [('body',0,0),('legL',.80,.39),('legR',.80,-.39),
                                ('armL',1.39,-.31),('armR',1.39,.31)]:
            section=parents[name+'_'+part]
            joint=empty('Pivot • '+name+' '+part,7,(0,0,level))
            joint.parent=root
            section.parent=joint
            original=Matrix.Translation(Vector(spec['start'])) @ Matrix.Rotation(spec['heading'],4,'Z') @ Matrix.Translation((0,0,level))
            section.matrix_parent_inverse=original.inverted()
            if swing:parts.append((joint,swing))
        # Give each curve its own natural period. Make the endpoint continuous in angle.
        period=2*(spec['travel']+spec['pause'])
        for i in range(2*round(period*12)+1):
            n=2*round(period*12)
            t=period*i/n
            frame=1+t*24
            pos,yaw,amp=mobility.walk(spec,t)
            yaw+=2*pi*int((t+spec['phase'])//period)
            root.location=pos
            root.rotation_euler.z=yaw
            root.keyframe_insert(data_path='location',frame=frame)
            root.keyframe_insert(data_path='rotation_euler',index=2,frame=frame)
            for joint,gain in parts:
                joint.rotation_euler.y=amp*gain
                joint.keyframe_insert(data_path='rotation_euler',index=1,frame=frame)
        for joint,gain in parts:linear(joint,True)
        linear(root,True)
        for fc in root.animation_data.action.fcurves:
            if fc.data_path=='rotation_euler':
                fc.modifiers[0].mode_after='REPEAT_OFFSET'
                fc.modifiers[0].mode_before='REPEAT_OFFSET'

def marquees(material):
    """One shared per-bulb phase attribute, 5s loop. No per-bulb point lights."""
    tree=material.node_tree
    def node(kind,x,y):
        op=tree.nodes.new(kind)
        op.location=(x,y)
        return op
    def mathnode(x,y,op,a,b=None):
        n=node('ShaderNodeMath',x,y)
        n.operation=op
        for i,pin in enumerate((a,b)):
            if pin is None:continue
            if isinstance(pin,(int,float)):n.inputs[i].default_value=pin
            else:tree.links.new(pin,n.inputs[i])
        return n.outputs[0]
    uv=node('ShaderNodeUVMap',-1790,-620);uv.uv_map='UVMap'
    sep=node('ShaderNodeSeparateXYZ',-1600,-630)
    tree.links.new(uv.outputs[0],sep.inputs[0])
    phase=mathnode(-1400,-535,'SUBTRACT',-5.,sep.outputs[0])
    clock=node('ShaderNodeValue',-1410,-715);clock.label='Warm bulbs — 5 s'
    value=clock.outputs[0]
    for x in [0,1]:
        value.default_value=x
        value.keyframe_insert('default_value',frame=1+120*x)
    linear(tree,True)
    delta=mathnode(-1200,-535,'SUBTRACT',phase,value)
    theta=mathnode(-1020,-535,'MULTIPLY',delta,2*pi)
    raw=mathnode(-840,-535,'COSINE',theta)
    gain=mathnode(-660,-535,'MAXIMUM',raw,0.)
    strength=mathnode(-480,-535,'POWER',gain,6.)
    extra=mathnode(-300,-535,'MULTIPLY',strength,.95)
    brightness=mathnode(-120,-535,'ADD',extra,.62)
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    port=bs.inputs['Emission Strength']
    baked=port.links[0].from_socket
    tree.links.new(mathnode(95,-535,'MULTIPLY',baked,brightness),port)
