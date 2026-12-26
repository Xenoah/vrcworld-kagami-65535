"""Procedural art shared by Blender and Unity. Work in each station's X/right Y/forward Z/up frame."""
from pathlib import Path
from math import sin,cos,tau,pi,sqrt
import random,struct,collections
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
G=ROOT/'Generator'
P=np.loadtxt(G/'Route.csv',delimiter=',',skiprows=1)
OUT=ROOT/'Unity/Assets/Kagami/Editor/Park.bytes'
R=random.Random(8849)
rnd=R.uniform
v=lambda *a:np.array(a,float)
up=v(0,0,1)
right=v(1,0,0)
fwd=v(0,1,0)
def unit(a):return a/np.linalg.norm(a)
def basis(row):
    return np.array([[row[6],row[5],0],[-row[5],row[6],0],[0,0,1]])
def frame(i,name):
    global group,M,O
    row=P[i];M=basis(row);O=row[[1,3,2]];group=name

buckets=collections.defaultdict(lambda:[[],[]])
def geom(c,pts,faces):
    a,b=buckets[(group,c)]
    offset=len(a)
    a.extend(np.asarray(pts)@M.T+O)
    for face in faces:
        for j in range(1,len(face)-1):
            b.append([offset+face[0],offset+face[j],offset+face[j+1]])
def tube(c,p,q,r,s=None,n=9):
    p=np.array(p);q=np.array(q);w=unit(q-p)
    a=unit(np.cross(w,up if abs(w[2])<.9 else fwd));b=np.cross(w,a)
    u=np.arange(n)*(tau/n)
    ring=np.cos(u[:,None])*a+np.sin(u[:,None])*b
    geom(c,np.concatenate([p+ring*r,q+ring*(r if s==None else s)]),
         [(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)]+[list(reversed(range(n))),list(range(n,2*n))])
def box(c,p,d,axes=None):
    D=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*d*.5
    geom(c,(D if axes is None else D@np.array(axes))+p,
         [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def beam(c,p,q,w,h=None):
    p=np.array(p);q=np.array(q);t=unit(q-p)
    a=unit(np.cross(t,up if abs(t[2])<.99 else fwd))
    box(c,(p+q)/2,(w,h or w,np.linalg.norm(q-p)),[a,np.cross(t,a),t])
navy='193643'; iron='384853'; gold='CA873D'; rim='FFCC7B'; cedar='884932'
amber='FF691D';lamp='FFDB88'; canvas='ECD6A7'; white='F2F6F8'
planks=['9B6245','AC7953','A26B48','B27D55','955B3D']
def rock(c,p,size,k=0):
    n=5+k%4
    pts=[];faces=[]
    shift=rnd(0,6.28)
    for h,r in [(-.85,.73),(0,1),(.72,.66),(.98,.28)]:
        for j in range(n):
            a=tau*j/n+shift+.15*h
            f=r*rnd(.8,1.2)
            pts.append(np.array(p)+np.array(size)*[f*cos(a)+.12*h,f*sin(a),h+rnd(-.16,.16)])
    for i in range(3*n):
        j=i+1 if i%n<n-1 else i+1-n
        faces.append([i,j,j+n,i+n])
    geom(c,pts,faces+[list(range(3*n,4*n)),list(reversed(range(n)))])
def pine(x,y,z,h,k=0,near=False):
    p=v(x,y,z)
    tube('553D32',p,p+up*h*.92,h*.022,h*.004,6)
    colors=[('123737','1F5141'),('1B4241','336047'),('284840','426A51'),('754225','D68A32')][k%4]
    lines=9 if near else 4
    for j in range(lines):
        t=j/lines
        w=h*(.18-.133*t)*rnd(.86,1.15)
        bottom=p+up*h*(.12+t*.83)
        if near:
            n=18
            pts=[]
            for i in range(n):
                a=tau*i/n+j*1.5;r=w*rnd(.9,1.18)*(1 if i%2 else .53)
                pts.append(bottom+v(cos(a)*r,sin(a)*r,w*rnd(-.35,0)+(.35*w if not i%2 else 0)))
            geom(colors[j%2],pts+[bottom+up*h*(.23-.115*t)],[(i,(i+1)%n,n) for i in range(n)]+[list(reversed(range(n)))])
        else:tube(colors[j%2],bottom,bottom+up*h*(.36-t*.14),w,.01,6)
def banner(p,h=3.5,d=1):
    p=np.array(p);tip=p+up*h
    tube(navy,p,tip,.052,.03)
    tube(gold,tip,tip+up*.1,.056,.013)
    tube(gold,tip-up*.09,tip-up*.09+right*d*.82,.027)
    for j in range(10):
        pts=[]
        for t in (j/10,(j+1)/10):
            for s in range(3):
                pts.append(tip+v(d*(.07+.33*s+.13*t),.11*sin(t*8+s*.7)*t,-.11-1.75*t+(.3*t**5 if s==1 else 0)))
        for f in [(0,3,4,1),(1,4,5,2)]:geom(canvas if j==2 else amber,pts,[f,f[::-1]])
def rail(x,y0,y1,count):
    for y in np.linspace(y0,y1,count+1):
        box(cedar,(x,y,.55),(.15,.15,1.15))
        box(navy,(x,y,1.1),(.18,.18,.12))
        box(gold,(x,y,1.18),(.2,.2,.05))
    for z in [.33,.72,1.1]:tube(iron,(x,y0,z),(x,y1,z),.019 if z<1 else .035)
def mirror(offset,theta):
    o=np.array(offset)
    for j in range(3):
        a=j*tau/3+.4;e=v(cos(a),sin(a),0)
        q=o+e*.63
        tube(navy,q,o+up*1.05+e*.085,.033,.048,12)
        tube(gold,q+up*.03,q+up*.13-e*.058,.044)
        tube(gold,q+.57*up-e*.293,o+up*.41,.016)
    for h,r,col in [(.86,.112,gold),(.94,.145,navy),(1.02,.113,gold),(1.1,.076,iron)]:
        tube(col,o+up*h,o+up*(h+.08),r,n=20)
    center=o+up*1.58
    normal=v(0,cos(theta),sin(theta));top=np.cross(right,normal)
    for k in (-1,1):
        q=center+k*right*.496
        tube(gold,o+up*1.13,q-up*.23,.033)
        tube(gold,q-up*.23,q,.033)
        tube(navy,q-right*.09,q+right*.09,.059,n=24)
        tube(rim,q,q+k*right*.117,.038,n=14)
    tube(gold,center-.05*normal,center+.05*normal,.45,n=64)
    for k in (-1,1):
        for r,d,col in [(.437,.063,rim),(.417,.068,navy),(.401,.075,gold),(.388,.077,'A5F1FA')]:
            tube(col,center+normal*(k*.047),center+normal*(k*d),r,n=64)
        for i in range(16):
            a=tau*i/16
            q=center+(right*cos(a)+top*sin(a))*.425
            tube(gold,q,q+k*normal*.072,.011,n=6)
    tube(gold,o+up*1.15,o+up*1.15+right*.39,.024)
    tube(cedar,o+up*1.15+right*.29,o+up*1.15+right*.47,.045)
def lodge(x,y):
    p=v(x,y,0)
    for i in range(17):
        for s in [-1,1]:
            box(planks[i%5],p+v(3*s,0,.098+i*.193),(.19,5,.187))
            box(planks[(i+2)%5],p+v(0,2.5*s,.098+i*.193),(6.28,.2,.187))
    for s in [-1,1]:
        for a in [-1,1]:box(cedar,p+v(s*3,a*2.5,1.8),(.23,.26,3.6))
        geom(cedar,[p+v(-3,s*2.5,3.2),p+v(3,s*2.5,3.2),p+v(0,s*2.5,5)],[(0,1,2),(2,1,0)])
        for yy in np.linspace(-3.25,3.25,27):
            beam(navy if int(yy*6)%5 else iron,p+v(0,yy,5.15),p+v(3.72*s,yy,2.99),.249,.16)
        beam(gold,p+v(0,-3.42,5.15),p+v(3.72*s,-3.42,2.99),.15)
        for j in [-1,1]:
            middle=p+v(1.81*j,s*2.62,1.66)
            box(navy,middle,(1.55,.17,1.46))
            for a in [-1,1]:
                for b in [-1,1]:box(lamp,middle+v(a*.333,s*.103,b*.308),(.6,.044,.55))
            box(cedar,middle-up*.73,(1.84,.43,.14))
        for j in [-1,1]:
            middle=p+v(s*3.13,j*1.23,1.66)
            box(navy,middle,(.17,1.45,1.46))
            for a in [-1,1]:
                for b in [-1,1]:box(lamp,middle+v(s*.103,a*.312,b*.314),(.044,.56,.55))
    box(navy,p+v(0,-2.65,1.21),(1.52,.19,2.42))
    box(cedar,p+v(0,-2.76,1.16),(1.2,.05,2.21))
    box(lamp,p+v(0,-2.8,1.72),(.78,.07,.8))
    box(iron,p+v(-1.5,.88,4.33),(.65,.7,2.7))
    box(navy,p+v(-1.5,.88,5.75),(.85,.95,.22))
def tent(x,y):
    p=v(x,y,.03)
    for d in [-1,1]:
        geom(amber,[p+v(d*1.7,j*1.91,0) for j in (-1,1)]+[p+v(0,j*1.73,1.94)for j in (-1,1)],[(0,1,3,2),(2,3,1,0)])
        geom(canvas,[p+v(-1.7,d*1.91,0),p+v(1.7,d*1.91,0),p+v(0,d*1.73,1.94)],[(0,1,2),(2,1,0)])
        for s in [-1,1]:
            tube(navy,p+v(s*1.7,1.92*d,0),p+v(0,1.74*d,1.94),.044)
            tube(canvas,p+v(s*2.44,2.48*d,0),p+v(s*.69,1.85*d,1.17),.012)
    geom(navy,[p+v(-.95,-1.94,0),p+v(.95,-1.94,0),p+v(0,-1.77,1.58)],[(0,1,2)])
def camp():
    frame(0,'BC')
    box('9B6245',(0,-4,-.111),(28,8.02,.22))
    lodge(-8.5,8.5)
    tent(8.1,7.8);tent(10.2,2.1)
    banner((-4.4,3,0),3.8,-1);banner((4.15,10,0))
    mirror((2.8,9.75,0),.55)
    for s in [-1,1]:rail(s*13.4,-6,10,8)
    for i in range(-32,76):
        y=.24*i
        box(R.choice(planks),(-.005*y*y,y,-.04),(27.65 if y<14 else 25,.232,.097))
    for i in range(120):
        s=R.choice([-1,1]);x=s*rnd(29,350);y=rnd(15,270)
        if s<0:y+=67
        a=rnd(6,22)
        rock(R.choice(['364C44','45584B','4D6150']),(x,y,-a*.74-2),(a*.8,a,a),i)
        for j in range(4):pine(x+rnd(-.21,.21)*a,y+rnd(-.22,.22)*a,a*.09-3,rnd(5,18),R.choice([0,0,1,2,3]))
    for s in [-1,1]:
        for i in range(16):
            x=s*rnd(18,34);y=rnd(-5,17)
            rock('3F5148',(x,y,-3),(5,7,3.42),i)
            pine(x,y,-1.4,rnd(5,14),R.choice([0,1,2,3]),True)
    for x in [-4,4]:
        for y in [-4,6,12]:
            p=v(x,y,0)
            tube(navy,p,p+up*.78,.09);tube(gold,p+up*.78,p+up*.84,.14)
            tube(lamp,p+up*.84,p+up*1.08,.103);tube(navy,p+up*1.08,p+up*1.2,.157,.037)
def summit():
    frame(9600,'Peak')
    mirror((10.4,-8,0),-.56);banner((11.9,-7.3,0),3.1)
    box('E4EFF6',(0,4,-.111),(28,8.02,.22))
    for s in [-1,1]:
        for i in range(42):
            x=s*rnd(13,34);y=rnd(-28,11)
            a=rnd(2,6);rock(R.choice(['DCEEF6','EBF6FF','9FB3C9']),(x,y,-a*.7),(a*.86,a,a),i)
    for h,w,c in [(0,1.46,iron),(.22,1.22,'B8CACE'),(.44,.91,navy)]:
        box(c,(-4,2,h+.11),(w,w,.22))
    box(navy,(-4,2,1.62),(.47,.47,2))
    for h in [.83,2.1,2.6]:box(gold,(-4,2,h),(.52,.52,.06))
    for i in range(64):
        a=tau*i/64;d=v(cos(a),sin(a),0)
        tube(gold,d*2+up*.02,d*(1.56 if i%8==0 else 1.87)+up*.02,.015)

def falls():
    frame(1200,'Falls')
    for i in range(-63,64):
        y=.24*i
        box(R.choice(planks),(0,y,-.04),(13.5,.232,.097))
    rail(-5.9,-14,14,14);rail(5.9,-14,-2,6);rail(5.9,2,14,6)
    banner((-5.7,2,0),3.8);banner((-5.7,11,0),3.8)
    for y in (-7,0,7):
        box(navy,(-5.87,y,1.55),(.15,.15,3.1))
        tube(iron,(-5.87,y,3),(-5.28,y,3),.054)
        tube(navy,(-5.28,y,2.58),(-5.28,y,2.88),.14)
        tube(gold,(-5.28,y,2.88),(-5.28,y,3),.24,.047)
    for i in range(125):
        y=rnd(-44,45);z=rnd(-12,39)
        rock(R.choice(['354841','505C52','364143','2A4840']),(rnd(-22,-15),y,z),(rnd(3,7),rnd(4,10),rnd(3,10)),i)
    for i in range(60):
        x=rnd(7.7,11);y=rnd(-6,10)
        tube(R.choice(['87CEDE','9CCFDE','C3EBF5','DAF5FF']),(x-.35,y,35),(x+1.2,y,-5),rnd(.06,.3),rnd(.07,.56),6)
    for i in range(30):
        rock('C3EBF5',(rnd(7,12),rnd(-4,10),-4.8),(1,1.8,1.5),i)
    for y in (-2.25,2.25):
        for dx in (-.77,.77):
            beam(cedar,(4.8+dx,y,.02),(4.8,y,1.59),.19)
    tube(navy,(4.8,-2.5,1.51),(4.8,2.5,1.51),.13,n=18)
    frame(1200,'Rotor')
    p=v(4.8,0,1.51)
    for i in range(24):
        a=i*tau/24;b=(i+1)*tau/24
        d=v(cos(a),0,sin(a));e=v(cos(b),0,sin(b))
        for side in [-.54,.54]:
            q=p+fwd*side
            beam(gold,q+d*1.36,q+e*1.36,.108)
            if i%3==0:beam(cedar,q,q+1.38*d,.127)
        box(planks[i%5],p+1.28*d,(.35,1.18,.063),[d,fwd,np.cross(d,fwd)])
    tube(gold,p-.73*fwd,p+.73*fwd,.235,n=24)
    tube(navy,p-.8*fwd,p+.8*fwd,.123,n=16)
def foothills():
    """A continuous, draped ridge below the 1:1 deck. Bounds are evaluated against the nearest trail segments."""
    from scipy.spatial import cKDTree
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    step=10
    X=np.arange(-1450,1451,step);Z=np.arange(-5650,5651,step)
    x,z=np.meshgrid(X,Z)
    dist,ix=cKDTree(P[:,[1,3]]).query(np.stack((x,z),axis=-1))
    from scipy.ndimage import gaussian_filter, maximum_filter
    rng=np.random.default_rng(149)
    def noise(scale):
        q=gaussian_filter(rng.normal(size=dist.shape),scale)
        return q/np.std(q)
    ripple=noise(2)*.078+noise(5)*.09+noise(.5)*.043
    seeds=P[ix,2]-dist*.86
    h=gaussian_filter(maximum_filter(seeds,7),2)-26
    h=np.minimum(h+np.minimum(dist,165)*ripple,P[ix,2]+dist*.6-12)
    h=np.minimum(h,3200-.32*np.abs(x))
    # Protect every deck triangle even at the hairpins.
    h=np.minimum(h,np.where(dist<28,P[ix,2]-11,1e6))
    h-=np.clip((np.abs(x)-1130)/300,0,1)*760
    h-=np.maximum(0,z-5140)*1.45
    h-=np.maximum(0,-z-5100)*.73
    h+=np.clip((dist-110)/175,0,1)*(35*noise(8)+11*noise(1)+25*noise(3))
    h=np.minimum(h,3160-abs(x)*.22)
    n=len(X)
    slope=np.hypot(*np.gradient(h,step))
    alt=h+5649+90*noise(4)
    choice=np.where(alt<3320,0,np.where(alt<4170,1,np.where(alt<4980,2,np.where(slope>1.19,3,np.where(alt<5990,4,5)))))
    for start in range(0,len(Z)-1,90):
        group='Ridge%02d'%(start//90);end=min(start+91,len(Z))
        pts=np.stack((x[start:end],z[start:end],h[start:end]),axis=-1).reshape(-1,3)
        a=np.arange(len(pts)).reshape(-1,n)[:-1,:-1].flatten()
        c=choice[start:end-1,:-1].flatten()
        for j,col in enumerate(['2D5144','53654F','606560','505D70','90ABBF','D6E6F4']):
            idx=a[c==j]
            if not len(idx):continue
            tri=np.vstack((np.stack([idx,idx+1,idx+n],axis=1),np.stack([idx+1,idx+n+1,idx+n],axis=1)))
            sel,inv=np.unique(tri,return_inverse=True)
            buckets[(group,col)]=[pts[sel],inv.reshape(-1,3)]
def alpine():
    # Near trail skirts replace the 1.35 km vertical walls in the source study.
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    for i in range(32):
        row=P[300*i:300*i+301];s=row[:,0]
        for side in [-1,1]:
            group='Skirt%02d'%i
            c=['41583F','636F45','6D7560','4E5960','97B5CC','CADCE5','DBE6ED','E4EFF6'][i//4]
            strips=[]
            for j,(w,drop) in enumerate([(0,0),(1,.24),(5,2.3),(12,7),(21,19),(32,38),(43,80)]):
                fluct=(np.sin(s*.032+side)+.47*np.sin(s*.17)+.22*np.sin(s*.713))
                r=side*(row[:,7]+w*(1+fluct*.099))
                strips.append(np.stack([row[:,1]+r*row[:,6],row[:,3]-r*row[:,5],row[:,2]-drop*(1+.24*fluct)],axis=1))
            verts=np.stack(strips,axis=1).reshape(-1,3)
            faces=[(n,n+1,n+8,n+7)[::side] for n in range(2100) if n%7!=6]
            geom(c,verts,faces)
    for i in range(22,9564,8):
        frame(i,'Flora%02d'%(i//300))
        side=R.choice([-1,1]);w=P[i,7]
        for j in range(2):
            size=rnd(.7,2.7)
            x=side*(w+size*1.7)
            c=R.choice(['435450','545B54','625D50'] if i<4400 else ['7493AE','BBD1DF','DAECF4'])
            rock(c,(x,rnd(-2,2),-.82*size),(size,size*1.8,size*1.4),i+j)
        if i<2130:
            for j in [-1,1]:
                pine(j*(w+rnd(5,11)),rnd(-3,3),-4.7,rnd(8,21)*(1-.38*i/2130),R.choice([0,1,1,2,3]))
        if 4310<i<4980:
            for j in (-1,1):
                for k in range(3):
                    rock(['42789E','64B7CF','98D6E5'][k],(j*(w+6.7),rnd(-4,4),k*3.8-2),(4.7,12.5,6),i)
    for i in range(1,32):
        frame(i*300,'Rest%02d'%i)
        banner((-3.94,1.6,0),2.8)
        for y in [-1.8,-.48]:box(iron,(-3.81,y,.23),(.5,.14,.46))
        for j in range(3):box(planks[j],(-4+j*.19,-1.14,.48),(.17,1.96,.09))
        box(cedar,(-4.12,-1.14,.81),(.1,1.96,.24))
def save():
    count=0;tri=0
    with OUT.open('wb') as f,(G/'Park.bin').open('rb') as src:
        assert src.read(4)==b'KAG1';f.write(b'KAG1')
        while h:=src.read(54):
            name,col,n,t=struct.unpack('<40s6sii',h);data=src.read(12*(n+t))
            if name.startswith((b'Signal_',b'West_',b'East_')):continue
            if name.startswith(b'Markers_'):
                name=name.rstrip(bytes(1))+b'_'+col
                h=struct.pack('<40s6sii',name,col,n,t)
            if name.startswith(b'Deck_'):
                k=int(name.split(bytes(1))[0][-2:])
                col=[b'93603B',b'906541',b'927956',b'888073',b'85939D',b'ABB9C4',b'BCCBD6',b'DDE9EE'][k//4]
                h=struct.pack('<40s6sii',name,col,n,t)
            if name.startswith(b'Lake'):
                vv=np.frombuffer(data,'<f4',count=3*n).reshape(-1,3).copy()
                vv[:,1]=-3201.45;data=vv.tobytes()+data[n*12:]
            f.write(h);f.write(data)
            count+=1;tri+=t
        for (key,c),(verts,faces) in sorted(buckets.items()):
            name=(key+'_'+c).encode();pts=np.array(verts,'<f4')[:,[0,2,1]]
            idx=np.array(faces,'<i4')[:,[0,2,1]]
            assert len(name)<40 and np.isfinite(pts).all() and 0<=idx.min()<=idx.max()<len(pts)
            f.write(struct.pack('<40s6sii',name,c.encode(),len(pts),len(idx)))
            f.write(pts.tobytes());f.write(idx.tobytes());count+=1;tri+=len(idx)
    print('Park',count,'meshes',tri,'triangles',OUT.stat().st_size,'bytes')
if __name__=='__main__':
    camp();summit();falls();alpine();foothills();save()

