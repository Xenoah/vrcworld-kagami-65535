"""One original, isolated fir bough. RGBA channels are linear.
Red is needle lighting, green is wood contribution and blue is new growth.
The coverage channel is sampled by an opaque alpha test in both engines.
"""
import math
from pathlib import Path
import numpy as np

def grow():
    n=768
    field=np.zeros((n,n,4),dtype=np.float32)
    rng=np.random.default_rng(60355)
    def shoot(a,b,start,end,intensity,bark,young):
        # Tapered round segment in supersampled needle space.
        dx,dy=b-a
        x0,y0=np.maximum(0,np.floor(np.minimum(a,b)-start-1)).astype(int)
        x1,y1=np.minimum(n,np.ceil(np.maximum(a,b)+start+1)).astype(int)
        if x0>=x1 or y0>=y1:return
        y,x=np.ogrid[y0:y1,x0:x1]
        u=x+.5-a[0];v=y+.5-a[1]
        s=np.clip((u*dx+v*dy)/max(dx*dx+dy*dy,.1),0,1)
        d=(u-s*dx)**2+(v-s*dy)**2
        hit=d<=(start+(end-start)*s)**2
        paint=field[y0:y1,x0:x1]
        weight=intensity*(.82+.18*s)
        paint[hit,0]=weight[hit]
        paint[hit,1]=bark
        paint[hit,2]=young
        paint[hit,3]=1.
    def needle(a,b,r,light,fresh):
        shoot(a,b,r,.42,light,.05,fresh)
    def feather(a,b,lit,leaf):
        stem=b-a
        shoot(a,b,4.5,1.15,lit,.25,leaf)
        length=np.linalg.norm(stem)
        axis=stem/length
        normal=np.array([axis[1],-axis[0]])
        for j in range(max(7,round(length/3.9))):
            x=(j+rng.uniform(.05,.85))/max(7,round(length/3.9))
            p=a+x*stem
            d=rng.uniform(7.,16.)*(1-.46*x)
            a1=d*(axis*.98+(-1 if j%2 else 1)*normal*rng.uniform(.49,1.08))
            needle(p,p+a1,2.75,lit*rng.uniform(.76,1.24),leaf*.65+x*.35)
    def trunk(t):
        return np.array([n*(.5+.012*math.sin(t*9.4)),n*t])
    # Four ages of needles. Longer lower lateral branches are cut by
    # small alternating gaps that remain legible at mid-distance.
    for i in range(47):
        t=(i+.08)/50
        shoot(trunk(t),trunk(t+.025),16*(1-t)+3,14*(1-t)+2,.47,.94,0)
    for i in range(61):
        side=1 if i%2 else -1
        t=i/64
        length=(.402-.318*t*t-.074*t)*rng.uniform(.69,1.1)
        if i%9==0:length*=.65
        a=trunk(t)
        dr=np.array([side*length,.215*(1-t)+.026])*n
        b=a+dr
        light=(.4+.32*t)*rng.uniform(.76,1.18)
        shoot(a,b,6,1,light,.62,.04)
        for j in range(17):
            k=(j+rng.uniform(.1,.75))/18
            base=a+dr*k
            s=1 if j%2 else -1
            r=(1-.58*k)*rng.uniform(.075,.126)*n*(1-.6*t)
            tip=base+np.array([side*r*(.42+.45*k),r*(.5+s*.92)])
            feather(base,tip,light*rng.uniform(.88,1.13),.24*t+.39*k)
        feather(a+.78*dr,b,light,1.)
    feather(trunk(.924),trunk(.973),.82,1.)
    field[:,:5]=0;field[:,-5:]=0;field[-6:]=0
    avg=field.reshape(256,3,256,3,4).mean(axis=(1,3))
    avg[:,:,:3]/=np.maximum(avg[:,:,3:],.001)
    # Grey at clear texels avoids a dark fringe after downsampling.
    avg[avg[:,:,3]==0,:3]=[.49,.02,.14]
    return np.clip(np.rint(avg*255),0,255).astype(np.uint8)

if __name__=='__main__':
    data=grow()
    path=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor/Bough.bytes'
    path.write_bytes(data.tobytes())
    print('Bough atlas RGBA',data.nbytes,'bytes, top-level area %.2f%%'%(100*(data[:,:,3]>=102).mean()))
