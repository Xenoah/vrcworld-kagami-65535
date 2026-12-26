"""Check actual warp, recovery and dismount poses against shipped surfaces.

The player may move 32 cm in either direction and has 32 cm body radius.
Use the full enclosing square, even in the corners, at each of 37 arrivals.
No VRChat controller, Unity or physics runtime is simulated here.
"""
from itertools import product
import csv
import numpy as np
from access import objects,work
from sightlines import scene
from volume import intersects,UP

HALF=.64
square=HALF*np.array([[-1,-1],[-1,1],[1,1],[1,-1]],float)
corners=np.array(list(product([-1.,1.],repeat=3)))

def area(points):
    p=np.array(points)
    return abs(p[:,0]@np.roll(p[:,1],1)-p[:,1]@np.roll(p[:,0],1))*.5

def uncovered(polygons):
    """Successively subtract convex floor patches, without double counting."""
    parts=[square]
    for patch in polygons:
        remain=[]
        for part in parts:
            for a,b in zip(patch,np.roll(patch,-1,axis=0)):
                # Keep the inside fragment for the next half plane of this
                # patch. Each outside fragment is already disjoint from it.
                edge=b-a
                d=(part-a)@np.array([edge[1],-edge[0]])
                if d.min()>=0:continue
                if d.max()<=0:
                    remain.append(part)
                    break
                inside=[];outside=[]
                for i,q in enumerate(part):
                    prev=part[i-1]
                    k,w=d[i-1],d[i]
                    if k*w<0:
                        crossing=prev+k/(k-w)*(q-prev)
                        inside.append(crossing);outside.append(crossing)
                    if w>=0:inside.append(q)
                    if w<=0:outside.append(q)
                if area(outside)>1e-12:remain.append(np.array(outside))
                part=np.array(inside)
        parts=remain
        if not parts:return 0.
    return sum(map(area,parts))

def exercise():
    assert uncovered([square[[0,1,2]],square[[2,3,0]]])==0.
    # Identical overlapping squares do not compensate for a 2 mm crack.
    a=square*[.5,1]-[.321,0]
    b=square*[.5,1]+[.321,0]
    assert abs(uncovered([a,a,b])-.002*2*HALF)<1.e-10
    assert abs(uncovered([square[::-1]])-area(square))<1.e-10
    assert uncovered([a*[1.01,1]+[.002,0],b*[1.01,1]-[.002,0]])==0.

def check():
    exercise()
    with (work/'arrivals.tsv').open(encoding='utf8') as f:
        rows=list(csv.reader(f,delimiter='\t'))
    names=[r[0] for r in rows]
    assert names==['CP%02d'%i for i in range(33)]+['Dismount Pass'+s for s in ['17A','17B','19A','19B']]
    data=np.array([r[1:] for r in rows],float)
    assert np.isfinite(data).all()
    feet=data[:,:3]-.12*UP
    forward=data[:,3:]
    assert np.max(abs(np.linalg.norm(forward,axis=1)-1))<.00001 and np.all(forward[:,1]==0)
    axes=np.stack([np.cross(UP,forward),forward],axis=1)
    bases=feet[:,None]+square@axes
    volumes=np.concatenate([bases+.05*UP,bases+2.10*UP],axis=1)
    lo=volumes.min(axis=1);hi=volumes.max(axis=1)
    bounds=lo.copy();bounds[:,1]=feet[:,1]-.005
    floors=[[] for n in names]
    issues=[]
    checked=0
    for filename in ['Park.bytes','Views.bytes']:
        for label,p,t in scene(filename):
            near=np.flatnonzero(np.all((p.max(axis=0)>=bounds)&(p.min(axis=0)<=hi),axis=1))
            if not near.size:continue
            triangles=p[t]
            lower,upper=triangles.min(axis=1),triangles.max(axis=1)
            for i in near:
                selected=np.all((upper>=bounds[i])&(lower<=hi[i]),axis=1)
                if not selected.any():continue
                faces=triangles[selected]
                checked+=len(faces)
                if intersects(np.repeat(volumes[i:i+1],len(faces),axis=0),faces).any():
                    issues.append((names[i],label,'obstruction'))
                if filename!='Park.bytes':continue
                prefixes=['Deck_%02d'%j for j in (i-1,i) if 0<=j<32] if i<33 else [names[i][9:]+'_']
                if not label.startswith(tuple(prefixes)):continue
                for face in faces:
                    a,b,c=face
                    normal=np.cross(b-a,c-a)
                    if normal[1]>.999*np.linalg.norm(normal) and np.max(abs(face[:,1]-feet[i,1]))<.005:
                        floors[i].append((face-feet[i])@axes[i].T)
    for state in ['layout','active']:
        supports=[x[:] for x in floors]
        count=0
        for box in objects(work/(state+'.tsv')):
            if box.kind in ('text','trigger'):continue
            v=box.p+(corners*box.extent)@box.rotation
            near=np.flatnonzero(np.all((v.max(axis=0)>=bounds)&(v.min(axis=0)<=hi),axis=1))
            for i in near:
                count+=1
                if intersects(volumes[i:i+1],v[None],box.rotation)[0]:
                    issues.append((names[i],state,box.name))
                if i in (0,32) and box.name=='Apron':
                    assert abs(box.rotation[1,1]-1)<.00001
                    assert abs(box.p[1]+box.extent[1]-feet[i,1])<.005
                    footprint=(square/HALF*box.extent[[0,2]])@box.rotation[[0,2]]
                    supports[i].append((box.p-feet[i]+footprint)@axes[i].T)
        for name,patches in zip(names,supports):
            gap=uncovered(patches)
            if gap>1.e-9:issues.append((name,state,'unsupported',round(float(gap),8)))
        print(state,count,'nearby fixtures and supports')
    print(checked,'nearby triangles across both files. Issues:',len(issues),issues[:10])
    assert not issues
    print('PASS 33 checkpoints and four dismounts, 1.28 m square support and clearance from 0.05 to 2.10 m. Offline geometry only.')

if __name__=='__main__':check()
