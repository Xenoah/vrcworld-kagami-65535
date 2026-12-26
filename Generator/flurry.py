"""Cycles still of the local flurry, with a stationary observer and a full plume.
Invoked by turns.py. A deterministic sample of the emission settings, not a
recording of the Unity runtime, particle seed, antialiasing or particle sorting.
"""
import bpy, random, math
from mathutils import Vector

def flurry(scene,cam,foot):
    assert 4248<=foot.z+5649<=6340
    assert min((scene.objects['Deck_%02d'%i].matrix_world@scene.objects['Deck_%02d'%i].data.vertices[0].co-foot).length for i in range(32))>50
    # Unity X,Z,Y expressed in Blender. Box local forward is the drift axis.
    forward=Vector((.27,.06,-1)).normalized()
    right=Vector((1,0,.27)).normalized()
    top=right.cross(forward).normalized()
    assert top.y>.99 and abs(forward.dot(right))<1e-6
    camera=cam.rotation_euler.to_quaternion()
    across=camera@Vector((1,0,0))
    up=camera@Vector((0,1,0))
    normal=camera@Vector((0,0,-1))
    rand=random.Random(65535)
    origin=foot+Vector((-1.3,0,6))
    vertices=[];faces=[];weights=[]
    # Triangular fans have a radial opacity ramp sampled at 0, .5 and 1.
    visible=0
    for index in range(207):
        spawn=origin+right*rand.uniform(-8.5,8.5)+top*rand.uniform(-8.5,8.5)+forward*rand.uniform(-.9,.9)
        age=(index+.5)/46
        pos=spawn+forward*(age*rand.uniform(1.52,1.96))
        r=rand.uniform(.008,.022)
        ray=pos-cam.location
        depth=ray.dot(normal)
        if depth<=1.25:continue
        t=min(1,(depth-1.25)/1.75)
        opacity=.52*t*t*(3-2*t)
        width=depth*18/cam.data.lens
        if abs(across.dot(ray))<width and abs(up.dot(ray))<width*9/16:visible+=1
        start=len(vertices)
        vertices.append(pos)
        weights.append(opacity)
        for gain in [.5,1]:
            for j in range(12):
                a=math.tau*j/12
                vertices.append(pos+r*gain*(math.cos(a)*across+math.sin(a)*up))
                weights.append(opacity*(1-gain*gain))
        for j in range(12):
            b=start+1+j;c=start+1+(j+1)%12
            faces.extend([(start,b,c),(b,b+12,c+12,c)])
    assert visible>4 and len(vertices)==len(weights) and max(weights)<=.52
    mesh=bpy.data.meshes.new('Ice crystals')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    attr=mesh.attributes.new(name='falloff',type='FLOAT',domain='POINT')
    attr.data.foreach_set('value',weights)
    obj=bpy.data.objects.new('Flurry sample',mesh)
    obj.visible_shadow=False
    obj.visible_diffuse=False
    obj.visible_glossy=False
    obj.visible_transmission=False
    scene.collection.objects.link(obj)
    mat=bpy.data.materials.new('Crystal falloff')
    mesh.materials.append(mat)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    nodes.clear()
    a=nodes.new('ShaderNodeAttribute');a.attribute_name='falloff'
    air=nodes.new('ShaderNodeBsdfTransparent')
    white=nodes.new('ShaderNodeEmission')
    white.inputs[0].default_value=(.91,.95,1,1)
    mix=nodes.new('ShaderNodeMixShader')
    link(a.outputs['Fac'],mix.inputs[0])
    link(air.outputs[0],mix.inputs[1])
    link(white.outputs[0],mix.inputs[2])
    link(mix.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    print('FLURRY 207 samples,',visible,'centres in frame before occlusion. Cycles study only.',flush=True)
    return obj
