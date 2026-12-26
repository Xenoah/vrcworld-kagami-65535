"""Check complete loop surfaces, both entrances and their link into the main trail.
The test reads final Unity data independently of the generating code. All units in metres.
"""
import numpy as np
from itertools import product
from scipy.spatial import cKDTree
from volume import intersects,LOW,HIGH,UP
from sightlines import scene
from access import work,objects,obstacles

def cells(a,b,lower,upper):
    # Clip across each actual triangle, following its diagonal. The same
    # test works on either side of the main trail and both winding orders.
    def cut(u):return a*(1-u)+b*u
    def diag(u):return a[1:]*(1-u)+b[:-1]*u
    p,q=cut(lower),cut(upper)
    r,s=diag(lower),diag(upper)
    floor=np.concatenate([np.stack([p[:-1],q[:-1],s,r],1),
                          np.stack([r,s,q[1:],p[1:]],1)])
    if upper==1:floor[:len(s),2]=r
    edges=np.roll(floor,-1,axis=1)-floor
    orientation=np.cross(edges,np.roll(edges,-1,axis=1))[:,:,1]
    # A strip extending all the way to the mesh edge includes a triangle.
    # Its first three vertices must span the plane even if the fourth repeats.
    assert (abs(orientation[:,0])>1.e-6).all()
    assert (orientation>=-1.e-8).all() or (orientation<=1.e-8).all()
    return np.concatenate((floor+UP*LOW,floor+UP*HIGH),axis=1)

def check():
    geometry=dict((n,(v,f)) for n,v,f in scene('Park.bytes'))
    probes=[]
    assert sum(n.startswith('Byway') for n in geometry)==3
    for cp,side in [(11,1),(14,-1),(25,1)]:
        (v,f),=[pair for n,pair in geometry.items() if n.startswith('Byway%02d_'%cp)]
        assert v.shape==(442,3) and f.shape==(440,3)
        order=np.array([[0,1,2],[1,3,2]])[:,::side][:,[0,2,1]]
        assert np.array_equal(f,(np.arange(0,440,2)[:,None,None]+order).reshape(-1,3))
        a,b,c=v[f].transpose(1,0,2)
        normal=np.cross(b-a,c-a)
        slope=np.degrees(np.arctan2(np.hypot(normal[:,0],normal[:,2]),normal[:,1]))
        assert slope.max()<=22.4 and np.all(normal[:,1]>0)
        inner,outer=v[::2],v[1::2]
        width=np.linalg.norm(outer-inner,axis=1)
        assert width.min()>3.
        path=(inner+outer)*.5
        assert np.diff(path[:,1]).min()>=0
        # The centre strip has at least 1.50 m usable width on these meshes.
        probes.append(cells(inner,outer,.225,.725))
        route=geometry['Deck_%02d'%cp][0].reshape(301,2,3)[40:261]
        j=(1+side)//2
        for anchor,walk in [(slice(0,10),slice(2,8)),(slice(-10,None),slice(-8,-2))]:
            assert np.array_equal(inner[anchor],route[anchor,j])
            probes.append(cells(inner[walk],outer[walk],0,.725))
            probes.append(cells(route[walk,0],route[walk,1],.46 if j else 0,1 if j else .54))
        print('CP%02d'%cp,'centreline %.3f m, min width %.3f m, maximum %.4f degrees, 2 x 9 shared edges'%(
          np.linalg.norm(np.diff(path,axis=0),axis=1).sum(),width.min(),slope.max()))
    prisms=np.vstack(probes)
    clear(geometry,prisms)
    print('PASS 3 complete loops, 6 entrances,',len(prisms),'clear prisms, both states, all scenery tiers. No player physics.')

def clear(geometry,prisms):
    lo,hi=prisms.min(1),prisms.max(1)
    mid=(lo+hi)/2
    tree=cKDTree(mid)
    radius=np.linalg.norm(mid-lo,axis=1).max()+1.e-5
    failures=[]
    def test(name,faces,rotation=None):
        low,high=faces.min(1),faces.max(1)
        p=(high+low)/2
        d=radius+np.linalg.norm(p-low,axis=1)
        near=np.flatnonzero(tree.query(p)[0]<=d)
        if not len(near):return
        pairs=tree.query_ball_point(p[near],d[near])
        a=np.repeat(near,list(map(len,pairs)))
        b=np.concatenate(pairs).astype(int)
        actual=((high[a]>=lo[b])&(low[a]<=hi[b])).all(1)
        a,b=a[actual],b[actual]
        if not len(a):return
        collides=intersects(prisms[b],faces[a],rotation)
        if collides.any():failures.append((name,int(a[collides][0]),int(b[collides][0]),int(collides.sum())))
    geometry.update((n,(v,f)) for n,v,f in scene('Views.bytes'))
    for name,(v,f) in geometry.items():
        test(name,v[f])
    signs=np.array(list(product([-1,1],repeat=3)))
    for key in ('layout','active'):
        for box in obstacles(objects(work/(key+'.tsv'))):
            test(box.name,(box.p+(signs*box.extent)@box.rotation)[None],box.rotation)
    assert not failures,failures[:12]

if __name__=='__main__':check()
