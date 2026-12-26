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

# Reconstruct the actual open perimeter edges, not just the axes.
# Glacier and Lab16 have independent culling distances in the scene.
from talus import ground as probe
walls=[];shards=[]
for name,p,f in scene('Park.bytes'):
    key=name[-6:]
    if name.startswith('Glacier_') and key in sides:
        abcd=p.reshape(-1,4,3)
        shards.append(abcd)
        assert (abcd[:,[3,2],1]>abcd[:,[0,1],1]).all(),name
    if name.startswith(('Lab16_','Glacier_')) and key in deep:
        walls.extend(p.reshape(-1,4,3)[:,:2])
assert len(walls)==2128 and sum(map(len,shards))==3024
assert len({tuple(q[0]) for q in walls})==2128
assert {tuple(q[1]) for q in walls}=={tuple(q[0]) for q in walls}
walls=np.asarray(walls)
t=np.linspace(0,1,49)[None,:,None]
xy=(walls[:,:1]*(1-t)+walls[:,1:]*t).reshape(-1,3)
for level,file in [('', 'Park.bytes'),('Mid','Views.bytes'),('Far','Views.bytes')]:
    # No Glacier mesh in this reference. It can be absent independently.
    soil=probe(file,level,xy[:,[0,2]],np.empty((0,3,3)))
    z=soil-xy[:,1]
    print(level or 'Near',len(z),'bare bank tests, min %.4f m buried'%z.min())
    assert np.isfinite(z).all() and z.min()>.16
print('PASS 312816 ice edge positions without the near shelf and 144 smaller fragments with rising sides.')

# Use the actual ring corners, not the input radius. Check the sign of
# every cap triangle and the distribution of projected crest widths.
from sightlines import folder
v,f=next((p,tri) for name,p,tri in scene('Park.bytes') if name=='Lab16_E7F6FC')
faces=v[f][:,:,[0,2]]
a,b,c=faces.transpose(1,0,2)
u=b-a;w=c-a
area=.5*(u[:,1]*w[:,0]-u[:,0]*w[:,1])
assert len(area)==1120 and (area>0).all()
plan=area.reshape(-1,7).sum(axis=1)
assert plan.min()>1. and 2.65<np.median(plan)<2.75
print('PASS 1120 upright crest triangles. Median horizontal crest area %.4f square metres.'%np.median(plan))
# Sample the packed field and all three projections at visible geometry.
# sRGB conversion is deliberately not part of the texture read.
tile=np.fromfile(folder/'Firn.bytes',np.uint8).reshape(512,512,4).astype(float)/255
axes=np.array([[(.093,.019,.063),(.004,.21,.007)],[(-.13,.031,.212),(-.015,.226,-.007)],
               [(.63,.057,-.34),(.38,.098,.61)]])
def sample(uv):
    ij=uv*512-.5
    a=np.floor(ij).astype(int)
    dx,dy=(ij-a).T
    return sum(tile[(a[:,1]+j)%512,(a[:,0]+i)%512]*
               ((dx if i else 1-dx)*(dy if j else 1-dy))[:,None] for i in (0,1) for j in (0,1))
seams=0
colors=set()
for name,p,f in scene('Park.bytes'):
    if not (name.startswith(('Glacier_','IceCut17_')) or
            (name.startswith('Lab16_') and name[-6:] in sides|{'E7F6FC'}) or
            (name.startswith('Flora') and name[-6:] in {'42789E','64B7CF','98D6E5'})):continue
    colors.add(name)
    centers=p[f].mean(axis=1)
    fields=np.stack([sample(centers@axis.T) for axis in axes])
    cracks=np.clip(np.einsum('i,ij->j',[1,.77,.32],fields[:,:,0]),0,1)
    assert cracks.std()>.02 and fields[:,:,1].std()>.045 and fields[:,:,2].std()>.09
    seams+=len(cracks)
assert len(colors)==40
print('PASS 40 ice meshes,',seams,'triangle centres with projected bands, fractures and snow. No device filtering test.')
