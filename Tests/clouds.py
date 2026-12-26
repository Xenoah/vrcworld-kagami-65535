"""Cloud transparency over the valley, sampled from the actual Park mesh.
CPU mip 0, bilinear and double-sided. This is not a Unity rasterization test.
"""
import numpy as np
from sightlines import folder,scene

red=np.fromfile(folder/'Strata.bytes',np.uint8).reshape(512,512,4)[:,:,0]/255
def sample(q):
    uv=q*512-.5
    i=np.floor(uv).astype(int)
    a,b=(uv-i).T
    x,y=i.T
    def at(i,j):return red[(y+j)%512,(x+i)%512]
    return (1-b)*((1-a)*at(0,0)+a*at(1,0))+b*((1-a)*at(0,1)+a*at(1,1))
def smooth(lo,hi,v):
    t=np.clip((v-lo)/(hi-lo),0,1)
    return t*t*(3.-2.*t)
def opacity(points,uv):
    p=points[:,[0,2]]+points[:,1:2]*[.25,-.31]
    broad=sample(p*.00052);wisp=sample(p*.00163)
    rim=np.minimum(uv,1-uv).min(1)
    cover=smooth(.028,.18,rim+(wisp-.5)*.045)
    mass=smooth(.065,.88,.66*broad+.34*wisp)
    return cover*(.13+.68*mass)

grids=[]
for name,v,f in scene('Park.bytes'):
    if name=='Deck_02':deck=v.reshape(301,2,3).mean(1)
    if not name.startswith('Cloud'):continue
    nx,ny=(125,37) if name.startswith('CloudBelt') else (20,55)
    assert len(v)==nx*ny and len(f)==2*(nx-1)*(ny-1)
    # Recover row order straight from the paired triangles. A shuffled
    # index layout would allow opacity to cross the four outer edges.
    t=np.arange(len(v))
    uv=np.stack([(t%nx)/(nx-1),(t//nx)/(ny-1)],axis=1)
    span=np.ptp(uv[f],axis=1)
    assert np.allclose(span,[1/(nx-1),1/(ny-1)])
    border=np.min(np.minimum(uv,1-uv),axis=1)==0
    assert np.sum(border)==2*(nx+ny-2)
    opacity_at_edge=opacity(v[border],uv[border])
    assert np.all(opacity_at_edge==0)
    mid=uv[f].mean(1)
    a=opacity(v[f].mean(1),mid)
    dist=np.minimum(mid,1-mid).min(1)
    inner=a[dist>.21]
    assert a.min()>=0 and a.max()<=.811 and .3<inner.mean()<.68
    assert np.percentile(inner,90)-np.percentile(inner,10)>.21
    assert a[dist<.04].max()<.13
    print(name,'perimeter',int(border.sum()),'outer %.3f'%a[dist<.04].mean(),'core %.3f'%inner.mean())
    grids.append(np.column_stack([v,uv])[f])
triangles=np.concatenate(grids)
assert len(grids)==7 and len(triangles)==34992

# The rim of the southern bank seen at 1.885 km. Reconstruct the exact
# direction of the 21 mm lens and the pixel centres in the 1280 px view.
eye=deck[154]+[0,1.6,0]
view=deck[168]+[0,.2,0]-eye
view/=np.linalg.norm(view)
right=np.cross([0,1,0],view);right/=np.linalg.norm(right)
up=np.cross(view,right)
def trace(x,y):
    ray=view+((x+.5-640)*right+(360-y-.5)*up)*36/(1280*21)
    ray/=np.linalg.norm(ray)
    a,b,c=triangles.transpose(1,0,2)
    delta=b-a;step=c-a
    d=eye-a[:,:3]
    q=np.cross(d,delta[:,:3]);k=np.cross(ray,step[:,:3])
    det=(delta[:,:3]*k).sum(1)
    valid=abs(det)>1e-8
    det[~valid]=1
    u=(d*k).sum(1)/det
    v=(q*ray).sum(1)/det
    t=(q*step[:,:3]).sum(1)/det
    hit=valid&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<14500)
    assert np.any(hit)
    samples=a[hit]+delta[hit]*u[hit,None]+step[hit]*v[hit,None]
    alpha=opacity(samples[:,:3],samples[:,3:])
    return t[hit].min(),alpha[np.argmin(t[hit])],1-np.prod(1-alpha)
# First hits in the previous, fully opaque material from Blender ray casts.
rays=[(120,8,1247),(163,17,1257),(192,36,1245),(212,55,1235),(406,18,1388),
      (475,8,1438),(513,108,1308),(545,17,1502),(569,65,1438),(627,42,1543),
      (676,143,1467),(684,178,1435),(749,142,1643),(810,84,1962)]
results=np.array([trace(x,y) for x,y,_ in rays])
error=abs(results[:,0]-np.array([n for x,y,n in rays]))
assert error.max()<1.,error
print('14 original rays: range error < 1 m, first opacity %.3f median, %.3f max, all layers %.3f median'%
      (np.median(results[:,1]),results[:,1].max(),np.median(results[:,2])))
assert np.median(results[:,1])<.3
print('PASS 7 cloud banks, 34992 triangles, fully transparent rims. CPU coverage only.')
