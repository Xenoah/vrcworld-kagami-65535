"""Offline geometry test using Blender's CPU BVH, in Unity XYZ metres. No PhysX."""
import sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sightlines import scene, np, stations
from mathutils.bvhtree import BVHTree
from mathutils import Vector
down=Vector((0,-1,0))
up=-down
grounds={}
walk={}
probes=0
pairs=[]
flags=collections.Counter()
for name,v,t in scene('Park.bytes'):
    if name.startswith(('Deck_', 'Byway', 'Pass')):
        walk[name]=v.reshape(-1,2,3)
    if not name.startswith(('Skirt','Ridge','Rampart','Berm')):continue
    tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    grounds[name]=(tree,v.min(axis=0),v.max(axis=0))
    a,b,c=v[t].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    assert n[:,1].min()>=0 and np.isfinite(n).all(),name
    if name.startswith('Ridge'):continue
    valid=n[:,1]>=np.linalg.norm(n,axis=1)*.58
    valid&=n[:,1]>1e-6
    if name.startswith('Skirt'):
        valid&=np.any(t%7==0,axis=1)
        assert valid.sum()==1200
        pairs.append((name[5:7],v.reshape(2,301,7,3)))
    for p in (a+(b-a+c-a)/3)[valid]:
        hit=tree.ray_cast(Vector(p)+up*.25,down,.5)[0]
        if hit is None or abs(hit.y-p[1])>.02:flags[name]+=1
        probes+=1
print('New terrain',len(grounds),'walk',len(walk),'rays',probes,'failures',flags,flush=True)
assert len(grounds)==76 and len(walk)==39 and not flags
for key,v in pairs:
    assert np.array_equal(walk['Deck_'+key], v[:,:,0,:].transpose(1,0,2))
    if key!='31':assert np.array_equal(v[:,-1],dict(pairs)['%02d'%(int(key)+1)][:,0])
# Cast through the body volume from above the walking surface on three lanes.
tested=0
for name,strip in walk.items():
    lanes=[]
    for ratio in (.18,.5,.82):
        p=strip[:,0]*(1-ratio)+strip[:,1]*ratio
        for s in (.13,.38,.63,.88):lanes.append(p[:-1]*(1-s)+p[1:]*s)
    pts=np.concatenate(lanes)
    tested+=len(pts)
    for tag,(tree,lo,hi) in grounds.items():
        if (pts.min(0)>hi).any() or (pts.max(0)+[0,2,0]<lo).any():continue
        mask=((pts<=hi)&(pts+[0,2,0]>=lo)).all(axis=1)
        for p in pts[mask]:
            hit=tree.ray_cast(Vector(p)+up*2,down,1.91)[0]
            if hit is not None:flags[(name,tag)]+=1
print('Walk body verticals',tested,'interferences',flags,flush=True)
assert not flags
# Check the actual landing centres and leave the ice slot open on either
# side of the narrow bridge. No virtual cover across CP17 or CP19.
for station in stations:
    for p in [station[1:4]+np.array([x,0,z]) for x in (-.7,0,.7) for z in (-.7,0,.7)]:
        assert not any(tree.ray_cast(Vector(p)+up*2,down,2.02)[0] for tree,_,_ in grounds.values())
lip=sorted(k for k in walk if k.startswith('Pass17'))
a,b=walk[lip[0]][-1],walk[lip[1]][0]
for s in np.linspace(.07,.93,15):
    edge=a*(1-s)+b*s
    for w in (.15,.5,.85):
        p=edge[0]*(1-w)+edge[1]*w
        assert not any(tree.ray_cast(Vector(p)+up*2,down,6)[0] for tree,_,_ in grounds.values())
print('PASS all 32 edge pairs, 31 shared seams, 297 arrival offsets and 45 below-bridge shafts. Offline BVH only.')
