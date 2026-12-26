"""Inspect independent LOD choices on all 62 joins of the exported mountain tiles."""
from sightlines import scene
from pathlib import Path
import numpy as np
import hashlib
from scipy.spatial import cKDTree

route=Path(__file__).resolve().parents[1]/'Generator/Route.csv'
levels=['','Mid','Far']
tiles={name.split('_')[0]:(xyz,tri) for filename in ('Park.bytes','Views.bytes')
       for name,xyz,tri in scene(filename) if 'Ridge' in name}
assert len(tiles)==3*39

def check_patch(points,tri):
    # The union of projected faces must cover the rectangle exactly once.
    # Every interior edge must have two oppositely directed incident faces.
    xz=points[:,[0,2]]
    low=xz.min(axis=0)
    high=xz.max(axis=0)
    a,b,c=xz[tri].transpose(1,0,2)
    ab=b-a;ac=c-a
    area=ab[:,1]*ac[:,0]-ab[:,0]*ac[:,1]
    assert area.min()>0 and area.sum()==2*np.prod(high-low)
    count=len(points)
    assert len(np.unique(xz,axis=0))==count and len(np.unique(tri))==count
    i=tri.ravel().astype('int64')
    j=np.roll(tri,-1,axis=1).ravel().astype('int64')
    directed=np.sort(i*count+j)
    assert np.all(np.diff(directed)>0)
    boundary=np.setdiff1d(directed,j*count+i,assume_unique=True)
    assert len(boundary)==2*sum(high-low)//12
    u=xz[boundary//count];v=xz[boundary%count]
    assert np.all(np.linalg.norm(u-v,axis=1)==12)
    assert np.all(np.any((u==v)&((u==low)|(u==high)),axis=1))
    assert count-(len(i)+len(boundary))//2+len(tri)==1
    sides=[]
    for d in [0,1]:
        for edge in [low,high]:
            side=points[xz[:,d]==edge[d]]
            sides.append(side[side[:,2-2*d].argsort()])
    return sides

# Check endpoints as well as the interior. No dropped 12 m sample and no
# T-junctions across two neighbours or at a four-way intersection.
edges={}
dem=np.full((1131,291),np.nan,dtype='<f4')
for level in levels:
    for row in range(13):
        for col in range(3):
            key=level+'Ridge%02d%s'%(row,'WCE'[col])
            p,t=tiles[key]
            edges[level,row,col]=check_patch(p,t)
            r=((p[:,2]+6780)/12).astype(int)
            c=((p[:,0]+1740)/12).astype(int)
            if not level:dem[r,c]=p[:,1]
            else:assert np.array_equal(dem[r,c],p[:,1])
assert np.isfinite(dem).all()
joins=0
for row in range(13):
    for col in range(3):
        for a in levels:
            for b in levels:
                tile=edges[a,row,col]
                if row<12:
                    assert np.array_equal(tile[3],edges[b,row+1,col][2])
                    joins+=1
                if col<2:
                    assert np.array_equal(tile[1],edges[b,row,col+1][0])
                    joins+=1
assert joins==558
points=np.loadtxt(route,delimiter=',',skiprows=1)
xz=np.stack(np.meshgrid(np.arange(-1740,1741,12),np.arange(-6780,6781,12)),axis=-1)
fixed=cKDTree(points[:,[1,3]]).query(xz)[0]<=52.
# Digest of the same 16,990 exported float32 elevations at the R3 design freeze.
assert fixed.sum()==16990
assert hashlib.sha256(dem[fixed].tobytes()).hexdigest()=='eda9504262ac39d4f042eaac435670da286c5193693af0e2f72123249b324b0e'
step=max(np.abs(np.diff(dem,axis=i)).max() for i in (0,1))
print('Peak axis-aligned height difference over 12 m in the lower terrain %.3f m'%step)
assert step<46.
print('PASS 39 hillside tiles, 117 manifolds, 62 shared boundaries x 9 LOD choices, 16990 unchanged trail-side elevations.')
