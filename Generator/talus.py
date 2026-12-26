"""Seat loose scree in the slope LODs and form layered ice shoulders."""
from math import cos,sin,tau
from pathlib import Path
import random,struct
import numpy as np
from scipy.spatial import cKDTree

stones={'435450','545B54','625D50','7493AE','BBD1DF','DAECF4'}
layers=('42789E','64B7CF','98D6E5')
def shelf(g,i,side,x,height,reach):
    # Three colours, one continuous shell. Lamination dips towards the
    # valley. The same seven corners occur on both sides of every joint.
    seed=random.Random(1927+i*21+side)
    y=seed.uniform(-1.17,1.17)
    length=seed.uniform(7.3,12.7)
    phase=seed.uniform(-.33,.33)
    profile=[seed.uniform(.83,1.09) for _ in range(7)]
    rise=1.18*height+1.6
    ring=[]
    for j,(h,r) in enumerate([(-.6,.79),(-.18,.98),(.07,1),(.24,.93),(.32,.96),
            (.48,.9),(.61,.84),(.68,.85),(.94,.73),(1,.55)]):
        points=[]
        for k in range(7):
            a=tau*k/7+phase+.088*h
            u=r*profile[k]*seed.uniform(.94,1.045)
            dx=cos(a)*u-.125*h*side
            dy=sin(a)*u+.068*h
            cut=seed.uniform(-.024,.024)-.089*dx*side
            points.append((side*x+reach*dx,y+length*dy,rise*(h+cut)))
        ring.append(points)
    for j,tint in enumerate(layers):
        q=sum(ring[3*j:3*j+4],[])
        panels=[]
        for k in range(21):
            b=k+1 if k%7<6 else k-6
            panels.append((k,b,b+7,k+7))
        if j==0:panels.append(tuple(reversed(range(7))))
        if j==2:panels.append(tuple(range(21,28)))
        g.geom(tint,q,panels)

def load_decks(path):
    # Generator buffers use x, northing, up. Park.bin is x, up, northing.
    with Path(path).open('rb') as f:
        assert f.read(4)==b'KAG1'
        while h:=f.read(54):
            label,_,n,k=struct.unpack('<40s6sii',h)
            if not label.startswith(b'Deck_'):
                f.seek(12*(n+k),1)
                continue
            points=np.frombuffer(f.read(12*n),'<f4').reshape(n,3)
            indices=np.frombuffer(f.read(12*k),'<i4').reshape(k,3)
            yield points[:,[0,2,1]][indices]

def find(tree,triangles):
    # Query only foot points in each triangle's horizontal bounding disk.
    # The exported triangles have different diagonals at each distance.
    result=np.full(tree.n,-np.inf)
    def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    for start in range(0,len(triangles),2048):
        f=triangles[start:start+2048].astype(float)
        lo=f[:,:,:2].min(axis=1);hi=f[:,:,:2].max(axis=1)
        ctr=(lo+hi)*.5
        groups=tree.query_ball_point(ctr,np.linalg.norm(hi-ctr,axis=1)+.001)
        keys=np.repeat(np.arange(len(f)),[len(x) for x in groups])
        if not len(keys):continue
        ids=np.concatenate(groups).astype(int)
        a,b,c=f[keys].transpose(1,0,2)
        u=b-a;v=c-a
        d=cross(u,v)
        ok=abs(d)>1.e-9
        d[~ok]=1
        p=tree.data[ids]-a[:,:2]
        s=cross(p,v)/d;t=cross(u,p)/d
        ok&=(s>=-1.e-7)&(t>=-1.e-7)&(s+t<=1.0000001)
        z=a[:,2]+s*u[:,2]+t*v[:,2]
        np.maximum.at(result,ids[ok],z[ok])
    return result

def seat(g):
    # Capture actual foot rings before writing the binary. A hanging
    # corner is drawn down into the soil while the outcrop stays intact.
    records=[]
    for (name,c),(p,f) in g.buckets.items():
        if not name.startswith('Flora') or c not in stones|{layers[0]}:continue
        # The emitter appends all triangles of each disconnected stone
        # consecutively, with contiguous ascending vertex ranges.
        faces=np.asarray(f)
        stop=np.maximum.accumulate(faces.max(axis=1))
        jumps=np.r_[0,stop[:-1][faces[1:].min(axis=1)>stop[:-1]]+1,len(p)]
        for a,b in zip(jumps,jumps[1:]):
            size=b-a
            assert size in (8,28,32), (name,c,size)
            count=5 if size==8 else size//4
            records.append((p,a,count,size,c))
    # Measure one axis point plus every corner of the base.
    samples=[]
    for p,a,n,size,c in records:
        v=np.asarray(p[a:a+n],np.float32).astype(float)[:,:2]
        samples.extend(v);samples.append(v.mean(axis=0))
    tree=cKDTree(samples)
    def faces(source,keys):
        for (name,c),(p,f) in source.items():
            if name.startswith(keys):yield np.asarray(p,np.float32)[f]
    always=find(tree,np.concatenate([*load_decks(g.G/'Park.bin'),
        *faces(g.buckets,('Byway','Berm','Pass','Rampart'))]))
    terrain=[]
    for src,prefix in [(g.buckets,''),(g.detail,'Mid'),(g.detail,'Far')]:
        slope=find(tree,np.concatenate(list(faces(src,prefix+'Skirt'))))
        terrain.append(np.maximum(slope,always))
    soil=np.stack(terrain,axis=1)
    assert np.isfinite(soil).all(),samples[np.flatnonzero(~np.isfinite(soil.min(axis=1)))[0]]
    offset=0
    changes=0
    for p,a,n,size,c in records:
        low=soil[offset:offset+n].min(axis=1)
        central=soil[offset+n]
        offset+=n+1
        # A planted base even if the nearest LOD drops away early.
        # Keep the silhouette and the two shared joints of glacier fins.
        if c!=layers[0] and size>8:
            lift=max(0.,central.max()+.16-max(q[2] for q in p[a:a+size]))
            for q in p[a:a+size]:q[2]+=lift
        foot=np.asarray(p[a:a+n])[:,2]
        depth=.085 if size==8 else .28
        limit=np.minimum(low-depth,central.min()-.04)
        changes+=int((foot>limit).sum())
        for j in range(n):p[a+j][2]=min(foot[j],limit[j])
    assert offset==tree.n
    print('Seated',len(records),'outcrops.',changes,'foot vertices adjusted.')
