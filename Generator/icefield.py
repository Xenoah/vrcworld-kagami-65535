"""CP16 seracs, seated on the exported terrain at every visibility tier."""
from math import cos,sin,tau
import numpy as np
import random
import ravine


def surface(buckets,level):
    faces=[]
    for (group,color),(verts,tri) in buckets.items():
        shelf=group=='Glacier' and color in ('24586C','73C3D3','DCEFF6')
        if shelf or group in (level+'Skirt15',level+'Skirt16'):
            faces.append(np.asarray(verts,dtype=np.float32)[tri])
    f=np.concatenate(faces).astype(float)
    return f,f[:,:,:2].min(axis=1),f[:,:,:2].max(axis=1)


def place(g,blocks):
    g.frame(4800,'Lab16')
    shelves=[surface(g.buckets,'')]+[surface(g.detail,l) for l in ('Mid','Far')]
    for a,b,r,t,k in blocks:
        # Chainage along the new glacier bend, not a tangent line
        # extrapolated 85 m to either side of the camp.
        step=a[1]/2.5+4800
        i=int(step);t=step-i
        row=(1-t)*g.P[i]+t*g.P[i+1]
        sign=1 if a[0]>0 else -1
        lateral=max(abs(a[0]),row[7]+3.62)
        point=row[[1,3,2]]+g.v(row[6],-row[5],0)*lateral*sign
        offset=g.M.T@(point-g.O)
        delta=g.v(offset[0]-a[0],offset[1]-a[1],0.)
        a=a+delta;b=b+delta
        xy=(g.O+g.M@a)[:2]
        z=[ravine.elevation(mesh,xy)-g.O[2] for mesh in shelves]
        form(g,a,b,r,t,k,z)


def form(g,a,b,r,t,k,z):
    # The colour bands follow a single tilted fracture, thinner at the
    # pressure lip. They share their edge coordinates and never overlap.
    rng=random.Random(775701+k*79)
    side=1 if a[0]>0 else -1
    phase=rng.random()*tau
    n=7
    radii=[rng.uniform(.76,1.12) for _ in range(n)]
    radii[k%n]*=.64
    angles=[phase+tau*(i+rng.uniform(-.17,.17))/n for i in range(n)]
    tooth=[rng.uniform(-.13,.17) for _ in range(n)]
    low=min(z)-.9
    # Standing ice follows the fall of the trail. Mixed height, crosswise
    # slope and windward shear soften the old row of upright columns.
    high=z[0]+max(3.6,(b[2]-a[2]-4.6)*rng.uniform(.65,1.04))
    h=high-low
    dip=rng.uniform(-.155,.155)
    shear=rng.uniform(-1.38,2.32)
    length=rng.uniform(.97,1.37)
    flank=rng.uniform(.68,.88)
    angle0=rng.uniform(-.54,.45)
    seam=rng.uniform(.32,.55)
    dark=['2C627C','438AA9','5CABC5','6EC5D9']
    blue=['84CDD9','9AD5E3','BEE5EF']
    previous=None
    for j,(p,bulge) in enumerate([(0,1),(seam,.99),(seam+.021,1.015),(.685,1.07),(.736,.96),(.91,1.035),(1,.64)]):
        center=(1-p)*a+p*b
        center[0]+=side*p*(.53+flank*p-.14*sin(3*p+phase))
        center[1]+=p*shear
        width=(r*(1-p)+p*(.59*t+.41*r))*bulge
        ring=[]
        for i,alpha in enumerate(angles):
            theta=alpha+.17*p
            shape=width*radii[i]
            x=shape*cos(theta)*flank
            y=shape*sin(theta)*length
            crown=dip*sin(alpha+angle0)+tooth[i]*.57
            warp=.036*sin(2*alpha+.07*a[1])+.029*cos(alpha+phase)
            height=low+h*p*(1+crown+warp*(1-p))
            ring.append(g.v(center[0]+x,center[1]+y,height))
        shift=np.mean(ring,axis=0)-center
        ring=[point-g.v(shift[0],shift[1],0) for point in ring]
        if previous:
            for i in range(n):
                m=(i+1)%n
                shade=(dark[(i+k)%4] if j==1 else 'ACECF0' if j in (2,4)
                       else blue[(k+i//3)%3] if j==3 else blue[(k+i//2+1)%3] if j==5 else 'BEE5EF')
                g.geom(shade,[previous[i],previous[m],ring[m],ring[i]],[(0,1,2,3)])
        previous=ring
    top=g.v(center[0],center[1],high+.165)
    g.geom('E7F6FC',ring+[top],[(i,(i+1)%n,n) for i in range(n)])
