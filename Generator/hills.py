"""Hills below the route. Near, medium and distant tiles have the same outer ring."""
from functools import lru_cache
import numpy as np
from scipy.ndimage import gaussian_filter,maximum_filter


def weathering(h,distance):
    # Smooth short waves on exposed flanks, preserving the draped surface
    # within 52 m of the trail. The map uses this same elevation field.
    band=np.clip((distance-52.)/101.,0.,1.)
    band=band*band*(3.-2.*band)
    shoulders=gaussian_filter(h,1.8,mode='nearest')
    valleys=gaussian_filter(h,4.3,mode='nearest')
    softened=.14*h+.59*shoulders+.27*valleys
    result=h+band*(softened-h)
    # Rework just the needle-like transverse steps in the outlying gullies.
    # Spread the transition over a shoulder so it does not create a new cliff.
    slope=np.maximum(*[np.abs(d) for d in np.gradient(result)])
    mask=np.clip((maximum_filter(slope,13)-32.)/16.,0.,1.)
    weight=gaussian_filter(mask,4.)*band
    return result+weight*(gaussian_filter(result,5.5,mode='nearest')-result)


@lru_cache(maxsize=24)
def topology(rows,cols,step):
    """Create an indexed patch with a full resolution boundary at each LOD."""
    assert rows%step==cols%step==0
    w=cols+1
    if step==1:
        a=np.arange(w*(rows+1)).reshape(rows+1,w)[:-1,:-1].ravel()
        first=np.stack((a,a+1,a+w),axis=1)
        second=np.stack((a+1,a+w+1,a+w),axis=1)
        return np.arange(w*(rows+1)),np.vstack((first,second))
    faces=[]
    for y in range(0,rows,step):
        for x in range(0,cols,step):
            a=y*w+x
            b=a+step
            c=b+step*w
            d=c-step
            if x>0 and x+step<cols and y>0 and y+step<rows:
                faces.extend([(a,b,d),(b,c,d)])
                continue
            # No overlapping skirts or vertical walls. Join every sample of
            # the boundary to a common DEM vertex inside the transition cell.
            rim=[]
            for start,delta,edge in [(a,1,y==0),(b,w,x+step==cols),
                                     (c,-1,y+step==rows),(d,-w,x==0)]:
                rim.extend(start+delta*k for k in range(step if edge else 1))
            hub=a+(step//2)*(1+w)
            faces.extend((hub,i,j) for i,j in zip(rim,rim[1:]+rim[:1]))
    used,idx=np.unique(np.asarray(faces),return_inverse=True)
    return used,idx.reshape(-1,3)


def emit(x,z,h,near,views):
    # Split each of 13 bands into three independently selected patches.
    # The shader uses continuous altitude and aspect, so a hard subdivision
    # by material is unnecessary and would leave sharp normal boundaries.
    for start in range(0,len(z)-1,90):
        end=min(start+90,len(z)-1)
        for col,(left,right) in enumerate([(0,90),(90,200),(200,290)]):
            j=np.s_[start:end+1,left:right+1]
            raw=np.stack([x[j],z[j],h[j]],axis=-1).reshape(-1,3)
            for level,step,store in [('',1,near),('Mid',2,views),('Far',5,views)]:
                key=level+'Ridge%02d%s'%(start//90,'WCE'[col])
                sel,faces=topology(end-start,right-left,step)
                store[(key,'71817E')]=[raw[sel],faces]
