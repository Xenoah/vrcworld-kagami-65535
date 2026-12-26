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

stones=field.copy()
stones[:,:,1:3]=np.fromfile(work.parent/'Unity/Assets/Kagami/Editor/Gravel.bytes','u1').reshape(512,512,2)/255.
assert np.array_equal(stones[:,:,[0,3]],field[:,:,[0,3]])
def sample(uv,field=field):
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
    chips=sample((pos[:,[0,2]]+pos[:,1:2]*[.051,-.087])*.219,stones)
    edge=np.clip(.43+.34*wear+.43*(grain[:,0]-.5)+.31*(chips[:,0]-.5)+.14*(chips[:,3]-.5),.34,.83)
    amount=(1-smooth((abs(u)-edge+.17)/.327))*(.69+.292*wear)
    drift=np.clip(.56*(grain[:,3]-.5)+.19*(grain[:,0]-.5),-.165,.165)*(1-wear)
    width=np.clip(.153+.25*wear+.12*(grain[:,0]-.5)+.105*(chips[:,3]-.5),.14,.46)
    trace=1-smooth((abs(u-drift)-width+.098)/.19)
    track=amount*(1-.49*(1-wear)*(1-trace))
    h=pos[:,1]+5649+(sample(p*.039)[:,0]-.5)*176+(grain[:,1]-.5)*59
    exposure=(1-.37*trace)*(1-.64*smooth((h-4070)/880))
    tone=.976+.32*(chips[:,0]-.5)+.16*(chips[:,3]-.5)-.09*trace+exposure*(2.07*(chips[:,1]-.48)+.39*(chips[:,2]-.278))
    return amount,track,np.maximum(.14,tone),trace

wild={9,10,11,13,14,15,16,17,18,19,21,22,25,26,27,28,29,30}
surface={};finish={};traces=[]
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
    mixed,track,tone,trace=[q.reshape(-1,len(u)) for q in profile(
        points.reshape(-1,3),np.tile(u,len(road)),np.repeat(amount,len(u)))]
    assert np.isfinite(tone).all() and tone.min()>=.14 and tone.max()<2.65
    assert np.min(track[:,12])>.50 and np.all(track<=mixed)
    assert np.all(track[:,[0,-1]]==0)
    finish[key]=np.stack((track,tone,trace),axis=2)
    if default==.14:
        narrow=amount<.141
        traces.extend(np.sum(trace[narrow],axis=1)*w[narrow]/12.)
    assert np.all(mixed[:,[0,-1]]==0) and np.min(mixed[:,10:15])>.72
    surface[key]=mixed
    starts+=len(mixed)
for k in range(31):
    a,b=('Deck_%02d'%i for i in (k,k+1))
    assert np.array_equal(surface[a][-1],surface[b][0])
    assert np.array_equal(finish[a][-1],finish[b][0])
    assert rows[a][-1]==rows[b][0]==1
print('Centre and exposed margins on',starts,'cross-sections. UV0 has two float components per vertex.')
for label,items in [('regular',[m for k,m in surface.items() if k.startswith('Deck_') and int(k[-2:]) not in wild]),
                    ('wild',[m for k,m in surface.items() if not k.startswith('Deck_') or int(k[-2:]) in wild])]:
    cover=np.vstack(items)[:,[3,-4]].reshape(-1)
    print(label,'75 percent across, mean %.3f spread %.3f'%(cover.mean(),cover.std()))
    assert cover.std()>.09
assert starts==10735
print('PASS 268375 tread samples, 31 continuous material boundaries, 39 shared collision meshes. CPU reference only.')
from scipy.ndimage import label
spans=np.bincount(label(stones[:,:,2]>.43)[0].ravel())[1:]
assert (spans>6).sum()>=650 and (spans>45).sum()>=210
tile=stones[:,:,1:3]
for axis in [0,1]:
    jump=np.abs(tile.take(0,axis)-tile.take(-1,axis)).mean(axis=0)
    assert np.all(jump<1.5*np.abs(np.diff(tile,axis=axis)).mean(axis=(0,1)))
reference=tile.mean(axis=(0,1))
prior=np.ones(2)
for mip in range(10):
    assert np.allclose(tile.mean(axis=(0,1)),reference)
    std=tile.std(axis=(0,1))
    assert (std<=prior).all()
    prior=std
    if mip<9:tile=tile.reshape(len(tile)//2,2,len(tile)//2,2,2).mean((1,3))
assert max(prior)<1.e-10
assert len(traces)>4600 and .56<np.median(traces)<1.2
print('Wild core width in metres, 10/50/90 percentiles',np.round(np.percentile(traces,[10,50,90]),3))
print('PASS gravel clusters and 10 mips. Reference box downsampling only. No GPU sampler test.')

# Compact boot impressions remain within the walkable mesh, with variation
# from the actual Strata and Gravel maps. Sample interpolated cross-sections.
steps=defaultdict(list)
with (work/'snowsteps.tsv').open() as stream:
    for key,index,left,right,phase in csv.reader(stream,delimiter='\t'):
        assert int(index)==len(steps[key])
        steps[key].append([float(left),float(right),float(phase)])
assert set(steps)=={'Deck_27','Deck_28'}
faces={k:f for k,v,f in scene('Park.bytes') if k in steps}
heavy=faint=0
for name,samples in steps.items():
    cp=int(name[-2:])
    a,b,f=np.asarray(samples).T
    j=np.arange(301)
    offset=.208*np.sin(j*.124+cp)+.102*np.sin(j*.316)
    assert np.max(abs(.5*(a+b)+offset))<1.e-5
    assert np.max(abs(f-(j*3.96+.46*np.sin(j*.33)+.28*np.sin(j*.074+cp))))<.0001
    assert min(np.diff(f))>3.7 and max(np.diff(f))<4.2
    points=walk[name].reshape(-1,2,3)
    ids=np.arange(53,1135)
    stride=ids+.5
    step=np.interp(stride,f,j)
    x=(ids%2*2-1)*.105
    lo=np.interp(step,j,a);hi=np.interp(step,j,b)
    i=step.astype(int);t=step-i
    assert (faces[name][:300]==np.arange(0,600,2)[:,None]+[0,2,1]).all()
    assert (np.sort(faces[name][300:],axis=1)==np.arange(0,600,2)[:,None]+[1,2,3]).all()
    # Interpolate on the same two triangles as the walk collider. Their
    # diagonal is the right vertex of row i to the left vertex of row i+1.
    mid=b[i]*(1-t)+a[i+1]*t
    near=x<=mid
    u=np.where(near,(x-lo)/(b[i]-a[i]),1-(hi-x)/(b[i+1]-a[i+1]))
    assert .33<u.min()<u.max()<.67
    assert (near==(u+t<=1.)).all()
    w=np.stack((np.maximum(0,1-t-u),np.minimum(u,1-t),np.minimum(t,1-u),np.maximum(0,t+u-1)),axis=1)
    assert np.min(w)>=0 and np.max(abs(w.sum(axis=1)-1))<1.e-10
    corners=points.reshape(-1,3)[i[:,None]*2+np.arange(4)]
    pos=(corners*w[:,:,None]).sum(axis=1)
    xx=(np.stack((a[i],b[i],a[i+1],b[i+1]),axis=1)*w).sum(axis=1)
    assert np.max(abs(xx-x))<1.e-6
    assert np.min(np.minimum(x-lo,hi-x))>1.3
    p=(pos[:,[0,2]]+pos[:,1:2]*[.191,-.294])*.073
    grain=sample((p@np.array([[.72,.69],[-.69,.72]]))*.226)
    chips=sample((pos[:,[0,2]]+pos[:,1:2]*[.051,-.087])*.219,stones)
    show=smooth((grain[:,3]+.22*(chips[:,0]-.5)-.31)/.23)
    show*=smooth((stride-53)/47)*(1-smooth((stride-1086)/49))
    spacing=np.diff(step)*2.5
    print(name, len(ids),round(spacing.min(),3),round(spacing.max(),3),sum(show>.75),sum(show<.1))
    assert spacing.min()>.60 and spacing.max()<.67
    assert sum(show>.75)>440 and sum(show<.1)>195
    heavy+=int(sum(show>.75));faint+=int(sum(show<.1))
    # No tracks through the landings. The view fade is complete by 19 m.
    assert smooth((f[:13]-53)/47).max()==0 and smooth((f[288:]-1086)/49).min()==1
    assert np.min(1.-smooth((np.linspace(0,9,42)-9)/10))==1
    assert np.max(1.-smooth((np.linspace(19,100,42)-9)/10))==0
print('PASS 2164 alternating snow step centres,',heavy,'strong,',faint,'nearly filled, more than 1.30 m to each side. CPU reference only.')
# The original orange and white markers are tested separately by waymarks.py.
# Count remaining thin lines over the measured stations in the two snow sectors.
guide={k:v for k,v,f in scene("Park.bytes") if k.startswith(("Guides27_","Guides28_"))}
for cp in (27,28):
    group="Guides%d_"%cp
    assert len(guide[group+"FF691D"])==len(guide[group+"F2F6F8"])==30*8
    edges=guide[group+"4B687F"].reshape(-1,4,3)
    assert len(edges)==42
    road=walk["Deck_%d"%cp].reshape(-1,2,3)
    centre=road.mean(axis=1)
    ids=np.array([*range(11),*range(290,300)]).repeat(2)
    for i,points in zip(ids,edges):
        assert np.max(abs(points[:,1]-road[i:i+2,:,1].reshape(-1)-.014))<.001
        assert min(np.linalg.norm(points[0]-road[i],axis=1))<.1
print("PASS 60 original orange marker heads, 42 pairs of short edge strips and two open snow traverses.")
# The sole narrows at the arch between the forefoot and the shorter heel.
def imprint(x,y,side):
    dx=np.abs(x-side*(.105+.039*y))
    r=np.sqrt(np.minimum((dx*13)**2+((y-.078)*6.65)**2,(dx*16)**2+((y+.132)*10.1)**2))
    return (1-smooth((r-.72)/.37))*(.122+.195*smooth((np.abs(y+.048)-.009)/.042))
xx=np.arange(-.3,.301,.001)
for side in [1,-1]:
    width=[]
    for y in [-.5,-.132,-.048,.078,.5]:
        weight=imprint(xx,y,side)
        assert np.max(np.abs(weight-imprint(-xx,y,-side)))<1.e-9
        width.append(int((weight>.06).sum()))
    assert width[0]==width[4]==0 and 0<width[2]<width[1]<width[3]
    assert width[3]<167 and width[1]>104
print('PASS mirrored footprints at 1 mm spacing, heel, arch and forefoot widths',width[1:4])
