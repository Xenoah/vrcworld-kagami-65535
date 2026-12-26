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

# The lake contains tightly clustered trees and overlapping stones.
# Recover each assignment from the actual trunk axis, not the nearest
# point on the horizontal map. The road runs above several treetops.
islands=[]
sprigs=[]
stems=[]
tints=set()
for name,v,f in scene('Park.bytes'):
    if not name.startswith('BC_'):continue
    color=name[-6:]
    if color in ['364C44','45584B','4D6150','3F5148']:islands.extend(v[f])
    if color=='553D32':stems.extend(v.reshape(-1,10,3))
    if color not in colors:continue
    tints.add(color)
    b=v.reshape(-1,4,3)
    assert np.array_equal((shape+4*np.arange(len(b))[:,None,None]).reshape(-1,3),f)
    a,c,d=v[f].transpose(1,0,2)
    assert (np.cross(c-a,d-a)[:,1]>1.e-5).all()
    assert (b[:,0,1]>b[:,2,1]).all() and (b[:,2:3,1]>b[:,[1,3],1]).all()
    sprigs.extend(b)
assert len(sprigs)==21888 and tints==colors and len(stems)==512
trunk=np.array(stems)
root=trunk[:,:5].mean(axis=1)
top=trunk[:,5:].mean(axis=1)
leaves=np.array(sprigs)
origin=leaves[:,0]
candidates=cKDTree(root[:,[0,2]]).query_ball_point(origin[:,[0,2]],2.)
which=np.repeat(np.arange(len(origin)),[len(row) for row in candidates])
index=np.concatenate(candidates).astype(int)
axis=top[index]-root[index]
w=(origin[which,1]-root[index,1])/axis[:,1]
err=np.linalg.norm(origin[which]-root[index]-w[:,None]*axis,axis=1)
best=np.full(len(origin),np.inf)
np.minimum.at(best,which,err)
assert best.max()<.001
mask=err==best[which]
assert np.array_equal(which[mask],np.arange(len(origin)))
ids=index[mask]
assert (w[mask]>.2).all() and (w[mask]<1.0001).all()
assert np.array_equal(np.bincount(ids),[36]*480+[144]*32)
# A vertical line through each stem foot must cross the topmost plate
# above its foot, below the leader, even where two islands intersect.
faces=np.array(islands)
lo=faces.min(axis=1)
hi=faces.max(axis=1)
cover=[]
for x,y,z in root:
    f=faces[(lo[:,0]<=x)&(lo[:,2]<=z)&(hi[:,0]>=x)&(hi[:,2]>=z)]
    a,b,c=f.transpose(1,0,2)
    def side(p,q):return (q[:,2]-p[:,2])*(x-p[:,0])-(q[:,0]-p[:,0])*(z-p[:,2])
    edges=np.array([side(a,b),side(b,c),side(c,a)])
    inside=((edges<=0).all(axis=0)|(edges>=0).all(axis=0))&(abs(edges.sum(axis=0))>1.e-7)
    normal=np.cross(b-a,c-a)[inside]
    cover.append((((a[inside]-[x,y,z])*normal).sum(axis=1)/normal[:,1]).max())
assert np.max(np.abs(np.array(cover)-.48))<.003
assert (top[:,1]-root[:,1]-cover).min()>2.8
# Disjoint either in plan or elevation. Each tree is enclosed in a
# vertical cylinder and segment heights are bounded by their endpoints.
radii=np.linalg.norm((trunk-root[:,None])[:,:,[0,2]],axis=2).max(axis=1)
np.maximum.at(radii,ids,np.linalg.norm((leaves-root[ids,None])[:,:,[0,2]],axis=2).max(axis=1))
high=trunk[:,:,1].max(axis=1)
np.maximum.at(high,ids,leaves[:,:,1].max(axis=1))
road=np.loadtxt(folder.parents[3]/'Generator/Route.csv',delimiter=',',skiprows=1)[:,2]
ceiling=np.minimum(road[1:],road[:-1])
delta=np.diff(route,axis=0)
under=[]
for i,p in enumerate(root[:,[0,2]]):
    q=p-route[:-1]
    k=np.clip((q*delta).sum(axis=1)/l2,0,1)
    mask=np.linalg.norm(q-k[:,None]*delta,axis=1)<radii[i]+2.5
    if mask.any():under.append(ceiling[mask].min()-high[i])
assert under and min(under)>3.
print('PASS 512 lakeside roots, %.3f to %.3f m embedded, %d overlapping in plan with %.3f m minimum vertical space.'%(
    min(cover),max(cover),len(under),min(under)))
print('PASS 21888 lakeside boughs, maximum axis error %.3f mm.'%(best.max()*1000))

# Independent base-mip reference for the shoreline shader. Use real
# centroids on the same island rocks whose tops support the trees.
lake,=[v for name,v,f in scene('Park.bytes') if name=='Lake']
assert abs(lake[:,1]+3201.45).max()<.0002
image=np.fromfile(folder/'Strata.bytes',dtype=np.uint8).reshape(512,512,4)/255.
def field(u,v):
    from scipy.ndimage import map_coordinates
    return [map_coordinates(s,(512*v-.5,512*u-.5),order=1,mode='grid-wrap') for s in image.transpose(2,0,1)]
def roll(low,high,x):
    t=np.clip((x-low)/(high-low),0,1)
    return t*t*(3-2*t)
centres=faces.mean(axis=1)
x,y,z=centres.T*1.72
a=x+y*.191;b=z-y*.294
broad=field(a*.039,b*.039)
grain=field((.72*a-.69*b)*.226,(.69*a+.72*b)*.226)
vein=field(.062*(x+z),.147*y+.03*broad[0])[2]
split=roll(.56,.66,vein+.16*(grain[0]-.5))
chips=roll(.72,.96,grain[1])
above=centres[:,1]-lake[0,1]
dry=roll(.06,.76,above+.32*(grain[0]-.5)+.21*(broad[0]-.5))
normal=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
facing=normal[:,1]/np.linalg.norm(normal,axis=1)
admit=roll(.39,.87,facing)
growth=roll(.40,.67,.62*broad[3]+.29*grain[3]+.09*grain[1])
lichen=.84*dry*growth*admit
bed=.37+.53*broad[0]+.47*grain[1]+.48*split+.18*chips
wet=(above>=0)&(above<.12)
dryland=above>1.03
assert len(centres)==7296 and wet.sum()>30 and dryland.sum()>600
assert dry[wet].max()<.47 and dry[dryland].min()==1
assert np.all(lichen[facing<.39]==0) and (lichen[dryland]>.35).sum()>50
assert np.ptp(bed[dryland])>1. and np.isfinite(lichen).all()
print('PASS 7296 island faces, %d near the waterline, %d on upper rock and %d with high lichen weight. CPU reference only.'%(
    wet.sum(),dryland.sum(),(lichen[dryland]>.35).sum()))
