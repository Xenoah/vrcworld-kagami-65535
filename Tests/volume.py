"""Continuous static clearance along a 2.54 m strip of the actual walk meshes.

Each deck triangle contributes a convex prism following its own slope.
Use the separating axis theorem so even edge-on and very thin scenery counts.
The tests cover geometry, not dynamic player collisions or SDK physics.
"""
from sightlines import scene
import numpy as np
from scipy.spatial import cKDTree

HALF=1.27
LOW,HIGH=.055,2.1
UP=np.array([0.,1.,0.])

def cross2(a,b):
    return a[:,0]*b[:,2]-a[:,2]*b[:,0]

def corridor():
    decks={n:(p,t) for n,p,t in scene('Park.bytes') if n.startswith('Deck_')}
    assert len(decks)==32
    sections=[]
    for i in range(32):
        p,t=decks['Deck_%02d'%i]
        assert p.shape==(602,3)
        # The diagonal goes from right at the start to left at the end.
        ix=2*np.arange(300)[:,None]
        assert np.array_equal(t,np.vstack([ix+[0,2,1],ix+[1,2,3]]))
        if i:assert np.array_equal(sections[-1][-2:],p[:2])
        sections.append(p)
    points=np.vstack([p[:-2] for p in sections]+[sections[-1][-2:]])
    left,right=points[::2],points[1::2]
    width=right-left
    assert np.all(width[:,1]==0) and np.linalg.norm(width,axis=1).min()>2*HALF
    center=(left+right)/2
    half=width*(HALF/np.linalg.norm(width,axis=1))[:,None]
    a,b=center-half,center+half
    def diagonal(side):
        r=right[:-1]
        edge=left[1:]-r
        d=np.diff(side,axis=0)
        u=cross2(side[:-1]-r,d)/cross2(edge,d)
        v=cross2(side[:-1]-r,edge)/cross2(edge,d)
        assert np.all((u>0)&(u<1)&(v>0)&(v<1))
        return r+u[:,None]*edge
    x,y=diagonal(a),diagonal(b)
    floor=np.empty((19200,4,3))
    floor[::2]=np.stack([a[:-1],x,y,b[:-1]],axis=1)
    floor[1::2]=np.stack([x,a[1:],b[1:],y],axis=1)
    edges=np.roll(floor,-1,axis=1)-floor
    assert np.all(np.cross(edges,np.roll(edges,-1,axis=1))[:,:,1]>0)
    return np.concatenate([floor+LOW*UP,floor+HIGH*UP],axis=1)

def intersects(prism,vertices,rotation=None):
    # Face normals of both polyhedra, and every pair of nonparallel edges.
    # Top and bottom are translates and all four upright edges are parallel.
    q=prism[:,:4]
    edges=np.roll(q,-1,axis=1)-q
    if rotation is None:
        sides=np.roll(vertices,-1,axis=1)-vertices
        normals=np.cross(sides[:,0],sides[:,1])[:,None]
    else:
        # Rotated box. The local axes are face normals and edge directions.
        normals=sides=np.broadcast_to(rotation,(len(q),3,3))
    directions=np.concatenate([edges,np.broadcast_to(UP,(len(q),1,3))],axis=1)
    axes=np.concatenate([np.cross(edges[:,0],edges[:,1])[:,None],
                         np.cross(edges,UP),
                         normals,
                         np.cross(directions[:,:,None],sides[:,None]).reshape(-1,15,3)],axis=1)
    origin=prism[:,:1]
    base=(prism-origin)@axes.transpose(0,2,1)
    face=(vertices-origin)@axes.transpose(0,2,1)
    tolerance=np.linalg.norm(axes,axis=2)*1.e-7
    apart=(base.max(axis=1)+tolerance<face.min(axis=1))|(face.max(axis=1)+tolerance<base.min(axis=1))
    return ~apart.any(axis=1)

def exercise():
    floor=np.array([[-1,0,0],[-1,.4,2],[1,.4,2],[1,0,0]])
    p=np.vstack([floor+LOW*UP,floor+HIGH*UP])
    wall=np.array([[.43,-1,.36],[.43,1,.36],[.43,1,.361]])
    ceiling=np.array([[-4,2.1,-4],[4,2.1,-4],[0,2.1,6]])
    tests=np.stack([wall,wall+[.58,0,0],ceiling,ceiling+[0,.41,0],
                    floor[:3]+UP*.054,floor[:3]+UP*.056,
                    [[.9,0,2.2],[1.2,0,1.9],[.9,1,2.2]]])
    from itertools import product
    corners=np.array(list(product([-.1,.1],repeat=3)))
    assert intersects(p[None],(corners+[0,.5,1])[None],np.eye(3))[0]
    assert not intersects(p[None],(corners+[1.11,.5,1])[None],np.eye(3))[0]
    for direction in [1,-1]:
        assert list(intersects(np.repeat(p[None],len(tests),axis=0),tests[:,::direction]))==[
            True,False,True,False,False,True,False]

def check():
    exercise()
    cells=corridor()
    lo,hi=cells.min(axis=1),cells.max(axis=1)
    mid=(lo+hi)*.5
    radius=np.linalg.norm(hi-mid,axis=1).max()
    tree=cKDTree(mid)
    failed=[]
    total=pairs=0
    for filename in ['Park.bytes','Views.bytes']:
        for name,p,t in scene(filename):
            if name.startswith('Deck_'):continue
            total+=len(t)
            faces=p[t]
            low,high=faces.min(axis=1),faces.max(axis=1)
            center=(low+high)*.5
            bounds=np.linalg.norm(high-center,axis=1)+radius+1.e-6
            near=np.flatnonzero(tree.query(center)[0]<=bounds)
            if not near.size:continue
            for start in range(0,len(near),1024):
                ix=near[start:start+1024]
                choices=tree.query_ball_point(center[ix],bounds[ix])
                i=np.repeat(ix,[len(c) for c in choices])
                j=np.concatenate(choices).astype(int)
                possible=((high[i]>=lo[j])&(low[i]<=hi[j])).all(axis=1)
                i,j=i[possible],j[possible]
                pairs+=len(j)
                for k in range(0,len(j),4096):
                    a,b=i[k:k+4096],j[k:k+4096]
                    hit=intersects(cells[b],faces[a])
                    if hit.any():
                        failed.append((name,int(a[hit][0]),float(b[hit][0]//2)*2.5))
    print(len(cells),'deck prisms,',total,'scenery triangles,',pairs,'narrow phase pairs')
    print('Intersections (mesh, triangle, section start in m)',len(failed),failed[:16])
    assert not failed
    print('PASS continuous 2.54 m strip, 0.055 to 2.10 m above both deck planes, all scenery tiers.')
    print('Excludes runtime objects, player physics, terrain outside the strip and the optional overlook.')

if __name__=='__main__':check()
