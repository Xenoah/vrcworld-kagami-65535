"""Four wind-combed tuft silhouettes. RGB is authored in sRGB, A is coverage."""
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt

def field():
    n=768
    rng=np.random.default_rng(755101)
    canvas=np.zeros((512,512,4),dtype=np.uint8)
    for tile,(straw,shoot,spike,wind) in enumerate([
        ('827043','A9BE5E','F2DFA9',.12),('988145','D8BD61','FFE6AB',.23),
        ('706139','85A549','DEC393',-.095),('916533','C69C44','F6B969',.18)]):
        picture=np.zeros((n,n,4),float)
        def rgb(s):return np.asarray(list(bytes.fromhex(s)))/255
        def stroke(p,q,r,s,base,tip):
            a=np.maximum(0,np.floor(np.minimum(p,q)-max(r,s)-1)).astype(int)
            b=np.minimum(n,np.ceil(np.maximum(p,q)+max(r,s)+1)).astype(int)
            if np.any(a>=b):return
            y,x=np.ogrid[a[1]:b[1],a[0]:b[0]]
            u=x+.5-p[0];v=y+.5-p[1];dx,dy=q-p
            t=np.clip((u*dx+v*dy)/max(dx*dx+dy*dy,.01),0,1)
            hit=(u-dx*t)**2+(v-dy*t)**2<=(r+(s-r)*t)**2
            patch=picture[a[1]:b[1],a[0]:b[0]]
            patch[hit,:3]=base+t[hit,None]*(tip-base)
            patch[hit,3]=1
        # Five close root crowns, each carrying a fan of recurved blades.
        roots=np.linspace(.18,.77,5)+rng.uniform(-.035,.035,5)
        for rank in range(3):
            for x in roots:
                for blade in range(26):
                    head=rank==0 and blade<4
                    turn=rng.uniform(-.225,.225)
                    h=rng.uniform(.61,.827) if head else rng.uniform(.34,.82)*(1-.17*rank)*(.95-abs(turn))
                    start=x+rng.uniform(-.057,.057)
                    a=rng.uniform(.74,1.08)
                    tint=rgb(straw if rng.random()<.37 else shoot)*a
                    def at(t):
                        return n*np.array([start+turn*t*(.52+.48*t)+wind*t*t*h,
                            -.008+h*(t+.22*t*(1-t))-(0 if head else .72*abs(turn)*t**4)])
                    def color(t):return tint*(.31+.88*t)+np.array([.11,.077,.03])*t*t
                    w=3.6 if head else rng.uniform(4.1,9.6)
                    for j in range(7):
                        t=j/7;u=(j+1)/7
                        taper=.52 if head else .95
                        stroke(at(t),at(u),w*(1-t*taper),w*(1-u*taper),color(t),color(u))
                    if head:
                        for j in range(9):
                            t=1+j*.014
                            p=at(t);q=at(t+.024)+np.array([(-1)**j*rng.uniform(3.5,9),0])
                            highlight=rgb(spike)*a
                            stroke(p,q,5.8,1.25,.84*highlight,highlight)
        picture[:,:12]=0;picture[:,-12:]=0;picture[-12:]=0
        data=picture.reshape(256,3,256,3,4).mean(axis=(1,3))
        data[:,:,:3]/=np.maximum(.001,data[:,:,3:])
        # Carry stem colours into the clear margin for bilinear sampling.
        index=distance_transform_edt(data[:,:,3]==0,return_distances=False,return_indices=True)
        data[:,:,:3]=data[tuple(index)][:,:,:3]
        x=256*(tile%2);y=256*(tile//2)
        canvas[y:y+256,x:x+256]=np.clip(np.rint(data*255),0,255).astype(np.uint8)
    return canvas

if __name__=='__main__':
    data=field()
    target=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor/Sedge.bytes'
    target.write_bytes(data.tobytes())
    print('Sedge RGBA',data.nbytes,'bytes. Coverage %.1f%%'%(100*(data[:,:,3]>99).mean()))
