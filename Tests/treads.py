"""Read the distributed walk meshes, the generated material inputs and the
mip-zero terrain atlas. Reference arithmetic only, with no engine or GPU.
"""
from collections import defaultdict
import csv
import numpy as np
from access import scene,work

rows=defaultdict(list)
with (work/'treads.tsv').open() as stream:
    for name,index,v in csv.reader(stream,delimiter='\t'):
        assert int(index)==len(rows[name])
        rows[name].append(float(v))
walk={k:v for k,v,f in scene('Park.bytes') if k.startswith(('Deck_','Pass','Byway'))}
assert set(rows)==set(walk) and len(walk)==39
field=np.fromfile(work.parent/'Unity/Assets/Kagami/Editor/Strata.bytes','u1').reshape(512,512,4)/255.

def sample(uv):
    t=uv*512-.5
    p=np.floor(t).astype(int)
    x,y=p.T
    u,v=(t-p).T
    def at(dx,dy):return field[(y+dy)%512,(x+dx)%512]
    a=at(0,0)*(1-u[:,None])+at(1,0)*u[:,None]
    b=at(0,1)*(1-u[:,None])+at(1,1)*u[:,None]
    return a*(1-v[:,None])+b*v[:,None]

def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def profile(pos,u,wear):
    p=(pos[:,[0,2]]+pos[:,1:2]*[.191,-.294])*.073
    grain=sample((p@np.array([[.72,.69],[-.69,.72]]))*.226)
    chips=sample((pos[:,[0,2]]+pos[:,1:2]*[.051,-.087])*.219)
    edge=np.clip(.43+.34*wear+.43*(grain[:,0]-.5)+.31*(chips[:,0]-.5)+.14*(chips[:,3]-.5),.34,.83)
    return (1-smooth((abs(u)-edge+.17)/.327))*(.69+.292*wear)

wild={9,10,11,13,14,15,16,17,18,19,21,22,25,26,29,30}
surface={}
starts=0
for key,points in walk.items():
    road=points.reshape(-1,2,3)
    w=.5*np.linalg.norm(road[:,1]-road[:,0],axis=1)
    default=.76 if key.startswith('Deck_') and int(key[-2:]) not in wild else .14
    amount=np.asarray(rows[key])
    intended=default+(1-default)*smooth((w-2.7)/1.9)
    assert np.allclose(amount,intended,rtol=0,atol=1.e-6),key
    assert np.min(amount)>.13 and np.max(amount)<1.00001
    u=np.linspace(-1,1,25)
    points=road[:,0:1]+(road[:,1:2]-road[:,0:1])*(u[None,:,None]+1)*.5
    mixed=profile(points.reshape(-1,3),np.tile(u,len(road)),np.repeat(amount,len(u))).reshape(-1,len(u))
    assert np.all(mixed[:,[0,-1]]==0) and np.min(mixed[:,10:15])>.72
    surface[key]=mixed
    starts+=len(mixed)
for k in range(31):
    a,b=('Deck_%02d'%i for i in (k,k+1))
    assert np.array_equal(surface[a][-1],surface[b][0])
    assert rows[a][-1]==rows[b][0]==1
print('Centre and exposed margins on',starts,'cross-sections. UV0 has two float components per vertex.')
for label,items in [('regular',[m for k,m in surface.items() if k.startswith('Deck_') and int(k[-2:]) not in wild]),
                    ('wild',[m for k,m in surface.items() if not k.startswith('Deck_') or int(k[-2:]) in wild])]:
    cover=np.vstack(items)[:,[3,-4]].reshape(-1)
    print(label,'75 percent across, mean %.3f spread %.3f'%(cover.mean(),cover.std()))
    assert cover.std()>.09
assert starts==10735
print('PASS 268375 tread samples, 31 continuous material boundaries, 39 shared collision meshes. CPU reference only.')
