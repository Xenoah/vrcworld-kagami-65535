"""Reopen the dual study and photograph each signed junction with the map open or closed.
Uses the unmodified chart transforms emitted by Tests/import_entry.py. Example
blender -b work/study38/Kagami-6553p5.blend -P Generator/forkviews.py -- Aup Aupmap
"""
from pathlib import Path
import bpy,os,sys,csv,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Generator'))
import fixtures

scene=bpy.context.scene
assert scene.render.engine=='CYCLES' and bpy.data.filepath and not bpy.data.libraries
scene.render.resolution_x=1440
scene.render.resolution_y=810
scene.render.resolution_percentage=100
scene.render.use_persistent_data=True
scene.render.use_stamp=scene.render.use_stamp_filename=False
scene.cycles.samples=int(os.getenv('SAMPLES','16'))
scene.cycles.seed=2026
if os.getenv('PORTFOLIO')=='1':
    import _cycles
    assert _cycles.with_openimagedenoise
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_prefilter='ACCURATE'

for layer in bpy.data.collections:
    if layer.name[:2].isdigit() and 1<=int(layer.name[:2])<=8:
        layer.hide_render=layer.hide_viewport=not layer.name.startswith('01 ')
def link(o,name):
    bpy.data.collections[name].objects.link(o)
    return o
def material(col,kind):
    name=('locator ' if kind=='Locator' else 'solid ')+col
    if name not in bpy.data.materials:
        assert col=='803B18',name
        paint=bpy.data.materials.new(name)
        paint.use_nodes=True
        shader=paint.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=tuple((int(col[i:i+2],16)/255.)**2.2 for i in (0,2,4))+(1.,)
        shader.inputs['Roughness'].default_value=.69
    return bpy.data.materials[name]
def xyz(q):
    return Vector((float(q[0]),float(q[2]),float(q[1])))

deck={k:cp for k,cp in zip('ABCDE',(11,14,25,17,19))}
labels=[k+d for k in deck for d in ('up','down')]
names=[label+suffix for label in labels for suffix in ('','map')]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else names
check=os.getenv('CHECK_ONLY')=='1' or args==['check']
if args==['check']:args=names
assert args and len(set(args))==len(args) and set(args)<=set(names)
dest=root/'work'/'Forks'
if not check:
    dest.mkdir(parents=True,exist_ok=True)
    for key in args:
        path=dest/('Kagami-M38-'+key+'.png')
        if path.exists():raise FileExistsError(path)
for label in labels:
    if not any(x.startswith(label) for x in args):continue
    cp=deck[label[0]]
    up=label.endswith('up')
    table=root/'work'/('fork'+label+'.tsv')
    rows=list(csv.reader(table.read_text().splitlines(),delimiter='\t'))
    row=rows[0]
    assert row[:2]==['atlas','Field chart'] and len(rows)==14
    layer=bpy.data.collections.new('Approach '+label)
    scene.collection.children.link(layer)
    fixtures.install(table,link,material,layer.name)
    bpy.context.view_layer.update()
    floor=scene.objects['Deck_%02d'%cp]
    j=(36 if up else 264)*2
    foot=sum((floor.matrix_world@floor.data.vertices[j+i].co for i in (0,1)),Vector())*.5
    if cp in (11,14,25):
        # Both diagrams must share real posts. Reject old studies with the
        # upper sign floating two sections away from the paired blaze.
        track,=[o for o in scene.objects if o.name.startswith('Byway%02d_'%cp)]
        k=4 if up else 214
        left,right=[track.matrix_world@track.data.vertices[2*k+i].co for i in (0,1)]
        mid=right-(right-left).normalized()*.127+Vector((0,0,1.606))
        dark=scene.objects['Guides%02d_193643'%cp]
        face=[dark.matrix_world@v.co for v in dark.data.vertices if (dark.matrix_world@v.co-mid).length<.79]
        corners=[p for p in face if abs(abs(p.z-mid.z)-.388)<.002]
        assert len(corners)==8 and (sum(corners,Vector())/8-mid).length<.002,(label,len(corners))
    eyes=foot+Vector((0,0,1.60))
    plate=xyz(row[2:5])
    forward=xyz(row[11:14])
    assert abs(forward.z)<1e-5 and abs(forward.length-1)<1.e-5
    assert (plate-eyes-.82*forward-Vector((0,0,.018))).length<.002
    step=floor.matrix_world@floor.data.vertices[j+(8 if up else -8)].co
    step+=floor.matrix_world@floor.data.vertices[j+1+(8 if up else -8)].co
    step=step*.5-foot
    step.z=0
    assert step.normalized().dot(forward)>.97
    camera=bpy.data.cameras.new('Mouth '+label)
    camera.sensor_fit='HORIZONTAL'
    camera.sensor_width=36
    camera.lens=36/(2*(16/9)*math.tan(math.radians(30)))
    camera.clip_start=.05
    camera.clip_end=14500
    cam=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(cam)
    cam.location=eyes
    cam.rotation_euler=(forward-Vector((0,0,math.tan(math.radians(3))))).to_track_quat('-Z','Y').to_euler()
    scene.camera=cam
    bpy.context.view_layer.update()
    strip,=[o for o in layer.objects if o.name.startswith('Fork strip')]
    text,=[o for o in layer.objects if o.type=='FONT' and o.data.body.startswith('FACING ')]
    assert text.data.body==rows[-1][18]
    size=[]
    for o in layer.objects:
        corners=([o.matrix_world@Vector(t) for t in o.bound_box] if o.type=='FONT' else
                 [o.matrix_world@v.co for v in o.data.vertices])
        points=[world_to_camera_view(scene,cam,p) for p in corners]
        assert all(.018<v.x<.982 and .018<v.y<.982 and v.z>0 for v in points),(label,o.name,points)
        if o.type=='FONT':
            size.append((max(p.y for p in points)-min(p.y for p in points))*810)
        if o==text:
            centre=sum((strip.matrix_world@v.co for v in strip.data.vertices),Vector())/len(strip.data.vertices)
            assert max(abs((p-centre).dot(xyz(row[5:8]))) for p in corners)<.525,label
            assert max(abs(p.z-centre.z) for p in corners)<.03,label
    assert len(size)==4 and min(size)>21,size
    print('CHECK',label,'CP%02d'%cp,'height %.1f'%(foot.z+5649.),'min px %.2f'%min(size),text.data.body,flush=True)
    for suffix in ('','map'):
        key=label+suffix
        if key not in args or check:continue
        layer.hide_render=layer.hide_viewport=not suffix
        scene.render.filepath=str(dest/('Kagami-M38-'+key+'.png'))
        print('EYE',key,'1.60 m',flush=True)
        bpy.ops.render.render(write_still=True)
        assert Path(scene.render.filepath).stat().st_size>32768
    layer.hide_render=layer.hide_viewport=True
print('PASS',len(args),'junction frames with real map positions and 60 degree vertical FOV.',flush=True)
