"""Routes to rest bays and both sides of signs, using the exported geometry.
The clearances are sampled with the same conservative disc as approach.py.
"""
import sys, numpy as np
from itertools import product
from access import objects,station,work,visibility
from approach import ground,flood
from sightlines import local,scene,stations
sys.path.insert(0,str(work.parent/'Generator'))
from lettering import direction,spur,NAMES,register

def check():
    assert NAMES[-1]=="鏡影岳"
    models=[(n,v,t,v.min(0),v.max(0)) for n,v,t in scene('Park.bytes')]
    # Both rails follow the original post centres. Confirm the continuous
    # tubular mesh spans all eight posts with only two end rings per cable.
    (verts,tri),=[(v,t) for n,v,t,*_ in models if n=='Pier_384853']
    v=verts-stations[0,1:4]
    for level in [.410,.815]:
        radius=np.linalg.norm(v[:,1:3]-[level,-7.67],axis=1)
        selected=np.abs(radius-.021)<.0005
        assert selected.sum()==18 and selected[tri].all(1).sum()==32
        assert np.allclose(np.sort(v[selected,0]),np.repeat([-13.60,13.56],9),atol=.0005)
        span=v[tri[selected[tri].all(1)],0]
        assert ((span.max(1)-span.min(1))>27.15).sum()==18
    print('PASS 2 uninterrupted pier cables, 27.16 m each and 64 triangles in total.')
    # Reproject the summit inscription onto the front of the mount,
    # including the arrival and two lateral views. Keep a real border.
    camp={n:v-stations[0,1:4] for n,v,*_ in models if n.startswith(('Board00_','Mount00_'))}
    panel=camp['Mount00_193643']
    panel=panel[(panel[:,0]>1)&(panel[:,2]<5)]
    ink=np.concatenate([v[v[:,0]>1] for n,v in camp.items() if n.startswith('Board00_')])
    assert panel.shape==(8,3) and ink.shape==(866,3)
    a,b=panel.min(0),panel.max(0)
    assert np.all((a[2]-ink[:,2]>.008)&(a[2]-ink[:,2]<.012))
    reserve=[]
    for eye in product([-1.3,0,3.04,4.5],[1.10,1.65],[-1.45,0,1.72,2.80]):
        e=np.array(eye)
        q=e+(ink-e)*(a[2]-e[2])/(ink[:,2:3]-e[2])
        reserve.append(np.minimum(q[:,:2]-a[:2],b[:2]-q[:,:2]).min())
    assert min(reserve)>.055
    print('PASS 866 inscription vertices, 32 views, minimum panel margin %.4f m'%min(reserve))
    states={k:list(objects(work/(k+'.tsv'))) for k in ('layout','active')}
    rays=visits=0
    for i in range(33):
        row=stations[i]
        span=52 if i==32 else 17
        near=[m for m in models if np.all(m[3]<row[1:4]+span) and np.all(m[4]>row[1:4]-span)]
        data=ground(i,near)
        _,support,_,step,tree=data
        def cell(x,z):
            d,j=tree.query(local(i,x,0,z))
            assert d<=step*.72,(i,x,z,d)
            return j
        x,z=register(i)
        targets=[]
        for side in [1,-1]:
            title,km,arrow=direction(i,side)
            assert title==(NAMES[i//4] if i%4==0 else ('山頂へ' if side>0 else '鏡湖へ'))
            assert km==abs(row[0]-stations[32 if side==1 else 0,0])/1000 and arrow==side
            # Both sides, at the CP approach rather than through a bench.
            a=np.sign(x)*1.3;b=z-side*2.2
            targets.append((a,b))
            for eye,h,dx in product([1.1,1.65],[1.30,1.74],[-.82,0,.82]):
                ray=local(i,a,eye,b),local(i,x+dx,h,z-side*.114)
                blocks=list(visibility(*ray,near))
                assert not blocks,(i,side,eye,h,dx,blocks)
                rays+=1
        if i==32:
            targets.extend((x,z) for x,z,_,_ in spur())
            targets.append((-22.2,-36.5))
            for eye,dx in product([1.1,1.65],[-.86,0,.86]):
                ray=local(i,-2.64,eye,-5),local(i,-9+dx,1.81,3.409)
                blocks=list(visibility(*ray,near))
                assert not blocks,(i,'mirror',eye,dx,blocks)
                rays+=1
        elif i>0:
            targets.extend([(-2.8,-1.6),(-2.8,-1.1),(-2.8,-.7)])
            for a,b in product([-4.5,-4.2],np.arange(-2.6,2.51,.1)):
                assert support[cell(a,b)],(i,'rail footing',a,b)
        for key,items in states.items():
            boxes=[b for b in items if station(b)==i]
            region=flood(i,data,boxes)
            start=region[cell(0,0)]
            assert start,(i,key,'centre')
            board,=[b for b in boxes if b.name=='Board support' and b.kind=='solid']
            assert np.linalg.norm(board.p-local(i,x,1.01,z))<.002,(i,board.p)
            if i==0:
                rail,=[b for b in boxes if b.name=='Camp lake rail']
                assert np.allclose(rail.p-row[1:4],[0,.46,-7.67],atol=.001)
                assert np.allclose(rail.extent,[13.60,.47,.065],atol=.001)
                lights=[b for b in boxes if b.name=='Camp lantern']
                posts=[b for b in boxes if b.name=='Camp banner']
                assert len(lights)==6 and len(posts)==2
                points=np.concatenate([v for n,v,*_ in near if n.startswith('BC_')])
                for b in lights+posts:
                    assert b.kind=='solid'
                    inside=(points-b.p)@b.rotation.T
                    vertices=inside[(np.abs(inside)<=b.extent+.002).all(1)]
                    assert len(vertices)==(72 if b.name=='Camp lantern' else 45),(b.name,b.p)
                    assert abs(vertices[:,1].min()+b.extent[1])<.002
                    assert abs(vertices[:,1].max()-b.extent[1])<.002
                print('PASS 6 CP00 lanterns and 2 poles fitted to 522 vertices',key)
            if 0<i<32:
                for part,p,q in [('Bench',-3.84,-1.14),('Rest rail',-4.37,-.1),('Rest banner',-3.94,1.6)]:
                    box,=[b for b in boxes if b.name==part and b.kind=='solid']
                    assert np.linalg.norm((box.p-local(i,p,0,q))[[0,2]])<.002
                    assert abs(box.p[1]-box.extent[1]-row[2])<.002
                    assert np.dot(box.rotation[2],row[[5,5,6]]*[1,0,1])>.99999
            if i==32:assert any(b.name=='Mirror wayfinding' and b.kind=='solid' for b in boxes)
            for a,b in targets:
                assert region[cell(a,b)]==start,(i,key,'unreachable',a,b)
                visits+=1
        print('CP%02d'%i,len(targets),'destinations per pose')
    print('PASS 31 guarded rest stops, 66 board faces, 22 spur markers,',visits,'approaches and',rays,'rays against exported meshes. No SDK or PhysX.')

if __name__=='__main__':check()
