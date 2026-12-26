"""Blender inspection of actual generated geometry and synthetic C# UI states.
Use after Tests/import_entry.py --party. Shader, font and antialiasing are
approximations. No Unity, headset, player recording or SDK required.
"""
from pathlib import Path
import bpy, numpy as np, math, csv, struct, sys, os
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
folder=root/'work/m39'
width=int(os.getenv('WIDTH','1920'))
views=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['crew','group','crowd']
geometry={}
with (folder/'relief.bin').open('rb') as f:
    for name in ['Party relief','Party tracks']:
        nv,ni=struct.unpack('<ii',f.read(8))
        geometry[name]=(np.fromfile(f,'<f4',nv*3).reshape(-1,3),np.fromfile(f,'<i4',ni).reshape(-1,3))
    assert not f.read(1)

def rgb(hexcode):
    return tuple((c/255.)**2.2 for c in bytes.fromhex(hexcode))+(1.,)

def ink(code):
    if code in materials:return materials[code]
    mat=bpy.data.materials.new(code)
    materials[code]=mat
    mat.use_nodes=True
    tree=mat.node_tree
    nodes=tree.nodes
    nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial')
    light=nodes.new('ShaderNodeEmission')
    if code=='Terrain':
        field=nodes.new('ShaderNodeVertexColor')
        field.layer_name='Land'
        tree.links.new(field.outputs[0],light.inputs[0])
    else:light.inputs[0].default_value=rgb(code)
    tree.links.new(light.outputs[0],output.inputs[0])
    return mat

def obj(name,points,faces,code):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points[:,[0,2,1]].tolist(),[],faces)
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(o)
    mesh.materials.append(ink(code))
    return mesh

def text(name,p,size,message):
    if not message:return
    font=bpy.data.curves.new(name,'FONT')
    font.font=typeface
    font.body=message
    font.size=size*6.4
    font.align_x='CENTER'
    font.align_y='CENTER'
    o=bpy.data.objects.new(name,font)
    scene.collection.objects.link(o)
    o.location=p[0],p[2],p[1]
    o.rotation_euler=(math.pi/2,0,0)
    font.materials.append(ink('FAFEFF'))

def shade(mesh,points,faces):
    a,b,c=points[faces].transpose((1,0,2))
    n=np.zeros_like(points)
    norms=np.cross(b-a,c-a)
    for i in range(3):np.add.at(n,faces[:,i],norms)
    n/=np.maximum(.001,np.linalg.norm(n,axis=1,keepdims=True))
    sun=np.array([-.62,.68,-.40]);sun/=np.linalg.norm(sun)
    value=np.maximum(0,n@sun)
    h=points[:,1]+5649
    ground=np.array([.018,.084,.125])
    for lo,hi,code in [(900,3300,[.052,.36,.31]),(3350,4640,[.43,.44,.39]),(4640,5800,[.76,.9,.99])]:
        t=np.clip((h-lo)/(hi-lo),0,1)[:,None]
        ground=ground+(np.array(code)-ground)*t*t*(3-2*t)
    rgba=np.c_[ground*(.26+.86*value[:,None]),np.ones(len(points))]
    att=mesh.color_attributes.new(name='Land',type='FLOAT_COLOR',domain='POINT')
    att.data.foreach_set('color',rgba.astype('f').ravel())

def bias(v,distance):
    # Rays intersect the same pixels as the source positions. Pull overlays
    # in depth for Cycles in the same order as the relief's render queues.
    return eye+(v-eye)*(1.-distance/(v[:,2:3]-eye[2]))

def mark(name,p,size,code):
    layer=2 if name.startswith('Player') else 7 if name=='Selected' else 6 if name=='You' else 3+int(name[-1])
    theta=np.arange(64)*2*math.pi/64
    uv=np.stack((np.cos(theta),np.sin(theta),np.zeros(64)),axis=1)
    if layer==6:uv/=np.abs(uv).sum(axis=1,keepdims=True)
    radii=[0,.88,1] if layer==2 else [.36,.88,1] if layer<=5 else [.57,.69,.88,1]
    for k,(r1,r2) in enumerate(zip(radii,radii[1:])):
        v=np.vstack((uv*r1,uv*r2))*size[0]*.5+p
        faces=[(i,(i+1)%64,(i+1)%64+64,i+64) for i in range(64)]
        obj(name,bias(v,.10+.001*layer),faces,code if r2==.88 else '0C1A26')

def show(row):
    kind,name=row[:2]
    p=np.array(row[2:5],float);axes=np.array(row[5:14],float).reshape(3,3)
    size=np.array(row[14:17],float)
    color,scale,message=row[17:]
    if kind=='text':text(name,p,float(scale),message)
    elif kind=='box':
        bpy.ops.mesh.primitive_cube_add(size=1,location=p[[0,2,1]])
        o=bpy.context.object;o.name=name
        o.scale=size[[0,2,1]]
        o.data.materials.append(ink(color))
    elif kind=='Party mark':mark(name,p,size,color)
    else:
        raw,faces=geometry[kind]
        v=p+(raw*size)@axes
        if kind=='Party relief':
            mesh=obj(name,v,faces.tolist(),'Terrain')
            shade(mesh,raw,faces)
        else:obj(name,bias(v,.025),faces.tolist(),color)

for view in views:
    assert view in ['crew','group','crowd']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    materials={}
    typeface=bpy.data.fonts.load(os.getenv('MAP_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    scene.world=bpy.data.worlds.new('Blue hour')
    scene.world.color=rgb('08121E')[:3]
    scene.render.engine='CYCLES'
    scene.cycles.use_denoising=False
    scene.cycles.samples=int(os.getenv('SAMPLES','5'))
    scene.cycles.max_bounces=1
    scene.render.resolution_x=width;scene.render.resolution_y=round(width*.78)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform='Standard'
    scene.render.image_settings.file_format='PNG'
    eye=np.array([{'crew':0,'group':-.077,'crowd':.045}[view],-.018,-.82])
    bpy.ops.object.camera_add(location=eye[[0,2,1]])
    camera=scene.camera=bpy.context.object
    camera.rotation_euler=(Vector((0,0,-.05))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=23.7
    camera.data.clip_start=.01
    with (folder/(view+'.tsv')).open() as f:
        for row in csv.reader(f,delimiter='\t'):show(row)
    # Identification in the margin is part of the proof, outside the UI.
    caption={'crew':'05 PLAYERS','group':'03 TOGETHER','crowd':'80 PLAYERS'}[view]
    text('Proof',np.array([0,-.49,0]),.004,'KAGAMI 65535    /    M39     +     BLENDER    /    MOCK    /    '+caption)
    scene.render.filepath=str(folder/('Kagami-M39-'+view+'.png'))
    bpy.ops.render.render(write_still=True)
