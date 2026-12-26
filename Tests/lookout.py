"""Extract the intended summit box dimensions from the Unity builder.
Probe all three walking lines and cross-check the visible meshes independently.
The Unity-side audit repeats this test with Physics after scene generation.
"""
from sightlines import scene,stations,local,hit,folder
import re
import numpy as np

source=(folder/'KagamiLayout.cs').read_text(encoding='utf-8')
def values(s):return np.array([float(x.rstrip('f')) for x in s.split(',')])
boxes={}
for label,center,size in re.findall(r'solid\("([^"]+)",new Vector3\(([^)]+)\),new Vector3\(([^)]+)\)',source):
    if 'side' in center:
        for side in [-1,1]:
            x,y,z=center.split(',')
            a,b=x.replace('f','').split('+')
            center3=','.join([str(float(a)+float(b.split('*')[0])*side),y,z])
            boxes[label+str(side)]=(values(center3),values(size))
    else:boxes[label]=(values(center),values(size))
assert set(boxes)=={'Spur A','Spur B','Spur C','Summit marker','West rail','East rail',
                    'North rail','Return rail','View guard','Lookout side-1','Lookout side1',
                    'Lookout shoulder-1','Lookout shoulder1','Tripod base','Signal desk','Mirror wayfinding'}
assert np.allclose(boxes['Mirror wayfinding'],[[-9,.94,3.52],[2.2,2.12,.2]])
assert np.allclose(boxes['Spur C'][1],[11.2,.2,6.02])
assert 'new Vector3(28,.22f,8.02f)' in source
boxes['Apron']=(np.array([0,-.23,4]),np.array([28,.22,8.02]))
def path(offset):
    x,z=-22+offset,2.2+offset
    q=-11.6+offset
    outer=5.35+offset
    legs=np.array([(offset,.1),(offset,outer),(q,outer),(q,z),(x,z),(x,-37.1)])
    samples=[]
    for p,b in zip(legs,legs[1:]):
        samples.extend(np.linspace(p,b,int(np.ceil(np.linalg.norm(b-p)/.10))+1))
    return np.array(samples)
lines=np.vstack([path(i) for i in [-.85,0,.85]])
on_floor=np.zeros(len(lines),bool)
for name,(p,size) in boxes.items():
    dist=np.abs(lines-p[[0,2]])-size[[0,2]]/2
    if name.startswith('Spur') or name=='Apron':
        assert abs(p[1]+size[1]/2+.12)<.001
        on_floor |= (dist<=0).all(axis=1)
    else:assert np.linalg.norm(np.maximum(dist,0),axis=1).min()>.32,name
assert on_floor.all(),lines[~on_floor][:3]

# Test panels and scenery across both vertical and horizontal ray directions.
# z in the drawing plane corresponds to Unity forward, y points upward.
def world(q,h):return local(32,q[0],h,q[1])
starts=np.array([world(q,.055) for q in lines])
obstacles=[]
for name,pts,faces in scene('Park.bytes'):
    if (pts.min(axis=0)>starts.max(axis=0)+[0,2.05,0]).any() or (pts.max(axis=0)<starts.min(axis=0)).any():continue
    tri=pts[faces]
    mask=(tri[:,:,1].max(axis=1)>stations[32,2]+.055)&(tri[:,:,1].min(axis=1)<stations[32,2]+2.1)
    if not mask.any():continue
    faces=faces[mask]
    bounds=pts[faces]
    lo=bounds.min(axis=(0,1));hi=bounds.max(axis=(0,1))
    for pos in starts[((starts[:,[0,2]]>=lo[[0,2]])&(starts[:,[0,2]]<=hi[[0,2]])).all(axis=1)]:
        if hit(pos,pos+[0,2.045,0],pts,faces) is not None:
            obstacles.append((name,pos));break
    for lateral in [-.85,0,.85]:
        line=path(lateral)
        d=np.diff(line,axis=0)
        bends=np.where((np.abs(d)<1.e-6).all(axis=1))[0]
        for leg in np.split(line,bends+1):
            for height in [.22,.65,1.1,1.6,1.95]:
                if hit(world(leg[0],height),world(leg[-1],height),pts,faces) is not None:
                    obstacles.append((name,height));break
assert not obstacles,obstacles
print('PASS',len(lines),'walkway probes, 3 lanes. Support, rail and marker clearance plus visual intersections.')
print('Numerical check only. CheckCapsule and PhysX probes require the Unity scene.')
