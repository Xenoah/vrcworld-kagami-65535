"""Create a seamless linear RGBA detail atlas with four scale bands."""
from pathlib import Path
from scipy.ndimage import gaussian_filter
import numpy as np

def packed():
    rng=np.random.default_rng(884932)
    def noise(radius):
        field=gaussian_filter(rng.standard_normal((512,512)),radius,mode='wrap')
        return (field-field.mean())/field.std()
    broad=noise(29)*.76+noise(11)*.48+noise(4)*.23
    grit=noise(.71)*.77+noise(1.9)*.57+noise(4)*.31
    strata=noise((2.38,14))*.62+noise((.87,4.82))*.51+noise((4,41))*.28
    moss=noise(8)*.64+noise(3.3)*.48+noise(1.1)*.36
    image=np.clip(127.5+54*np.stack([broad,grit,strata,moss],axis=2),0,255).round().astype(np.uint8)
    # Wrapping should not introduce a discontinuity larger than local variation.
    for axis in [0,1]:
        delta=np.abs(np.diff(image.astype(float),axis=axis))
        seam=np.abs(np.take(image,-1,axis=axis).astype(float)-np.take(image,0,axis=axis))
        assert (seam.mean(axis=0)<1.6*delta.mean(axis=(0,1))).all()
    return image.tobytes()

if __name__=='__main__':
    output=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor/Strata.bytes'
    data=packed()
    output.write_bytes(data)
    print('Packed terrain detail RGBA',len(data),'bytes')
