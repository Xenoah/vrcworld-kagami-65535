"""Check the eye height, floor, readout framing and radio rows in the saved study.
Run in Blender after Tests/blender_entry.py. The file is never saved here.
"""
import bpy,csv
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
assert s.render.resolution_y>=720
rows=list(csv.reader(Path('Unity/Assets/Kagami/Editor/Stations.csv').open()))[1:]
labels=['REPLY SENT','HEAD 5 m','UPWIND','CLOUD BASE','TRAPPED AIR','SHADE CLOSED','RELAY   /','SLOPE RANGE','BLUE  /']
ground=[BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(f.vertices) for f in o.data.polygons])
        for o in s.objects if o.name.startswith('Deck_')]
for title,hide in [('01 Arrival',True),('02 Experiment',False)]:
    c=bpy.data.collections[title]
    c.hide_viewport=c.hide_render=hide
bpy.context.view_layer.update()
def project(camera,points):
    screen=[world_to_camera_view(s,camera,p) for p in points]
    assert all(v.z>0 for v in screen),camera.name
    for v in screen:assert .01<v.x<.99 and .01<v.y<.99,(camera.name,tuple(v))
    return (max(v.y for v in screen)-min(v.y for v in screen))*s.render.resolution_y
def local(q,cp):
    r=list(map(float,rows[cp]));d=q-Vector((r[1],r[3],r[2]))
    return Vector((d.x*r[6]-d.y*r[5],d.x*r[5]+d.y*r[6],d.z))
for i,name in enumerate(labels):
    cp=i*4
    cam=s.objects['%02d • Visitor'%cp]
    pos=local(cam.location,cp)
    assert 1.4<pos.z<1.7,(cp,pos)
    if cp==32:
        assert abs(pos.x+22)<5.6 and abs(pos.y+35)<3
    else:
        feet=[b.ray_cast(cam.location,Vector((0,0,-1)),2)[3] for b in ground]
        assert any(h and abs(h-pos.z)<.02 for h in feet),(cp,pos)
    match=[o for o in c.objects if o.type=='FONT' and o.data.body.startswith(name)]
    assert len(match)==1,(cp,name)
    text=match[0]
    corners=[text.matrix_world@Vector(q) for q in text.bound_box]
    project(cam,corners)
    # Measure the shorter projected vertical edge. A tilted baseline across
    # the entire text block can exaggerate the apparent line height.
    box=text.bound_box
    height=min(project(cam,[text.matrix_world@Vector(q) for q in box if abs(q[0]-x)<1e-5])
               for x in [min(q[0] for q in box),max(q[0] for q in box)])/len(text.data.body.splitlines())
    print('CP%02d eye %.3f m, display %.1f px per line at %d px'%(cp,pos.z,height,s.render.resolution_y))
    assert height>8
for cam in [s.objects['24 • Visitor'],s.objects['24 • relay']]:
    r=list(map(float,rows[24]))
    outline=[Vector((r[1]+a*r[6]+.528*r[5],r[3]+.528*r[6]-a*r[5],z+r[2]))
             for a in [5.375,6.785] for z in [.935,2.485]]
    assert project(cam,outline)>190
print('PASS visitor eyes and nine projected readouts plus both radio views. Blender bounds only, no HMD or contrast estimate.')
# Rig heights are measured against the exported walking meshes after reload.
branches=[BVHTree.FromPolygons([v.co[:] for v in o.data.vertices],[list(f.vertices) for f in o.data.polygons])
          for o in s.objects if o.name.startswith('Byway')]
assert len(branches)==3
for prefix,expected,floors in [('Trail ',21,ground),('Branch ',3,branches)]:
    cams=[o for o in s.objects if o.type=='CAMERA' and o.name.startswith(prefix)]
    assert len(cams)==expected,(prefix,len(cams))
    for cam in cams:
        assert abs(cam.data.lens-22)<.001 and cam.data.sensor_width==36
        heights=[t.ray_cast(cam.location,Vector((0,0,-1)),1.7)[3] for t in floors]
        assert any(h and abs(h-1.6)<.01 for h in heights),(cam.name,heights)
print('PASS 21 primary trail views and 3 fork views at 1.60 m, 22 mm lens.')
# Project physical and personal sheets from the exported camera rigs.
for key in range(0,33,4):
    cam=s.objects['%02d • Camp map'%key]
    with Path('work/layout.tsv').open() as table:
        row=[r for r in csv.reader(table,delimiter='\t') if r[0]=='atlas'][key//4]
    def xyz(a):return Vector((float(a[0]),float(a[2]),float(a[1])))
    assert abs(cam.location.z-float(rows[key][2])-1.60)<.002
    corners=[xyz(row[2:5])+a*xyz(row[5:8])+b*xyz(row[8:11]) for a in (-1.34,1.34) for b in (-.67,.67)]
    assert project(cam,corners)>360
field=bpy.data.collections['03 Field chart']
cam=s.objects['14 • Field chart']
assert abs(cam.location.z-float(rows[14][2])-1.60)<.002
sheet,=[o for o in field.objects if o.name.startswith('Field chart')]
corners=[v.co.copy() for v in sheet.data.vertices]
def verify_chart_origin(corners,cam,scale):
    offset=(sum(corners,Vector())*.25-cam.location)/scale
    assert abs(offset.z-.018)<.001,tuple(offset)
    assert abs(offset.xy.length-.82)<.001,tuple(offset)
verify_chart_origin(corners,cam,1.)
assert project(cam,corners)>375
lower,=[o for o in field.objects if o.name.startswith('Descent strip')]
assert project(cam,[v.co for v in lower.data.vertices])>32
print('PASS nine topographic boards and a CP14 field chart at 1.60 m. Framing only.')
original=None
for title,key,lead in [('06 Approaching CP14','pre14',-.10),('07 Leaving CP14','post14',.10)]:
    layer=bpy.data.collections[title]
    cam=s.objects['14 • '+key]
    offset=local(cam.location,14)
    assert abs(offset.z-1.6)<.002 and abs(offset.y-lead)<.002
    sheet,=[o for o in layer.objects if o.name.startswith('Field chart')]
    corners=[v.co.copy() for v in sheet.data.vertices]
    if original is None:
        original=corners
        verify_chart_origin(corners,cam,1.)
    else:
        assert max((v-q).length for v,q in zip(original,corners))<.001
    assert project(cam,corners)>300
    for label in ('Trail strip','Descent strip'):
        strip,=[o for o in layer.objects if o.name.startswith(label)]
        assert project(cam,[v.co for v in strip.data.vertices])>21
    caption=[o.data.body for o in layer.objects if o.type=='FONT']
    assert len(caption)==3
    match='UP AHEAD' if key=='pre14' else 'DOWN BEHIND'
    assert any(match in line and line.endswith('CP14 <5 m') for line in caption),caption
print('PASS CP14 approach and exit cameras 0.20 m apart, stationary paper and both directions framed.')
# All crossing cameras stand on the actual final approaches.
for key,cp,end in [('bridge',17,'A'),('return',17,'B'),('cliff',19,'A'),('lip',19,'B')]:
    cam=s.objects['%02d • '%cp+key]
    pad,=[o for o in s.objects if o.name.startswith('Pass%d%s_'%(cp,end))]
    path=BVHTree.FromPolygons([v.co[:] for v in pad.data.vertices],[list(f.vertices) for f in pad.data.polygons])
    distance=path.ray_cast(cam.location,Vector((0,0,-1)),1.7)[3]
    assert distance and abs(distance-1.60)<.002,(cam.name,distance)
    print('PASS',cam.name,'height %.3f m'%distance)
print('PASS four landing camera heights on matching mesh triangles.')
# Check the observer's foot on a visible rung and the invisible bridge.
with Path('work/layout.tsv').open() as table:
    row,=[q for q in csv.reader(table,delimiter='\t') if q[1]=='Ice crossing']
cam=s.objects['17 • midspan']
foot=xyz(row[2:5])+xyz(row[8:11])*(.5*float(row[15]))
eye=foot+.322*xyz(row[5:8])-1.395*xyz(row[11:14])+Vector((0,0,1.60))
assert (cam.location-eye).length<.001 and abs(cam.data.lens-17.537)<.001
mesh=s.objects['Cross17_283A43'].data
pad=BVHTree.FromPolygons([v.co[:] for v in mesh.vertices],[list(f.vertices) for f in mesh.polygons])
for a in (-.13,0,.13):
    for b in (-.012,0,.012):
        ray=cam.location+a*xyz(row[5:8])+b*xyz(row[11:14])
        distance=pad.ray_cast(ray,Vector((0,0,-1)),1.7)[3]
        assert distance and abs(distance-1.60)<.001
print('PASS midspan 1.60 m eye above the eleventh tread and bridge box, nine contacts.')
# Check the close approach independently of the original four landing views.
pad,=[o for o in s.objects if o.name.startswith('Pass19A_')]
path=BVHTree.FromPolygons([v.co[:] for v in pad.data.vertices],[list(f.vertices) for f in pad.data.polygons])
cam=s.objects['19 • steps']
assert abs(path.ray_cast(cam.location,Vector((0,0,-1)),1.7)[3]-1.60)<.002
for obj in bpy.data.collections['02 Experiment'].objects:
    if obj.name.startswith(('Cross Pass19A','Steps Pass19A')):
        assert project(cam,[v.co for v in obj.data.vertices])>55
flight=bpy.data.collections['04 Rung 12']
plate,=[o for o in flight.objects if o.name.startswith('Foot plate')]
support=BVHTree.FromPolygons([v.co[:] for v in plate.data.vertices],[list(f.vertices) for f in plate.data.polygons])
for key in ('rung','rungout','rungmap'):
    eye=s.objects['19 • '+key].location
    assert abs(support.ray_cast(eye,Vector((0,0,-1)),1.7)[3]-1.60)<.002
for group,part,key,minimum in [('04 Rung 12','Rung gauge','rung',125),('05 Rung chart','Field chart','rungmap',370),
                               ('05 Rung chart','Trail strip','rungmap',32),
                               ('05 Rung chart','Descent strip','rungmap',32)]:
    panel,=[o for o in bpy.data.collections[group].objects if o.name.startswith(part)]
    if part=='Field chart':
        verify_chart_origin([v.co.copy() for v in panel.data.vertices],s.objects['19 • '+key],.715)
    size=project(s.objects['19 • '+key],[v.co for v in panel.data.vertices])
    print(part,'%.1f px'%size)
    assert size>minimum
print('PASS approach and three visitor views at rung 12, 1.60 m eye and chart framing.')

# Test the device-specific counter on the actual 12th step with the paper
# closed. Eye offsets use the camera's horizontal axis at 64 mm spacing.
for key,group,h,legend in [('ahead','04 Rung 12',1.6,'UP   12 / 24|K   NEXT|L   BACK'),
                           ('lowstep','08 VR return',1.1,'DOWN   12 / 24|R TAP   NEXT|HOLD 0.8s   BACK')]:
    cam=s.objects['19 • '+key]
    assert abs(support.ray_cast(cam.location,Vector((0,0,-1)),2)[3]-h)<.001
    assert abs(cam.data.lens-17.537)<.001
    layer=bpy.data.collections[group]
    layer.hide_viewport=False
    bpy.context.view_layer.update()
    gauge,=[o for o in layer.objects if o.name.startswith('Rung gauge')]
    word,=[o for o in layer.objects if o.type=='FONT']
    assert word.data.body==legend.replace('|','\n')
    board=[v.co for v in gauge.data.vertices]
    bounds=[word.matrix_world@Vector(q) for q in word.bound_box]
    basis=word.matrix_world.to_3x3()
    # The panel is turned by 20 degrees. Check the margins in its own basis.
    for a in (0,1):
        axis=basis.col[a].normalized()
        rim=[p.dot(axis) for p in board]
        lettering=[p.dot(axis) for p in bounds]
        assert min(lettering)-min(rim)>.014 and max(rim)-max(lettering)>.014,(key,a,rim,lettering)
    horizontal=cam.matrix_world.to_3x3().col[0]
    for offset in (-.032,0.,.032):
        height=project(cam,[p-horizontal*offset for p in board])
        assert height>135,(key,height)
        assert project(cam,[p-horizontal*offset for p in bounds])>70
    layer.hide_viewport=True
    print('CP19',key,'eye',h,'m. Label:',legend)
print('PASS 6 desktop and seated VR projections of the rung counter, 64 mm spacing. Model font only.')

# Both lake views are on the real, flat apron in front of the rail.
with Path('work/layout.tsv').open() as h:
    apron,=[line for line in csv.reader(h,delimiter='\t') if line[1]=='Apron' and float(line[3])<-3000]
u,v,w=map(float,apron[2:5])
right,up,ahead=[float(x)*.5 for x in apron[14:17]]
for key in ('cove','banks'):
    cam=s.objects['00 • '+key]
    x,y,z=cam.location
    assert abs(z-v-up-1.6)<.002
    assert abs(x-u)<right-.5 and abs(y-w)<ahead-.5
    assert abs(local(cam.location,0).x)<12.3 and -6.65<local(cam.location,0).y<-5.8
print('PASS both lake cameras 1.60 m above the camp apron with 0.5 m edge reserve.')

# Coarse sight check of the immediate pier, island group and lake only.
# Include the complete opaque outlines of needle cards at all samples.
verts=[];faces=[];tag=[]
for o in s.objects:
    if o.type!='MESH' or not o.name.startswith(('BC_','Pier_','Lake','Foreshore','Deck_00')):continue
    begin=len(verts)
    verts.extend([o.matrix_world@v.co for v in o.data.vertices])
    faces.extend([tuple(i+begin for i in f.vertices) for f in o.data.polygons])
    mat=o.data.materials[0].name
    tag.extend([mat.split(' ')[0]]*len(o.data.polygons))
bank=BVHTree.FromPolygons(verts,faces)
for key in ('cove','banks','cedar'):
    cam=s.objects['00 • '+key]
    rot=cam.matrix_world.to_quaternion()
    wet=rock=lake=0
    for j in range(54):
        for i in range(96):
            unit=cam.data.sensor_width/96
            d=rot@Vector(((i-47.5)*unit,(j-26.5)*unit,-cam.data.lens))
            hit,normal,index,distance=bank.ray_cast(cam.location,d.normalized(),300)
            if index is None:continue
            if tag[index]=='shore':
                rock+=1
                if 0<=hit.z+3201.45<.76:wet+=1
            if tag[index]=='water':lake+=1
    print('Near bank',key,'of 5184 rays, rock',rock,'wet margin',wet,'lake',lake)
    assert rock>500 and wet>60 and lake>30
    if key!='cedar':assert wet>180 and lake>1500
print('PASS 15552 bank sight samples at three eyes. Opaque needle cards and local shore geometry only.')

# Exercise both states of CP00 against the actual static mesh and layout boxes.
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trailhead
trailhead.check()
import icecore
icecore.check()
import starchart
starchart.check()
import readouts
readouts.readouts()
