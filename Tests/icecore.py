"""CP16 air display, using the reloaded .blend and six exported Mono poses.
No camera ray is a substitute for a VRChat material, HMD or physics test.
"""
import bpy,csv
from pathlib import Path
from itertools import product
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view


def check():
    root=Path(__file__).resolve().parents[1]
    scene=bpy.context.scene
    cam=scene.objects['16 • Visitor']
    with (root/'Generator/Stations.csv').open() as f:r=list(map(float,list(csv.reader(f))[17]))
    def world(s):return Vector((float(s[0]),float(s[2]),float(s[1])))
    base=world(r[1:4])
    right=Vector((r[6],-r[5],0))
    forward=Vector((r[5],r[6],0))
    def local(q):
        v=q-base
        return Vector((v.dot(right),v.dot(forward),v.z))
    eye=local(cam.location)
    assert (eye-Vector((1.73,-3.42,1.65))).length<.002
    names=[];faces=[];verts=[];centres=[]
    counts=[2,4,8,11,7,4]
    for ob in scene.objects:
        if not ob.name.startswith('Lab16_'):continue
        points=[local(p.co) for p in ob.data.vertices]
        offset=len(verts)
        verts.extend(points)
        mesh=ob.data
        marks=[ob.name]*len(points)
        if ob.name=='Lab16_F2F6F8':
            # Recover each connected cap independently of its export order.
            links=[set() for q in points]
            for edge in mesh.edges:
                a,b=edge.vertices;links[a].add(b);links[b].add(a)
            remaining=set(range(len(points)))
            while remaining:
                ids={min(remaining)}
                queue=list(ids)
                while queue:
                    for i in links[queue.pop()]-ids:
                        ids.add(i);queue.append(i)
                remaining-=ids
                p=[points[i] for i in sorted(ids)]
                radii=[((v.y-.85)**2+(v.z-1.55)**2)**.5 for v in p]
                assert min(radii)<.309 and max(radii)>.326,(min(radii),max(radii))
                assert 20<=len(p)<=32
                centre=sum(p,Vector())/len(p)
                tag=len(centres)
                centres.append(centre)
                for i in ids:marks[i]=tag
                uv=[world_to_camera_view(scene,cam,mesh.vertices[i].co) for i in ids]
                assert all(.05<v.x<.95 and .05<v.y<.95 and v.z>0 for v in uv)
        for f in mesh.polygons:
            faces.append(tuple(offset+i for i in f.vertices))
            names.append(marks[f.vertices[0]])
    assert len(centres)==36
    # Include virtual left and right eyes at 64 mm spacing and a central
    # desktop eye. All figures are in metres relative to the station floor.
    views=[eye]+[Vector((x+delta,y,h)) for x,y,h,delta in product(
        (3.00,3.65,4.30),(-2.30,-1.60),(1.10,1.60,1.80),(-.032,0,.032))]
    target=0
    for phase,count in enumerate(counts):
        limits=[];lamps=[];arms=[];hints=[];back=[]
        v=verts.copy();f=faces.copy();tags=names.copy()
        with (root/'work'/('phase%02d.tsv'%phase)).open() as table:
            for row in csv.reader(table,delimiter='\t'):
                kind,name=row[:2]
                pos=world(row[2:5])
                if (pos-base).length>6:continue
                if kind=='text':
                    if row[18].startswith('TRAPPED AIR'):hints.append(row[18])
                    continue
                if kind=='trigger' or row[17]=='-':continue
                p=local(pos)
                if name=='Sample limit':limits.append(p)
                if name=='Air pair':lamps.append(p)
                if name=='Scanner arm':arms.append(p)
                if name=='Scanning beam':back.append(p)
                basis=[world(row[start:start+3])*(float(row[14+i])/2)
                       for i,start in enumerate((5,8,11))]
                off=len(v)
                v.extend(local(pos+a*basis[0]+b*basis[1]+c*basis[2]) for a,b,c in product((-1,1),repeat=3))
                for quad in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
                    f.append(tuple(off+i for i in quad));tags.append(name)
        assert len(limits)==len(arms)==2 and len(back)==1
        assert len(lamps)==(2 if count>=8 else 0)
        assert hints==['TRAPPED AIR   %d/6    %d BUBBLES'%(phase+1,count)]
        mid=limits[0].x
        assert all(abs(p.x-mid)<.001 for p in limits+arms+back)
        assert abs(mid-2.60-.42*phase)<.001
        selected=[i for i,p in enumerate(centres) if abs(p.x-mid)<.121]
        assert len(selected)==count,(phase,selected)
        tree=BVHTree.FromPolygons(v,f)
        for origin in views:
            for i,p in enumerate(centres):
                for dx,dz in ((0,0),(-.005,0),(.005,0),(0,.005),(0,-.005)):
                    d=p+Vector((dx,0,dz))-origin
                    _,_,idx,_=tree.ray_cast(origin,d.normalized(),d.length+.005)
                    assert idx is not None and tags[idx]==i,(phase,i,origin,dx,dz,tags[idx] if idx is not None else None)
                    target+=1
        print('CP16',phase+1,'bubbles',len(selected),'eyes',len(views),'lamps',len(lamps))
    assert target==59400
    print('PASS 59400 first hits on 36 ice inclusions, 55 eye positions and 6 detents. CP16 model and exported boxes only.')
