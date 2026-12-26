"""Inspect reopened off-centre Cycles frames, using linear RGB and pixel centres.

After rendering the PAIR=1 study, run with Blender:
blender -b --factory-startup --python-exit-code 1 -P Tests/photometry.py -- work/study37
"""
import bpy, sys, math
import numpy as np
from pathlib import Path

directory=Path(sys.argv[sys.argv.index('--')+1])
def read(key):
    image=bpy.data.images.load(str((directory/('Kagami-M37-'+key+'.png')).resolve()))
    assert tuple(image.size)==(1920,1080)
    values=np.empty(1920*1080*4,dtype=np.float32)
    image.pixels.foreach_get(values)
    return values.reshape(1080,1920,4)[:,:,:3]

# Same sensor and offsets as the pair camera. Blender's image origin is
# bottom left. The target was 10 degrees right and 5 degrees below centre.
u,v=map(math.radians,(10,5))
focal=540/math.tan(math.radians(30))
x=960+focal*math.tan(u)/math.cos(v)
y=540-focal*math.tan(v)
radius=focal*.011/(math.cos(u)*math.cos(v))
print('Projection centre (bottom left) %.2f %.2f px, expected diameter %.2f px'%(x,y,2*radius))
for on,off in [('reply','auto'),('lowblue','lowauto'),('amber','standby')]:
    print('Pair',on,off)
    lit=read(on)
    dark=read(off)
    yy,xx=np.ogrid[.5:1080:1,.5:1920:1]
    r=np.hypot(xx-x,yy-y)
    core=r<4
    band=(r>6)&(r<7.6)
    rim=(r>9)&(r<9.85)
    outer=(r>14)&(r<27)
    delta=np.max(abs(lit-dark),axis=2)
    luma=lit@np.array([.2126,.7152,.0722])
    changed=(r<=13)&(delta>.07)
    Y,X=np.where(changed)
    assert len(X)>140,len(X)
    bounds=(np.ptp(X)+1,np.ptp(Y)+1)
    print('Changed pixels within 13 px of target',len(X),'bounds %d x %d'%bounds)
    for tag,mask in [('core',core),('amber band' if on=='amber' else 'blue band',band),('dark rim',rim),('background',outer)]:
        print(tag,'mean linear RGB on',np.round(lit[mask].mean(axis=0),3),
              'off',np.round(dark[mask].mean(axis=0),3))
    print('Median brightness lit core %.3f / dark rim %.3f'%(np.median(luma[core]),np.median(luma[rim])))
    assert np.all((np.array(bounds)>=18)&(np.array(bounds)<=24)),bounds
    assert np.median(luma[core])>np.median(luma[rim])+.25
    red=np.median(lit[band,0]-lit[band,2])
    assert red>.25 if on=='amber' else red<-.25
    assert np.median(delta[core])>.08
    assert np.median(delta[rim])>.06
    assert np.median(delta[outer])<.04
print('PASS paired Cycles frames. Two summit heights and one lake view. Shaded discs and linear mist approximate the Unity sight aid. No HMD test.')
