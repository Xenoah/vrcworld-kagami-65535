"""Screen-space limits for the current C# player map, not an HMD capture."""
from pathlib import Path
import struct,csv
import numpy as np
folder=Path(__file__).resolve().parents[1]/'work/m39'
with (folder/'relief.bin').open('rb') as f:
    for expected,tri in [(13393,26216),(5362,5350)]:
        n,k=struct.unpack('<ii',f.read(8))
        assert (n,k)==(expected,3*tri)
        verts=np.fromfile(f,'<f4',n*3).reshape(n,3)
        idx=np.fromfile(f,'<i4',k)
        assert idx.min()==0 and idx.max()==n-1 and np.isfinite(verts).all()
        if n==13393:terrain=verts
    assert not f.read(1)
with (folder/'crew.tsv').open() as file:
    rows=list(csv.reader(file,delimiter='\t'))
def read(name):
    row,=[r for r in rows if r[1]==name]
    return np.array(row[2:5],float),np.array(row[5:14],float).reshape(3,3),np.array(row[14:17],float)
pivot,axes,scale=read('Relief')
assert np.allclose(scale,.00005,atol=1e-9) and np.allclose(axes@axes.T,np.eye(3),atol=1e-6)
for a,b in zip((pivot,axes,scale),read('Itinerary')):assert np.array_equal(a,b)
ocean,_,size=read('Ocean')
assert np.max((pivot+(terrain*scale)@axes)[:,2])<ocean[2]-size[2]/2
walk=verts.reshape(-1,2,3).mean(axis=1)
feet=pivot+(walk*scale)@axes
focus,_,diameter=read('Selected')
assert np.linalg.norm(focus-feet[16*75])<.0006
for k,j in [('You',0),('Next 0',32),('Next 1',8),('Next 2',24)]:
    assert np.linalg.norm(read(k)[0]-feet[j*75])<.0006
assert abs(diameter[0]-.03725)<1e-5
margin=1
focal=540/np.tan(np.deg2rad(30))
for eye in (-.032,0,.032):
    viewer=np.array([eye,-.018])
    p=(feet[:,:2]-viewer)*.82/(.82+feet[:,2:])+viewer
    radius=diameter[0]*.5*.82/(.82+feet[:,2])
    for name in ['Focus','Focus rule','Map key','Climber 0','Climber 1','Climber 2','Swatch 0','Swatch 1','Swatch 2']:
        center,_,whd=read(name)
        gap=np.linalg.norm(np.maximum(0,np.abs(p-center[:2])-whd[:2]*.5),axis=1)-radius
        margin=min(margin,gap.min())
    assert (np.abs(p[:,0])+radius).max()<.54
assert margin>.015
dot=read('Player 0')[2][0]
print('PASS 8043 projected positions: 2681 samples x L/C/R, minimum selected ring clearance %.2f mm; nominal 1080p/60deg diameters %.1f px dot, %.1f px focus.'%
      (1000*margin,dot*focal/(.82+feet[:,2].max()),diameter[0]*focal/(.82+feet[:,2].max())))
print('Assumes neutral view, 64 mm IPD, centred chart. No lens distortion, depth testing or device rendering.')
