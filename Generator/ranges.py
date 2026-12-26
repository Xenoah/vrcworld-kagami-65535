"""Connected outer ridges in metre coordinates. Shared by both renderers."""
import numpy as np
import landforms

def emit(out,name,color,x,y,z):
    x,y,z=np.broadcast_arrays(x,y,z)
    vertices=np.stack((x,y,z),axis=-1).reshape(-1,3)
    a=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    w=x.shape[1]
    faces=np.vstack([np.stack((a,a+1,a+w),1),np.stack((a+1,a+w+1,a+w),1)])
    out[name,color]=[vertices,faces]

def profile(s,seed):
    # Vary the wavelength and direction of each spur. Narrow cuts sit
    # inside the broad saddles, with a smaller lee-side secondary crest.
    a=s+125*np.sin(s/381+seed)+49*np.cos(s/173)
    q=408*np.sin(a/653+seed)+206*np.cos(a/323-seed*.71)
    for scale,size,phase in [(238,383,.49),(119,155,.83),(49,102,1.34),(26,63,3.38)]:
        q+=size*(.63-abs(np.sin(a/scale+seed*phase)))
    return q

def ranges(route,out):
    for sign in (-1,1):
        for band in (0,1):
            seed=sign*6.77+band*3.62
            y=np.linspace(-7100,7530,267)[:,None]
            u=np.array([-1,-.76,-.54,-.36,-.22,-.102,0,.095,.22,.40,.67,1])[None,:]
            spine=2580+1890*band+329*np.sin(y/791+seed)+163*np.sin(y/327-seed)
            x=sign*spine+u*(1000+220*band)
            cut=abs(u)
            s=y+u*sign*(380+172*np.cos(y/715+seed))
            level=landforms.valley(route,s)
            # Each ridge rises from below the massif and turns down towards
            # the lake and the pass. No repeated towers or open ridge ends.
            rise=898+band*351+profile(s,seed)*.79
            cap=route[-1,2]-391+band*87+profile(s,seed+2)*.32
            summit=np.minimum(level+rise,np.minimum(route[-1,2]-91,cap))
            shoulder=190*np.cos(s/130+seed+u*4)+106*np.sin(s/56-u*4.2)
            tip=summit-(1050+201*band)*cut**.81+shoulder*np.minimum(1,cut*4)
            tip-=1280*cut**4+np.maximum(0,abs(y-260)-5700)*1.25
            z=tip-202*np.exp(-((u*sign+.37)/.097)**2)
            assert np.min(abs(x))>950
            emit(out,'Crags%d%d'%(sign+1,band),'687988' if band==0 else '8498A9',x,y,z)

    # The headlands behind the lake overlap at the waterline, then split
    # into rippling watersheds beneath the distant belts of cloud.
    for j in range(2):
        x=np.linspace(-4980,4980,181)[None,:]
        u=np.array([-1,-.63,-.34,-.15,0,.13,.29,.48,.75,1])[:,None]
        y=-7560-1280*j+u*(732+359*j)+173*np.sin(x/663-j*2)+66*np.sin(x/239+1.2*j)
        s=x+u*202
        summit=-2950+850*j+profile(s,1.8+j*8.135)*(.41+.35*j)
        z=summit-(730+640*j)*abs(u)**1.13-75*np.sin(s/71+j+u)*abs(u)
        z-=np.maximum(0,abs(x)-3910)*1.53
        emit(out,'Backbank%02d'%j,['33554B','58706C'][j],x,y,z)

    # Rolling banks only outside the central optical corridor. A continuous
    # perimeter drops into shadow instead of exposing the underside of a slab.
    for side in (-1,1):
        for bank in (0,1):
            s=np.linspace(-1,1,55)[:,None]
            t=np.linspace(-1,1,20)[None,:]
            y=-1220+bank*2580+s*1695
            x=side*(3090-475*bank+170*np.sin(y/420+side))+t*1390
            a=x/316+y/686
            d=145*np.sin(a+bank)+114*np.cos(x/421-y/392)
            d+=64*np.sin(2.14*a+side)+46*np.sin(y/84+np.sin(x/147)+side)
            d+=29*np.cos(y/47+x/37+np.sin(a))
            h=-1930+116*bank+d-529*s**8-900*t**8
            emit(out,'Cloud%d%d'%(side+1,bank),'DFEAF2',x,y,h)
