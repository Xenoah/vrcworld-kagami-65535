"""Blender visual check for the apparent-size aid. Run after photograph.py,
with the saved .blend open. No Unity shaders, Udon or VRChat are run here."""
import bpy,csv,math,os
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
from mathutils import Vector
base=Path(__file__).resolve().parents[1]
out=Path(bpy.data.filepath).parent
stations=list(csv.reader((base/'Generator/Stations.csv').open()))[1:]
def at(n,x,y,h):
    s=list(map(float,stations[n]))
    return Vector((s[1]+x*s[6]+y*s[5],s[3]+s[6]*y-s[5]*x,s[2]+h))
s=bpy.context.scene
s.cycles.samples=int(os.getenv("SAMPLES","24"))
s.render.resolution_x=1920;s.render.resolution_y=1080
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=-.35
s.world.mist_settings.start=250
s.world.mist_settings.depth=13550
s.world.mist_settings.falloff='LINEAR'
t=s.node_tree
mix=next(n for n in t.nodes if n.type=='MIX_RGB')
mix.inputs[2].default_value=(.38,.58,.785,1)
t.links.new(next(n for n in t.nodes if n.type=='R_LAYERS').outputs['Mist'],mix.inputs[0])
a=at(0,0,0,1.7);b=at(32,-22.24,-37.21,3.45)
axis=(b-a).normalized()
shots=[
    ('LakeSignal',at(0,4.26,7.5,1.65),a+axis*720,False),
    ('HumanReply',at(32,-22.99,-37.1,1.1),b-axis*675,True)
]
pair=os.getenv('PAIR')=='1'
if pair:
    # At t=10s the amber pulse has passed. The handled reply alone should
    # show the blue aid. This is a visual study, not a network simulation.
    shots=[('M26-reply',at(32,-20.74,-37.28,1.65),b-axis*675,True)]
    bpy.data.collections['01 Arrival'].hide_render=True
    bpy.data.collections['02 Experiment'].hide_render=False
    s.render.resolution_percentage=100
    s.cycles.seed=447
    s.render.use_persistent_data=True
for name,eye,center,blue in shots:
    cam=bpy.data.cameras.new(name)
    cam.sensor_fit='VERTICAL';cam.sensor_height=24;cam.lens=12/math.tan(math.radians(30))
    cam.clip_start=.05;cam.clip_end=14500
    view=bpy.data.objects.new(name,cam);s.collection.objects.link(view);s.camera=view
    view.location=eye
    view.rotation_euler=(center-eye).to_track_quat('-Z','Y').to_euler()
    if pair:
        # Aim away from the signal by ten degrees horizontally and five
        # degrees vertically to test the angular aid outside the centre.
        from mathutils import Quaternion
        rotation=view.rotation_euler.to_quaternion()
        rotation=rotation@Quaternion((0,1,0),math.radians(10))@Quaternion((1,0,0),math.radians(5))
        view.rotation_euler=rotation.to_euler()
        bpy.context.view_layer.update()
        xy=world_to_camera_view(s,view,center)
        pixel=(xy.x*1920,xy.y*1080)
        print('PAIR target, pixels from bottom left',*pixel,flush=True)
        assert 130<abs(pixel[0]-960)<220 and 60<abs(pixel[1]-540)<120
        assert not any((out/('Kagami-'+n+'.png')).exists() for n in [name,'M26-auto'])
    objects=[]
    for k,(radius,color) in enumerate([
        (.011,(.008,.022,.038)),(.0084,(.025,.43,1.) if blue else (1.,.35,.015)),
        (.0055,(.41,.91,1.) if blue else (1.,.975,.81))]):
        bpy.ops.mesh.primitive_circle_add(vertices=64,radius=radius*(center-eye).length,
            fill_type='NGON',location=center-k*.15*(center-eye).normalized())
        disk=bpy.context.object;disk.rotation_euler=view.rotation_euler
        mat=bpy.data.materials.new('Signal layer');mat.use_nodes=True
        graph=mat.node_tree;node=graph.nodes.new('ShaderNodeEmission');node.inputs[0].default_value=(*color,1)
        graph.links.new(node.outputs[0],graph.nodes['Material Output'].inputs[0])
        disk.data.materials.append(mat);objects.append(disk)
    s.render.filepath=str(out/('Kagami-'+name+'.png'))
    bpy.ops.render.render(write_still=True)
    for ob in objects:ob.hide_render=True
    if pair:
        c=bpy.data.collections['02 Experiment']
        lamp=[o for o in c.objects if 'Blue return' in o.name]
        assert len(lamp)==1,[(o.name) for o in c.objects if 'return' in o.name]
        lamp[0].hide_render=True
        for o in c.objects:
            if o.type!='FONT':continue
            if 'HUMAN REPLY' in o.data.body:o.data.body='WHITE  /  AUTO RECEIVE'
            elif 'REPLY SENT' in o.data.body:o.data.body='SIGNAL   /   REPLY'
        s.render.filepath=str(out/'Kagami-M26-auto.png')
        bpy.ops.render.render(write_still=True)
