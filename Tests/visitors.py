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
