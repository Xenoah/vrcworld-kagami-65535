"""Add the optional Mono scene dump to Blender for eye-level exhibit inspection.
Text uses Blender's built-in font and approximate metrics. No SDK assets are used.
"""
import bpy,csv
from mathutils import Matrix,Vector

def chart_image():
    from pathlib import Path
    import numpy as np
    key='KAGAMI • field chart'
    if key in bpy.data.materials:return bpy.data.materials[key]
    data=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor/Atlas.bytes'
    pixels=np.fromfile(data,np.uint8)
    assert len(pixels)==2048*1024*4
    image=bpy.data.images.new(key,2048,1024,alpha=True)
    image.pixels.foreach_set(pixels.astype('f')/255.)
    image.update();image.pack()
    paint=bpy.data.materials.new(key)
    paint.use_nodes=True
    graph=paint.node_tree;graph.nodes.clear()
    output=graph.nodes.new('ShaderNodeOutputMaterial')
    emission=graph.nodes.new('ShaderNodeEmission')
    picture=graph.nodes.new('ShaderNodeTexImage');picture.image=image
    graph.links.new(picture.outputs['Color'],emission.inputs['Color'])
    graph.links.new(emission.outputs[0],output.inputs[0])
    return paint

def install(path,link,material,collection):
    if not path.exists():raise FileNotFoundError('First run Tests/SceneModel.cs for this build')
    def xyz(q):return Vector((float(q[0]),float(q[2]),float(q[1])))
    # There is no external font, linked asset, or reference back to the TSV.
    for row in csv.reader(path.open(encoding='utf-8'),delimiter='\t'):
        kind,name=row[:2]
        if kind=='trigger' or (kind!='text' and row[17]=='-'):continue
        x,y,z=xyz(row[5:8]),xyz(row[8:11]),xyz(row[11:14])
        pos=xyz(row[2:5])
        if kind=='atlas':
            w,h=float(row[14]),float(row[15])
            data=bpy.data.meshes.new(name)
            coords=[(0,0),(1,0),(1,1),(0,1)]
            verts=[pos+(u-.5)*w*x+(v-.5)*h*y for u,v in coords]
            data.from_pydata(verts,[],[(0,1,2),(0,2,3)])
            uv=data.uv_layers.new()
            for loop in data.loops:uv.data[loop.index].uv=coords[loop.vertex_index]
            data.materials.append(chart_image())
            link(bpy.data.objects.new(name,data),collection)
            continue
        if kind=='text':
            data=bpy.data.curves.new('Readout','FONT')
            data.body=row[18].replace('|','\n')
            data.align_x='CENTER';data.align_y='CENTER'
            data.size=float(row[19])*7.15;data.space_line=1.1;data.resolution_u=4
            data.materials.append(material('FFDB88','Readout'))
            o=link(bpy.data.objects.new('Readout',data),collection)
            o.matrix_world=Matrix((x,y,-z)).transposed().to_4x4()
            o.location=pos
            continue
        size=list(map(float,row[14:17]))
        points=[]
        for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            points.append(pos+.5*(x*(size[0]*a)+z*(size[2]*b)+y*(size[1]*c)))
        data=bpy.data.meshes.new(name)
        data.from_pydata(points,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        # These markers use Unlit/Color in the Unity scene.
        locator=name in ('You are here','Selected camp','Arrow face','Position')
        star=name in ('Alcor','Alcor inset')
        data.materials.append(material(row[17],'Locator' if locator else 'Sky pin' if star else 'Fixture'))
        o=link(bpy.data.objects.new(name,data),collection)
        if min(size)>.08:
            b=o.modifiers.new('Machined rim','BEVEL');b.width=.012;b.segments=2
