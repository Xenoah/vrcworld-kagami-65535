import bpy,struct,csv
import numpy as np
from collections import Counter
from pathlib import Path
scene=bpy.context.scene
allobjects=scene.objects
meshes={o.name:o for o in allobjects if o.type=='MESH'}
cameras=[o for o in allobjects if o.type=='CAMERA']
assert len([o for o in meshes if o.startswith("Deck_")])==32
assert len(cameras)>=11 and not bpy.data.libraries
checked=vertices=triangles=0
with Path('Unity/Assets/Kagami/Editor/Park.bytes').open('rb') as f:
    assert f.read(4)==b'KAG1'
    while h:=f.read(54):
        name,col,n,k=struct.unpack('<40s6sii',h)
        name=name.decode().strip(chr(0))
        mesh=meshes[name].data
        assert len(mesh.polygons)==k and len(mesh.vertices)==n
        # Compare every raw mesh before photography-only bevel modifiers.
        points=np.empty(n*3,np.float32)
        loops=np.empty(k*3,np.int32)
        mesh.vertices.foreach_get('co',points)
        mesh.loops.foreach_get('vertex_index',loops)
        src=np.frombuffer(f.read(n*12),'<f4').reshape(n,3)
        tri=np.frombuffer(f.read(k*12),'<i4').reshape(k,3)
        assert np.array_equal(points.reshape(n,3),src[:,[0,2,1]]),name
        assert np.array_equal(loops.reshape(k,3),tri[:,[0,2,1]]),name
        assert meshes[name].matrix_world.is_identity,name
        checked+=1;vertices+=n;triangles+=k
assert checked==sum(1 for o in meshes.values() if not any(c.name in ('01 Arrival','02 Experiment','03 Field chart') for c in o.users_collection))
field=bpy.data.collections['03 Field chart']
assert field.hide_render and field.hide_viewport and len(field.objects)==6
assert any(o.type=='FONT' and o.data.body.startswith('NEAR CP14') for o in field.objects)
assert any(o.type=='FONT' and o.data.body=='MAIN   /   UP AHEAD   /   CP15 ~750 m' for o in field.objects)
assert scene.camera.name=='00 • First waypoint'
for title,hidden in [('01 Arrival',False),('02 Experiment',True)]:
    collection=bpy.data.collections[title]
    assert collection.hide_viewport==collection.hide_render==hidden
    text=[o.data.body for o in collection.objects if o.type=='FONT']
    assert ('REPLY SENT' in text)==hidden
    assert any('OPEN RECEIVER' in s for s in text)==(not hidden)
    table=Path('work/active.tsv' if hidden else 'work/layout.tsv')
    with table.open(encoding='utf8') as source:
        rows=list(csv.reader(source,delimiter='\t'))
    labels=[r[18].replace('|','\n') for r in rows if r[0]=='text']
    assert Counter(text)==Counter(labels),title
    expected=[r for r in rows if r[0] not in ['trigger','text'] and r[17]!='-']
    drawn=[o for o in collection.objects if o.type=='MESH']
    assert len(drawn)==len(expected)
    charts=[o for o in drawn if o.name.startswith('Camp chart')]
    assert len(charts)==9
    assert all(len(o.data.uv_layers)==1 and len(o.data.polygons)==2 for o in charts)
    assert bpy.data.images['KAGAMI • field chart'].packed_file
    # Match centres independently of Blender name suffixes or collection order.
    centers=np.array([np.mean([tuple(q.co) for q in o.data.vertices],axis=0) for o in drawn])
    for r in expected:
        goal=np.array(r[2:5],float)[[0,2,1]]
        d=np.linalg.norm(centers-goal,axis=1)
        assert d.min()<.001,(title,r[1],d.min())
        centers[d.argmin()]=np.inf
    print('POSE',title,len(collection.objects),'objects',len(text),'labels')
assert any(area.spaces.active.region_3d.view_perspective=='CAMERA' for area in bpy.context.screen.areas if area.type=='VIEW_3D')
assert not any(im.source=='FILE' and im.filepath and not im.packed_file for im in bpy.data.images)
print('ENTRY',scene.camera.name,'no linked libraries or missing file textures')
print('PASS Blender',bpy.app.version_string,'reopened',checked,'meshes and',len(cameras),'cameras,',vertices,'vertices and',triangles,'triangles exactly matched')
print('Camera views',', '.join(c.name for c in cameras))
