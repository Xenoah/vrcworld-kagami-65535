"""Exercise the editor's actual depth bake, compare held-out triangles and
check that the forward shader uses the same origin, direction and encoding."""
from pathlib import Path
import os,tempfile,subprocess as sp,numpy as np
from sightlines import scene
root=Path(__file__).resolve().parents[1]
assets=root/'Unity/Assets/Kagami'
mono=os.environ.get('KAGAMI_MONO','mono')
compiler=['mcs']
if 'KAGAMI_MCS_DLL' in os.environ:
    dll=Path(os.environ['KAGAMI_MCS_DLL']).resolve()
    compiler=[mono,dll,'-lib:'+str(dll.parent)]
with tempfile.TemporaryDirectory() as folder:
    out=Path(folder)/'Sun.exe'
    file=Path(folder)/'depth.bin'
    sp.run(compiler+['-define:KAGAMI_SUN_TEST','-out:'+str(out),str(root/'Tests/SunCheck.cs'),
                     str(assets/'Editor/KagamiSun.cs')],check=True)
    sp.run([mono,out,assets/'Editor/Park.bytes',file],check=True)
    raw=np.fromfile(file,'<u2').reshape(2048,2048)
depth=raw.astype(np.float32)/6.-8192.
assert np.count_nonzero(raw)>500000 and raw.max()<65535
s=(assets/'Landscape.shader').read_text()
for token in ('1.094025','-.917996','14336.','20224.','35840.','65535.','8192.'):
    assert token in s,token
def shade(p):
    uv=(p[:,[0,2]]-p[:,1:2]*np.array([1.094025,-.917996])+[14336,20224])/17.5-.5
    x,z=np.floor(uv).astype(int).T
    assert min(x.min(),z.min())>=0 and max(x.max(),z.max())<2047
    dx,dz=(uv-[0,0]-np.floor(uv)).T
    h=(1-dz)*((1-dx)*depth[z,x]+dx*depth[z,x+1])+dz*((1-dx)*depth[z+1,x]+dx*depth[z+1,x+1])
    f=np.clip((h-p[:,1]-12.)/48.,0,1)
    return f*f*(3-2*f)
values={}
for name,p,t in scene('Park.bytes'):
    for prefix in ['Deck_','Massif','Ridge','Horizon','Skirt','Crags']:
        if name.startswith(prefix):
            q=p[t].mean(axis=1)
            values.setdefault(prefix,[]).append(shade(q))
for k,arrays in values.items():
    v=np.concatenate(arrays)
    print(k,len(v),'in sun',int(np.sum(v<.04)),'in shadow',int(np.sum(v>.5)))
all_values=np.concatenate([np.concatenate(v) for v in values.values()])
assert (all_values>.5).sum()>500 and (all_values<.04).sum()>10000
print('PASS static sun visibility, 8 MiB R16. No Unity real-time shadow simulation.')
