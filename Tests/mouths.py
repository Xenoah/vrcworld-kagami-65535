"""Check the path selector and physical signs from both ends of five loops.
Use Blender in background after Tests/import_entry.py. Ray tests omit
transparency and use the exported near mesh before material evaluation.
"""
from pathlib import Path
import sys,csv,math,hashlib
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sightlines import scene

# Generator CSV is east, up, north, like the Worlds import.
def unit(v):return v/np.linalg.norm(v)
def centre(line,j):return line[2*j:2*j+2].mean(axis=0)
up=np.array([0.,1.,0.])
index={}
verts=[]
faces=[]
bounds=[]
names=[]
n=t=0
prior='--prior' in sys.argv
src=Path(sys.argv[sys.argv.index('--prior')+1]).resolve() if prior else 'Park.bytes'
if prior:assert hashlib.sha256(src.read_bytes()).hexdigest()=='2cc42569abf25f5d7caf93a6fe17a93319182ced33a4c1169277e90189b5e22c'
for key,p,f in scene(src):
    if key.startswith(('Deck_','Byway','Pass','Guides')):index[key if key.startswith(('Deck_','Guides')) else key.split('_')[0]]=p
    verts.append(p)
    faces.append(f+n)
    n+=len(p)
    t+=len(f)
    bounds.append(t)
    names.append(key)
world=BVHTree.FromPolygons(np.concatenate(verts),np.concatenate(faces),all_triangles=True)
def number(i):return names[np.searchsorted(bounds,i,side='right')]
route=np.loadtxt('Generator/Route.csv',delimiter=',',skiprows=1)
samples=hints=blocked=outside=0
projected=[]
cell_min=100
totals=[]
for letter,cp in zip('ABCDE',[11,14,25,17,19]):
    main=index['Deck_%02d'%cp]
    side=letter in 'DE'
    for direction in (1,-1):
        rising=direction==1
        title=letter+('up' if rising else 'down')
        file=Path('work/fork'+title+'.tsv')
        rows=list(csv.reader(file.read_text().splitlines(),delimiter='\t'))
        start=40 if rising else 260
        trail=index['Pass%d%s'%(cp,'A' if rising else 'B')] if side else index['Byway%d'%cp]
        # The marker stands on the outer edge of the 5th or 6th cross-section.
        j=5 if side else (4 if rising or prior else 6)
        a,b=trail.reshape(-1,2,3)[j if rising else -1-j]
        outer=unit(b-a)
        mid=b-outer*(.182 if side else .135 if prior else .127)+up*(1.77 if side else 1.606)
        halfwidth,halfheight=(.385,.56) if side else (.655,.388)
        if not side:
            points=index['Guides%d_193643'%cp]
            post=b-outer*.218
            foot=points[(np.linalg.norm(points-post,axis=1)<.09)&(np.abs(points[:,1]-post[1])<.002)]
            connection=points[(np.linalg.norm(points-post-up,axis=1)<.09)&(np.abs(points[:,1]-post[1]-1.)<.002)]
            if prior and not rising:assert len(foot)==0
            else:
                assert len(foot)==4 and np.linalg.norm(foot.mean(0)-post)<.001
                assert len(connection)==4 and np.linalg.norm(connection.mean(0)-post-up)<.01
            corners=points[(np.linalg.norm(points-mid,axis=1)<.79)&(np.abs(np.abs(points[:,1]-mid[1])-.388)<.002)]
            assert len(corners)==8 and np.linalg.norm(corners.mean(0)-mid)<.002
        # Assert both marker geometry and label direction against real
        # coordinates. The text code only uses 10 m course samples.
        root=centre(main,start)
        across=unit(main[2*start+1]-main[2*start])*direction
        right=np.dot(mid-root,across)>0
        word=' RIGHT' if right else ' LEFT'
        cue=('FACING UP' if rising else 'FACING DOWN')+'  /  '+{'D':'D ICE','E':'E LADDER'}.get(letter,letter)+word+'  /  ~10 m'
        assert rows[-1][18]==cue and rows[-2][1]=='Fork strip',(title,cue,rows[-1])
        assert np.linalg.norm(np.array(rows[0][2:5],float)-.82*np.array(rows[0][11:14],float)-up*1.618-centre(main,start-4*direction))<.002
        hints+=1
        seen=0
        for delta in (-8,-4,-2,0,1):
            mark=start+direction*delta
            p=centre(main,mark)
            assert np.linalg.norm(p-route[cp*300+mark,1:4])<.002
            rightvec=direction*unit(main[2*mark+1]-main[2*mark])
            along=np.cross(rightvec,up)
            for eye in (1.1,1.60,1.80):
                for margin in (-1.2,0,1.2):
                    base=p+up*eye+margin*rightvec
                    hits=0
                    for x in (-.84,-.42,0,.42,.84):
                        for y in (-.78,0,.78):
                            target=mid+x*halfwidth*outer+y*halfheight*up
                            ray=target-base
                            span=np.linalg.norm(ray)
                            _,_,tri,metres=world.ray_cast(base,ray,span+.03)
                            if tri is not None and number(tri).startswith('Guides%d_'%cp) and abs(metres-span)<.26:
                                hits+=1
                            elif blocked<4:print('blocked',title,delta,eye,margin,x,y,number(tri) if tri!=None else None,metres,span)
                            ahead=np.dot(ray,along)
                            if abs(np.dot(ray,rightvec))>ahead*16/9*math.tan(math.radians(30)) or abs(ray[1])>ahead*math.tan(math.radians(30)):
                                outside+=1
                    seen+=hits
                    samples+=1
                    cell_min=min(cell_min,hits)
                    blocked+=15-hits
                    if delta==-4:
                        zdepth=np.dot(mid-base,along)
                        projected.append(810*halfheight/(math.tan(math.radians(30))*zdepth))
        totals.append(seen)
        print(title,'visible',seen,'of',45*15,'cues',cue)
print('Sightlines',samples*15,'blocked',blocked,'offscreen',outside,'minimum',cell_min)
print('Geometry height 10 m before the shared edge (810p)',round(min(projected),2),round(max(projected),2))
assert hints==10 and samples==450 and len(projected)==90
assert blocked==0 and cell_min==15 and min(projected)>20
if prior:
    assert outside==18
    print('M37 baseline, 18 samples out of frame and three unsupported boards.')
else:
    assert outside==0
    print('PASS 10 matched fork labels, 450 poses and 6750 first hits on junction signs. No Unity physics or glyph tests.')
