"""Registration of camp markers and excursion routes on the actual RGBA atlas."""
import numpy as np
from access import work,objects,station,visibility
from sightlines import scene,stations,folder

atlas=np.fromfile(folder/'Atlas.bytes',np.uint8).reshape(1024,2048,4)
assert (atlas[:,:,3]==255).all()
def uv(points):
    # Derive both scales independently of the rasteriser.
    return np.stack((.5+points[...,2]/11600,.57-points[...,0]/5800),axis=-1)
def sample(points,ink):
    px=np.rint(uv(points)*[2048,1024]).astype(int)
    return (atlas[px[...,1],px[...,0],:3]==ink).all(axis=-1)

gold=np.array([255,172,75])
cream=np.array([255,241,204])
major=np.arange(33)%4==0
assert sample(stations[major,1:4],gold).all()
assert sample(stations[~major,1:4],cream).all()
meshes=[(n,v,f,v.min(0),v.max(0)) for n,v,f in scene('Park.bytes')]
for n,v,f,lo,hi in meshes:
    if not n.startswith('Byway'):continue
    center=(v[::2]+v[1::2])*.5
    score=sample(center,gold).mean()
    print(n,'%.1f%% centre points on amber pixels'%(100*score))
    assert score>.85
frost=np.array([143,229,235])
for cp in (17,19):
    for end in 'AB':
        path,=[v for name,v,f,lo,hi in meshes if name.startswith('Pass%d%s_'%(cp,end))]
        center=(path[::2]+path[1::2])*.5
        score=sample(center,frost).mean()
        assert score>.86,(cp,end,score)
        print('CP%d%s %.1f%% centre points on blue pixels'%(cp,end,100*score))
for pose in ('layout','active'):
    items=list(objects(work/(pose+'.tsv')))
    for k in range(0,33,4):
        local=[b for b in items if station(b)==k]
        sheet,=[b for b in local if b.kind=='atlas']
        marker,=[b for b in local if b.name=='You are here']
        dest,=[b for b in local if b.name=='Selected camp']
        for pin,target in [(marker,k),(dest,(k+4)%36)]:
            pos=(pin.p-sheet.p)@sheet.rotation.T
            p=pos[:2]/(sheet.extent[:2]*2)+.5
            err=np.abs((p-uv(stations[target,1:4]))*[2048,1024])
            assert np.max(err)<.6 and pos[2]<0,(k,target,p,err)
        assert sum(1 for b in local if b.name.startswith('Portal ') and b.kind=='button')==4
        assert np.allclose(sheet.extent,[1.34,.67,.0005])
        # The complete printed area must be visible from the camera.
        for eye in [1.1,1.6]:
            viewer=sheet.p-2.253*sheet.rotation[2]
            viewer[1]=stations[k,2]+eye
            for x in [-1.26,0,1.26]:
                for y in [-.64,0,.64]:
                    target=sheet.p+np.array([x,y,-.005])@sheet.rotation
                    assert not list(visibility(viewer,target,meshes)),(k,eye,x,y)
print('PASS 33 CP symbols, 36 pin registrations to <0.6 texel, 3 loops, 4 ladder approaches and 324 chart sight lines against exported terrain.')
