"""Validate the two C# chart exports and the heading arrow independent of the labels."""
from access import objects,work
import numpy as np
from itertools import product

corners=np.array(list(product([-1.,1.],repeat=3)))
def check(name,scale):
    boxes=list(objects(work/(name+'.tsv')))
    sheet,=[b for b in boxes if b.kind=='atlas']
    pin,=[b for b in boxes if b.name=='Position']
    ink=[b for b in boxes if b.name=='Arrow face']
    rim=[b for b in boxes if b.name=='Arrow rim']
    controls=[b for b in boxes if b.name=='Controls']
    assert len(ink)==len(rim)==2
    assert len(controls)==(1 if name=='pocket' else 0)
    assert len(boxes)==12+2*len(controls)
    if controls:
        assert controls[0].material=='153143' and controls[0].kind=='detail'
        assert 'R GRIP' in (work/(name+'.tsv')).read_text()
    down,=[b for b in boxes if b.name=='Descent strip']
    assert down.kind=='detail' and down.material=='224568'
    # Lower edge relative to a level head at opening. Allow 2% margin
    # on every side of a 1080p, 60 degree vertical 16:9 projection.
    for box in (down,sheet,*controls):
        vertices=(box.p-sheet.p+(corners*box.extent)@box.rotation)@sheet.rotation.T/scale
        vertices+=np.array([0,.018,.82])
        ratios=np.abs(vertices[:,:2]/vertices[:,2,None])/np.array([16/9,1])/np.tan(np.pi/6)
        assert ratios.max()<.96
    print(name,'descent and plan bounds at neutral gaze, both inside 96% of 60 degree frame')
    assert all(b.kind=='detail' for b in ink+rim)
    assert {q.material for q in ink}=={'97F6EB'} and {q.material for q in rim}=={'122F38'}
    # The C# snapshot looks at the map straight on. A north-facing visitor
    # sees the arrow extend to chart right, an east-facing one sees it point down.
    x,_,z=sheet.rotation[2]
    forward=np.array([z,-x])
    normal=np.array([x,z])
    assert abs(np.linalg.norm(forward)-1)<.00001
    tips=[]
    edge=[]
    for i in range(2):
        a,b=ink[i],rim[i]
        coords=(a.p-pin.p)@sheet.rotation.T/scale
        assert abs(coords[:2]@forward-.022)<.0004
        assert abs(abs(coords[:2]@normal)-.005)<.0004
        assert (a.extent[:2]<b.extent[:2]).all()
        # At 1.44 km or farther from the origin the input exported floats
        # can shift by a fraction of a millimetre. Allow 0.4 mm error.
        offset=(a.p-b.p)@b.rotation.T/scale
        assert np.max(abs(offset[:2]))<.0004 and abs(offset[2]+.003)<.0004
        assert np.allclose(a.rotation,b.rotation,atol=.00001)
        near=(a.p-a.rotation[0]*a.extent[0]-pin.p)@sheet.rotation.T/scale
        far=(a.p+a.rotation[0]*a.extent[0]-pin.p)@sheet.rotation.T/scale
        assert far[:2]@forward>near[:2]@forward+.010
        assert abs(far[:2]@normal)<.001
        tips.append(far[:2])
        for block in (a,b):
            points=(block.p-pin.p+(corners*block.extent)@block.rotation)@sheet.rotation.T/scale
            assert points[:,2].max()<0 and np.linalg.norm(points[:,:2],axis=1).max()<.036
            edge.append(points)
    assert np.linalg.norm(tips[0]-tips[1])<.002
    # Projection estimate only, prior to rasterisation or headset optics.
    focal=540/np.tan(np.deg2rad(30))
    thickness=ink[0].extent[1]*2*focal/(.82*scale)
    assert thickness>5.
    print(name,'open chevron, 1080p / 60 degree nominal bar width %.2f px'%thickness)
check('pocket',1.)
check('climbmap',.715)
print('PASS both chart headings, outline, pointer alignment and tip continuity. Projection only.')
