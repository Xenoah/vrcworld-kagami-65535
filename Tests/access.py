"""Check standing and seated interaction from actual exported layout poses.
Requires the offline C# layout exercise. Does not substitute for PhysX or VR.
"""
from volume import corridor,intersects
from itertools import product
from sightlines import scene,stations,hit
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.spatial import cKDTree
import csv

work=Path(__file__).resolve().parents[1]/'work'
def objects(path):
    for row in csv.reader(path.open(encoding='utf8'),delimiter='\t'):
        yield SimpleNamespace(kind=row[0],name=row[1],p=np.array(row[2:5],float),
            rotation=np.array(row[5:14],float).reshape(3,3),extent=np.array(row[14:17],float)/2,material=row[17])
def station(box):
    return int(np.linalg.norm(stations[:,1:4]-box.p,axis=1).argmin())
def effort(box,positions,radius=.32):
    # Conservative upright capsule envelope for a standing visitor.
    # The full horizontal disc is tested throughout the entire height.
    q=positions-box.p
    R=box.rotation.copy()
    if abs(R[1,1]-1)<1e-4:
        d=np.abs(q@R.T)-box.extent
        footprint=d[:,[0,2]];height=box.extent[1]
    else:
        ext=box.extent@np.abs(R)
        footprint=(np.abs(q)-ext)[:,[0,2]];height=ext[1]
    overlap=(q[:,1]+1.92>=-height)&(q[:,1]+.05<=height)
    return np.where(overlap,np.linalg.norm(np.maximum(footprint,0),axis=1)-radius,1.e6)

def path():
    raw=np.loadtxt(work.parent/'Generator/Route.csv',delimiter=',',skiprows=1)
    s=np.arange(0,len(raw)-1,.04)
    index=s.astype(int)
    t=(s-index)[:,None]
    p=(1-t)*raw[index]+t*raw[index+1]
    lines=[]
    for side in [-.95,0,.95]:
        lines.append(p[:,1:4]+side*np.column_stack((p[:,6],np.zeros(len(s)),-p[:,5])))
    return np.vstack(lines)

def visibility(start,goal,meshes):
    lo=np.minimum(start,goal);hi=np.maximum(start,goal)
    for name,v,f,lower,upper in meshes:
        if (lower>hi).any() or (upper<lo).any():continue
        x=hit(start,goal,v,f)
        if x is not None:yield name,x

def obstacles(boxes):
    return [b for b in boxes if b.kind not in ['text','trigger'] and b.name not in ['Apron','Spur A','Spur B','Spur C']]

def check(combined=None):
    points=path();tree=cKDTree(points)
    meshes=[(n,v,f,v.min(axis=0),v.max(axis=0)) for n,v,f in scene('Park.bytes')]
    cells=corridor()
    mid=cells.mean(axis=1)
    radius=np.linalg.norm(cells-mid[:,None],axis=2).max()
    strip=cKDTree(mid)
    signs=np.array(list(product([-1,1],repeat=3)))
    reports=[]
    for state in (['combined'] if combined is not None else ['layout','active']):
        boxes=combined if combined is not None else list(objects(work/(state+'.tsv')))
        controls=[b for b in boxes if b.kind=='button']
        assert len(controls)==75
        assert sum(b.name.startswith('Cross Pass') for b in controls)==4
        assert sum(b.name.startswith('Steps Pass') for b in controls)==2
        minimum=1.e6
        fixtures=obstacles(boxes)
        for b in fixtures:
            verts=b.p+(signs*b.extent)@b.rotation
            ids=strip.query_ball_point(b.p,np.linalg.norm(verts-b.p,axis=1).max()+radius+.0001)
            if ids and intersects(cells[ids],verts[None],b.rotation).any():
                reports.append((state,'continuous strip',station(b),b.name))
            subset=tree.query_ball_point(b.p,np.linalg.norm(b.extent)+2.25)
            if not subset:continue
            dist=effort(b,points[subset])
            minimum=min(minimum,dist.min())
            if dist.min()<.03:
                reports.append((state,'trail',b.name,round(float(dist.min()),3),station(b)))
        print(state,len(fixtures),'oriented boxes against the continuous 2.54 m strip')
        print(state,len(points),'samples, minimum spare distance around a 0.32 m horizontal disc: %.3f m'%minimum)
        for button in controls:
            cp=station(button)
            facing=-button.rotation[2]
            stand=button.p+facing*1.26
            stand[1]=stations[cp,2]
            crossing=button.name.startswith(('Cross Pass','Steps Pass'))
            if crossing:stand[1]=button.p[1]-1.11
            normal=button.rotation[0]
            if cp==32 and button.name=='Summit | transmit':
                # Walk up from the north side of the mirror.
                stand=button.p-facing*1.26
                stand[1]=stations[cp,2]
                facing=-facing
            for obstacle in obstacles(boxes):
                if effort(obstacle,stand[None])[0]<0:reports.append((state,'approach',cp,button.name,obstacle.name))
            for dx,dz in [(0,0),(.32,0),(-.32,0),(0,-.32),(0,.32)]:
                foot=stand+normal*dx+facing*dz
                # Test the actual platform and deck footprints. CP32 now
                # has controls both on its north apron and on the south spur.
                support=any(abs(b.p[1]+b.extent[1]-foot[1])<.01 and
                            (np.abs((foot-b.p)@b.rotation.T)[[0,2]]<b.extent[[0,2]]).all()
                            for b in boxes if b.name in ['Spur C','Apron'])
                if not support:
                    support=any(name.startswith(button.name[6:]+'_' if crossing else 'Deck_') and abs(d-.18)<.01
                              for name,d in visibility(foot+[0,.18,0],foot-[0,.18,0],meshes))
                if not support:reports.append((state,'support',cp,button.name))
            for h in [1.10,1.65]:
                eye=stand+[0,h,0]
                target=button.p+facing*button.extent[2]
                if np.linalg.norm(target-eye)>1.9:reports.append((state,'reach',cp,button.name,h))
                for name,dist in visibility(eye,target,meshes):
                    if button.name=='Summit | transmit' and name.startswith('Lookout_') and dist>.79:continue
                    reports.append((state,'blocked eye',cp,button.name,h,name,round(float(dist),3)))
                for off in [-.32,0,.32]:
                    x=stand+off*normal
                    for name,dist in visibility(x+[0,.06,0],x+[0,1.95,0],meshes):
                        reports.append((state,'stand',cp,button.name,name,round(float(dist),3)))
                for other in obstacles(boxes):
                    if other is button:continue
                    pos=(eye-other.p)@other.rotation.T
                    d=(target-eye)@other.rotation.T
                    inv=np.where(np.abs(d)>1.e-8,d,1.e-8)
                    a=(-other.extent-pos)/inv;b=(other.extent-pos)/inv
                    line_min=max(0,np.minimum(a,b).max());line_max=min(1,np.maximum(a,b).min())
                    if line_min<line_max:reports.append((state,'box in view',cp,button.name,h,other.name))
        print(state,len(controls),'interactions on landings',sorted(set(station(b) for b in controls)))
    unique=sorted(set(reports),key=str)
    print('Issues',len(unique),unique[:40],flush=True)
    assert not unique
    print('PASS 75 controls at 2 eye heights. No player or Unity physics run.')
if __name__=='__main__':check()
