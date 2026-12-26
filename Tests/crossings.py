"""Test exported side routes, both ladder systems and the actual support boxes.
This checks authored geometry and the offline layout, without controller physics.
"""
import numpy as np
from access import objects,work,scene
from forks import cells,clear
from volume import UP,LOW,HIGH

geometry={n:(v,f) for n,v,f in scene('Park.bytes')}
boxes=list(objects(work/'layout.tsv'))
assert sum(k.startswith('Pass') for k in geometry)==4
probes=[]
def slab(origin,x,z,w,first,last):
    footprint=np.array([origin+a*x+b*z for a,b in [(-w,first),(w,first),(w,last),(-w,last)]])
    probes.append(np.vstack([footprint+UP*LOW,footprint+UP*HIGH])[None])

def shaft(lip,frame):
    # Reconstruct the top of every rubber cap from the delivered ladder.
    # The layout run dumps the active local support separately at every stop.
    x,y,z=frame
    assert np.allclose(y,UP,atol=.0001)
    raw=(geometry['Cross19_283A43'][0]-lip)@frame.T
    caps=raw[(abs(raw[:,0])<.28)&(abs(raw[:,2]+.38)<.021)]
    assert len(caps)==24*8
    caps=caps[np.argsort(caps[:,1])].reshape(24,8,3)
    assert np.allclose(caps.min(1)[:,[0,2]],[-.275,-.4],atol=.001)
    assert np.allclose(caps.max(1)[:,[0,2]],[.275,-.36],atol=.001)
    top=caps.max(1)[:,1]
    assert np.allclose(top,.1815+.3*np.arange(24),atol=.001)
    assert all(b.name!='Foot plate' for b in boxes)
    # Bound a level chart turning about the support centre. The reference
    # camera faces out into the valley. No head translation in this test.
    panel=list(objects(work/'climbmap.tsv'))
    actual,=[b for b in panel if b.kind=='atlas']
    assert np.allclose(actual.extent[:2],[.3861,.19305])
    lower=lip-z*1.34+UP*top[11]
    scale=.715
    assert np.allclose((actual.p-lower)@frame.T,[.82*scale,1.60+.018*scale,0.],atol=.001)
    down,=[b for b in panel if b.name=='Descent strip']
    assert np.allclose((down.p-actual.p)@frame.T,[0.,-.427*scale,0.],atol=.001)
    assert np.allclose(down.extent,np.array([.54,.031,.003])*scale,atol=.0001)
    edges=[np.dot(b.p-lower,UP)+sign*b.extent[1] for b in panel if b.kind!='text' for sign in (-1,1)]
    assert abs(min(edges)-(1.6-.44*scale))<.001 and abs(max(edges)-(1.6+.288*scale))<.001
    assert min(edges)>LOW and max(edges)<HIGH
    print('Chart bounds at 1.60 m eye, %.4f to %.4f m, both navigation strips included'%(min(edges),max(edges)))
    bound=max(np.linalg.norm((b.p-lower)[[0,2]]+i*b.extent[0]*b.rotation[0,[0,2]]
                  +j*b.extent[2]*b.rotation[2,[0,2]]) for b in panel if b.kind!='text'
                  for i in [-1,1] for j in [-1,1])
    assert .701<bound<.71
    for k,h in enumerate(top):
        local=list(objects(work/('step%02d.tsv'%k)))
        foot,=[b for b in local if b.kind=='solid']
        assert foot.name=='Foot plate'
        assert np.allclose(foot.extent,[.66,.035,.66],atol=.0001)
        assert np.allclose(foot.rotation,frame,atol=.0001)
        p=foot.p+UP*foot.extent[1]
        assert np.allclose((p-lip)@frame.T,[0,h,-1.34],atol=.001)
        assert len(local)==6 and sum(b.name=='Plate trim' for b in local)==2
        # A standing radius of .32 plus a .28 m displacement in any direction.
        # All solid props must clear this envelope. The counter is off to the side.
        for t in local:
            if t.kind=='text' or t is foot:continue
            d=(t.p-p)@t.rotation.T
            if t.name=='Rung gauge':
                angle=np.radians(20)
                turn=np.array([[np.cos(angle),0,np.sin(angle)],[0,1,0],[-np.sin(angle),0,np.cos(angle)]])
                assert np.allclose(t.rotation,turn@frame,atol=.0001)
            else:assert np.allclose(t.rotation,frame,atol=.0001)
            assert np.linalg.norm(np.maximum(np.abs(d[[0,2]])-t.extent[[0,2]],0))>(.6 if t.name=='Plate trim' else bound)
        slab(p,x,z,.60,-.60,.60)
        slab(p,x,z,bound,-bound,bound)
        # The plate sits inside this whole visible and physical envelope.
        slab(p-.13*UP,x,z,.66,-.66,.66)
    print('Chart radius on axis %.4f m across 24 stops, no room-scale lean'%bound)
    print('PASS 24 cap heights match the 24 local plates, 0.28 m drift plus 0.32 m radius clear.')

def check(cp,side):
    route=geometry['Deck_%02d'%cp][0].reshape(301,2,3)
    boundaries=[]
    for suffix in 'AB':
        key='Pass%d%s'%(cp,suffix)
        v,f=next(pair for n,pair in geometry.items() if n.startswith(key+'_'))
        count=109 if cp==17 else 111
        assert v.shape==(2*count,3) and f.shape==(2*count-2,3)
        order=np.array([[0,1,2],[1,3,2]])[:,::side][:,[0,2,1]]
        assert np.array_equal(f,(np.arange(0,len(v)-2,2)[:,None,None]+order).reshape(-1,3))
        p,q,r=v[f].transpose(1,0,2)
        normal=np.cross(q-p,r-p)
        slope=np.degrees(np.arctan2(np.hypot(normal[:,0],normal[:,2]),normal[:,1]))
        assert slope.max()<=22.4 and np.all(normal[:,1]>0)
        a,b=v[::2],v[1::2]
        width=np.linalg.norm(b-a,axis=1)
        assert width.min()>=3.49
        mid=(a+b)*.5
        assert (np.diff(mid[:,1])>=0).all()
        print(key,'%.3f m long, %.3f m wide minimum, %.4f deg max'%(
            np.linalg.norm(np.diff(mid,axis=0),axis=1).sum(),width.min(),slope.max()))
        approach=suffix=='A'
        anchor=slice(0,10) if approach else slice(-10,None)
        walk=slice(2,8) if approach else slice(-8,-2)
        j=(1+side)//2
        assert np.array_equal(a[anchor],route[40:261][anchor,j])
        probes.append(cells(a[walk],b[walk],0,.71))
        road=route[40:261][walk]
        probes.append(cells(road[:,0],road[:,1],.46 if j else 0,1 if j else .54))
        # Follow the side trail to the level terrace, then narrow the corridor
        # into the two climbing rails. Keep all original gate checks intact.
        broad=slice(None,-3) if approach else slice(3,None)
        probes.append(cells(a[broad],b[broad],.29,.71))
        terrace=slice(-4,None) if approach else slice(0,4)
        edge=-1 if approach else 0
        lip=mid[edge]
        assert (abs(v.reshape(-1,2,3)[terrace,:,1]-lip[1])<.001).all()
        control,=[b for b in boxes if b.name=='Cross '+key and b.kind=='button']
        x,y,z=control.rotation
        normal=(1 if approach else -1)*side
        assert np.linalg.norm((b[edge]-a[edge])*normal-4.24*x)<.002
        assert np.allclose((control.p-lip)@control.rotation.T,[1.375,1.11,-1.05],atol=.002)
        assert np.max(np.abs((mid[terrace]-lip)@x))<.001
        assert abs(((mid[terrace]-lip)@z).min()+7.02)<.002
        # Includes the actual dismount at -2.71 and an approach to the
        # button at (+1.375, -2.31) with the full 32 cm radial envelope.
        slab(lip,x,z,.45,-7.04,0 if cp==17 else -.85)
        slab(lip+.6875*x,x,z,1.0075,-2.65,-1.98)
        if cp==19:
            step,=[b for b in boxes if b.name=='Steps '+key and b.kind=='button']
            assert np.allclose((step.p-lip)@control.rotation.T,[-1.375,1.11,-1.05],atol=.002)
            slab(lip-.6875*x,x,z,1.0075,-2.65,-1.98)
            if approach:shaft(lip,control.rotation)
        boundaries.append(lip)
    a,b=boundaries
    if cp==17:
        floor,=[b for b in boxes if b.name=='Ice crossing']
        x,y,z=floor.rotation
        assert np.allclose(floor.extent,[.775,.067,4.65],atol=.001)
        origin=floor.p+UP*floor.extent[1]
        assert np.linalg.norm(origin-4.65*z-a)<.001 and np.linalg.norm(origin+4.65*z-b)<.001
        assert np.linalg.norm(b-a-9.30*z)<.001
        for sign in (-1,1):
            assert any(t.name=='Ice line' and np.linalg.norm(t.p-origin-x*.773*sign-UP*.55)<.001 and
                        np.allclose(t.extent,[.042,.55,4.65],atol=.001) for t in boxes)
        slab(origin,x,z,.45,-4.65,4.65)
    else:
        assert np.linalg.norm(b-a-7.20*UP)<.001
        wall,=[b for b in boxes if b.name=='Cliff face']
        fence,=[b for b in boxes if b.name=='Cliff edge']
        assert np.allclose(wall.extent,[2.115,3.60,.215],atol=.001)
        assert np.allclose(fence.extent,[2.115,.54,.16],atol=.001)
        assert abs(wall.p[1]-a[1]-3.6)<.001 and abs(fence.p[1]-b[1]-.54)<.001

def shoulders(cp):
    """The four open banks must meet the whole inner or outer edge of a path.
    Welding is only for topology analysis. Unity retains flat normals on seams.
    """
    from collections import Counter
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    verts,tri=next(mesh for name,mesh in geometry.items() if name.startswith('Rampart%d_'%cp))
    unique,indices=np.unique(verts,axis=0,return_inverse=True)
    faces=indices.reshape(-1)[tri]
    a,b,c=unique[faces].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    assert (normal[:,1]>=0).all() and np.min(np.linalg.norm(normal,axis=1))>.001
    edges=np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
    count=Counter(tuple(sorted(e)) for e in edges)
    assert len(set(map(tuple,edges)))==len(edges) and max(count.values())==2
    graph=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(unique),len(unique)))
    parts,labels=connected_components(graph,directed=False)
    assert parts==4
    lut={tuple(p):j for j,p in enumerate(unique)}
    covered=set()
    for suffix in 'AB':
        route=next(mesh[0] for name,mesh in geometry.items() if name.startswith('Pass%d%s_'%(cp,suffix)))
        for side in [0,1]:
            bank=[lut[tuple(p)] for p in route[side::2]]
            assert len(set(labels[bank]))==1
            covered.add(labels[bank[0]])
            assert all(count[tuple(sorted(pair))]==1 for pair in zip(bank,bank[1:]))
    assert len(covered)==4 and sum(value==1 for value in count.values())==4*(len(bank)*2+2)
    # Each component is a topological disk. No detached caps or internal rings.
    for i in range(parts):
        v=np.count_nonzero(labels==i)
        e=sum(labels[p]==i for p,q in count)
        t=np.count_nonzero(labels[faces[:,0]]==i)
        assert v-e+t==1
    print('CP%02d four connected shoulders, %d triangles, no detached cap or interior holes'%(cp,len(tri)))

def ice_seams():
    """Work in the collider's frame, using the actual exported footbridge.
    Join strips by exact points only. No rounding or search tolerance for seams.
    """
    from collections import Counter
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    floor,=[b for b in boxes if b.name=='Ice crossing']
    origin=floor.p+UP*floor.extent[1]
    def local(v):return (v-origin)@floor.rotation.T
    barrier=geometry['Rampart17_7398AD'][0]
    raw=local(barrier)
    strips={n:v[f] for n,(v,f) in geometry.items() if n.startswith('IceCut17_')}
    assert len(strips)==10
    faces=np.concatenate(list(strips.values()))
    assert len(faces)==1226
    for n,tri in strips.items():
        a,b,c=local(tri).transpose(1,0,2)
        normals=np.cross(b-a,c-a)
        assert np.min(np.linalg.norm(normals,axis=1))>.03
        if n.endswith('BBD1DF'):
            assert len(tri)==74 and (normals[:,1]>0).all()
        else:
            assert len(tri)==128 and (np.sign(a[:,2])*normals[:,2]<0).all()
    points,idx=np.unique(faces.reshape(-1,3),axis=0,return_inverse=True)
    tri=idx.reshape(-1,3)
    edges=np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    assert len(set(map(tuple,edges)))==len(edges)
    links=Counter(tuple(sorted(e)) for e in edges)
    assert max(links.values())==2
    G=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(points),)*2)
    k,labels=connected_components(G,directed=False)
    assert k==2
    known={tuple(p):i for i,p in enumerate(points)}
    for side,suffix in ((-1,'A'),(1,'B')):
        path=geometry['Pass17'+suffix+'_BBD1DF'][0]
        end=path[-2:] if side<0 else path[:2]
        knots=np.unique(barrier[abs(raw[:,2]-side*4.65)<.001],axis=0)
        knots=knots[np.argsort(local(knots)[:,0])]
        assert len(knots)==6 and np.array_equal(knots[2:4],end[::-1])
        border=[known[tuple(p)] for p in knots]
        membership=labels[border[0]]
        assert (labels[border]==membership).all()
        assert all(links[tuple(sorted(pair))]==1 for pair in zip(border,border[1:]))
        boundary=[e for e,n in links.items() if labels[e[0]]==membership and n==1]
        assert len(boundary)==5+32+2*10
        assert set(Counter(i for e in boundary for i in e).values())=={2}
        v=np.count_nonzero(labels==membership)
        e=sum(labels[i]==membership for i,j in links)
        t=np.count_nonzero(labels[tri[:,0]]==membership)
        assert v-e+t==1 and t==613
    print('PASS 10 exact crevasse seams including both 4.24 m landings, 2 connected walls and 1226 well-wound faces.')
    def sample(code,x0,y0,z0):
        p=local(geometry['Cross17_'+code][0])
        return p[(abs(p[:,0])<x0)&(abs(p[:,1])<y0)&(abs(p[:,2])<z0)]
    pads=sample('283A43',.53,.013,4.65)
    assert len(pads)==480
    # The two parallel ladders each have three units of ten non-slip caps.
    for d in (-1,1):
        lane=pads[d*pads[:,0]>0]
        assert len(lane)==240
        for z in np.arange(30)*.31-4.495:
            block=lane[abs(lane[:,2]-z)<.021]
            assert len(block)==8
            assert np.allclose(block.min(0),[d*.322-.195,-.012,z-.0195],atol=.0006)
            assert np.allclose(block.max(0),[d*.322+.195,0,z+.0195],atol=.0006)
    caps=sample('CFDEE4',.65,.095,4.79)
    for sign in (-1,1):
        for x in (-.607,-.037,.037,.607):
            region=caps[(abs(caps[:,0]-x)<.037)&(caps[:,2]*sign>4.51)]
            at=region[abs(region[:,1]-.016)<.0006]
            assert len(at)==4
            extent=at[:,2]*sign-4.65
            assert extent.max()>.129 and extent.min()<-.129
    for code in ('CFDEE4','FA7E25','FFD276','283A43'):
        candidates=sample(code,.65,3.,4.80)
        assert candidates[:,1].max()<.023
    print('PASS 60 anti-slip pads within 0.6 mm of the bridge collider, 8 end shoes and under 23 mm of relief.')

ice_seams()

shoulders(17)
shoulders(19)

check(17,-1)
check(19,1)
prisms=np.vstack(probes)
clear(geometry,prisms)
print('PASS 4 shared approaches, 9.30 m bridge, 7.20 m rise,',len(prisms),'clear prisms and both control directions. No PhysX.')
