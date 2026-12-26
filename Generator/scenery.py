"""Procedural art shared by Blender and Unity. Work in each station's X/right Y/forward Z/up frame."""
from pathlib import Path
from math import sin,cos,tau,pi,sqrt
import random,struct,collections,sys,biomes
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
detail=collections.defaultdict(lambda:[[],[]])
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
    banner((-4.4,3,0),3.8,-1);banner((6.4,11.5,0))
    mirror((4.03,9.75,0),.55)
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
def backcountry():
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    # Forested banks extend beyond the edge of the lake. A distant shelf of
    # clouds below the summit leaves the main optical path entirely open.
    for j in range(5):
        group='Backbank%02d'%j
        for i in range(44):
            x=rnd(-3850,3850);y=-6260-j*530+sin(x/411)*163+rnd(-115,115)
            h=-3230+j*300+rnd(0,72+j*140)
            extent=rnd(320,900)
            spire(v(x,y,-4560),v(x+rnd(-200,200),y,h),extent,4345+43*j+i)
    for side in (-1,1):
        group='Foreshore%d'%(side+1)
        for j in range(50):
            x=side*(1430+130*sin(j/8)+rnd(-95,95));y=rnd(-6130,-4680)
            rock('405A4E',(x,y,-3266),(rnd(180,425),rnd(125,315),rnd(70,205)),j)
    from scipy.ndimage import gaussian_filter
    rng=np.random.default_rng(510)
    for j in range(3):
        group='CloudBelt%02d'%j
        rows,cols=43,163
        xx,yy=np.meshgrid(np.linspace(-4850,4850,cols),np.linspace(-1330,1330,rows))
        yy+=-8400 if j==0 else -3750
        if j:xx=xx*.31+(-3000 if j==1 else 3000)
        else:yy+=np.sin(xx/930)*280
        h=np.zeros_like(xx)
        for scale,a in [(3.5,89),(1.4,44),(.74,17)]:
            val=gaussian_filter(rng.normal(size=xx.shape),scale)
            h+=val/np.std(val)*a
        h+=(-2280 if j==0 else -2040)+np.sin(xx/320)*76
        h-=np.power(np.linspace(-1,1,rows)[:,None],8)*630+np.power(np.linspace(-1,1,cols)[None,:],8)*520
        pts=np.stack((xx,yy,h),axis=-1).reshape(-1,3)
        a=np.arange(rows*cols).reshape(rows,cols)[:-1,:-1].flatten()
        t=np.vstack([np.stack([a,a+1,a+cols],1),np.stack([a+1,a+cols+1,a+cols],1)])
        buckets[(group,'DCEAF6')]=[pts,t]

def balcony():
    frame(9600,'Lookout')
    # Real-scale side spur to a clear southward ray, off the main 24 km chain.
    for x,y,w,l in [(-18,2.2,12.8,3.6),(-22,-15.8,4.8,32.4),(-22,-35,11.2,6)]:
        box(navy,(x,y,-.185),(w,l,.29))
        n=round(l/.24)
        for i in range(n):
            box(planks[i%5],(x,y-l*.5+(i+.5)*l/n,-.05),(w,l/n-.012,.10))
        for side in (-1,1):
            beam(iron,(x+side*(w*.5-.15),y-l*.5,-.34),(x+side*(w*.5-.15),y+l*.5,-.34),.21)
    rail(-24.22,-31.94,3.8,17);rail(-19.77,-31.94,.42,15)
    rail(-27.44,-37.85,-32.12,3);rail(-16.56,-37.85,-32.12,3)
    for x1,x2,y in [(-24.2,-13.82,3.81),(-19.72,-13.85,.56),(-27.43,-24.14,-32.13),(-19.94,-16.57,-32.13)]:
        for z in (.48,1.09):tube(iron,(x1,y,z),(x2,y,z),.033)
    for y in (3.8,.56):box(cedar,(-14,y,.55),(.14,.14,1.10))
    for side in (-1,1):
        x=-22+side*1.8
        for i in range(6):
            y=-4-i*5
            depth=4+i*1.1
            beam(iron,(x,y,-.21),(x,y,-depth),.25)
            beam(iron,(x,y,-depth),(x,y-5,-.2),.16)
            beam(cedar,(x,y,-depth),(x,y+4.6,-.3),.17)
        beam(iron,(x,-29,-8),(x,-37.65,-.26),.32)
        beam(gold,(x,-37.7,-.12),(x,-37.7,.21),.085)
    # Keep the optic in its surveyed position. Two open spans accommodate
    # both seated and standing sight lines through the front guard.
    for x in (-27.44,-25.58,-18.42,-16.56):
        box(navy,(x,-37.94,.636),(.095,.085,1.272))
        box(gold,(x,-37.94,1.275),(.132,.136,.059))
    for z,width in [(.117,.083),(1.277,.067)]:
        beam(iron,(-27.47,-37.94,z),(-16.53,-37.94,z),width)
    for x in [-27.44,-18.42]:
        for z in [.45,.87]:beam(iron,(x,-37.94,z),(x+1.86,-37.94,z),.039)
    tube(navy,(-19.85,-36.10,.002),(-19.85,-36.10,.054),.68,.66,32)
    tube(gold,(-19.85,-36.10,.054),(-19.85,-36.10,.064),.66,.65,32)
    mirror((-19.85,-36.10,0),-.555)
    banner((-16.86,-32.56,0),3.28,-1)
    for a in range(40):
        angle=tau*a/40
        d=v(cos(angle),sin(angle),0);q=v(-22.24,-36.57,.014)
        tube(gold,q+1.05*d,q+(.78 if a%5==0 else .95)*d,.011, n=6)
    # Braced piers continue beneath the camp, below lake level.
    frame(0,'Pier')
    for x in [-13.58,-9,-4.5,0,4.5,9,13.58]:
        for y in [-7.63,.3,7.8,13.3]:
            tube(cedar,(x,y,-3.64),(x,y,-.05),.19,.168,10)
            tube(iron,(x,y,-.42),(x,y,-.18),.218,n=10)
            if x<13:
                beam(cedar,(x,y,-1.94),(x+3.67,y,-.16),.12)
    for y in [-7.72,0,7,13.6]:
        box(cedar,(0,y,-.27),(27.72,.34,.27))
    for x in [-13.6,13.6]:box(cedar,(x,2.74,-.26),(.24,21.4,.28))
    for i in range(8):
        x=-13.6+i*3.88
        box(cedar,(x,-7.67,.46),(.16,.16,.92))
        box(gold,(x,-7.67,.95),(.195,.195,.06))
        if i<7:
            for z in [.41,.815]:tube(iron,(x,-7.67,z),(x+3.88,-7.67,z),.021)

def summit():
    frame(9600,'Peak')
    banner((6.9,1,0),3.1)
    box('E4EFF6',(0,4,-.111),(28,8.02,.22))
    for s in [-1,1]:
        for i in range(42):
            x=s*rnd(13,34);y=rnd(-28,11)
            a=rnd(2,6)
            if s<0 and (-30<x<-14 or -6<y<9):x-=17
            if s>0 and x<18:x+=6
            rock(R.choice(['DCEEF6','EBF6FF','9FB3C9']),(x,y,-a*.7),(a*.86,a,a),i)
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
        for stride,label in ((2,'Mid'),(5,'Far')):
            # Neighbouring bands may be shown at different scales. Add a short
            # skirt at each boundary to occlude the difference in interpolation.
            rows=np.arange(start,end,stride);cols=np.arange(0,len(X),stride)
            grid=np.stack([x,z,h],axis=-1)[np.ix_(rows,cols)]
            fade=grid[[0,-1]].copy();fade[:,:,2]-=95
            pts=np.concatenate((fade[:1],grid,fade[1:]),axis=0).reshape(-1,3)
            width=len(cols)
            a=np.arange(len(pts)).reshape(-1,width)[:-1,:-1].flatten()
            c=choice[np.ix_(rows[:-1],cols[:-1])]
            c=np.concatenate([c[:1],c,c[-1:]],axis=0).flatten()
            for j,col in enumerate(['2D5144','53654F','606560','505D70','90ABBF','D6E6F4']):
                idx=a[c==j]
                if not len(idx):continue
                tri=np.vstack((np.stack([idx,idx+1,idx+width],axis=1),np.stack([idx+1,idx+width+1,idx+width],axis=1)))
                sel,inv=np.unique(tri,return_inverse=True)
                detail[(label+group,col)]=[pts[sel],inv.reshape(-1,3)]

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
            for label,pick in [('Mid',[0,2,4,6]),('Far',[0,3,6])]:
                # The road-side edge is retained at all 301 samples on purpose.
                vtx=verts.reshape(301,7,3)[:,pick].reshape(-1,3)
                nv,nt=detail[(label+group,c)];offset=len(nv);nv.extend(vtx);w=len(pick)
                for k in range(w*300):
                    if k%w==w-1:continue
                    m=offset+k
                    nt.extend([(m,m+1,m+w)[::side],(m+1,m+w+1,m+w)[::side]])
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
                px=j*(w+rnd(5,11));py=rnd(-3,3);ph=rnd(8,21)*(1-.38*i/2130);pk=R.choice([0,1,1,2,3])
                pine(px,py,-4.7,ph,pk)
                nv,nt=detail[('Mid'+group,'345B47' if pk<3 else 'A67635')]
                base=O+M@v(px,py,-4.1);tip=base+up*ph
                off=len(nv)
                nv.extend([base+v(cos(tau*k/4)*.22*ph,sin(tau*k/4)*.22*ph,0) for k in range(4)]+[tip])
                nt.extend([(off+k,off+(k+1)%4,off+4) for k in range(4)])
        if 4310<i<4980:
            for j in (-1,1):
                for k in range(3):
                    rock(['42789E','64B7CF','98D6E5'][k],(j*(w+6.7),rnd(-4,4),k*3.8-2),(4.7,12.5,6),i)
    for i in range(1,32):
        frame(i*300,'Rest%02d'%i)
        banner((-3.94,1.6,0),3.98,-1)
        for y in [-1.8,-.48]:box(iron,(-3.81,y,.23),(.5,.14,.46))
        for j in range(3):box(planks[j],(-4+j*.19,-1.14,.48),(.17,1.96,.09))
        box(cedar,(-4.12,-1.14,.81),(.1,1.96,.24))
def instruments():
    # Human-scale operations are installed by the editor on the right of the clear path.
    for cp in (8,12,16,20,24,28):
        frame(cp*300,'Lab%02d'%cp)
        x=3.65
        for side in [-1,1]:
            for y in [.26,1.62]:
                box(navy,(x+side*1.42,y,.52),(.11,.11,1.02))
                box(gold,(x+side*1.42,y,.09),(.25,.25,.16))
        box(cedar,(x,.95,1),(3.21,1.67,.17))
        box(navy,(x,.95,1.088),(3.13,1.61,.041))
        for y in [.167,1.73]:box(gold,(x,y,1.124),(3.21,.042,.045))
        for side in [-1,1]:
            tube(navy,(x+side*1.55,1.66,1.1),(x+side*1.55,1.66,2.82),.065)
            tube(gold,(x+side*1.55,1.66,2.83),(x+side*1.55,1.66,2.97),.079)
        box(navy,(x,.07 if cp==20 else 1.66,2.63),(3.15,.16,.38))
        for side in [-1,1]:
            box(gold,(x+side*.69,.075,.91),(.11,.28,.115))
            if cp==20:beam(cedar,(x+side*1.49,.08,2.64),(x+side*1.49,1.64,2.64),.08)
        if cp==8:
            # Hollow fabric wind sock facing the lee side.
            for i in range(2):
                q=v(-4.65,5.15+i*4,0)
                tube(iron,q,q+up*4.34,.062,.037)
                tube(gold,q+up*4.32,q+up*4.48,.081)
                for j in range(7):
                    a=q+v(.2+j*.24,0,4.36-.07*j);b=a+v(.24,0,-.07)
                    tube(amber if j%2==0 else white,a,b,.30-.024*j,.276-.024*j,16)
            tube(gold,(x,.94,1.07),(x,.94,1.54),.084,.045)
            for j in range(32):
                a=tau*j/32
                d=v(cos(a),sin(a),0)
                p=v(x,.94,1.13)
                beam(rim,p+d*.67,p+d*(.51 if j%4==0 else .61),.024)
            for i in range(260):
                xx=R.choice([-1,1])*rnd(7.5,11);y=rnd(-15,15)
                for k in range(5):
                    a=v(xx+rnd(-.35,.35),y+rnd(-.35,.35),-1.14)
                    c=R.choice(['81944C','9F9846','C1AA54']);h=rnd(.85,1.8)
                    if i<38:tube(c,a,a+v(.55,.07,h),.058,.004,3)
        if cp==12:
            for j in range(5):
                q=v(x+(j-2)*.54,.98,1.11)
                h=.22+j*.175
                tube('628398',q,q+up*h,.37,.027,7)
                tube(white,q+up*h*.71,q+up*h+.017*up,.12,.013,7)
        if cp==16:
            for j in range(16):
                a=v(x-1.28+j*.16,.85,1.55)
                tube(['3A9AC7','88DFEA','73C9D6','97DDEE'][j%4],a,a+.156*right,.311,n=32)
                if j%3==0:
                    for k in range(6):
                        d=v(.045+rnd(0,.06),-.293,rnd(-.1,.1))
                        rock(white,a+d,(.016,.014,.021),k)
            for side in [-1,1]:
                q=v(x+1.29*side,.85,1.55)
                tube(gold,q-.072*right,q+.072*right,.379,n=36)
                beam(navy,q,q-.44*up,.18)
            for j in range(160):
                y=rnd(-84,85);side=R.choice([-1,1])
                xx=side*(rnd(9.3,12.7) if abs(y)<38 else rnd(5.5,8.4))
                a=v(xx,y,-4-rnd(0,3));b=a+v(-.8*side,rnd(-1,1),rnd(8,18))
                R.choice(['5785A7','69ACCF','9DE0E7','C2F2EF'])
                r,t=rnd(1.5,2.38),rnd(.38,1.6)
                biomes.serac(geom,a,b+up*rnd(.45,2.1),r,t,j)
        if cp==20:
            box('0B172E',(x,1.43,1.8),(2.93,.18,1.34))
            for j in range(22):
                q=v(x+rnd(-1.26,1.26),1.32,rnd(1.23,2.32))
                tube('B1DDEE',q,q-.021*fwd,rnd(.006,.022),n=7)
            for s in [-1,1]:box(navy,(x+s*1.49,.8,1.82),(.09,1.28,1.45))
            box(navy,(x,.8,2.48),(3.05,1.4,.12))
        if cp==24:
            for i in range(2):
                q=v(-5.55,3.2+5.05*i,0)
                for k in [-1,1]:
                    beam(iron,q+right*k*.71,q+up*10+right*k*.22,.109)
                    for j in range(9):
                        beam(cedar,q+up*j+right*k*(.71-.049*j), q+up*(j+1)-right*k*(.66-.049*j),.047)
                for j in range(9):beam(navy,q+up*j-right*(.72-.049*j),q+up*j+right*(.72-.049*j),.072)
                tube(gold,q+up*9.6,q+up*12,.055)
                tube(amber,q+up*12,q+up*12.28,.115)
                for j in range(5):tube(iron,q+up*(9+j*.32)-right*.75,q+up*(9+j*.32)+right*.75,.024)
            box(navy,(x,1.03,1.58),(2.34,.62,.95))
            for j in range(24):
                box(gold,(x-1.01+j*.089,.71,1.78),(.021,.036,.16 if j%3==0 else .08))
            for s in [-1,1]:
                tube(iron,(x+s*.77,.71,1.41),(x+s*.77,.55,1.41),.186,n=32)
                tube(gold,(x+s*.77,.57,1.41),(x+s*.77,.51,1.41),.136,n=32)
        if cp==28:
            q=v(x,.87,1.71)
            tube(gold,q-up*.62,q,.069)
            tube(navy,q-fwd*.57,q+fwd*.56,.221,n=32)
            for j in [-1,1]:
                tube(gold,q+fwd*j*.47,q+fwd*j*.61,.248,n=32)
                tube('9CDFEC',q+fwd*j*.61,q+fwd*j*.618,.197,n=32)
            for j in [-1,1]:tube(iron,q+right*j*.13,q+right*j*.369,.09,n=16)

def spire(base,tip,r,seed):
    # Stratified rock with a wind-scoured cap and an asymmetric silhouette.
    n=10
    rng=random.Random(seed)
    a0=rng.random()*tau
    ring=[(a0+tau*(i+rng.uniform(-.27,.27))/n,rng.uniform(.64,1.28)) for i in range(n)]
    drifts=[rng.uniform(-.06,.09) for i in range(n)]
    previous=[]
    for j,(level,w) in enumerate([(0,1.27),(.34,.91),(.64,.55),(.85,.31),(.98,.084)]):
        layer=[]
        for i,(a,r0) in enumerate(ring):
            t=level+drifts[i]*(.11 if j==4 else 1)+rng.uniform(-.024,.024)
            radius=r*w*r0*rng.uniform(.84,1.15)
            layer.append(base*(1-t)+tip*t+v(radius*cos(a+level*.31),radius*sin(a+level*.31),0))
        if j:
            for i in range(n):
                k=(i+1)%n
                c=rng.choice(['637384','49586F','657886','566E82'])
                if tip[2]>-540 and (j==4 or (j==3 and rng.random()<.48)):
                    c=rng.choice(['BADEE7','D3EBF5','EDF5FA'])
                geom(c,[previous[i],previous[k],layer[k],layer[i]],[(0,1,2,3)])
        previous=layer
    geom('D3EBF5' if tip[2]>-540 else '637384',previous,[list(range(n))])

def strata():
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    # Broken cloud banks, with a gap over the sight line between receiver and summit.
    for j in range(12):
        group='Cloud%02d'%j
        for i in range(47):
            x=rnd(1720 if j%6<=1 else 910,4120)*(-1 if j<6 else 1)
            y=-1640+(j%6)*1130+rnd(-390,390)
            h=-1470+rnd(-92,44)
            rock(R.choice(['AEC5DB','DEE9F2','CBDDEB']),(x,y,h),(rnd(155,440),rnd(210,610),rnd(65,187)),i)
    # Layered spires, visible in both directions, outside the playable corridor.
    for side in [-1,1]:
        for j in range(8):
            group='Crags%d%02d'%(side+1,j)
            for i in range(22):
                y=rnd(-4700+j*1320,-3400+j*1320)
                x=side*rnd(1560,4890)
                base=np.interp(y,P[:,3],P[:,2])-rnd(980,1480)
                height=rnd(650,2150);peak=min(base+height,3070)
                q=v(x,y,base);r=rnd(215,550)
                tip=v(x+rnd(-300,300),y+rnd(-290,290),peak)
                for k in range(4):
                    p=q+v(rnd(-.68,.68)*r,rnd(-.68,.68)*r,-160)
                    end=tip+v(rnd(-.25,.25)*r,rnd(-.25,.25)*r,-rnd(0,232))
                    if end[2]-p[2]<10 or (k>=(2 if abs(x)<3200 else 1)):continue
                    spire(p,end,r,9388+side*5000+j*120+i*4+k)

    # Three circumferential ranges close the far clip under a downward-looking sky.
    for j in range(3):
        radii=[7780,9580,11600]
        n=480
        rs=[radii[j]+260*sin(k*tau*7/n+j*3)+430*sin(k*tau*4/n)+rnd(-170,170) for k in range(n)]
        hs=[430+j*920+370*sin(k*tau*13/n+j)+270*sin(k*tau*31/n+3*j)+rnd(-270,270)for k in range(n)]
        for i in range(n):
            southern=max(0,-sin(tau*i/n))**2
            hs[i]-=southern*(2990-200*j+360*cos(6*tau*i/n))
        for band in range(4):
            group='Horizon%d%d'%(j,band);pts=[];faces=[]
            for k in range(n//4*band,n//4*(band+1)+1):
                i=k%n;a=tau*i/n;d=v(cos(a),sin(a),0)
                for off,h in [(-1180,-7300),(-650,hs[i]-1100),(-260,hs[i]-380),(0,hs[i])]:
                    pts.append(d*(rs[i]+off)+up*h)
                t=len(pts)-4
                if t:
                    for u in range(3):faces.append([t+u-4,t+u-3,t+u+1,t+u])
            geom(['607990','91A9BC','BACDE0'][j],pts,faces)
    group='HorizonValley'
    geom('667E91',[(-13000,-13000,-6500),(13000,-13000,-6500),(13000,13000,-6500),(-13000,13000,-6500)],[(0,1,2,3)])

def guides():
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    for i in range(9600):
        group='Guides%02d'%(i//300)
        p=P[i:i+2]
        if i<8 or i>=9592:continue
        for side in (-1,1):
            if i<4500 and i%10>2:continue
            # Two lines run inside the actual road edge, raised only 14 mm.
            pts=[]
            for row in p:
                for gap in (.09,.159):
                    r=side*(row[7]-gap)
                    pts.append((row[1]+row[6]*r,row[3]-row[5]*r,row[2]+.014))
            geom('4B687F' if i>=4500 else 'D7AA6A',pts,[(0,2,3,1)[::side]])
        if i%10==5:
            frame(i,group)
            w=p[0,7]
            side=1
            q=v(w-.28,0,0)
            tube(navy,q,q+up*1.22,.033,.022,5)
            box(amber,q+up*1.1,(.126,.109,.31))
            box(white,q+up*1.12,(.137,.116,.068))
            M=np.eye(3);O=np.zeros(3)
def furniture():
    # Racks bridge the switches to their displays; no geometry on the trail axis.
    def frame_box(x,y,width,z,height):
        box(navy,(x,y,z),(width,.074,height))
        for k in [-1,1]:
            pole=x+k*(width*.5-.142)
            box(cedar,(pole,y+.07,(z+.14)*.5),(.09,.134,z+.14))
            box(iron,(pole,y+.07,.087),(.205,.21,.174))
            box(gold,(x,y-.01,z+k*height*.5),(width+.045,.113,.029))
    for cp in range(0,33,4):
        frame(cp*300,'Mount%02d'%cp)
        x=3.14 if cp==32 else -3.14
        y=3.49 if cp==0 else .08
        box(navy,(x,y,2.085),(.64,.21,.14))
        box(gold,(x,y,2.299),(.545,.19,.038))
        for s in [-1,1]:box(iron,(x+s*.269,y,2.195),(.04,.18,.204))
    frame(0,'Mount00')
    frame_box(2.06,9.35,1.7,1.272,.98)
    frame_box(2.94,3.17,3.08,1.32,.91)
    frame(1200,'Mount04')
    box(cedar,(2.72,-2.54,1.16),(2.22,.085,.41))
    frame(9600,'Mount32')
    frame_box(-18.12,-35.39,1.76,1.158,1.37)
    for c in range(0,33,4):
        frame(c*300,'Mount%02d'%c)
        box(navy,(-2.91,-2.813,1.01),(1.46,.076,.81))
        box(gold,(-2.91,-2.82,1.414),(1.57,.091,.046))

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
                col=[b'93603B',b'906541',b'927956',b'888073',b'85939D',b'92AABA',b'93AFC0',b'B6CAD6'][k//4]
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
    # Separate file for secondary visibility meshes. No collider data here.
    with OUT.with_name('Views.bytes').open('wb') as f:
        f.write(b'KAG1')
        for (key,c),(vertices,faces) in sorted(detail.items()):
            pts=np.array(vertices,'<f4')[:,[0,2,1]]
            idx=np.array(faces,'<i4')[:,[0,2,1]]
            assert np.isfinite(pts).all() and idx.min()>=0 and idx.max()<len(pts)
            f.write(struct.pack('<40s6sii',(key+'_'+c).encode(),c.encode(),len(pts),len(idx)))
            f.write(pts.tobytes());f.write(idx.tobytes())
    print('Visibility meshes',len(detail))
    print('Park',count,'meshes',tri,'triangles',OUT.stat().st_size,'bytes')
if __name__=='__main__':
    camp();summit();falls();alpine();foothills();instruments();strata();guides();balcony();backcountry();furniture()
    biomes.decorate(sys.modules[__name__])
    import lettering
    lettering.install(P[::300],frame,box,geom)
    save()
