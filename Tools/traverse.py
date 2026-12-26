"""Walk the actual Unity triangles, independent of the route and scenery generators.
This is a sampled clearance check, NOT a VRChat player-controller simulation.
"""
import struct
import numpy as np
from scipy.spatial import cKDTree
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Unity/Assets/Kagami/Editor'
def meshes(path):
    with path.open('rb') as f:
        assert f.read(4)==b'KAG1'
        seen=set()
        while h:=f.read(54):
            label,col,n,k=struct.unpack('<40s6sii',h)
            name=label.rstrip(bytes(1)).decode()
            assert (path.suffix=='.bin' or name not in seen) and 0<n<=200000 and 0<k<=400000, name
            seen.add(name)
            v=np.frombuffer(f.read(12*n),'<f4').reshape(n,3).astype(float)
            t=np.frombuffer(f.read(12*k),'<i4').reshape(k,3)
            assert np.isfinite(v).all() and 0<=t.min()<=t.max()<n
            yield name,v,t

raw={name:(v,t) for name,v,t in meshes(ROOT/'Generator/Park.bin') if name.startswith('Deck_')}
decks={};obstacles=[]
for name,v,t in meshes(SRC/'Park.bytes'):
    if name.startswith('Deck_'):
        assert np.array_equal(v,raw[name][0]) and np.array_equal(t,raw[name][1])
        decks[name]=(v,t)
    else:obstacles.append((name,v,t))
assert len(decks)==32
p=np.loadtxt(ROOT/'Generator/Route.csv',skiprows=1,delimiter=',')
cp=np.loadtxt(SRC/'Stations.csv',skiprows=1,delimiter=',')
assert np.array_equal(p[::300],cp)
prev=None;maximum=0;path=[]
for j in range(32):
    v,t=decks['Deck_%02d'%j]
    if prev is not None:assert np.array_equal(prev,v[:2])
    prev=v[-2:]
    a,b,c=v[t].transpose(1,0,2)
    no=np.cross(b-a,c-a)
    assert np.all(no[:,1]>0)
    maximum=max(maximum,np.degrees(np.arctan2(np.hypot(no[:,0],no[:,2]),no[:,1])).max())
    # Each quad consists of (L0,L1,R0) and (R0,L1,R1).
    left,right=v[::2],v[1::2]
    width=np.linalg.norm(left-right,axis=1)
    assert width.min()>3.479 and maximum<=22.4
    lanes=[]
    for lateral in [-.95,0,.95]:
        u=(np.arange(10)/10)[None,:,None]
        w=.5+lateral/((1-u)*width[:-1,None,None]+u*width[1:,None,None])
        A,B,C,D=left[:-1,None],left[1:,None],right[:-1,None],right[1:,None]
        q=np.where(u+w<=1,A+(B-A)*u+(C-A)*w,D+(C-D)*(1-u)+(B-D)*(1-w))
        lanes.append(q.reshape(-1,3))
    path.append(np.stack(lanes))
samples=np.concatenate(path,axis=1)
assert samples.shape==(3,96000,3)
dy=np.diff(samples[:,:,1],axis=1)
assert dy.max()<.10 and dy.min()>=-1.e-6
deltas=np.linalg.norm(np.diff(samples,axis=1),axis=2)
print("max sample spacing", deltas.max(),np.unravel_index(deltas.argmax(),deltas.shape))
assert deltas.max()<.37
print('Decks 32. Seams 31/31. Max incline %.5f deg. %d lane samples.'%(maximum,samples.shape[0]*samples.shape[1]))
# Broad phase tests X,Z,Y against the whole route. Narrow phase casts vertical
# rays at all three foot paths, from just above the deck to 2.1 m eye clearance.
def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
xyz=samples.reshape(-1,3);tree=cKDTree(xyz[:,[0,2]])
issues=[]
for name,v,t in obstacles:
    if name.startswith('Lake'):continue
    tri=v[t]
    centers=tri.mean(axis=1)
    rad=np.linalg.norm((tri-centers[:,None])[:,:,[0,2]],axis=2).max(axis=1)
    near=tree.query(centers[:,[0,2]])[0]<=rad+.005
    if not near.any():continue
    for i in np.flatnonzero(near):
        idx=np.array(tree.query_ball_point(centers[i,[0,2]],rad[i]+.002),int)
        q=xyz[idx]
        a,b,c=tri[i]
        if not len(idx) or tri[i,:,1].max()<q[:,1].min()+.055 or tri[i,:,1].min()>q[:,1].max()+2.1:continue
        d=b-a;e=c-a;det=d[0]*e[2]-d[2]*e[0]
        if abs(det)<1e-10:continue
        r=q-a
        u=(r[:,0]*e[2]-r[:,2]*e[0])/det;w=(r[:,2]*d[0]-r[:,0]*d[2])/det
        h=a[1]+u*d[1]+w*e[1]-q[:,1]
        hit=(u>=0)&(w>=0)&(u+w<=1)&(h>.055)&(h<2.1)
        if np.any(hit):
            issues.append((name,round(float(idx[hit][0]%96000)/4,2),round(float(h[hit][0]),3)))
            break
print('Obstructions (mesh, distance m, height m):',issues[:32],flush=True)
assert not issues
print('PASS: three sampled lanes. Vertical or sub-sample obstructions and physical walking need separate checks.')

