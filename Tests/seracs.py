"""CP16. Verify the planted ring, rising strata and capped crests on the exported seracs."""
from sightlines import scene
import numpy as np

deep={'2C627C','438AA9','5CABC5','6EC5D9'}
sides=deep|{'ACECF0','84CDD9','9AD5E3','BEE5EF'}
shelves=[]
corners={}
feet={}
cap={}
for name,p,tri in scene('Park.bytes'):
    key=name.split('_')[-1]
    if name in ('Glacier_24586C','Glacier_73C3D3','Glacier_DCEFF6'):shelves.append(p[tri])
    if not name.startswith('Lab16_'):continue
    if key in sides:
        assert len(tri)*2==len(p)
        for a,b,c,d in p.reshape(-1,4,3):
            assert d[1]>a[1] and c[1]>b[1]
            edge=(tuple(a),tuple(b))
            assert edge not in corners
            corners[edge]=(tuple(d),tuple(c))
            if key in deep:
                assert tuple(a) not in feet
                feet[tuple(a)]=tuple(b)
    if key=='E7F6FC':
        for i,k,j in tri:
            cap[tuple(p[i]),tuple(p[j])]=tuple(p[k])

def ground(file,tier):
    faces=[p[t] for name,p,t in scene(file) if name.startswith((tier+'Skirt15',tier+'Skirt16'))]
    if not tier:faces+=shelves
    a,b,c=np.concatenate(faces).transpose(1,0,2)
    u=b-a;v=c-a
    def cross(x,y):return x[:,0]*y[:,2]-x[:,2]*y[:,0]
    det=cross(u,v)
    assert np.all(np.abs(det)>1e-9)
    def find(point):
        p=point-a;r=cross(p,v)/det;s=cross(u,p)/det
        sel=(r>=0)&(s>=0)&(r+s<=1)
        assert sel.any()
        return (a[:,1]+u[:,1]*r+v[:,1]*s)[sel].max()
    return find

levels=[ground('Park.bytes','')]+[ground('Views.bytes',tier) for tier in ('Mid','Far')]
depths=[]
while feet:
    q=next(iter(feet));ring=[]
    while True:
        ring.append(q);q=feet.pop(q)
        if q==ring[0]:break
    assert len(ring)==7
    foot=np.mean(ring,axis=0)
    depths.append([top(foot)-foot[1] for top in levels])
    for i in range(6):
        lift=[corners.pop(e) for e in zip(ring,ring[1:]+ring[:1])]
        ring=[a for a,b in lift]
        assert [b for a,b in lift]==ring[1:]+ring[:1]
    tips={cap.pop(e) for e in zip(ring,ring[1:]+ring[:1])}
    assert len(tips)==1
assert not corners and not cap and len(depths)==160
print('Minimum planted depth in metres by tier',np.min(depths,axis=0).round(4))
assert np.min(depths)>.88
print('PASS 160 ice formations, 480 seated bases, 6720 connected rising panels and 160 solid crests.')
