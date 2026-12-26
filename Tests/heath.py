"""Independent planting, missing-face and atlas checks on exported binary geometry."""
import numpy as np
from scipy.spatial import cKDTree
from sightlines import scene,folder
from talus import ground

def omissions(v,f):
    # Reconstruct all four rings from connected components. Every side
    # removed below grade must retain its clockwise neighbour.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    edges=f[:,[0,1,1,2]].reshape(-1,2)
    graph=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(v),len(v)))
    _,labels=connected_components(graph,directed=False)
    assert np.all(np.diff(labels)>=0)
    found=set(map(tuple,f))
    assert len(found)==len(f)
    for ids in np.split(np.arange(len(v)),np.flatnonzero(np.diff(labels))+1):
        if len(ids)==8:continue
        n=len(ids)//4
        assert len(ids) in (28,32)
        def match(i,j,k,hidden=False):
            tri=tuple(ids[[i,k,j]])
            if tri not in found:
                assert hidden,tri
                yield v[list(tri)]
        for i in range(n*3):
            j=i+1 if i%n<n-1 else i+1-n
            yield from match(i,j,j+n,i<n)
            yield from match(i,j+n,i+n)
        for j in range(1,n-1):
            yield from match(n-1,n-1-j,n-2-j,True)
            yield from match(n*3,n*3+j,n*3+j+1)

def distance(xz,track):
    # Closest point along the two actual segments adjacent to the nearest
    # trail station, without assuming a straight or monotone northing.
    _,j=cKDTree(track).query(xz)
    result=[]
    for k in [np.maximum(0,j-1),np.minimum(len(track)-2,j)]:
        d=track[k+1]-track[k]
        rel=xz-track[k]
        u=np.clip((rel*d).sum(axis=1)/(d*d).sum(axis=1),0,1)
        result.append(np.linalg.norm(rel-u[:,None]*d,axis=1))
    return np.minimum(*result)

def check():
    beds=[];stone=[];walk=[];tracks=[];turnout=None
    for name,v,f in scene('Park.bytes'):
        if name.startswith('Deck_'):
            walk.append(v[f])
            tracks.append((int(name[-2:]),v.reshape(-1,2,3).mean(axis=1)))
        if name.startswith('Byway11'):
            turnout=v.reshape(-1,2,3).mean(axis=1)
        if not name.startswith('Flora') or int(name[5:7]) not in range(7,12):continue
        if name.endswith('_BFA153'):
            shape=np.array([[0,2,1],[0,3,2]])+4*np.arange(len(v)//4)[:,None,None]
            assert np.array_equal(shape.reshape(-1,3),f)
            beds.append(v.reshape(-1,4,3))
        if name[-6:] in ('435450','545B54','625D50'):
            stone.extend(omissions(v,f))
    walk=np.concatenate(walk)
    assert len(beds)==5 and len(stone)==3265
    track=np.concatenate([xyz[:-1] for _,xyz in sorted(tracks)])
    assert len(track)==9600
    tufts=np.concatenate(beds)
    assert len(tufts)==1631
    base=tufts[:,:2];top=tufts[:,[3,2]]
    assert np.array_equal(base[:,:,[0,2]],top[:,:,[0,2]])
    t=np.linspace(0,1,33)[None,:,None]
    probes=((1-t)*base[:,:1]+t*base[:,1:]).reshape(-1,3)
    earth=ground('Park.bytes','',probes[:,[0,2]],walk)
    depth=earth-probes[:,1]
    height=((1-t)*top[:,:1]+t*top[:,1:]).reshape(-1,3)[:,1]-earth
    width=distance(probes[:,[0,2]],track[:,[0,2]])
    escape=distance(probes[:,[0,2]],turnout[:,[0,2]])
    rest=cKDTree(track[::300,[0,2]]).query(probes[:,[0,2]])[0]
    print('Depth %.4f m. Height %.4f to %.4f m. Main %.3f m, fork %.3f m, stops %.2f m.'%(
        depth.min(),height.min(),height.max(),width.min(),escape.min(),rest.min()))
    assert np.all(depth>.03) and np.percentile(height,1)>.12
    assert width.min()>1.55 and escape.min()>3. and rest.min()>55
    # Check the exported omission pattern at a different resolution than
    # the generator's polygon clipping. Include every edge and corner.
    weights=np.array([(i,j,6-i-j) for i in range(7) for j in range(7-i)])/6.
    probes=(weights@np.asarray(stone)).reshape(-1,3)
    for file,prefix in [('Park.bytes',''),('Views.bytes','Mid'),('Views.bytes','Far')]:
        depth=ground(file,prefix,probes[:,[0,2]],walk)-probes[:,1]
        print(prefix or 'Near',len(depth),'rock checks, min %.5f m under the surface'%depth.min())
        assert np.isfinite(depth).all() and depth.min()>.0699
    print('PASS 1631 sedge clumps, 53823 root positions and 274260 buried rock samples.')
    data=np.fromfile(folder/'Sedge.bytes',np.uint8).reshape(512,512,4)
    for level in range(6):
        tiles=np.stack(np.split(data,2,axis=0))
        tiles=np.concatenate(np.split(tiles,2,axis=2))
        alpha=tiles[:,:,:,3]
        filled=(alpha>99).mean(axis=(1,2))
        print('Atlas',level,'coverage',np.round(filled,3))
        if level==0:
            assert alpha[:,-1,:].max()==alpha[:,:,0].max()==alpha[:,:,-1].max()==0
            assert (alpha[:,0,:].max(axis=1)>200).all()
        assert filled.min()>.15 and filled.max()<.72
        h=len(data)//2
        data=data.reshape(h,2,h,2,4).mean(axis=(1,3))
    print('PASS 6 simulated mip levels. Four plant silhouettes, no GPU filtering test.')

if __name__=='__main__':check()
