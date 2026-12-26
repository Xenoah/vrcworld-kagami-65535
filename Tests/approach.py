"""Check whether each normal interaction point can be reached from the trail.

Use 4-neighbour connectivity on the flat landings and the optional summit spur.
Conservative horizontal bounds are used for scenery. This is a sampled test.
"""
import numpy as np
from scipy.ndimage import distance_transform_edt,label
from scipy.spatial import cKDTree
from access import objects,station,obstacles,effort,work
from sightlines import scene,stations

STEP=.10
RADIUS=.32
FOOTING=['Apron','Spur A','Spur B','Spur C']

def ground(cp,meshes,fine=False):
    row=stations[cp]
    basis=np.array([[row[6],0,-row[5]],[0,1,0],[row[5],0,row[6]]])
    low=np.array([-28,-41] if cp==32 else [-9,-9])
    high=np.array([9,12])
    if fine:low,high=np.array([-23,-37]),np.array([-16,-33])
    step=.01 if fine else STEP
    grid=np.indices(tuple(np.rint((high-low)/step).astype(int)+1)).transpose(1,2,0)
    offset=grid.reshape(-1,2)*step+low
    xyz=offset@basis[[0,2]]+row[1:4]
    support=np.zeros(len(xyz),bool)
    blocked=np.zeros(grid.shape[:2],bool)
    for name,v,f,lo,hi in meshes:
        if hi[1]<row[2]-.01 or lo[1]>row[2]+1.92:continue
        local=(v-row[1:4])@basis.T
        if name.startswith('Deck_'):
            # Only the level portion at the station elevation is walkable here.
            for tri in local[f[np.max(np.abs(local[:,1][f]),axis=1)<.01]]:
                inside=np.ones(len(offset),bool)
                for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                    edge=b-a
                    inside&=edge[2]*(offset[:,0]-a[0])-edge[0]*(offset[:,1]-a[2])>=-1.e-6
                support|=inside
        else:
            tri=local[f]
            mask=(tri[:,:,1].max(axis=1)>.055)&(tri[:,:,1].min(axis=1)<1.92)
            tri=tri[mask][:,:,[0,2]]
            a=tri.min(axis=1);b=tri.max(axis=1)
            relevant=((b>=low)&(a<=high)).all(axis=1)
            begin=np.maximum(0,np.floor((a[relevant]-low)/step).astype(int))
            end=np.ceil((b[relevant]-low)/step).astype(int)+1
            for (i,j),(u,w) in zip(begin,end):blocked[i:u,j:w]=True
    return xyz,support,blocked,step,cKDTree(xyz)

def flood(cp,mapdata,boxes):
    xyz,grounded,blocked,step,tree=mapdata
    support=grounded.copy()
    for b in boxes:
        if b.name in FOOTING:
            assert abs(b.p[1]+b.extent[1]-stations[cp,2])<.01
            support|=(np.abs((xyz-b.p)@b.rotation.T)[:,[0,2]]<=b.extent[[0,2]]).all(axis=1)
    # Require spare space on both sides of each grid step, including
    # the final offset from a cell centre to the true target.
    raw=support.reshape(blocked.shape)&~blocked
    free=distance_transform_edt(raw)*step>RADIUS+step
    for b in obstacles(boxes):
        ids=tree.query_ball_point(b.p,np.linalg.norm(b.extent)+2.35)
        if ids:free.flat[ids]=free.flat[ids]&(effort(b,xyz[ids])>step*.72)
    regions,_=label(free)
    return regions.ravel()

def check(combined=None):
    models=[(n,v,t,v.min(axis=0),v.max(axis=0)) for n,v,t in scene('Park.bytes')]
    poses={'combined':combined} if combined is not None else {key:list(objects(work/(key+'.tsv'))) for key in ['layout','active']}
    # The two ladder junctions are on ramps, far from the flat CP
    # grid. Tests/crossings.py covers the four transfers and two step controls separately.
    for key,items in poses.items():
        assert sum(b.kind=='button' and b.name.startswith('Cross Pass') for b in items)==4
        assert sum(b.kind=='button' and b.name.startswith('Steps Pass') for b in items)==2
    total=0
    for cp in range(0,33,4):
        base=ground(cp,models)
        xyz,_,_,_,tree=base
        if cp==32:fine=ground(cp,models,True)
        for key,items in poses.items():
            boxes=[b for b in items if station(b)==cp]
            regions=flood(cp,base,boxes)
            start=regions[tree.query(stations[cp,1:4])[1]]
            assert start,(cp,key,'CP centre blocked')
            if cp==32:
                # Require both 10 cm and 1 cm approaches, sharing a free node.
                upper=flood(cp,fine,boxes)
                centre=xyz[regions==start]
                gaps,ids=fine[-1].query(centre)
                linked=set(upper[ids[gaps<1.e-5]])-{0}
                assert linked
            count=0
            for b in boxes:
                if b.kind!='button' or b.name.startswith(('Cross Pass','Steps Pass')):continue
                stand=b.p+(1 if b.name=='Summit | transmit' else -1)*1.26*b.rotation[2]
                stand[1]=stations[cp,2]
                error,cell=tree.query(stand)
                assert error<.072 and regions[cell]==start,(cp,key,b.name,error,regions[cell])
                if cp==32 and stand[2]<stations[cp,3]-30:
                    gap,index=fine[-1].query(stand)
                    assert gap<.0072 and upper[index] in linked,(cp,key,b.name,gap,upper[index])
                count+=1
            print('CP%02d'%cp,key,count,'reachable interactions')
            total+=count
    assert total==69*len(poses)
    print('PASS 69 approaches per pose, 10 cm grid with 1 cm summit inset, 32 cm radius, 4-connected.')
    print('No moving occupants, other LOD tiers, off-grid hazards or physical walking simulated.')

if __name__=='__main__':check()
