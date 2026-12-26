"""Rehearse R3 bends from exact cross-edges in the saved Blender model.
Launch Blender in background on the dual study with -P Generator/turns.py.
Camera names may be passed after --.  Nothing is saved over the study.
"""
import bpy, os, sys, math
from pathlib import Path
from mathutils import Vector

# Metres measured on the grade, side offset, metres to look ahead.
angles={
    'stonebed':(10020,-.21,5.),
    'reedline':(5892.5,.66,8.),
    'shelter':(6522.5,-.61,6.),
    'tawny':(6945,.37,8.),
    'grassfall':(7722.5,.22,5.),
    'uppergrass':(8670,-.49,5.5),
    'heathsoil':(7015,-.18,7.5),
    'bluesnow':(17535,.18,-10.),
    'snowbend':(16195,-.9,-20),
    'chute':(11602.5,0,22.5),
    'fallreturn':(3015,.9,-32.5),
    'lava':(4652.5,.15,26),
    'cirque':(10020,-.21,32),
    'east':(22882.5,.12,29),
    'col':(17365,.14,25),
    'ravine':(1885,0,34),
    'woodline':(1425,0,30),
    'firgrove':(3425,0,30),
    'overlook':(9550,0,32),
    'highcloud':(12600,0,32),
    'moraine':(11592.5,.1,28),
    'heath':(7015,-.18,33),
    'gallery':(11330,.19,33),
    'bluewall':(11907.5,-.24,38),
    'crest':(20652.5,-.12,32),
    'sole':(20652.5,-.12,5.),
    'traceCheck':(20622.5,.04,2.5),
    'foot':(20622.5,.04,2.5),
    'fading':(21585.,-.1,2.5),
    'crestwalk':(20660.,.11,7.5),
    'spindrift':(21312.5,.25,-10),
    'stepback':(20962.5,.15,-8),
}
scene=bpy.context.scene
assert bpy.data.filepath and scene.render.engine=='CYCLES'
dest=Path(bpy.data.filepath).parent/'Turns'
dest.mkdir(exist_ok=True)
weather={'whitebend':'snowbend','quietbend':'snowbend','driftcrest':'crest','powder':'crest'}
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(angles)
assert len(set(args))==len(args) and all(x in angles or x in weather for x in args)
scene.render.use_persistent_data=True
scene.render.resolution_x=int(os.getenv('WIDTH',1280))
scene.render.resolution_y=scene.render.resolution_x*9//16
scene.render.resolution_percentage=100
scene.cycles.samples=int(os.getenv('SAMPLES',24))
scene.cycles.seed=2026
scene.render.use_stamp=False
scene.render.use_stamp_filename=False
if os.getenv('PORTFOLIO')=='1':
    import _cycles
    assert _cycles.with_openimagedenoise
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_prefilter='ACCURATE'

def cross(i,x=0):
    deck=scene.objects['Deck_%02d'%(i//300)]
    j=(i%300)*2
    a,b=[deck.matrix_world@deck.data.vertices[j+k].co for k in (0,1)]
    assert abs(a.z-b.z)<.002 and (a-b).length>3.47 and abs(x)<1.2
    return (a+b)*.5+(b-a).normalized()*x

for capture in args:
    label=weather.get(capture,capture)
    metres,x,lead=angles[label]
    i=round(metres/2.5)
    assert i*2.5==metres
    foot=cross(i,x)
    height=1.10 if label=='snowbend' else 1.60
    eye=foot+Vector((0,0,height))
    # Face slightly into the approaching bend. Keep some foreground under
    # the horizon and allow the user to reproduce the same shot on foot.
    target=cross(i+round(lead/2.5))+Vector((0,0,.2))
    view=target-eye
    if label=='snowbend':
        # Look horizontally downhill along the same tangent as the BVH test.
        right=cross(i,.5)-cross(i,-.5)
        view=Vector((right.y,-right.x,0))
    if label in ('overlook','highcloud'):
        yaw=math.radians(220 if label=='overlook' else 176)
        view=Vector((math.sin(yaw),math.cos(yaw),-math.tan(math.radians(11))))
    cam=bpy.data.cameras.new('Bend '+label)
    cam.lens=36/(2*(16/9)*math.tan(math.radians(30))) if label=='snowbend' else 21
    cam.sensor_width=36
    cam.sensor_fit='HORIZONTAL'
    cam.clip_start=.05
    cam.clip_end=14500
    o=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(o)
    o.location=eye
    o.rotation_euler=view.to_track_quat('-Z','Y').to_euler()
    scene.camera=o
    assert abs(o.location.z-foot.z-height)<.001
    prior=os.getenv('BEND_PRIOR')=='1'
    if prior:assert label=='snowbend'
    original=os.getenv('GRAVEL_PRIOR')=='1'
    if original:assert label=='stonebed'
    if capture in weather:assert not prior and not original
    capture='oldbed' if original else 'before' if prior else capture
    name=dest/('Kagami-M36-'+capture+'.png')
    cloud=None
    if capture in weather and capture!='quietbend':
        import runpy
        study=runpy.run_path(str(Path(__file__).with_name('flurry.py')))
        cloud=study['flurry'](scene,o,foot)
    if os.getenv('CHECK_ONLY')=='1':
        print('CHECK',capture,metres,round(foot.z+5649,2))
        if cloud:cloud.hide_render=True
        continue
    if name.exists():raise FileExistsError(name)
    scene.render.filepath=str(name)
    print('EYE',capture,'distance %.1f m, altitude %.2f m, %.2f m above deck, yaw %.1f deg'%(
        metres,foot.z+5649,height,math.degrees(math.atan2(view.x,view.y))),flush=True)
    bpy.ops.render.render(write_still=True)
    assert name.stat().st_size>32768
    if cloud:cloud.hide_render=True
