"""First hits on orange route markers along the exported route, in Blender.

Run after Tests/import_entry.py. BVH stacks every tier plus the visible
fixture boxes of both states, including opaque foliage cards. No Unity.
"""
from itertools import product
from pathlib import Path
from mathutils.bvhtree import BVHTree
import csv,sys
import numpy as np
sys.path.insert(0,str(Path.cwd()/'Tests'))
from sightlines import scene

def boxes():
    corners=np.array(list(product([-1.,1.],repeat=3)))
    quads=np.array([[0,1,3,2],[4,6,7,5],[4,5,1,0],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
    for state in ('layout','active'):
        with open('work/'+state+'.tsv',encoding='utf8') as f:
            for row in csv.reader(f,delimiter='\t'):
                if row[0] in ('trigger','text') or row[17]=='-':continue
                center=np.array(row[2:5],float)
                rot=np.array(row[5:14],float).reshape(3,3)
                dims=np.array(row[14:17],float)
                yield row[1],center+(corners*dims/2)@rot,np.vstack((quads[:,[0,1,2]],quads[:,[0,2,3]]))

def geometry(route):
    vs=[];fs=[];owners=[];names=[];offset=0
    caps=[];decks=[];ident=[];wands=[];secondary=2000;posts=[]
    for obj in (scene('Park.bytes'),scene('Views.bytes'),boxes()):
        for name,p,f in obj:
            if name.startswith('Markers_') and name.endswith('_193340'):
                posts.append(p.reshape(-1,12,3))
                assert len(f)==len(p)//12*16
                assert np.all(f//12==np.arange(len(f))[:,None]//16)
                assert not np.any((f%12>=6).all(1))
            if name.startswith('Deck_'):decks.append(p.reshape(-1,2,3))
            if name.startswith('Markers_') and name.endswith('_FB6929'):
                caps.append(p.reshape(-1,2,12,3))
                assert len(f)==len(p)//12*20
                assert np.all(f//12==np.arange(len(f))[:,None]//20)
                ident.extend(range(len(ident),len(ident)+len(f)//20))
                owners.append(np.repeat(ident[-(len(f)//20):],20))
            elif name.startswith('Guides') and name.endswith('_FF691D'):
                assert len(f)==len(p)//8*12
                assert np.all(f//8==np.arange(len(f))[:,None]//12)
                # Rule out orange diagrams on the three optional paths.
                pts=p.reshape(-1,8,3)
                take=np.isclose(np.ptp(pts[:,:,1],axis=1),.31,atol=.001)
                large=np.isclose(np.ptp(pts[:,:,1],axis=1),.37,atol=.001)
                take|=large
                names.append(name)
                wands.append(pts[take].mean(1)-np.where(large[take,None],.10,.080)*np.array([0,1,0]))
                owners.append(np.repeat(np.where(take,secondary+np.cumsum(take)-1,-len(names)),12))
                secondary+=int(take.sum())
            else:
                names.append(name)
                owners.append(np.full(len(f),-len(names),np.int32))
            vs.append(p);fs.append(f+offset);offset+=len(p)
    deck=np.concatenate([p[:-1] for p in decks]+[decks[-1][-1:]]).mean(1)
    assert np.abs(deck-route[:,1:4]).max()<.001
    caps=np.concatenate(caps)
    assert caps.shape==(481,2,12,3)
    assert np.max(np.abs(caps.mean(axis=(1,2))[:,[0,2]]-deck[::20,[0,2]]))<.001
    # Shafts must finish inside their opaque caps with no coincident lid.
    shafts=np.concatenate(posts)
    lids=caps.reshape(-1,12,3)
    assert shafts.shape==lids.shape==(962,12,3)
    assert np.max(np.abs(shafts[:,:6,1]-np.repeat(deck[::20,1],2)[:,None]))<.001
    assert np.max(np.abs(lids[:,6:,1]-shafts[:,6:,1]-.04))<.001
    assert np.max(np.abs(shafts.mean(1)[:,[0,2]]-lids.mean(1)[:,[0,2]]))<.001
    assert np.max(np.linalg.norm((shafts-shafts.mean(1)[:,None])[:,:,[0,2]],axis=2))<.046
    assert np.min(np.linalg.norm((lids-lids.mean(1)[:,None])[:,:,[0,2]],axis=2))>.067
    wands=np.concatenate(wands)
    wide=np.zeros(len(deck),bool)
    table=np.full(len(deck),-1)
    for i,q in enumerate(wands):
        k=np.linalg.norm(deck-q,axis=1).argmin()
        assert table[k]<0
        table[k]=i
        diff=q-deck[k]
        special=abs(diff[1]-1.1)<.001
        wide[k]=special
        pad=min(route[k,7]-.26,4.55) if special else route[k,7]-.28
        right=np.array([route[k,6],0.,-route[k,5]])
        side=np.sign(right@diff) if special else 1
        target=deck[k]+right*(pad*side)+[0,1.10 if special else 1.02,0]
        assert np.linalg.norm(q-target)<.002,(k,q,target)
    assert wide.sum()==20 and len(wands)==530
    print('PASS 962 primary shafts, 510 small sleeves and 20 extra wands. No coplanar shaft lids.',flush=True)
    bvh=BVHTree.FromPolygons(np.concatenate(vs),np.concatenate(fs),all_triangles=True)
    return deck,caps.mean(2),bvh,np.concatenate(owners),names,wands,table,wide

def runs(mask):
    edges=np.flatnonzero(np.diff(np.r_[0,mask,0]))
    return sorted([((b-a)*2.5,a*2.5,(b-1)*2.5) for a,b in edges.reshape(-1,2)],reverse=True)

def inspect():
    route=np.loadtxt('Generator/Route.csv',skiprows=1,delimiter=',')
    deck,caps,bvh,owners,names,wands,table,wide=geometry(route)
    tested=missed=single=rescued=0
    for direction,eye,offset in product((1,-1),(1.10,1.65),(0.,-.9,.9)):
        n=len(route)
        right=np.column_stack((route[:,6],np.zeros(n),-route[:,5]))
        start=deck+[0,eye,0]+offset*right
        # Horizontal camera, 16:9, 60 degrees vertical.
        ahead=np.column_stack((route[:,5],np.zeros(n),route[:,6]))*direction
        index=np.arange(n)
        count=np.zeros(n,int)
        labelled=np.zeros(n,int)
        sectors={}
        strong=np.zeros(n,bool)
        # At least one second ray 6 cm higher or lower on the same sleeve.
        def spans_height(i,delta,owner):
            for dy in (-.06,.06):
                d=delta+[0,dy,0]
                if abs(d[1])>=(d@ahead[i])*.57735:continue
                hit=bvh.ray_cast(start[i],d,77.)[2]
                if hit is not None and owners[hit]==owner:return True
            return False
        for lead in (0,1):
            k=(index//20+lead+1) if direction==1 else (index-1)//20-lead
            for side in (0,1):
                valid=(k>=0)&(k<=480)
                delta=caps[np.clip(k,0,480),side]-start
                z=(delta*ahead).sum(1)
                x=(delta*right).sum(1)
                valid&=(np.abs(k*20-index)*2.5<=75)&(abs(x)<z*1.0264)&(abs(delta[:,1])<z*.57735)
                labelled+=valid
                for i in np.flatnonzero(valid&~strong):
                    _,_,hit,dist=bvh.ray_cast(start[i],delta[i],77.)
                    if hit is not None and owners[hit]==2*k[i]+side:
                        count[i]+=1
                        strong[i]=spans_height(i,delta[i],owners[hit])
                    else:
                        blocker=names[-owners[hit]-1] if hit is not None and owners[hit]<0 else 'other post'
                        sectors.setdefault(i,[]).append(blocker)
        interior=(index>=8)&(index<=9592)
        # Hold the twenty new wands out of the candidate list on the
        # first pass. Their geometry remains in the occlusion tree.
        for extra in (False,True):
            for i in np.flatnonzero(~strong&interior):
                for k in range(i+direction,i+31*direction,direction):
                    if k<0 or k>=n:break
                    j=table[k]
                    if j<0 or wide[k]!=extra:continue
                    delta=wands[j]-start[i]
                    z=delta@ahead[i]
                    if abs(delta@right[i])>=z*1.0264 or abs(delta[1])>=z*.57735:continue
                    labelled[i]+=1
                    hit=bvh.ray_cast(start[i],delta,77.)[2]
                    if hit is not None and owners[hit]==2000+j:
                        count[i]+=1
                        strong[i]=spans_height(i,delta,owners[hit])
                        if strong[i]:break
                    else:
                        blocker=names[-owners[hit]-1] if hit is not None and owners[hit]<0 else 'other post'
                        sectors.setdefault(i,[]).append(blocker)
            if not extra:
                rescued+=int((interior&~strong).sum())
        holes=interior&(count==0)
        spans=runs(holes)
        print('direction',direction,'eye',eye,'offset',offset,'unmarked',int(holes.sum()),'frustum',int((interior&(labelled==0)).sum()),'spans',len(spans),flush=True)
        tested+=int(interior.sum())
        missed+=int(holes.sum())
        single+=int((interior&~strong).sum())
        if (interior&~strong).any():print('NO SECOND',*index[interior&~strong][:20])
        for m,a,b in spans[:4]:
            print('%g metres at %g..%g'%(m,a,b),sectors.get(round((a+b)/5),[]),flush=True)
    print('Samples',tested,'without centre hit',missed,'without paired hit',single,flush=True)
    print('Cases requiring the new wands for a paired hit',rescued)
    assert rescued>0
    assert tested==115020 and not missed and not single
    print('PASS 115020 first-hit pairs on individual orange sleeves. No fog, shading, VR or player-obstruction test.')
if __name__=='__main__':inspect()
