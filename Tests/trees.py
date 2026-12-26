"""Inspect the exported near trunks and coarse silhouettes against real skirt triangles."""
from sightlines import scene
import numpy as np
from scipy.spatial import cKDTree

# Independent of the generator. Use horizontal barycentric interpolation on
# the exported float32 triangles with a padded bounding box broad-phase.
def surface(meshes,tag):
    triangles=np.concatenate([v[f] for name,v,f in meshes if name.startswith(tag+'Skirt') and int(name[len(tag)+5:len(tag)+7])<=7])
    flat=triangles[:,:,[0,2]]
    ctr=flat.mean(axis=1)
    tree=cKDTree(ctr)
    r=np.linalg.norm(flat-ctr[:,None],axis=2).max()+.01
    def top(point):
        xz=point[[0,2]]
        ids=tree.query_ball_point(xz,r)
        f=flat[ids]
        ok=(f.min(axis=1)<=xz).all(axis=1)&(f.max(axis=1)>=xz).all(axis=1)
        f=f[ok]
        assert len(f),point
        matrix=(f[:,1:]-f[:,:1]).transpose(0,2,1)
        coords=np.linalg.solve(matrix,(xz-f[:,0])[:,:,None])[:,:,0]
        weights=np.column_stack([1-coords.sum(axis=1),coords])
        y=(weights*triangles[ids][ok,:,1]).sum(axis=1)
        return y[(weights>=-1.e-7).all(axis=1)].max()
    return top

def check():
    park=[m for m in scene('Park.bytes') if m[0].startswith(('Skirt','Flora'))]
    views=[m for m in scene('Views.bytes') if m[0].startswith(('MidSkirt','FarSkirt','MidFlora'))]
    ground=[surface(park,''),surface(views,'Mid'),surface(views,'Far')]
    trunks=np.concatenate([p.reshape(-1,10,3) for name,p,f in park if name.endswith('_553D32')])
    cones=np.concatenate([p.reshape(-1,5,3) for name,p,f in views if name.startswith('MidFlora')])
    roots=trunks[:,:5].mean(axis=1)
    centers=cones[:,:4].mean(axis=1)
    errors,ids=cKDTree(centers[:,[0,2]]).query(roots[:,[0,2]])
    assert errors.max()<.002 and len(set(ids))==len(roots)==len(cones)
    # Near geometry and mid-distance trees have independent LOD groups from
    # the terrain. Even the coarsest soil must meet the bottom of the axis.
    for label,base,tip in [('trunk',roots,trunks[:,5:].mean(axis=1)),('mid',centers[ids],cones[ids,4])]:
        heights=np.array([[top(p) for top in ground] for p in base])
        gaps=base[:,1,None]-heights
        print(label,len(base),'suspended by > 1cm',np.sum(gaps>.01,axis=0),'worst gaps',gaps.max(axis=0).round(3),'buried tips',np.sum(tip[:,1,None]<=heights,axis=0),flush=True)
        assert len(base)==446
        assert gaps.max()<-.30 and (tip[:,1,None]-heights).min()>2
    # Check that each coarse top is an actual near tree vertex, preserving
    # crown height and lateral drift through the distance switch.
    points=np.concatenate([p for name,p,f in park if name.startswith('Flora') and name.endswith(('_1F5141','_336047','_426A51','_D68A32'))])
    assert cKDTree(points).query(cones[:,4])[0].max()<.001
    print('PASS 446 pairs of terrain-rooted trees with matched tips, 2676 base vs soil tests.')

if __name__=='__main__':check()
