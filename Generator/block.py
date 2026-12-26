from pathlib import Path
import numpy as np, math as m, struct, os, random
os.chdir(Path(__file__).resolve().parent)
P=np.loadtxt("Route.csv",delimiter=',',skiprows=1)
f=open("Park.bin","wb");f.write(b"KAG1")
def obj(name,col,v,t):
 v=np.array(v,np.float32).reshape((-1,3))
 t=np.array(t,'<i4').reshape((-1,3))
 assert 0<=t.min() and t.max()<len(v) and np.isfinite(v).all()
 f.write(struct.pack("<40s6sii",name.encode(),col.encode(),len(v),len(t)))
 f.write(v.tobytes());f.write(t.tobytes())
def grid(n,m):
 a=np.arange(n*m).reshape(n,m)[:-1,:-1].reshape(-1)
 return np.array([[a,a+m,a+1],[a+1,a+m,a+m+1]]).transpose(0,2,1).reshape(-1,3)
def strip(p,d,h):
 return p[:,1:4]+np.column_stack((d*p[:,6],np.broadcast_to(h,(len(p),)),-d*p[:,5]))
def ribbon(p,*offs):
 return np.stack([strip(p,d,h) for d,h in offs],axis=1)
for i in range(32):
 p=P[i*300:i*300+301]; w=p[:,7]
 obj('Deck_%02d'%i, 'C59662' if i<16 else 'B87B4A',ribbon(p,(-w,0),(w,0)),grid(len(p),2))
 for side in [-1,1]:
  offs=[(w*side,-.04),((w+1.2)*side,-.55),((w+8)*side,-7-1.1*np.sin(p[:,0]/8)),((w+8)*side,-1350)]
  if side==-1:offs=offs[::-1]
  obj(('West' if side==-1 else 'East')+'_%02d'%i,['475B4B','535F57','596367','748087','98AEBD','B2C9D0','BBCFE1','CFDFEF'][i//4],ribbon(p,*offs),grid(len(p),4))
x=np.arange(-5800,5801,40); z=np.arange(-6600,6801,40)
xx,zz=np.meshgrid(x,z)
rng=np.random.default_rng(21)
def noise(step):
 gx=(xx-x.min())/step;gz=(zz-z.min())/step
 i=gx.astype(int);j=gz.astype(int);u=gx-i;v=gz-j
 u=u*u*(3-2*u);v=v*v*(3-2*v)
 n=rng.uniform(-1,1,(j.max()+2,i.max()+2))
 return (n[j,i]*(1-u)+n[j,i+1]*u)*(1-v)+(n[j+1,i]*(1-u)+n[j+1,i+1]*u)*v
def sat(t):return np.clip(t,0,1)
warp=noise(960)*220+noise(340)*40
ridge=(1-abs(noise(1500)))*1300+(1-abs(noise(700)))*550+(1-abs(noise(240)))*210+noise(110)*58+noise(60)*24
from scipy.spatial import cKDTree
import landforms
yh=landforms.valley(P,zz)
val,hit=cKDTree(P[:,[1,3]]).query(np.stack((xx,zz),axis=-1))
side=sat((abs(xx+warp)-900)/1900)
y=yh-190-0.43*val+side*(ridge+0.27*val+500)+(1-side)*(ridge-1350)*sat(val/1500)*.62
y=np.minimum(y,P[-1,2]-165-abs(xx)*.04+noise(570)*82)
y-=sat((zz-P[-1,3])/830)*1390
y-=sat((P[0,3]+270-zz)/760)*450
# Use all track points whose footprint overlaps the grid cell, including
# southbound sections and both sides of a hairpin.
near=np.full_like(xx,1e5,dtype=float)
for row,Z in enumerate(z):
 local=P[abs(P[:,3]-Z)<100]
 if not len(local):continue
 d=abs(x[:,None]-local[None,:,1])
 near[row]=np.where(d<100,local[None,:,2]-22,1e5).min(axis=1)
y=np.minimum(np.minimum(y,near),landforms.optical_ceiling(P,xx,zz,49))
for k in range(10):
 u=k*33;v=(k+1)*33+1 if k<9 else len(z)
 pts=np.stack([xx[u:v],y[u:v],zz[u:v]],axis=-1).reshape((-1,3))
 tris=grid(v-u,len(x))
 a,b,c=pts[tris].transpose(1,0,2)
 no=np.cross(b-a,c-a);steep=no[:,1]/np.linalg.norm(no,axis=1)
 alt=(a[:,1]+b[:,1]+c[:,1])/3+5649+noise(225)[u:v].ravel()[tris[:,0]]*119
 mat=np.where(alt<2988,0,np.where(alt<3450,1,np.where(alt<4079,2,np.where(steep<.59,3,np.where(alt<4860,4,5)))))
 for j,col in enumerate(['234B44','577163','616E72','586779','A6BBC5','E4F0F5']):
  mask=tris[mat==j]
  if not len(mask):continue
  ix,rem=np.unique(mask,return_inverse=True)
  obj('Massif_%02d_%02d'%(k,j),col,pts[ix],rem)
obj('Lake','2A8089',[(-1680,-3206,-7250),(1560,-3206,-7250),(-1680,-3206,-5550),(1560,-3206,-5550)],grid(2,2))
items={}
def surf(label,col,verts,faces):
 v,t=items.setdefault((label,col),([],[])); d=len(v);v.extend(verts)
 for face in faces:
  for i in range(1,len(face)-1):t.append([d+face[0],d+face[i],d+face[i+1]])
def pole(label,col,o,end,r,r2=None,n=8):
 if r2==None:r2=r
 e=np.array(end)-o;e=e/np.linalg.norm(e)
 a=np.cross(e,[1,0,0] if abs(e[0])<.9 else [0,0,1]);a/=np.linalg.norm(a);b=np.cross(e,a)
 ring=[a*m.cos(i*m.tau/n)+b*m.sin(i*m.tau/n) for i in range(n)]
 surf(label,col,[o+x*r for x in ring]+[end+x*r2 for x in ring],[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]+[list(range(n))[::-1],list(range(n,2*n))])
up=np.array([0.,1,0])
for i in range(0,len(P),20):
 p=P[i];q=p[1:4];right=np.array([p[6],0,-p[5]])
 tag='Markers_%d'%(i//1200)
 for si in [-1,1]:
  foot=q+right*(p[7]-.11)*si
  long=i%300==0
  h=2.6 if long else 1.05
  pole(tag,'193340',foot,foot+up*h,.045,n=6)
  pole(tag,'FB6929',foot+up*(h-.31),foot+up*h,.068,n=6)
  if long:
   pole('Pennant','F05424',foot+up*(h-.25),foot+up*(h-.25)+right*si*1.15,.225,.012,n=3)
for p in [P[4],P[-1]]:
 q=p[1:4];r=np.array([p[6],0,-p[5]])
 o=q+r*2.8
 for j in range(3):
  a=m.tau*j/3
  pole('Signal_Tripod','273744',o+[m.cos(a)*.37,0,m.sin(a)*.37],o+up*.95,.029,.019)
 pole('Signal_Yoke','D88A30',o+up*.88,o+up*1.38,.047)
 dr=np.array([0,.29,.957])*(1 if p[2]<0 else -1)
 pole('Signal_Frame','DDA24D',o+up*1.37-dr*.045,o+up*1.37+dr*.045,.35,n=40)
 pole('Signal_Disc','A5F1FA',o+up*1.37-dr*.05,o+up*1.37+dr*.05,.309,n=40)
for (label,col),(v,t) in items.items():obj(label,col,v,t)
f.close()
print('Generated',Path('Park.bin').stat().st_size)
