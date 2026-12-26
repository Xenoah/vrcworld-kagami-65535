"""Measure the bearing faces of scenic trail boulders in the exported scene."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sightlines import scene
from collections import Counter


def blocks():
    for n,v,f in scene('Park.bytes'):
        if not n.startswith('Flora') or n[-6:] not in ['435450','545B54','625D50','7493AE','BBD1DF','DAECF4','42789E','64B7CF','98D6E5']:continue
        indices=np.vstack([f[:,[0,1]],f[:,[1,2]]])
        graph=coo_matrix((np.ones(len(indices)),indices.T),shape=(len(v),len(v)))
        count,labels=connected_components(graph,directed=False)
        assert (np.diff(labels)>=0).all()
        for ix,p in enumerate(np.split(v,np.where(np.diff(labels))[0]+1)):
            assert len(p) in (8,28,32),n
            yield n,ix,p


# Use connectivity of exported components and an independent matrix solve.
def ground(file,prefix,locations,common):
    faces=np.concatenate([common]+[p[f] for name,p,f in scene(file) if name.startswith(prefix+'Skirt')])
    flat=faces[:,:,[0,2]]
    lower,upper=flat.min(axis=1),flat.max(axis=1)
    probe=cKDTree(locations)
    center=(lower+upper)*.5
    broad=probe.query_ball_point(center,np.linalg.norm(upper-center,axis=1)+.001)
    hits=np.repeat(np.arange(len(flat)),[len(x) for x in broad])
    points=np.concatenate(broad).astype(int)
    pos=locations[points]
    ok=(lower[hits]<=pos).all(axis=1)&(upper[hits]>=pos).all(axis=1)
    hits=hits[ok];points=points[ok];pos=pos[ok]
    f=flat[hits]
    matrix=(f[:,1:]-f[:,:1]).transpose(0,2,1)
    regular=np.abs(np.linalg.det(matrix))>1.e-9
    f,matrix,pos,hits,points=(a[regular] for a in (f,matrix,pos,hits,points))
    coords=np.linalg.solve(matrix,(pos-f[:,0])[:,:,None])[:,:,0]
    weights=np.column_stack([1-coords.sum(axis=1),coords])
    valid=(weights>=-1e-7).all(axis=1)
    top=np.full(len(locations),-np.inf)
    heights=(weights*faces[hits,:,1]).sum(axis=1)
    np.maximum.at(top,points[valid],heights[valid])
    return top


def check():
    tints=('42789E','64B7CF','98D6E5')
    supports=[]
    count=Counter()
    stack={}
    for name,index,p in blocks():
        part,c=name.split('_')
        if c in tints:
            stack[part,index,c]=p
            if c!=tints[0]:continue
        n=5 if len(p)==8 else len(p)//4
        supports.append(p[:n])
        count['ice' if c in tints else 'slab' if n==5 else 'rock']+=1
    assert count==dict(ice=135,rock=2386,slab=3218),count
    joints=0
    for (part,i,c),bottom in stack.items():
        if c!=tints[0]:continue
        a,b,d=(stack[part,i,tint] for tint in tints)
        assert np.array_equal(a[-7:],b[:7]) and np.array_equal(b[-7:],d[:7])
        rings=np.vstack((a,b[7:],d[7:])).reshape(10,7,3)
        assert (np.diff(rings[:,:,1],axis=0)>0.).all()
        joints+=2
    assert joints==270 and len(stack)==405
    # Mesh closure matters independently of the nominal stack height.
    # Every directed edge must have exactly one counterpart, across tints too.
    edges=Counter()
    for name,p,f in scene('Park.bytes'):
        if name.startswith('Flora') and name[-6:] in tints:
            for face in p[f]:
                v=list(map(tuple,face))
                for a,b in zip(v,v[1:]+v[:1]):edges[a,b]+=1
    assert len(edges)==135*136*3 and all(k==edges[b,a]==1 for (a,b),k in edges.items())
    base=np.concatenate(supports)
    # Byway side stones also sit on the main deck or a spur's fixed bank.
    common=np.concatenate([v[f] for name,v,f in scene('Park.bytes') if name.startswith(('Deck_','Byway','Berm','Pass','Rampart'))])
    for file,prefix in [('Park.bytes',''),('Views.bytes','Mid'),('Views.bytes','Far')]:
        y=ground(file,prefix,base[:,[0,2]],common)
        depth=y-base[:,1]
        print(prefix or 'Near',len(base),'base vertices, minimum depth %.4f m. Gaps:'%depth.min(),sum(depth<0))
        assert np.isfinite(depth).all() and np.min(depth)>.082
    print('PASS 2386 outcrops, 3218 scree slabs and 135 layered ice formations with 270 closed joints.',len(base)*3,'contact checks.')

if __name__=='__main__':check()
