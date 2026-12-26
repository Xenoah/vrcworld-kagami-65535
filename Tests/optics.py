"""Measure the sight aid in the exported landscape, including the secondary tiers.
A centred perspective projection and a linear fog approximation. No rendered
Unity pixels or player performance can be inferred from this check.
"""
from sightlines import local,scene,hit,folder
import numpy as np
from math import tan,radians,cos,sin,pi
def unit(x):return x/np.linalg.norm(x)
def segments(summit_z=-37.10,heights=(1.10,1.65)):
    a=local(0,0,1.7,0);b=local(32,-22.24,3.45,-37.21)
    axis=unit(b-a)
    for cp,offset,z,base,distance in [(0,0,0,a,720),(0,2.76,7.5,a,720),(32,-22.24,summit_z,b,675)]:
        center=base+distance*(axis if cp==0 else -axis)
        for height in heights:
            for side in [-2.25,-1.5,-.75,0,.75,1.5,2.25]:
                p=local(cp,offset+side,height,z)
                view=unit(center-p)
                right=unit(np.cross([0,1,0],view));up=unit(np.cross(view,right))
                rays=[center]
                for radius in [.005,.010]:
                    for i in range(8):
                        ang=i*pi/4
                        rays.append(center+distance*radius*(cos(ang)*right+sin(ang)*up))
                yield (cp,offset,z,height,side),p,np.array(rays)
def visibility(paths=None):
    if paths is None:paths=list(segments())
    scenes=list(scene('Park.bytes'))+list(scene('Views.bytes'))
    blocked=[]
    # Bound all rays from a given station once. This only prunes faces
    # outside the union's bounding box, preserving the individual ray tests.
    candidates={}
    for cp in set(k[0] for k,_,_ in paths):
        endpoints=np.concatenate([np.vstack([a,b]) for k,a,b in paths if k[0]==cp])
        low,high=endpoints.min(axis=0),endpoints.max(axis=0)
        candidates[cp]=[]
        for name,pts,tri in scenes:
            if (pts.min(axis=0)>high).any() or (pts.max(axis=0)<low).any():continue
            faces=pts[tri]
            left,right=faces.min(axis=1),faces.max(axis=1)
            keep=((right>=low)&(left<=high)).all(axis=1)
            if keep.any():candidates[cp].append((name,pts,tri[keep],left[keep],right[keep]))
    for (cp,x,z,h,d),start,targets in paths:
        paths_seen={}
        lo=np.minimum(targets.min(axis=0),start)
        hi=np.maximum(targets.max(axis=0),start)
        for name,pts,tri,left,right in candidates[cp]:
            mask=((left<=hi)&(right>=lo)).all(axis=1)
            if not mask.any():continue
            clipped=tri[mask]
            for i,q in enumerate(targets):
                if hit(start,q,pts,clipped) is not None:paths_seen[i]=name
        if paths_seen:blocked.append(((cp,x,z,h,d),len(paths_seen),paths_seen.get(0),list(set(paths_seen.values()))))
    print('Observer positions',len(paths),'rays',len(paths)*17,'blocked groups',len(blocked),blocked[:3])
    return blocked
def projection():
    shader=(folder.parent/'Signal.shader').read_text()
    layout=(folder/'KagamiLayout.cs').read_text()
    for mark in ['.0055-w','.0084-w','.011-w','ZTest LEqual','UNITY_APPLY_FOG','UNITY_VERTEX_OUTPUT_STEREO']:
        assert mark in shader,mark
    assert 'fogStartDistance=250' in layout and 'fogEndDistance=13800' in layout
    for dist,old in [(720,1.54),(675,1.50)]:
        assert 'direction*%df'%dist in layout
        print('Distance',dist,'m, linear fog factor %.4f'%((dist-250)/(13800-250)))
        for height,angle in [(1080,60),(1080,90),(720,60),(720,90)]:
            focal=height/(2*tan(radians(angle/2)))
            inner=focal*.011;outline=focal*.022
            assert inner>=3.9 and outline>=7.9
            print('%dpx / %d deg: old %.2f px, core %.2f px, total %.2f px'%(height,angle,focal*old/dist,inner,outline))

if __name__=='__main__':
    projection()
    blocked=visibility()
    assert not blocked,blocked
    print('PASS sampled line of sight and analytic projection. No Unity rasterization or VR testing.')
