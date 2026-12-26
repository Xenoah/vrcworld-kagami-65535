from pathlib import Path
import os,struct,numpy as np,csv,zipfile,math,json
os.chdir(Path(__file__).resolve().parent)
csvdata=np.loadtxt('Route.csv',delimiter=',',skiprows=1)
stations=np.loadtxt('Stations.csv',delimiter=',',skiprows=1)
assert np.array_equal(csvdata[::300],stations)
assert np.max(np.abs(csvdata[:,2]+5649-csvdata[:,4]))<1e-5
def geometry():
 with open('Park.bin','rb') as f:
  assert f.read(4)==b'KAG1'
  while h:=f.read(54):
   name,col,n,k=struct.unpack('<40s6sii',h)
   name=name.decode().rstrip('\0')
   v=np.frombuffer(f.read(n*12),'<f4').reshape((-1,3))
   t=np.frombuffer(f.read(k*12),'<i4').reshape((-1,3))
   assert len(t)==k and np.isfinite(v).all() and 0<=t.min()<=t.max()<n
   yield name,(v,t)
G=dict(geometry())
last=None;angles=[];E=[];pieces=[]
for i in range(32):
 v,t=G['Deck_%02d'%i]
 if last is not None:assert np.array_equal(last,v[:2])
 last=v[-2:]
 assert len(t)==600
 a,b,c=v.astype(float)[t].transpose(1,0,2)
 normal=np.cross(b-a,c-a)
 assert (normal[:,1]>0).all()
 angles.extend(np.degrees(np.arctan2(np.hypot(normal[:,0],normal[:,2]),normal[:,1])))
 ctr=v.astype(float).reshape((-1,2,3)).mean(axis=1)
 E.append(np.max(np.linalg.norm(ctr-csvdata[300*i:300*i+301,1:4],axis=1)))
 pieces.append(np.linalg.norm(np.diff(ctr,axis=0),axis=1).sum())
assert max(E)<.001
assert abs(sum(pieces)-24000)<.005
assert max(angles)<=22.4
assert np.array_equal(stations[[0,-1],4],[2449.,6553.5])
assert abs(np.diff(csvdata[:,2]).sum()-4104.5)<1e-5
assert all(abs(x-750)<.002 for x in pieces)
print('OK',len(G),'objects', max(angles),'degrees',sum(pieces),'metres',max(E),'max centre error m')
Path('Check.txt').write_text('KAGAMI 65535  /  Route 3  /  2449 to 6553.5 m  /  geometry check\nFloat32 Unity input compared with CSV\n\n'+
 'Total meshes   %d\nTrail meshes   32\nTrail triangles   19200\nStation anchors   33\nJoint pairs (bit-identical ends)   31/31\nLength   %.6f m\nMaximum triangle inclination   %.5f deg\nMaximum centre deviation from CSV   %.6f m\n'%(len(G),sum(pieces),max(angles),max(E))+
 '\n'.join('CP%02d - CP%02d    %.6f m'%(i,i+1,x)for i,x in enumerate(pieces))+
 '\n\nGeometry only. No player physics, Udon VM, networking, or performance claims.\n',encoding='utf8')
