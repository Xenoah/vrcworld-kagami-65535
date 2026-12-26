"""Compare the released far-field surfaces to the unmodified source geometry."""
import struct
import numpy as np
from sightlines import scene,folder

legacy={}
with (folder.parents[3]/'Generator/Park.bin').open('rb') as src:
    assert src.read(4)==b'KAG1'
    while header:=src.read(54):
        name,col,n,t=struct.unpack('<40s6sii',header)
        if not name.startswith(b'Massif_'):
            src.seek((n+t)*12,1)
            continue
        points=np.frombuffer(src.read(n*12),'<f4').reshape(-1,3)
        tri=np.frombuffer(src.read(t*12),'<i4').reshape(-1,3)
        legacy.setdefault(name[:9].decode(),[]).append(points[tri])
assert len(legacy)==10 and sum(map(len,legacy.values()))==41
new={k:(v,f) for k,v,f in scene('Park.bytes') if k.startswith('Massif_')}
assert set(new)==set(legacy)
previous=None
count=0
for k in sorted(new):
    v,f=new[k]
    assert np.array_equal(v[f],np.concatenate(legacy[k])),k
    assert len(np.unique(v,axis=0))==len(v)<65535 and len(np.unique(f))==len(v)
    assert len(np.unique(v[:,[0,2]],axis=0))==len(v)
    a,b,c=v[f].transpose(1,0,2)
    assert (np.cross(b-a,c-a)[:,1]==1600.).all()
    south=v[v[:,2]==v[:,2].min()]
    north=v[v[:,2]==v[:,2].max()]
    assert len(north)==len(south)==291
    if previous is not None:assert np.array_equal(previous,south)
    previous=north
    count+=len(f)
assert count==194300 and sum(len(v) for v,f in new.values())==100395
print('PASS 194300 original triangles in identical order and winding, 41 to 10 meshes, 21582 fewer vertices.')
