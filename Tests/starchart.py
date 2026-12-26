"""Verify the CP20 star chart from the reopened model and both exported shade positions.
Screen coordinates are analytic. No HMD, anti-aliasing or client occlusion is predicted.
"""
import bpy,csv,sys,math
from pathlib import Path
from itertools import product
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

def check():
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'Generator'))
    import dipper
    field,detail=dipper.plate()
    def unit(star):
        _,a,b=star
        ra=math.radians(a);dec=math.radians(b)
        return [math.cos(dec)*math.cos(ra),math.cos(dec)*math.sin(ra),math.sin(dec)]
    u,v=map(unit,dipper.sky[5::2])
    angle=math.degrees(math.acos(sum(x*y for x,y in zip(u,v))))*60
    assert 11.80<angle<11.82
    scene=bpy.context.scene
    cam=scene.objects['20 • Stars']
    with (root/'Generator/Stations.csv').open() as f:r=list(map(float,list(csv.reader(f))[21]))
    def world(s):return Vector((float(s[0]),float(s[2]),float(s[1])))
    base=world(r[1:4])
    right=Vector((r[6],-r[5],0))
    forward=Vector((r[5],r[6],0))
    def local(q):
        v=q-base
        return Vector((v.dot(right),v.dot(forward),v.z))
    eye=local(cam.location)
    assert (eye-Vector((3.35,-3.03,1.6))).length<.001
    verts=[];faces=[];names=[];targets=[]
    for ob in scene.objects:
        if not ob.name.startswith('Lab20_'):continue
        mesh=ob.data
        offset=len(verts)
        pts=[local(ob.matrix_world@p.co) for p in mesh.vertices]
        verts.extend(pts)
        sky=ob.name=='Lab20_B1DDEE'
        if sky:
            assert mesh.materials[0].name=='starlight B1DDEE'
            for p in mesh.vertices:
                q=world_to_camera_view(scene,cam,ob.matrix_world@p.co)
                assert .04<q.x<.96 and .04<q.y<.96 and q.z>0,(q,cam.name)
            for x,z in list(field[:7])+[detail[0]]:
                p=Vector((x,1.327,z))
                assert min((q-p).length for q in pts)<.0004
                targets.append(('primary',p))
            assert len(mesh.polygons)<=528
        for f in mesh.polygons:
            if sky:
                assert all(1.326<v.y<1.334 for v in (pts[k] for k in f.vertices))
                # Front face points back toward the user.
                assert f.normal.dot(forward)<-.98
            faces.append(tuple(offset+k for k in f.vertices))
            names.append('primary' if sky else ob.name)
    assert len(targets)==8
    views=[eye]+[Vector((x+delta,y,h)) for x,y,h,delta in product(
        (3.00,3.65,4.30),(-3.00,-1.60),(1.10,1.60,1.80),(-.032,0,.032))]
    total=0
    for phase in range(2):
        v=verts.copy();f=faces.copy();tags=names.copy();extra=[];shade=[]
        with (root/'work'/('phase%02d.tsv'%phase)).open() as table:
            for row in csv.reader(table,delimiter='\t'):
                kind,name=row[:2]
                pos=world(row[2:5])
                if (pos-base).length>6 or kind in ('text','trigger') or row[17]=='-':continue
                p=local(pos)
                if name=='Shade':shade.append(p)
                if name.startswith('Alcor'):
                    assert row[17]=='B1DDEE'
                    x,z=(field[7] if name=='Alcor' else detail[1])
                    assert (Vector((x,1.327,z))-p).length<.0004
                    extra.append((name,p))
                basis=[world(row[start:start+3])*(float(row[14+i])/2)
                       for i,start in enumerate((5,8,11))]
                off=len(v)
                v.extend(local(pos+a*basis[0]+b*basis[1]+c*basis[2]) for a,b,c in product((-1,1),repeat=3))
                for quad in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
                    f.append(tuple(off+i for i in quad));tags.append(name)
        assert len(shade)==1 and abs(shade[0].z-(2.31 if phase else 1.19))<.001
        assert len(extra)==phase*2
        if phase:
            a=extra[0][1]-targets[5][1]
            b=extra[1][1]-targets[7][1]
            assert a.x<0 and a.z>0 and (b-a*16).length<.003
        tree=BVHTree.FromPolygons(v,f)
        for origin in views:
            for name,p in targets+extra:
                for dx,dz in ((0,0),(-.002,0),(.002,0),(0,-.002),(0,.002)):
                    d=p+Vector((dx,0,dz))-origin
                    _,_,idx,_=tree.ray_cast(origin,d.normalized(),d.length+.005)
                    actual=tags[idx] if idx is not None else None
                    assert actual==name,(phase,name,origin,p,dx,dz,actual)
                    total+=1
    assert total==4950
    print('PASS 4950 sky chart rays, 55 eyes, 2 shade positions, Mizar A to Alcor %.3f arcmin and 16x inset.'%angle)
if __name__=='__main__':check()
