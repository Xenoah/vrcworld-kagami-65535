"""Check straight and projected views from both ends of the trail. Distances in metres."""
from pathlib import Path
import struct
import numpy as np

folder=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor'
stations=np.loadtxt(folder/'Stations.csv',skiprows=1,delimiter=',')
def local(i,x,y,z):
    p=stations[i]
    return p[1:4]+np.array([p[6]*x+p[5]*z,y,-p[5]*x+p[6]*z])
def scene(filename):
    with (folder/filename).open('rb') as f:
        assert f.read(4)==b'KAG1'
        while h:=f.read(54):
            label,col,n,k=struct.unpack('<40s6sii',h)
            points=np.frombuffer(f.read(n*12),'<f4').reshape(n,3).astype(float)
            tri=np.frombuffer(f.read(k*12),'<i4').reshape(k,3)
            yield label.rstrip(bytes(1)).decode(),points,tri

def hit(start,dest,points,tri):
    # Moller-Trumbore test, double sided. Keep only the open sight segment.
    lo=np.minimum(start,dest);hi=np.maximum(start,dest)
    if (points.max(axis=0)<lo).any() or (points.min(axis=0)>hi).any():return None
    a,b,c=points[tri].transpose(1,0,2)
    direction=dest-start
    edge=b-a;side=c-a
    p=np.cross(direction,side);det=(edge*p).sum(axis=1)
    ok=np.abs(det)>1.e-8
    offset=start-a;cross=np.cross(offset,edge)
    det[~ok]=1
    u=(offset*p).sum(axis=1)/det
    v=(cross*direction).sum(axis=1)/det
    t=(side*cross).sum(axis=1)/det
    valid=ok&(u>=0)&(v>=0)&(u+v<=1)&(t>.000001)&(t<.999999)
    if not np.any(valid):return None
    return t[valid].min()*np.linalg.norm(direction)

def check():
    meshes=list(scene('Park.bytes'))+list(scene('Views.bytes'))
    problems=[]
    for i in (0,32):
        other=32-i
        for x,z in ([(0,0),(2.76,7.5)] if i==0 else [(-22.24,-37.1),(-21.77,-36.9)]):
            for height in (1.1,1.65):
                origin=local(i,x,height,z);target=local(32,-22.24,3.45,-37.21) if i==0 else local(0,0,1.7,0)
                blockers=[]
                for name,pts,faces in meshes:
                    distance=hit(origin,target,pts,faces)
                    if distance is not None:blockers.append((round(float(distance),2),name))
                if blockers:problems.append((i,x,height,sorted(blockers)[:3]))
                print('CP%02d x %.2f z %.2f eye %.2f nearest direct blockers'%(i,x,z,height),sorted(blockers)[:3])
    assert not problems,problems
    print('PASS 8 sight segments across all exported tiers. No Udon or editor-added elements included.')
if __name__=='__main__':check()
