import bpy,struct
from pathlib import Path
scene=bpy.context.scene
allobjects=scene.objects
meshes={o.name:o for o in allobjects if o.type=='MESH'}
cameras=[o for o in allobjects if o.type=='CAMERA']
assert len([o for o in meshes if o.startswith("Deck_")])==32
assert len(cameras)>=11 and not bpy.data.libraries
checked=0
with Path('Unity/Assets/Kagami/Editor/Park.bytes').open('rb') as f:
    assert f.read(4)==b'KAG1'
    while h:=f.read(54):
        name,col,n,k=struct.unpack('<40s6sii',h)
        name=name.decode().strip(chr(0))
        mesh=meshes[name].data
        assert len(mesh.polygons)==k and len(mesh.vertices)==n
        if name.startswith("Deck_"):
            for i,(x,y,z) in enumerate(struct.iter_unpack('<fff',f.read(12*n))):
                assert tuple(mesh.vertices[i].co)==(x,z,y)
            for i,(a,b,c) in enumerate(struct.iter_unpack('<iii',f.read(12*k))):
                assert tuple(mesh.polygons[i].vertices)==(a,c,b)
        else:f.seek((n+k)*12,1)
        checked+=1
assert checked==sum(1 for o in meshes.values() if not any(c.name in ('01 Arrival','02 Experiment') for c in o.users_collection))
assert scene.camera.name=='00 • First waypoint'
for title,hidden in [('01 Arrival',False),('02 Experiment',True)]:
    collection=bpy.data.collections[title]
    assert collection.hide_viewport==collection.hide_render==hidden
    text=[o.data.body for o in collection.objects if o.type=='FONT']
    assert ('REPLY SENT' in text)==hidden
    assert any('OPEN RECEIVER' in s for s in text)==(not hidden)
    print('POSE',title,len(collection.objects),'objects',len(text),'labels')
assert any(area.spaces.active.region_3d.view_perspective=='CAMERA' for area in bpy.context.screen.areas if area.type=='VIEW_3D')
assert not any(im.source=='FILE' and im.filepath and not im.packed_file for im in bpy.data.images)
print('ENTRY',scene.camera.name,'no linked libraries or missing file textures')
print('PASS Blender',bpy.app.version_string,'reopened',checked,'meshes and',len(cameras),'cameras, 32 walking meshes exactly matched')
print('Camera views',', '.join(c.name for c in cameras))
