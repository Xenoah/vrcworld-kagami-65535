"""Measure CP00 obstructions in the reloaded Blender study. Metric distances.
Ignore text and bevels. Stop 8 cm in front of the chart to exclude its pins.
"""
import bpy,csv
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from itertools import product
from collections import Counter

def check():
    root=Path(__file__).resolve().parents[1]
    def xyz(q):return Vector((float(q[0]),float(q[2]),float(q[1])))
    with (root/'Generator/Stations.csv').open() as f:
        r=list(csv.reader(f))[1]
    cp=xyz(r[1:4]);assert r[5:7]==['0.0','1.0']
    with (root/'work/arrivals.tsv').open() as f:
        start=next(csv.reader(f,delimiter='\t'))
    assert start[0]=='CP00' and (xyz(start[1:4])-cp-Vector((0,0,.12))).length<.002
    scene=bpy.context.scene
    from bpy_extras.object_utils import world_to_camera_view
    for suffix,h in [('Arrival',1.65),('Seated',1.10)]:
        cam=scene.objects['00 • '+suffix]
        assert (cam.location-cp-Vector((0,0,h))).length<.002
        assert abs(cam.data.lens-17.537)<.001 and cam.data.sensor_width==36
    for pose,group in [('layout','01 Arrival'),('active','02 Experiment')]:
        visible=bpy.data.collections[group]
        verts=[];faces=[];names=[]
        for ob in scene.objects:
            if ob.type!='MESH':continue
            if any(c.name[:2].isdigit() and c.name!=group and c.name[:2]!='00' for c in ob.users_collection):continue
            bounds=[ob.matrix_world@Vector(b)-cp for b in ob.bound_box]
            if any(max(q[k] for q in bounds)<lo or min(q[k] for q in bounds)>hi for k,(lo,hi) in enumerate([(-5.2,4.8),(-1.6,11.5),(.5,2.7)])):continue
            offset=len(verts)
            verts.extend([ob.matrix_world@v.co-cp for v in ob.data.vertices])
            faces.extend([tuple(offset+j for j in p.vertices) for p in ob.data.polygons])
            names.extend([ob.name]*len(ob.data.polygons))
        assert any(n.startswith('Board00_') for n in names) and any(n.startswith('Mount00_') for n in names)
        tree=BVHTree.FromPolygons(verts,faces)
        # Check the plate faces and the distant receiver. Keep both the
        # desktop framing and the occlusion checks separate from CP00's map.
        panels={}
        for o in visible.objects:
            name=o.name.split('.')[0]
            if name not in ('Local sound','Resume','Receiver','OPEN') or o.type!='MESH':continue
            pts=[o.matrix_world@v.co-cp for v in o.data.vertices]
            if pts[0].length>12:continue
            x,y,z=zip(*pts)
            edge=min(y)-.025
            panels[name]=[Vector((u,edge,w)) for u in [min(x),max(x)] for w in [min(z),max(z)]]
        assert len(panels)==4
        count=0
        for name,corners in panels.items():
            for camera in ['Arrival']+(['Start panel'] if name in ('Local sound','Resume') else []):
                cam=scene.objects['00 • '+camera]
                for p in corners:
                    v=world_to_camera_view(scene,cam,cp+p)
                    assert v.z>0 and .015<v.x<.985 and .015<v.y<.985,(camera,name,v)
            for x,h in product((-.16,0,.16),(1.1,1.65)):
                eye=Vector((x,0,h))
                for a,b in product(range(9),range(5)):
                    pos=corners[0].lerp(corners[2],a/8).lerp(corners[1].lerp(corners[3],a/8),b/4)
                    d=pos-eye
                    _,_,idx,_=tree.ray_cast(eye,d.normalized(),d.length)
                    assert idx is None,(pose,name,x,h,tuple(pos),names[idx])
                    count+=1
        assert count==1080
        labels=[]
        for o in visible.objects:
            if o.type!='FONT' or not o.data.body.startswith(('START ','RESUME ','AUDIO ')):continue
            if (o.location-cp).length>9:continue
            labels.append(o.data.body)
            name='Local sound' if o.data.body.startswith('AUDIO') else 'Resume'
            a,b=panels[name][0],panels[name][-1]
            for corner in o.bound_box:
                p=o.matrix_world@Vector(corner)-cp
                assert a.x+.025<p.x<b.x-.025 and a.z+.025<p.z<b.z-.025,(o.data.body,p,a,b)
        assert len(labels)==2 and any(('START' if pose=='layout' else 'RESUME') in t for t in labels)
        print('CP00',pose,'controls',labels,count,'unobstructed rays')
        plates={}
        for o in visible.objects:
            if o.type!='MESH':continue
            name=o.name.split('.')[0]
            if name not in ('Camp chart','Portal PREV','Portal NEXT','Portal WARP','Portal MAP'):continue
            pts=[o.matrix_world@v.co-cp for v in o.data.vertices]
            if pts[0].length>12:continue
            assert name not in plates
            for key in ('Arrival','Seated','First waypoint'):
                camera=scene.objects['00 • '+key]
                for p in pts:
                    v=world_to_camera_view(scene,camera,cp+p)
                    assert v.z>0 and .01<v.x<.99 and .01<v.y<.99,(name,key,tuple(v))
            x,y,z=zip(*pts)
            nx,nz=(33,17) if name=='Camp chart' else (7,3)
            gap=.08 if name=='Camp chart' else .02
            plates[name]=[Vector((min(x)+(max(x)-min(x))*(i+.5)/nx,min(y)-gap,min(z)+(max(z)-min(z))*(j+.5)/nz))
                          for i,j in product(range(nx),range(nz))]
        assert len(plates)==5
        total=Counter();blocked=Counter();cause=Counter()
        for x,y,h in product([-1.30,-.58,0,.58,1.30],[-1.45,0,1.0],[1.10,1.65]):
            eye=Vector((x,y,h))
            for name,points in plates.items():
                count=0
                for p in points:
                    d=p-eye
                    _,_,i,_=tree.ray_cast(eye,d.normalized(),d.length)
                    if i is not None:
                        count+=1
                        cause[names[i]]+=1
                total[name]+=len(points);blocked[name]+=count
                if (x,y) in ((0,0),(-.58,-1.45)) and count:
                    print('Obstructed',pose,x,y,h,name,count,'/',len(points))
        print('CP00',pose,'obstructed',sorted(blocked.items()),'of',sorted(total.items()),cause)
        assert sum(total.values())==19350 and sum(blocked.values())==0,cause
    print('PASS 2160 start, audio and receiver samples. Framing and Blender font bounds only.')
    print('PASS 3 CP00 camera frames, chart and four portal controls, both poses.')
    print('PASS 38700 CP00 sight segments, both states, 30 eyes each. Sampled geometry only.')
