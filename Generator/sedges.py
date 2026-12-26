"""Subalpine sedges on the margin of the heath. All coordinates are metres."""
import numpy as np
from scipy.spatial import cKDTree
import talus

def hidden(tri,land):
    # Intersect each projected base with the local linear ground pieces.
    # The difference of elevations is affine on each clipped polygon,
    # so it is enough to check its corners. Reject gaps and overlapping
    # terrain by requiring the sum of the areas to match the whole base.
    lo=land[:,:,:2].min(axis=1);hi=land[:,:,:2].max(axis=1)
    tree=cKDTree((lo+hi)*.5)
    radius=np.linalg.norm(hi-lo,axis=1).max()*.5+.002
    def area(q):
        a=q[0]
        return abs(sum((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]) for b,c in zip(q[1:],q[2:])))
    def cover(t):
        low=t[:,:2].min(axis=0);high=t[:,:2].max(axis=0)
        idx=tree.query_ball_point((low+high)*.5,radius+np.linalg.norm(high-low)*.5)
        idx=np.asarray(idx,dtype=int)
        k=idx[((lo[idx]<=high)&(hi[idx]>=low)).all(axis=1)]
        total=0.
        for a,b,c in land[k]:
            # Clip a rock triangle in barycentric coordinates of the ground.
            u=b-a;v=c-a
            det=u[0]*v[1]-v[0]*u[1]
            if abs(det)<1e-10:continue
            x,y,z=(t-a).T
            s=(x*v[1]-y*v[0])/det;r=(y*u[0]-x*u[1])/det
            p=list(np.column_stack([s,r,1-s-r,s*u[2]+r*v[2]-z]))
            for j in range(3):
                q=[]
                for e,f in zip(p,p[1:]+p[:1]):
                    if e[j]>=0:q.append(e)
                    if (e[j]>=0)!=(f[j]>=0):q.append(e+(f-e)*e[j]/(e[j]-f[j]))
                p=q
                if len(p)<3:break
            if len(p)<3:continue
            if min(x[3] for x in p)<.07:return False
            total+=abs(det)*area(p)
        return area(t)>.00001 and abs(total-area(t))<1.e-7
    return np.asarray([cover(t) for t in tri])

def place(g):
    patches=range(7,12)
    candidates=[]
    caps=[]
    for (key,c),(points,faces) in g.buckets.items():
        if not key.startswith('Flora') or int(key[5:]) not in patches or c not in ('435450','545B54','625D50'):continue
        # The last n-2 faces of each four-ring rock form its base.
        # Do not touch any of the 8-vertex scree slabs.
        f=np.asarray(faces);v=np.asarray(points,np.float32).astype(float)
        top=np.maximum.accumulate(f.max(axis=1))
        seams=np.r_[0,np.where(f[1:].min(axis=1)>top[:-1])[0]+1,len(f)]
        for a,b in zip(seams,seams[1:]):
            start=f[a:b].min();size=f[a:b].max()+1-start
            if size==8:continue
            assert size in (28,32)
            # Each even side triangle has two base vertices. Keep the
            # adjacent odd one, so every corner remains tied to an upper ring.
            for j in range(a,a+size//2,2):
                assert np.count_nonzero(f[j]<start+size//4)==2
                candidates.append((key,c,j));caps.append(v[f[j]])
            for j in range(b-size//4+2,b):
                assert f[j].max()<start+size//4
                candidates.append((key,c,j));caps.append(v[f[j]])
    caps=np.asarray(caps)
    mask=np.ones(len(caps),bool)
    decks=np.concatenate(list(talus.load_decks(g.G/'Park.bin'))).astype(float)
    for src,prefix in [(g.buckets,''),(g.detail,'Mid'),(g.detail,'Far')]:
        bank=np.concatenate([np.asarray(v,np.float32)[f] for (k,c),(v,f) in src.items()
                             if k.startswith(prefix+'Skirt') and 6<=int(k[-2:])<=12])
        land=np.concatenate([decks,bank])
        if prefix=='':near=land
        mask[mask]=hidden(caps[mask],land)
    counts={}
    for key,c,j in reversed([a for a,b in zip(candidates,mask) if b]):
        g.buckets[key,c][1].pop(j)
        counts[key]=counts.get(key,0)+1
    print('Sedge beds:',sum(counts.values()),'of',len(caps),'basal faces under all three terrain tiers',counts,flush=True)
    for cp in patches:
        key='Flora%02d'%cp
        # Dense in sheltered hollows, lower and more scattered upwind.
        count=counts[key]//2
        assert count>120
        rng=np.random.default_rng(25111+cp*233)
        sides=(-1,) if cp==11 else (-1,1)
        beds=[]
        for x in np.arange(78,681,12 if cp!=11 else 11):
            i=(x+rng.uniform(-3.25,3.25))/2.5+300*cp
            side=rng.choice(sides)
            beds.append((i,side,rng.uniform(.72,1.16)))
            if cp!=11 and rng.random()<.32:
                beds.append((i+rng.uniform(-2.5,2.5),-side,rng.uniform(.58,1.14)))
        roots=[];heights=[]
        scale=[.89,1.12,1.02,.88,.69][cp-7]
        wind=rng.uniform(-.24,.24)
        order=list(rng.permutation(len(beds)))
        while len(roots)<count:
            if not order:order=list(rng.permutation(len(beds)))
            center,side,health=beds[order.pop()]
            for j in range(min(count-len(roots),rng.integers(3,8))):
                i=center+rng.normal()*1.22
                row=g.P[int(i)]*(1-i%1)+g.P[int(i)+1]*(i%1)
                axis=row[5:7]/np.linalg.norm(row[5:7])
                lateral=side*np.array([axis[1],-axis[0]])
                theta=rng.uniform(-1.41,1.41)
                length=rng.uniform(.81,1.45)
                offset=.5*length*(np.cos(theta)*lateral+np.sin(theta)*axis)
                if np.dot(offset,[1,wind])<0:offset=-offset
                width=max(row[7]+rng.uniform(-.33,.62),1.61+abs(np.dot(offset,lateral)))
                origin=row[[1,3]]+lateral*width
                roots.append([origin-offset,origin+offset])
                heights.append(rng.uniform(.49,.79)*scale*health)
        roots=np.asarray(roots,np.float32).astype(float)
        t=np.linspace(0,1,17)[None,:,None]
        track=roots[:,0:1]*(1-t)+roots[:,1:2]*t
        y=talus.find(cKDTree(track.reshape(-1,2)),near).reshape(-1,17)
        assert np.isfinite(y).all()
        # A slightly deeper planting at a change of grade prevents exposed
        # corners. Covers the entire root line, including across the seam.
        line=y[:,:1]*(1-t[:,:,0])+y[:,16:]*t[:,:,0]
        base=y[:,[0,16]]-(line-y).max(axis=1)[:,None]-.057
        v,f=g.buckets[key,'BFA153']
        for xy,z,h in zip(roots,base,heights):
            a,b=np.column_stack([xy,z]);up=np.array([0.,0.,h])
            k=len(v)
            v.extend([a,b,b+up,a+up])
            f.extend([(k,k+1,k+2),(k,k+2,k+3)])
        print(key,'clumps',len(roots),'min/max height',round(min(heights),3),round(max(heights),3))
