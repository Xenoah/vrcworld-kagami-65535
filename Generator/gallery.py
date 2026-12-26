"""Render real, named camera views from the reopened, dual-state study.
Example: blender -b work/study37/Kagami-6553p5.blend -P Generator/gallery.py -- relay lab24
"""
import bpy,os,sys
from pathlib import Path

scene=bpy.context.scene
assert scene.render.engine=='CYCLES'
assert bpy.data.filepath and not bpy.data.libraries
target=Path(bpy.data.filepath).parent
if os.getenv('PORTFOLIO')=='1':
    # Some Linux packages omit OIDN and silently leave residual noise.
    # Keep the default path available for those builds and for the QA pair.
    import _cycles
    if not getattr(_cycles,'with_openimagedenoise',False):
        raise RuntimeError("PORTFOLIO=1 requires a Blender build with OpenImageDenoise")
    target=target/'Portfolio'
    target.mkdir(exist_ok=True)
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_prefilter='ACCURATE'
    scene.render.use_stamp=False
    scene.render.use_stamp_filename=False
    print('Cycles denoiser',scene.cycles.denoiser,flush=True)
views={'begin':'00 • First waypoint','direct':'24 • relay','relay':'24 • relay',
       'spray':'04 • spray','cedar':'00 • cedar','terrace':'32 • terrace',
       'flume':'04 • flume','moraine':'16 • moraine','wildflower':'08 • wildflower'}
for cp in range(0,33,4):views['lab%02d'%cp]='%02d • Visitor'%cp
default=['relay','lab24','flume','cedar','lab32','spray','begin','direct','terrace',
         'lab00','lab04','lab08','lab12','lab16','lab20','lab28','moraine','wildflower']
assert len(set(default))==len(views)==len(default)
views.update({'cove':'00 • cove','banks':'00 • banks','lake':'00 • Mirror camp','windsock':'08 • windsock','blueice':'16 • blueice',
              'grass':'08 • grasspath','signal':'32 • True sightline','stars':'20 • Stars'})
for cp in range(0,33,4):views['map%02d'%cp]='%02d • Camp map'%cp
for cp in range(0,33,4):
    for state in ('idle','read'):
        views[state+'%02d'%cp]='%02d • Visitor'%cp
views['skyopen']='20 • Stars'
views['midspan']='17 • midspan'
views['core0']='16 • Visitor'
views['pocket']='14 • Field chart'
for key in ('pre14','post14'):views[key]='14 • '+key
views.update({'ready':'00 • Start panel','kiosk':'00 • Start panel'})
views['register32']='32 • Trail register'
views.update({'arrival':'00 • Arrival','seated':'00 • Seated'})
views['register00']='00 • Trail register'
for key in ('icefall','crest','meadow','peak','saddle','timber','snowline','junction'):
    views[key]=next(o.name for o in scene.objects if o.type=='CAMERA' and o.name.startswith('Trail ') and o.name.endswith('• '+key))
views['open08']='08 • Camp map'
for key,cp in [('bridge',17),('return',17),('cliff',19),('lip',19),('steps',19),('ahead',19),('lowstep',19),('rung',19),('rungmap',19),('rungout',19)]:
    views[key]='%02d • '%cp+key
names=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else default
assert names and all(name in views for name in names)
scene.cycles.samples=int(os.getenv('SAMPLES','64'))
scene.render.resolution_percentage=100
scene.render.use_persistent_data=True
scene.render.resolution_x=int(os.getenv('WIDTH','1280'))
scene.render.resolution_y=scene.render.resolution_x*9//16
for key in names:
    output=target/('Kagami-M37-'+key+'.png')
    if output.exists():raise FileExistsError(output.name)
    initial=key in ('skyopen','core0','kiosk','arrival','seated','begin','direct','register32','register00','icefall','crest','meadow','peak','saddle','timber','snowline','junction') or key.startswith(('map','idle'))
    for title,show in [('04 Rung 12',key in ('rung','rungmap','rungout','ahead')),('08 VR return',key=='lowstep'),('05 Rung chart',key=='rungmap'),
                       ('06 Approaching CP14',key=='pre14'),('07 Leaving CP14',key=='post14')]:
        layer=bpy.data.collections[title]
        layer.hide_render=layer.hide_viewport=not show
    pocket=bpy.data.collections['03 Field chart']
    pocket.hide_viewport=pocket.hide_render=key!='pocket'
    for title,hide in [('01 Arrival',not initial),('02 Experiment',initial)]:
        layer=bpy.data.collections[title]
        layer.hide_viewport=layer.hide_render=hide
    scene.camera=scene.objects[views[key]]
    scene.render.filepath=str(output)
    scene.view_settings.exposure=.08 if key in ('flume','spray','cedar','lab04','idle04','read04','cove','banks') else -.25
    print('VIEW',key,scene.camera.name,'arrival' if initial else 'experiment',flush=True)
    if os.getenv('CHECK_ONLY')=='1':continue
    bpy.ops.render.render(write_still=True)
    assert output.stat().st_size>65536
# No save: leave the file on disk in its original arrival state.
