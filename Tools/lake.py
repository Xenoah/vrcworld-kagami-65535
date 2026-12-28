"""Bake the CP00 lake environment, bed and wind slopes from the released Park meshes.
Run with Blender in background. Data textures are linear RGBA8, row zero = bottom.
"""
from pathlib import Path
import numpy as np
import struct
from mathutils.bvhtree import BVHTree
from mathutils import Vector

editor=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor'
origin=np.array([-73.06925,-3201.45,-6223.45])
size=512
rng=np.random.default_rng(65535)

def meshes():
    with (editor/'Park.bytes').open('rb') as f:
        assert f.read(4)==b'KAG1'
        while h:=f.read(54):
            name,col,n,k=struct.unpack('<40s6sii',h)
            p=np.frombuffer(f.read(n*12),'<f4').reshape(n,3)-origin
            t=np.frombuffer(f.read(k*12),'<i4').reshape(k,3)
            yield name.rstrip(b'\0').decode(),np.array(list(bytes.fromhex(col.decode())))/255,p,t

def spectrum(h,w,scale,anisotropy=1,angle=0,gradient=False):
    y=np.fft.fftfreq(h)[:,None]
    x=np.fft.rfftfreq(w)[None,:]
    u=x*np.cos(angle)+y*np.sin(angle)
    v=y*np.cos(angle)-x*np.sin(angle)
    power=(u*u+v*v*anisotropy**2)*scale**2
    fft=np.fft.rfft2(rng.normal(size=(h,w)))*power*np.exp(-power*.78)
    if gradient:
        z=np.stack([np.fft.irfft2(fft*1j*f) for f in (x,y)],axis=-1)
    else:z=np.fft.irfft2(fft)
    return z/np.std(z)

def write(name,img):
    assert np.isfinite(img).all()
    data=np.rint(np.clip(img,0,1)*255).astype('uint8')
    (editor/(name+'.bytes')).write_bytes(data.tobytes())
    print(name,data.shape,data.nbytes,flush=True)

# The capture point is just beyond the pier at water level. Omit the dock itself,
# graphics, players, cloud cards and distant LOD duplicates.
rocks={'BC_364C44','BC_45584B','BC_4D6150','BC_3F5148'}
trees={'BC_'+x for x in '123737 1B4241 1F5141 284840 336047 426A51 553D32 754225 D68A32'.split()}
xyz=[];tri=[];colour=[];beds=[];start=0
for name,c,p,t in meshes():
    if name=='Lake':assert np.max(abs(p[:,1]))<.001
    if name in rocks:beds.append(p[t])
    if name not in (rocks|trees) and not name.startswith(('Ridge','Skirt','Backbank','Horizon','Crags','Massif_','Foreshore')):continue
    if p[:,1].max()<=0:continue
    faces=t[p[t,1].max(axis=1)>0]
    if not len(faces):continue
    a,b,d=p[faces].transpose(1,0,2)
    normal=np.cross(b-a,d-a)
    normal/=np.maximum(.00001,np.linalg.norm(normal,axis=1,keepdims=True))
    light=np.maximum(0,normal@np.array([.6275,.5736,-.5265]))
    snow=np.clip((a[:,1]-1290)/700,0,.93)*np.clip(normal[:,1]*1.2,0,1)
    albedo=c[None,:]**2.2*(1-snow[:,None])+np.array([.83,.90,.96])*snow[:,None]
    shade=albedo*(np.array([.33,.41,.52])+light[:,None]*[1.14,.96,.78])
    colour.append(shade);xyz.extend(p.tolist());tri.extend((faces+start).tolist());start+=len(p)
tree=BVHTree.FromPolygons(xyz,tri,all_triangles=True)
del xyz,tri
colour=np.vstack(colour)
w,h=2048,512
y,x=np.mgrid[:h,:w]
azimuth=((x+.5)/w-.5)*2*np.pi
elevation=(y+.5)/h
r=np.sqrt(1-elevation**2)
rays=np.stack([np.sin(azimuth)*r,elevation,np.cos(azimuth)*r],axis=-1)
dist=np.full((h,w),16384.)
surface=np.zeros((h,w,3))
src=Vector((0,0,0))
for j in range(h):
    for i,ray in enumerate(rays[j].tolist()):
        _,_,face,depth=tree.ray_cast(src,Vector(ray),15000)
        if face is not None:
            surface[j,i]=colour[face];dist[j,i]=depth
# Pale horizon, cool zenith, light cirrus with a warm lobe towards Dawn.
sun=np.maximum(0,rays@[.6275,.5736,-.5265])
haze=np.exp(-elevation*3.4)
sky=np.array([.092,.26,.49])+haze[:,:,None]*[.63,.52,.39]
veil=sum(weight*spectrum(h,w,k,2.8,.19) for k,weight in [(75,1),(32,.53),(14,.35),(6,.17),(3,.08)])
cover=np.clip((veil-.51)*.54,0,.79)*np.clip(1.15-elevation,0,1)
sky+=(.038*sun**6+.32*sun**44)[:,:,None]*[1,.81,.56]
sky=sky*(1-cover[:,:,None])+np.array([.96,.946,.916])*cover[:,:,None]
mist=1-np.exp(-dist/5700)
rgb=np.where((dist==16384)[:,:,None],sky,surface*(1-mist[:,:,None])+mist[:,:,None]*[.48,.61,.78])
print('Reflected terrain pixels',int((dist<16384).sum()),'of',w*h)
write('LakeView',np.dstack([np.sqrt(rgb),np.log2(np.maximum(dist,1))/14]))
# A shallow gravel shelf under the pier. Include the actual top of each submerged
# island in a 128 m square with 25 cm cells. Depth in metres encoded as sqrt(d/12).
bottom=np.vstack(beds).reshape(-1,3)
bvh=BVHTree.FromPolygons(bottom.tolist(),np.arange(len(bottom)).reshape(-1,3).tolist(),all_triangles=True)
z,x=(np.mgrid[:size,:size]+.5-size/2)*.25
depth=1.43+.18*np.maximum(0,-z)+.045*abs(x)+.07*np.maximum(z,0)
depth+=.15*spectrum(size,size,69)+.07*spectrum(size,size,19)
down=Vector((0,-1,0))
for j in range(size):
    for i in range(size):
        pos=bvh.ray_cast(Vector((x[j,i],30,z[j,i])),down,42)[0]
        if pos is not None:depth[j,i]=min(depth[j,i],max(0,-pos.y))
# Band-limited, seamless slope field from wave-height gradients. Three
# differently rotated travelling samples in the shader break the repeat.
slopes=sum(g*spectrum(size,size,k,a,angle,True) for k,a,angle,g in
           [(63,3.1,.85,.78),(31,3.7,.99,.79),(14,2.2,.56,.55),(6,1.66,-.67,.30)])
# A periodic gravel bed with a shaded rim on each stone.
j,i=np.mgrid[:size,:size]
nearest=np.full_like(i,1e5,dtype=float);second=nearest.copy()
stone=np.zeros_like(i,dtype=float);tone=rng.uniform(.12,.77,(32,32))
offset=rng.uniform(.09,.91,(32,32,2))
for di in (-1,0,1):
    for dj in (-1,0,1):
        ix=i//16+di;iz=j//16+dj
        seed=offset[iz%32,ix%32]
        u=i/16-ix-seed[:,:,0];v=j/16-iz-seed[:,:,1]
        d=np.sqrt(u*u+v*v)
        mask=d<nearest
        second=np.minimum(second,np.maximum(d,nearest))
        nearest=np.minimum(d,nearest)
        stone=np.where(mask,tone[iz%32,ix%32]+.18*(u-v),stone)
grit=.23+.76*stone*np.clip((second-nearest)*5.8,0,1)-.23*nearest+.06*spectrum(size,size,4)
write('LakeField',np.dstack([.5+.144*slopes,grit,np.sqrt(np.maximum(depth,0)/12)]))
