"""Registration of camp markers and excursion routes on the actual RGBA atlas."""
import numpy as np
from access import work,objects,station,visibility
from sightlines import scene,stations,folder

atlas=np.fromfile(folder/'Atlas.bytes',np.uint8).reshape(1024,2048,4)
assert (atlas[:,:,3]==255).all()
def uv(points):
    # Derive both scales independently of the rasteriser.
    return np.stack((.5+points[...,2]/13920,.57-points[...,0]/6960),axis=-1)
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

# Identify plate boundaries directly in the exported RGBA. Each glyph
# must appear within a separate plaque. Dark interiors of letters are
# smaller components and cannot substitute for the surrounding plaque.
from scipy.ndimage import label as components,find_objects
plate=(atlas[:,:,:3]==[10,34,44]).all(axis=2)
areas,total=components(plate)
labels=[]
kinds=[]
for region in find_objects(areas):
    y,x=region
    dims=(x.stop-x.start,y.stop-y.start)
    if dims[0]<24 or dims[1]<22:continue
    if dims==(98,38):kind='portal';allowed=[gold]
    elif dims==(49,49):kind='spur';allowed=[gold,frost]
    else:assert dims==(46,34),dims;kind='cp';allowed=[cream]
    image=atlas[region][:,:,:3]
    ink=np.logical_or.reduce([(image==color).all(axis=2) for color in allowed])
    if kind=='spur':
        # Exclude leader strokes outside the circular badge. The CP20
        # leader and the letter E deliberately share the same blue ink.
        y0,x0=np.ogrid[-24:25,-24:25]
        ink &= x0*x0+y0*y0<=24**2
        assert not np.any(ink&(x0*x0+y0*y0>=23**2))
    py,px=np.where(ink)
    assert len(px)>65 and np.ptp(py)>=19 and min(py)>0 and max(py)<dims[1]-1
    assert min(px)>0 and max(px)<dims[0]-1
    labels.append([[x.start,y.start],[x.stop,y.stop]])
    kinds.append(kind)
assert (kinds.count('portal'),kinds.count('cp'),kinds.count('spur'))==(9,24,5),kinds
bounds=np.array(labels)
print('PASS 38 disjoint printed labels, 9 portal camps, 24 ordinary checkpoints and 5 excursions.')

# In chart units, bound every orientation by a circle around the pivot.
# Perspective moves a raised arrow outward relative to the printed sheet.
# Use the actual corner depths of the exported pointer and rim. At neutral
# opening the viewer is 0.82 sheet units away and 0.018 below centre.
# Include 40 mm of horizontal eye shift on either side of the head.
from itertools import product
corners=np.array(list(product([-1.,1.],repeat=3)))
arrows=[]
for name,scale in [('pocket',1.),('climbmap',.715),('pre14',1.),('post14',1.)]:
    items=list(objects(work/(name+'.tsv')))
    paper,=[b for b in items if b.kind=='atlas']
    anchor,=[b for b in items if b.name=='Position']
    for b in items:
        if b.name not in ('Position','Arrow rim','Arrow face'):continue
        delta=(b.p-anchor.p+(corners*b.extent)@b.rotation)@paper.rotation.T/scale
        depth=-((b.p-paper.p+(corners*b.extent)@b.rotation)@paper.rotation.T)[:,2]/scale
        arrows.append((np.linalg.norm(delta[:,:2],axis=1).max(),depth.min(),depth.max()))
assert len(arrows)==20
radius,_,depth_high=np.max(arrows,axis=0)
assert min(a[1] for a in arrows)>0
assert radius<.034 and depth_high<.019
paths=[]
for name,v,f,lo,hi in meshes:
    if name.startswith(('Deck_','Byway','Pass17A_','Pass17B_','Pass19A_','Pass19B_')):
        paths.append(uv(v)*[2048,1024])
assert len(paths)==39,len(paths)
# Add the direct segments across both ladder gaps, including unwalkable
# vertical space. For any point in the horizontal bounds of a triangle,
# perspective at the max/min depth and both eye offsets bounds the whole
# projection. Test rectangles including their margins, not just centres.
regions=[]
for path in paths:
    pair=path.reshape(-1,2,2)
    regions.append(np.concatenate([pair[1:],pair[:-1]],axis=1))
for cp in (17,19):
    lips=[]
    for end in 'AB':
        v,=[v for n,v,f,lo,hi in meshes if n.startswith('Pass%d%s_'%(cp,end))]
        lips.append(uv(v[[0,-2]])*[2048,1024])
    d=np.linalg.norm(lips[0][:,None]-lips[1][None,:],axis=2)
    a,b=np.unravel_index(d.argmin(),d.shape)
    assert d[a,b]<2.
    regions.append(np.array([[lips[0][a],lips[1][b]]*2]))
decks=np.concatenate(regions)
lo=decks.min(axis=1);hi=decks.max(axis=1)
unit=2048/1.08
margin=radius*unit*.82/(.82-depth_high)
left=lo.copy();right=hi.copy()
for eye in (-.04/.715,.04/.715):
    q=[1024+eye*unit,512-.018*unit]
    factor=.82/(.82-depth_high)
    left=np.minimum(left,q+(lo-q)*factor)
    right=np.maximum(right,q+(hi-q)*factor)
def clearance(bounds,left,right):
    d=np.maximum(0,np.maximum(left[:,None]-bounds[:,1],bounds[:,0]-right[:,None]))
    return np.linalg.norm(d,axis=-1).min(axis=0)
space=clearance(bounds,left,right)-margin
print('Projected radius %.2f pixels. Minimum space %.2f pixels.'%(margin,space.min()))
assert space.min()>6.,(bounds[space.argmin()],space.min())
print('PASS 38 plates outside every heading on %d projected walk cells at map opening. No stereo rasterisation.'%len(decks))
