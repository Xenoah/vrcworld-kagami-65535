"""Extra endpoint checks with actual generated exhibits, standing space and sight aids.
Raw 3-D rehearsal positions are not teleports. The body radius is 32 cm.
"""
import numpy as np
from access import work,objects,obstacles,effort
from optics import segments,visibility
from sightlines import scene,local,stations

def blocked(box,origin,targets):
    # Visible cuboids only. A hidden collision volume does not occlude light.
    direction=(targets-origin)@box.rotation.T
    pos=(origin-box.p)@box.rotation.T
    safe=np.where(np.abs(direction)>1.e-10,direction,1.e-10)
    start=(-box.extent-pos)/safe
    end=(box.extent-pos)/safe
    near=np.maximum(np.minimum(start,end).max(axis=1),0)
    far=np.minimum(np.maximum(start,end).min(axis=1),1)
    return int(np.count_nonzero(near<far))

def aperture():
    # Bound the union of rays for every eye in a rectangular viewing area.
    # Enclose the 675 m disc in a cube. At each of the two depth limits the
    # componentwise extrema are at endpoints (linear-fractional interpolation
    # with positive denominator). Keep both faces of the whole guard assembly.
    from itertools import product
    eyes=np.array([local(32,x,h,z) for x,h,z in product((-24.49,-19.99),(1.1,1.8),(-37.44,-37.1))])
    lake=local(0,0,1.70,0)
    summit=local(32,-22.24,3.45,-37.21)
    lamp=summit+(lake-summit)*(675/np.linalg.norm(lake-summit))
    targets=lamp+np.array(list(product((-7.5,7.5),repeat=3)))
    station=stations[32,1:4]
    assert np.allclose(stations[32,5:7],[0,1])
    eye=eyes[:,None,None,:]-station
    ray=targets[None,:,None,:]-station-eye
    assert ray[...,2].max()<-600
    t=(np.array([-38.02,-37.87])-eye[...,2])/ray[...,2]
    assert 0<t.min()<=t.max()<.002
    cloud=(eye+ray*t[...,None]).reshape(-1,3)
    low,high=cloud.min(axis=0),cloud.max(axis=0)
    print('Eye box rays at guard in CP32 metres',low.round(3),high.round(3))
    gaps=[]
    for name,v,tri in scene('Park.bytes'):
        if not name.startswith('Lookout_'):continue
        faces=(v-station)[tri]
        a,b=faces.min(axis=1),faces.max(axis=1)
        mask=(a[:,2]<=high[2])&(b[:,2]>=low[2])
        if not mask.any():continue
        clearance=np.maximum(low[:2]-b[mask,:2],a[mask,:2]-high[:2]).max(axis=1)
        gaps.append((clearance.min(),name))
    assert len(gaps)>=5 and min(gaps)[0]>.1,gaps
    print('PASS full 4.50 by 0.34 m visitor zone, eye height 1.10 to 1.80 m. Guard margin %.3f m'%min(gaps)[0])

def check():
    aperture()
    original=list(segments())
    heights=(1.1,1.2,1.3,1.4,1.5,1.6,1.65,1.7,1.8)
    # The nominal 1.10 / 1.65 m points are already in the standard study.
    extra=[p for z in [-37.1,-37.28,-37.44] for p in segments(z,heights)
           if p[0][0]==32 and (z!=-37.1 or p[0][3] not in (1.1,1.65))]
    assert len(original)==42 and len(extra)==175 and not visibility(extra)
    for pose in ['layout','active']:
        items=list(objects(work/(pose+'.tsv')))
        visible=[b for b in items if b.kind!='text' and b.material!='-']
        assert len(visible)>60
        guard,=[b for b in items if b.name=='View guard']
        assert np.linalg.norm(guard.p-local(32,-22,.939,-37.94))<.002
        assert np.allclose(guard.extent,[5.6,.939,.045],atol=.001)
        panel,=[b for b in items if b.name=='Receiver']
        assert np.linalg.norm(panel.p-local(0,2.76,1.501,10.53))<.002
        assert {key[1] for key,_,_ in original if key[0]==0}=={0,2.76}
        count=0
        for key,eye,targets in original+extra:
            for b in visible:
                assert not blocked(b,eye,targets),(key,b.name)
            count+=len(targets)
        print(pose,len(visible),'visible boxes,',count,'rays without a box hit')
        for forward in [-37.10,-37.28,-37.44]:
            feet=np.array([local(32,-22.24+x,0,forward) for x in np.linspace(-2.25,2.25,91)])
            platform=next(b for b in items if b.name=='Spur C')
            dist=(feet-platform.p)@platform.rotation.T
            assert np.max(np.abs(dist[:,1]-platform.extent[1]))<.002
            assert np.all(np.abs(dist[:,[0,2]])+.32<platform.extent[[0,2]])
            nearest=min((effort(b,feet).min(),b.name) for b in obstacles(items))
            print(pose,'CP32 forward %.2f, minimum spare space %.3f m to %s'%(forward,*nearest))
            assert nearest[0]>(.12 if forward==-37.44 else .19)
    # Bound the entire lateral segment on all three rows. The cut is
    # continuous from -2.25 m to +2.25 m even between the samples above.
    row=stations[32]
    axes=np.array([[row[6],0,-row[5]],[0,1,0],[row[5],0,row[6]]])
    lines={z:[] for z in [-37.10,-37.28,-37.44]}
    for name,v,t in scene('Park.bytes'):
        if v[:,1].max()<row[2]+.055:continue
        f=((v-row[1:4])@axes.T)[t]
        f=f[(f[:,:,1].max(axis=1)>.055)&(f[:,:,1].min(axis=1)<1.92)]
        if not len(f):continue
        low=f.min(axis=1)[:,[0,2]]
        high=f.max(axis=1)[:,[0,2]]
        for z,distances in lines.items():
            gap=np.maximum(0,np.maximum(low-[-19.99,z],[-24.49,z]-high))
            distances.append((np.linalg.norm(gap,axis=1).min()-.32,name))
    for z,distances in lines.items():
        space,nearest=min(distances)
        print('Visible scenery forward %.2f, minimum spare %.3f m to %s'%(z,space,nearest))
        assert space>(.12 if z==-37.44 else .19)
    print('PASS 217 observation positions per pose. No text, particles, other players or HMD testing.')

if __name__=='__main__':check()
