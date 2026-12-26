"""Periodic glacier field. Red fractures, green ice, blue firn, alpha fractures' bright lips."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

def packed():
    rng=np.random.default_rng(125374)
    n=512
    y,x=np.mgrid[0:n,0:n].astype(float)/n
    def noise(size):
        data=gaussian_filter(rng.normal(size=x.shape),size,mode='wrap')
        return (data-data.mean())/data.std()
    def unit(x):return np.clip(x,0,1)
    # Broken sediment bands, compressed annual layers and frosted pockets.
    grain=noise(.55);coarse=noise(7)
    w=noise(26)*.014+noise(7)*.004+noise(1)*.0015
    strata=(y+.043*noise(47)+w+.002*grain)%1
    profile=np.zeros(n)
    for k in range(46):
        offset=rng.integers(n)
        width=rng.uniform(.7,6)
        delta=((np.arange(n)-offset+n/2)%n-n/2)
        profile+=np.exp(-.5*(delta/width)**2)*rng.uniform(.08,.65)
    profile=map_coordinates(profile,[strata.ravel()*n],order=1,mode='grid-wrap').reshape(n,n)
    flow=unit(.35+.36*profile+.082*grain+.064*coarse+.088*noise(2.5))
    frost=unit(.46+.145*noise(19)+.11*noise(4)+.093*grain+.14*profile)
    # Periodic distorted Voronoi ridges for broken slabs. Only part of
    # each vein reaches the exposed ice, with a thin pale rim to one side.
    def joints(cols,rows,bend):
        u=cols*(x+bend*w+.015*noise(21))
        v=rows*(y+.017*noise(33)+.003*noise(2))
        query=np.stack((u%cols,v%rows),axis=-1)
        points=rng.uniform([0,0],[cols,rows],(cols*rows,2))
        d,i=cKDTree(points,boxsize=[cols,rows]).query(query,k=2)
        signed=(d[:,:,1]-d[:,:,0])*np.where(i[:,:,1]>i[:,:,0],1,-1)
        return signed
    a=joints(6,3,.71);b=joints(16,7,.31)
    exposed=unit(.57+.28*noise(26)+.11*coarse)
    fractures=unit(exposed*np.exp(-abs(a)*39)+.58*frost*np.exp(-abs(b)*30))
    rim=unit(exposed*np.exp(-abs(a-.046)*40)+.65*frost*np.exp(-abs(b+.063)*32))
    return np.rint(255*np.stack([fractures,flow,frost,rim],axis=2)).astype(np.uint8)

if __name__=='__main__':
    field=packed()
    path=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor/Firn.bytes'
    path.write_bytes(field.tobytes())
    print('Glacial seams, layers, firn and lips. RGBA',field.nbytes,'bytes.')
