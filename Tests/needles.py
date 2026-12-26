"""Check the separate, near-only spruce parts in the exported Unity payload."""
from sightlines import scene,folder
import numpy as np
from scipy.spatial import cKDTree

colors={'123737','1F5141','1B4241','336047','284840','426A51','754225','D68A32'}
groups=set()
limbs=[]
trunks=[]
for name,v,f in scene('Park.bytes'):
    if not name.startswith('Flora'):continue
    if name.endswith('_553D32'):
        trunks.extend(v.reshape(-1,10,3))
    if name.split('_')[-1] not in colors:continue
    assert name not in groups
    groups.add(name)
    b=v.reshape(-1,4,3)
    shape=np.array([[0,2,3],[0,1,2]])[:,[0,2,1]]
    indices=shape+np.arange(len(b))[:,None,None]*4
    assert np.array_equal(indices.reshape(-1,3),f)
    a,c,d=v[f].transpose(1,0,2)
    normal=np.cross(c-a,d-a)
    assert (normal[:,1]>1.e-5).all(),name
    assert (b[:,0,1]>b[:,2,1]).all()
    assert (b[:,2:3,1]>b[:,[1,3],1]).all()
    limbs.extend(b)
assert len(groups)==56 and len(limbs)==21612
tops=np.array(trunks)[:,5:].mean(axis=1)
assert len(tops)==446
base=np.asarray(limbs)[:,0]
distance,t=cKDTree(tops[:,[0,2]]).query(base[:,[0,2]])
assert distance.max()<2.1
counts=np.bincount(t,minlength=446)
assert set(counts)=={40,50,98},np.unique(counts,return_counts=True)
roots=np.array(trunks)[:,:5].mean(axis=1)
a=roots[t];b=tops[t]
s=(base[:,1]-a[:,1])/(b[:,1]-a[:,1])
residual=np.linalg.norm(base-(a+s[:,None]*(b-a)),axis=1)
assert residual.max()<.001 and s.min()>.2 and s.max()<=1.0001
print('Maximum axis error %.3f mm'%(residual.max()*1000))
print('PASS 446 fir crowns with 40, 50 or 98 folded branches, maximum projected stem offset %.3f m'%distance.max())
# Independently find the nearest point on every horizontal route segment
# to each tree base. Since a convex triangle lies inside the disk of its
# furthest vertex, this also protects unsampled points of the full limb.
route=np.loadtxt(folder.parents[3]/'Generator/Route.csv',delimiter=',',skiprows=1)[:,[1,3]]
d=np.diff(route,axis=0)
l2=(d*d).sum(axis=1)
distance=[]
for p in roots[:,[0,2]]:
    q=p-route[:-1]
    k=np.clip((q*d).sum(axis=1)/l2,0,1)
    distance.append(np.linalg.norm(q-k[:,None]*d,axis=1).min())
radii=np.linalg.norm((np.asarray(limbs)-a[:,None])[:,:,[0,2]],axis=2).max(axis=1)
clearance=np.asarray(distance)[t]-radii
assert clearance.min()>2.,clearance.min()
print('PASS all branches clear the projected main centreline by at least %.3f m'%clearance.min())
raw=np.fromfile(folder/'Bough.bytes',dtype=np.uint8).reshape(256,256,4)
assert raw[:,0,3].max()==raw[:,-1,3].max()==raw[-1,:,3].max()==0
assert raw[0,128,3]>127 and raw[241:,128,3].max()>200
assert (np.ptp(raw,axis=(0,1))>125).all()
texture=raw.astype(float)/255
for level in range(6):
    alpha=texture[:,:,3]
    area=(alpha>=.4).mean()
    assert .46<area<.52,(level,area)
    print('Simulated box mip',level,len(alpha),'covered %.2f%%'%(100*area))
    n=len(texture)//2
    texture=texture.reshape(n,2,n,2,4).mean((1,3))
print('PASS 21612 folded boughs, 43224 upward triangles. CPU box mips only. No Unity sampler or GPU.')

# Test the actual triangular domain, including the two straight boundaries.
# A rectangular texture average alone does not detect a blade cut short at
# the sides. Samples across the width are weighted by the actual area.
def sample(a,u,v):
    x=u*len(a)-.5;y=v*len(a)-.5
    i=np.floor(x).astype(int);j=np.floor(y).astype(int)
    tx=x-i;ty=y-j
    def at(r,s):return a[(j+r).clip(0,len(a)-1),(i+s).clip(0,len(a)-1),3]
    return ((1-tx)*at(0,0)+tx*at(0,1))*(1-ty)+((1-tx)*at(1,0)+tx*at(1,1))*ty
v=(np.arange(384)+.5)/384
x=(np.arange(300)+.5)/300
img=raw.astype(float)/255
for level in range(6):
    n=len(img)
    for slope in [0.,.92]:
        w=.5*v/(1-slope+slope*v)
        u=.5+np.array([[-1.],[1.]])*w
        assert u.min()>=0. and u.max()<=1.
        side=np.mean(sample(img,u,v)>=.4)
        interior=sample(img,.5+(2*x[None,:]-1)*w[:,None],v[:,None])
        fill=np.average((interior>=.4).mean(1),weights=v)
        spine=np.mean(sample(img,v*0+.5,v)>=.4)
        if slope==0.:
            old=side
            assert .55<old<.61
        else:
            assert .48<fill<.54 and side<.03 and spine>.97
            print('Bough width',n,'straight rim %.2f%% to %.2f%%, cover %.2f%%, spine %.2f%%'%(
                100*old,100*side,100*fill,100*spine))
    img=img.reshape(n//2,2,n//2,2,4).mean((1,3))
print('PASS 6 bilinear fir levels, clipped rim under 3 percent, centre coverage above 97 percent. No GPU derivatives tested.')
