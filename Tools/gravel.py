"""Tile of weathered clasts in compacted soil. Generate the two new
linear channels only. The shared red and alpha remain in Strata.bytes.
A texel represents about 8.9 mm on a level, horizontal trail.
"""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter

def packed():
    n=512
    rng=np.random.default_rng(415065535)
    def noise(s):
        a=gaussian_filter(rng.standard_normal((n,n)),s,mode='wrap')
        return (a-a.mean())/a.std()
    patina=noise(4.1)
    dust=noise(.58)
    # Build independent fracture planes around every centre. Vary the
    # larger clusters with a second, low-frequency density mask.
    density=noise(23)
    depth=np.zeros((n,n))
    tone=np.zeros_like(depth)
    shadow=np.zeros_like(depth)
    for count,low,high in [(225,6.,14.),(620,3.2,7.6),(1920,1.6,4.2),(3600,.74,2.)]:
        span=int(np.ceil(high*1.8))+3
        yy,xx=np.mgrid[-span:span+1,-span:span+1]
        for _ in range(count):
            u,v=rng.integers(n,size=2)
            if density[v,u]<-.8 and rng.random()<.58:continue
            a=rng.uniform(low,high);b=a*rng.uniform(.31,.93)
            bearing=rng.uniform(0,np.pi)
            c,s=np.cos(bearing),np.sin(bearing)
            dx=xx-rng.uniform(-.5,.5);dy=yy-rng.uniform(-.5,.5)
            x=(c*dx+s*dy)/a
            y=(-s*dx+c*dy)/b
            # Offset the sides of a convex six-sided chip. Take the
            # limiting plane, break its crown and bevel the exposed rim.
            q=np.arange(6)*np.pi/3+rng.uniform(-.38,.38,6)
            cuts=rng.uniform(.75,1.07,6)
            rho=np.maximum.reduce([(np.cos(t)*x+np.sin(t)*y)/r for t,r in zip(q,cuts)])
            tiltx,tilty=rng.uniform(-.27,.27,2)
            top=.72+x*tiltx+y*tilty
            shape=np.clip(np.minimum((1-rho)*1.77,top),0,1)
            height=shape*rng.uniform(.75,1.28)*min(1.,(a/9)**.63)
            index=((v+yy)%n,(u+xx)%n)
            front=height>depth[index]
            light=rng.uniform(-.225,.27)
            color=light+(top-.72)*.27-.12*np.clip(rho,0.,1.)+.12
            tone[index]=np.where(front,color,tone[index])
            depth[index]=np.maximum(depth[index],height)
            shadow[index]=np.maximum(shadow[index],np.clip(1-(rho-1)*b*.78,0,1)*min(1.,a/3))
    relief=gaussian_filter(depth,.42,mode='wrap')
    rim=gaussian_filter(shadow,.54,mode='wrap')*np.clip(1-depth*5,0,1)
    shade=gaussian_filter(tone,.35,mode='wrap')-.19*rim
    # Low directional contrast. Actual cast shadows come from geometry.
    tone=.49+shade+.060*dust+.041*patina
    height=.19+.73*relief+.043*dust+.026*patina
    raw=np.clip(np.stack([tone,height],axis=2),0.,1.)
    return np.rint(raw*255).astype('u1').tobytes()

if __name__=='__main__':
    target=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor/Gravel.bytes'
    target.write_bytes(packed())
    print('Gravel tone and height',target.stat().st_size,'bytes')
