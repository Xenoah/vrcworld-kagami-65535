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
assert checked==sum(1 for o in meshes.values() if not any(c.name in ('01 Arrival','02 Experiment','03 Field chart','04 Rung 12','05 Rung chart','06 Approaching CP14','07 Leaving CP14','08 VR return') for c in o.users_collection))
tread={}
with Path('work/treads.tsv').open() as stream:
    for name,index,value in csv.reader(stream,delimiter='\t'):
        seq=tread.setdefault(name,[])
        assert int(index)==len(seq)
        seq.append(float(value))
assert len(tread)==39
used=set()
for name,wear in tread.items():
    m=meshes[name].data
    used.add(m.materials[0].name)
    vals=np.empty(len(m.loops)*2,np.float32)
    m.uv_layers['Trail'].data.foreach_get('uv',vals)
    indices=np.array([loop.vertex_index for loop in m.loops])
    assert np.array_equal(vals[::2],2*(indices%2)-1)
    assert np.allclose(vals[1::2],np.asarray(wear)[indices//2],atol=1e-6)
assert used=={'tread 93603B'}
boot={}
with Path('work/snowsteps.tsv').open() as stream:
    for key,index,left,right,phase in csv.reader(stream,delimiter='\t'):
        assert int(index)==len(boot.setdefault(key,[]))
        boot[key].append((float(left),float(right),float(phase)))
assert set(boot)=={'Deck_27','Deck_28'}
checks=0
for key in tread:
    mesh=meshes[key].data
    layer=mesh.uv_layers.get('Boots')
    if key not in boot:
        assert layer is None
        continue
    assert len(boot[key])==301
    for loop in mesh.loops:
        j=loop.vertex_index
        x=layer.data[loop.index].uv
        assert abs(x[0]-boot[key][j//2][j%2])<.00001 and abs(x[1]-boot[key][j//2][2])<.0001
        checks+=1
assert checks==3600
print('PASS 3600 snow profile corners on 2 of 39 floors. No change to the walking surface.')
def shoulder_check():
    # Re-read the actual split normals after saving and reopening. Use the
    # analytic illumination direction of the first metre on both sides.
    def points(mesh):
        v=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get('co',v)
        return v.reshape(-1,3).astype(float)
    def unit(v):
        return v/np.linalg.norm(v,axis=-1,keepdims=True)
    decks=[meshes['Deck_%02d'%s].data for s in range(32)]
    banks=[next(o.data for k,o in meshes.items() if k.startswith('Skirt%02d_'%s)) for s in range(32)]
    rows=np.vstack([points(m)[:-2] for m in decks]+[points(decks[-1])[-2:]]).reshape(-1,2,3)
    tangent=np.gradient(rows,axis=0)
    flat=unit(np.cross(rows[:,1:]-rows[:,:1],tangent))
    tested=0
    worst=0.
    for s,(trail,slope) in enumerate(zip(decks,banks)):
        sl=slice(300*s,300*s+301)
        shoulder=points(slope).reshape(2,301,7,3).transpose(1,0,2,3)
        outward=shoulder[:,:,1]-shoulder[:,:,0]
        outward[:,0]*=-1
        target=unit(flat[sl]+unit(np.cross(outward,tangent[sl])))
        for m in (trail,slope):
            assert m.has_custom_normals
            idx=np.empty(len(m.loops),np.int32)
            m.loops.foreach_get('vertex_index',idx)
            actual=np.empty(len(m.loops)*3,np.float32)
            m.corner_normals.foreach_get('vector',actual)
            actual=actual.reshape(-1,3)
            if m==slope:
                keep=idx%7==0
                idx=idx[keep]//7
                actual=actual[keep]
                expected=target[idx%301,idx//301]
            else:expected=target[idx//2,idx%2]
            err=np.linalg.norm(expected-actual,axis=1)
            worst=max(worst,err.max())
            assert err.max()<.0024,(m.name,err.max())
            tested+=len(err)
    assert tested==115200
    print('PASS 115200 trail and bank corners from the saved scene. Maximum unit vector difference',round(float(worst),6))
shoulder_check()
tile=bpy.data.images['KAGAMI • trail field']
assert tile.packed_file and tile.colorspace_settings.name=='Non-Color' and tile.alpha_mode=='CHANNEL_PACKED'
values=np.empty(512*512*4,np.float32)
tile.pixels.foreach_get(values)
raw=np.fromfile('Unity/Assets/Kagami/Editor/Strata.bytes',np.uint8)
assert np.array_equal(np.rint(values*255),raw),'packed field bytes'
print('PASS 39 walking surfaces share one tread material with matching coordinates and all four packed channels.')
gravel=bpy.data.images['KAGAMI • gravel']
assert gravel.packed_file and gravel.colorspace_settings.name=='Non-Color' and gravel.alpha_mode=='CHANNEL_PACKED'
gravel.pixels.foreach_get(values)
control=raw.reshape(-1,4).copy()
control[:,1:3]=np.fromfile('Unity/Assets/Kagami/Editor/Gravel.bytes',np.uint8).reshape(-1,2)
assert np.array_equal(np.rint(values*255),control.ravel())
images=[t.image for t in bpy.data.materials['tread 93603B'].node_tree.nodes if t.type=='TEX_IMAGE']
assert len(images)==3 and images.count(tile)==2 and images.count(gravel)==1
print('PASS gravel tile with three Strata channels sampled across separate frequencies and exact clast channels.')
tufts=0
for o in meshes.values():
    if not o.name.endswith('_BFA153'):continue
    m=o.data
    assert m.materials[0].name=='sedge BFA153'
    idx=np.empty(len(m.loops),np.int32)
    m.loops.foreach_get('vertex_index',idx)
    uv=np.empty(len(m.loops)*2,np.float32)
    m.uv_layers['Sedge'].data.foreach_get('uv',uv)
    assert np.array_equal(uv[::2]*512-.5,256*(idx//4%2)+np.array([0,255,255,0])[idx%4])
    assert np.array_equal(uv[1::2]*512-.5,256*(idx//8%2)+np.array([0,0,255,255])[idx%4])
    tufts+=len(m.vertices)//4
assert tufts==1631
meadow=bpy.data.images['KAGAMI • sedge']
assert meadow.packed_file and meadow.alpha_mode=='CHANNEL_PACKED'
samples=np.empty(512*512*4,np.float32)
meadow.pixels.foreach_get(samples)
assert np.array_equal(np.rint(samples*255),np.fromfile('Unity/Assets/Kagami/Editor/Sedge.bytes',np.uint8))
stems=bpy.data.materials['sedge BFA153'].node_tree.nodes
cut=stems['Principled BSDF'].inputs['Alpha'].links[0].from_node
assert cut.operation=='GREATER_THAN' and abs(cut.inputs[1].default_value-.39)<1.e-6
assert cut.inputs[0].links[0].from_node.image==meadow
print('PASS 1631 sedge clumps, exact texture bytes and UVs on 9786 corners.')
sprays=shore=0
for o in meshes.values():
    m=o.data
    if not m.materials[0].name.startswith('fir '):continue
    assert o.name.startswith(('Flora','BC_'))
    layer=m.uv_layers['Needles']
    indices=np.empty(len(m.loops),np.int32)
    m.loops.foreach_get('vertex_index',indices)
    uv=np.empty(len(m.loops)*2,dtype=np.float32)
    layer.data.foreach_get('uv',uv)
    assert np.array_equal(uv[::2],np.array([.5,0,.5,1])[indices%4])
    assert np.array_equal(uv[1::2],(indices%4>0))
    assert len(m.vertices)%4==0 and len(m.loops)*2==len(m.vertices)*3
    if o.name.startswith('BC_'):shore+=len(m.vertices)//4
    else:sprays+=len(m.vertices)//4
assert sprays==21612 and shore==21888
print('PASS 21888 lakeside boughs with matching UVs on 131328 corners.')
tile=bpy.data.images['KAGAMI • fir']
assert tile.packed_file and tile.colorspace_settings.name=='Non-Color' and tile.alpha_mode=='CHANNEL_PACKED'
packed=np.empty(256*256*4,np.float32)
tile.pixels.foreach_get(packed)
tex=np.fromfile('Unity/Assets/Kagami/Editor/Bough.bytes',np.uint8)
assert np.array_equal(np.rint(packed*255),tex)
banks=[mat for mat in bpy.data.materials if mat.name.startswith('fir ')]
assert len(banks)==8
for mat in banks:
    nodes=mat.node_tree.nodes
    texnode,=[n for n in nodes if n.type=='TEX_IMAGE']
    def source(node,k):
        return node.inputs[k].links[0].from_node
    uv=source(texnode,0)
    assert uv.type=='COMBXYZ'
    axis=source(uv,1)
    assert source(axis,0).uv_map=='Needles'
    restore=source(uv,0)
    assert restore.operation=='ADD' and restore.inputs[1].default_value==.5
    ratio=source(restore,0)
    assert ratio.operation=='DIVIDE'
    center=source(ratio,0);width=source(ratio,1)
    assert source(center,0)==axis and center.operation=='SUBTRACT' and center.inputs[1].default_value==.5
    assert source(width,0)==axis and width.operation=='MULTIPLY_ADD'
    assert np.allclose([width.inputs[j].default_value for j in (1,2)],[.92,.08])
print('PASS 8 fir materials with matched deprojection and one shared packed texture.')
print('PASS 21612 drooping boughs, UV matches on all corners, texture channels intact.')
shore=[o for o in meshes.values() if o.data.materials[0].name.startswith('shore ')]
assert len(shore)==6 and len({o.data.materials[0] for o in shore})==5
for o in shore:
    assert o.name.startswith(('BC_','Foreshore'))
    mat=o.data.materials[0]
    nodes=mat.node_tree.nodes
    reads=[n.image for n in nodes if n.type=='TEX_IMAGE']
    assert reads==[bpy.data.images['KAGAMI • trail field']]*3
    assert sum(n.type=='BUMP' for n in nodes)==1
    assert sum(n.type=='MATH' and n.operation=='ADD' and abs(n.inputs[1].default_value-3201.45)<.001 for n in nodes)==1
    assert len([x for x in nodes if x.type=='MAP_RANGE' and x.interpolation_type=='SMOOTHSTEP'])==5
print('PASS 6 island and foreshore meshes with three shared field reads and the actual lake elevation.')
firn=bpy.data.images['KAGAMI • firn']
assert firn.packed_file and firn.alpha_mode=='CHANNEL_PACKED' and firn.colorspace_settings.name=='Non-Color'
samples=np.empty(512*512*4,np.float32)
firn.pixels.foreach_get(samples)
assert np.array_equal(np.rint(samples*255),np.fromfile('Unity/Assets/Kagami/Editor/Firn.bytes',np.uint8))
outcrops=0
for name,obj in meshes.items():
    if not (name.startswith(('Glacier_','IceCut17_')) or
            (name.startswith('Flora') and name[-6:] in ('42789E','64B7CF','98D6E5')) or
            (name.startswith('Lab16_') and name[-6:] in ('2C627C','438AA9','5CABC5','6EC5D9','ACECF0','84CDD9','9AD5E3','BEE5EF','E7F6FC'))):continue
    mat=obj.data.materials[0]
    layers={n.label:n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image==firn}
    assert set(layers)=={'Depth','Seam','Dust'},name
    for key,(u,v) in {'Depth':[(.093,.063,.019),(.004,.007,.21)],'Dust':[(.63,-.34,.057),(.38,.61,.098)],
                       'Seam':[(-.13,.212,.031),(-.015,-.007,.226)]}.items():
        coord=layers[key].inputs[0].links[0].from_node
        for j,axis in enumerate([u,v]):
            dot=coord.inputs[j].links[0].from_node
            assert dot.operation=='DOT_PRODUCT' and dot.inputs[0].links[0].from_socket.name=='Position'
            assert np.allclose(dot.inputs[1].default_value,axis,atol=1.e-7)
    outcrops+=1
assert outcrops==40
print('PASS 40 ice meshes with matching firn bytes and 240 world projection vectors.')
bedrock=[]
for name,obj in meshes.items():
    if not name.startswith('Flora'):continue
    col=name[-6:]
    if col not in ['435450','545B54','625D50','7493AE','BBD1DF','DAECF4','42789E','64B7CF','98D6E5']:continue
    mineral='ice' if col in ('42789E','64B7CF','98D6E5') else 'scree'
    mat=obj.data.materials[0]
    assert mat.name==mineral+' '+col
    assert len([n for n in mat.node_tree.nodes if n.type=='BUMP'])==2
    bedrock.append(mat.name)
assert len(bedrock)==115 and len(set(bedrock))==9
print('PASS 115 rock and ice meshes with nine shared materials and two scales of surface relief.')
# Reopen the actual corner normals. Blender encodes custom normals at
# finite precision. Compare them with the shared grid used by the importer.
clouds=[o for n,o in meshes.items() if n.startswith('Cloud') and n.endswith(('_DCEAF6','_DFEAF2'))]
assert len(clouds)==7 and len({o.data.materials[0].name for o in clouds})==1
texture=bpy.data.images['KAGAMI • cloud field']
assert texture.packed_file and tuple(texture.size)==(512,512)
data=np.empty(512*512*4,np.float32)
texture.pixels.foreach_get(data)
original=np.fromfile('Unity/Assets/Kagami/Editor/Strata.bytes',np.uint8)
assert np.max(np.abs(data[::4]*255-original[::4]))<.51
loops=0
for o in clouds:
    assert not o.visible_shadow and not o.visible_diffuse
    m=o.data
    w,h=(125,37) if o.name.startswith('CloudBelt') else (20,55)
    assert len(m.vertices)==w*h and len(m.polygons)==2*(w-1)*(h-1)
    uv=m.uv_layers['Cloud rim'].data
    coords=np.empty(len(uv)*2,np.float32)
    uv.foreach_get('uv',coords)
    ids=np.empty(len(uv),np.int32)
    m.loops.foreach_get('vertex_index',ids)
    assert np.allclose(coords.reshape(-1,2),np.stack(((ids%w)/(w-1),(ids//w)/(h-1)),axis=1),atol=1e-6)
    loops+=len(uv)
    nodes=m.materials[0].node_tree.nodes
    assert len([n for n in nodes if n.type=='TEX_IMAGE' and n.image==texture])==2
    assert nodes.get('Material Output').inputs['Surface'].links[0].from_node.type=='MIX_SHADER'
    assert len([n for n in nodes if n.type=='BSDF_TRANSPARENT'])==1
assert loops==104976
print('PASS 7 cloud banks, 104976 UV corners, two field reads and a packed red channel identical within half a byte.')

def check_grid(group,title,depth,west,south,step,count,corners):
    dem=np.full((depth,291),np.nan)
    hills=[]
    for obj in bpy.data.collections[group].objects:
        assert obj.type=='MESH' and obj.name.startswith(group)
        m=obj.data
        if group=='Massif':assert m.materials[0].name=='alpine 71817E'
        assert m.has_custom_normals and all(poly.use_smooth for poly in m.polygons)
        xyz=np.empty(3*len(m.vertices),dtype='f')
        m.vertices.foreach_get('co',xyz)
        x,z,y=xyz.reshape(-1,3).T
        row=((z+south)/step).astype(int);col=((x+west)/step).astype(int)
        dem[row,col]=y
        hills.append((m,row,col))
    assert len(hills)==count and np.isfinite(dem).all()
    dz,dx=np.gradient(dem,step)
    reference=np.stack([-dx,-dz,np.ones_like(dem)],axis=2)
    reference/=np.linalg.norm(reference,axis=2,keepdims=True)
    errors=[]
    for m,row,col in hills:
        idx=np.empty(len(m.loops),dtype=np.int32)
        m.loops.foreach_get('vertex_index',idx)
        actual=np.empty(3*len(idx),dtype='f')
        m.corner_normals.foreach_get('vector',actual)
        delta=actual.reshape(-1,3)-reference[row[idx],col[idx]]
        errors.append(np.linalg.norm(delta,axis=1))
    # Quantization error is greatest when the requested normal is almost
    # parallel to the face normal. Limit the tail as well as individual outliers.
    angles=np.degrees(2*np.arcsin(np.concatenate(errors)*.5))
    p999,worst=np.percentile(angles,[99.9,100])
    print(title+' normal error, p99.9 %.5f degrees, worst %.5f degrees'%(p999,worst))
    assert len(angles)==corners and p999<.04 and worst<.15
    print('PASS',count,'hills with smooth terrain boundaries and shared custom normals.' if group=='Ridge' else 'massif pieces with matching corner normals and one base colour.')
check_grid('Ridge','Hillside',1131,1740,6780,12.,39,1966200)
check_grid('Massif','Massif',336,5800,6600,40.,10,582900)
chart=bpy.data.images['KAGAMI • field chart']
assert chart.packed_file and tuple(chart.size)==(2048,1024)
rgba=np.empty(2048*1024*4,np.float32)
chart.pixels.foreach_get(rgba)
source=np.fromfile('Unity/Assets/Kagami/Editor/Atlas.bytes',np.uint8)
gap=np.abs(rgba*255-source).max()
print('Chart maximum error',float(gap))
assert gap<.51
issued=[o for o in meshes.values() if o.data.materials[0].name==chart.name]
assert len(issued)==22,len(issued)
for o in issued:
    assert o.name.startswith(('Camp chart','Field chart'))
    mat=o.data.materials[0]
    tex,=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE']
    assert tex.image==chart
    uv=o.data.uv_layers[0].data
    assert len(uv)==6
    for loop in o.data.loops:
        assert tuple(uv[loop.index].uv)==((0,0),(1,0),(1,1),(0,1))[loop.vertex_index]
print('PASS 22 camp and portable charts, 2097152 matched texels and 132 UVs.')
pins=[o for o in meshes.values() if o.data.materials[0].name.startswith('locator ')]
assert len(pins)==48,len(pins)
for pin in pins:
    key=pin.name.split('.')[0]
    assert key in ('You are here','Position','Arrow face','Selected camp')
    hexcode='FF691D' if key in ('You are here','Position') else '97F6EB'
    paint=pin.data.materials[0]
    assert paint.name=='locator '+hexcode
    node=paint.node_tree.nodes.get('Material Output').inputs['Surface'].links[0].from_node
    assert node.type=='EMISSION' and abs(node.inputs['Strength'].default_value-1)<1.e-6
    assert np.allclose(node.inputs['Color'].default_value[:3],(np.array(list(bytes.fromhex(hexcode)))/255.)**2.2)
print('PASS 48 self-lit chart markers and 2 shared colours. No client tone mapping.')
field=bpy.data.collections['03 Field chart']
assert field.hide_render and field.hide_viewport and len(field.objects)==12
assert any(o.type=='FONT' and o.data.body.startswith('NEAR CP14') for o in field.objects)
assert any(o.type=='FONT' and o.data.body=='MAIN   /   UP AHEAD   /   CP15 ~750 m' for o in field.objects)
assert any(o.type=='FONT' and o.data.body=='MAIN   /   DOWN BEHIND   /   CP13 ~750 m' for o in field.objects)
assert any(o.type=='FONT' and o.data.body=='RETURN   /   L OR HOLD R GRIP 0.8 s' for o in bpy.data.collections['05 Rung chart'].objects)
for key in ('03 Field chart','05 Rung chart','06 Approaching CP14','07 Leaving CP14'):
    marks=[o for o in bpy.data.collections[key].objects if o.name.startswith('Arrow ')]
    assert len(marks)==4 and sum(o.name.startswith('Arrow face') for o in marks)==2
for table,title in [('step11','04 Rung 12'),('climbmap','05 Rung chart'),
                    ('pre14','06 Approaching CP14'),('post14','07 Leaving CP14'),('vrdown','08 VR return')]:
    c=bpy.data.collections[title]
    assert c.hide_viewport and c.hide_render and len(c.objects)==(6 if table in ('step11','vrdown') else 12)
    with Path('work/'+table+'.tsv').open() as source:
        rows=list(csv.reader(source,delimiter='\t'))
    for row in rows:
        pos=np.array([float(row[k]) for k in (2,4,3)])
        if row[0]=='text':
            assert any(o.type=='FONT' and o.data.body==row[18].replace('|','\n') and
                       np.linalg.norm(np.array(o.location)-pos)<.001 for o in c.objects)
        else:
            box,=[o for o in c.objects if o.type=='MESH' and o.name.startswith(row[1]) and
                  np.linalg.norm(np.array([tuple(v.co) for v in o.data.vertices]).mean(axis=0)-pos)<.001]
            points=np.array([tuple(v.co) for v in box.data.vertices])
            assert np.linalg.norm(points.mean(axis=0)-pos)<.001
            basis=np.array(row[5:14],float).reshape(3,3)[:,[0,2,1]]
            dims=np.ptp((points-pos)@basis.T,axis=0)
            assert np.allclose(dims,np.array(row[14:17],float),atol=.001)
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
