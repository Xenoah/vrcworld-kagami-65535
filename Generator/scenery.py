"""Procedural art shared by Blender and Unity. Work in each station's X/right Y/forward Z/up frame."""
from pathlib import Path
from math import sin,cos,tau,pi,sqrt
import random,struct,collections,sys,biomes,ravine,ranges,byways,crossings
import numpy as np
import landforms,talus,lettering,dipper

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
def pine_widths(near):
    # Keep the established site and species sequence while refining crowns.
    widths=[]
    for j in range(9 if near else 4):
        widths.append(rnd(.86,1.15))
        if near:
            for _ in range(36):R.random()
    return widths
def pine(x,y,z,h,k=0,near=False,root_drop=0.):
    return ravine.crown(sys.modules[__name__],v(x,y,z),h,k,near,pine_widths(near),root_drop)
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
def optical_axis():
    # Use the same anchors as the signal shader's apparent-size aids.
    lake=P[0,[1,3,2]]+up*1.70
    summit=P[-1,[1,3,2]]+basis(P[-1])@v(-22.24,-37.21,3.45)
    return unit(summit-lake)
def mirror(offset):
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
    normal=unit(M.T@optical_axis())
    horizontal=unit(np.cross(normal,up))
    top=np.cross(horizontal,normal)
    for k in (-1,1):
        q=center+k*horizontal*.496
        tube(gold,o+up*1.13,q-up*.23,.033)
        tube(gold,q-up*.23,q,.033)
        tube(navy,q-horizontal*.09,q+horizontal*.09,.059,n=24)
        tube(rim,q,q+k*horizontal*.117,.038,n=14)
    tube(gold,center-.05*normal,center+.05*normal,.45,n=64)
    for k in (-1,1):
        for r,d,col in [(.437,.063,rim),(.417,.068,navy),(.401,.075,gold),(.388,.077,'A5F1FA')]:
            tube(col,center+normal*(k*.047),center+normal*(k*d),r,n=64)
        for i in range(16):
            a=tau*i/16
            q=center+(horizontal*cos(a)+top*sin(a))*.425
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
    banner((-5.90,3.70,0),3.8,-1);banner((6.4,11.5,0))
    mirror((4.03,11.04,0))
    for s in [-1,1]:rail(s*13.4,-6,10,8)
    for i in range(-32,76):
        y=.24*i
        box(R.choice(planks),(-.005*y*y,y,-.04),(27.65 if y<14 else 25,.232,.097))
    # Generate every overlapping island before finding the topmost rock
    # at a root. Draw species and widths in their original order.
    shore=[]
    def grove(x,y,z,h,k,near=False):
        shore.append((v(x,y,z),h,k,near,pine_widths(near)))
    for i in range(120):
        s=R.choice([-1,1]);x=s*rnd(29,350);y=rnd(15,270)
        if s<0:y+=67
        a=rnd(6,22)
        rock(R.choice(['364C44','45584B','4D6150']),(x,y,-a*.74-2),(a*.8,a,a),i)
        for j in range(4):grove(x+rnd(-.21,.21)*a,y+rnd(-.22,.22)*a,a*.09-3,rnd(5,18),R.choice([0,0,1,2,3]))
    for s in [-1,1]:
        for i in range(16):
            x=s*rnd(18,34);y=rnd(-5,17)
            rock('3F5148',(x,y,-3),(5,7,3.42),i)
            grove(x,y,-1.4,rnd(5,14),R.choice([0,1,2,3]),True)
    ravine.lakeside(sys.modules[__name__],shore)
    for x in [-4,4]:
        for y in [-4,6,12]:
            p=v(-5.64,5.12,0) if (x,y)==(-4,6) else v(x,y,0)
            tube(navy,p,p+up*.78,.09);tube(gold,p+up*.78,p+up*.84,.14)
            tube(lamp,p+up*.84,p+up*1.08,.103);tube(navy,p+up*1.08,p+up*1.2,.157,.037)
def backcountry():
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    # Forested banks extend beyond the edge of the lake. A distant shelf of
    # clouds below the summit leaves the main optical path entirely open.
    R.seed(884941)
    for side in (-1,1):
        group='Foreshore%d'%(side+1)
        for j in range(50):
            x=side*(1430+130*sin(j/8)+rnd(-95,95));y=rnd(-7250,-5530)
            rock('405A4E',(x,y,-3266),(rnd(180,425),rnd(125,315),rnd(70,205)),j)
    from scipy.ndimage import gaussian_filter
    rng=np.random.default_rng(510)
    for j in range(3):
        group='CloudBelt%02d'%j
        rows,cols=37,141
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
        # Retain the original ridge heights and boundary, dropping one
        # column in nine from these distant cloud banks.
        keep=np.arange(cols)%9!=4
        xx,yy,h=xx[:,keep],yy[:,keep],h[:,keep]
        cols=xx.shape[1]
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
        beam(gold,(x,-37.94,-.12),(x,-37.94,.21),.085)
    # Keep the optic in its surveyed position. The high sight window accommodates
    # both seated and standing sight lines through the front guard.
    for x in (-27.44,-25.58,-18.42,-16.56):
        box(navy,(x,-37.94,.921),(.095,.085,1.842))
        box(gold,(x,-37.94,1.844),(.132,.136,.059))
    for z,width in [(.117,.083),(1.844,.067)]:
        beam(iron,(-27.47,-37.94,z),(-16.53,-37.94,z),width)
    for x in [-27.44,-18.42]:
        for z in [.45,.87]:beam(iron,(x,-37.94,z),(x+1.86,-37.94,z),.039)
    tube(navy,(-19.85,-35.86,.002),(-19.85,-35.86,.054),.68,.66,32)
    tube(gold,(-19.85,-35.86,.054),(-19.85,-35.86,.064),.66,.65,32)
    mirror((-19.85,-35.86,0))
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
    # Two taut lines through all eight posts. Only the terminal caps are
    # needed. Joining the segments preserves both radii and endpoints.
    for z in [.41,.815]:tube(iron,(-13.6,-7.67,z),(-13.6+7*3.88,-7.67,z),.021)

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
    ravine.cascade(sys.modules[__name__])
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
    step=12
    X=np.arange(-1740,1741,step);Z=np.arange(-6780,6781,step)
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
    h=np.minimum(h,P[-1,2]-.27*np.abs(x))
    # Protect every deck triangle even at the hairpins.
    h=np.minimum(h,np.where(dist<28,P[ix,2]-11,1e6))
    h-=np.clip((np.abs(x)-1390)/340,0,1)*760
    h-=np.maximum(0,z-P[-1,3]-46)*1.45
    h-=np.maximum(0,P[0,3]-z-10)*.73
    h+=np.clip((dist-110)/175,0,1)*(35*noise(8)+11*noise(1)+25*noise(3))
    h=np.minimum(h,P[-1,2]-28-abs(x)*.20)
    import atlas,hills
    h=landforms.hillside(P,ix,dist,x,z,hills.weathering(h,dist))
    atlas.render(P,X,Z,h,OUT.with_name("Atlas.bytes"))
    hills.emit(x,z,h,buckets,detail)

def alpine():
    # Near trail skirts replace the 1.35 km vertical walls in the source study.
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    edge,features=landforms.buttresses(P)
    for i in range(32):
        part=slice(300*i,300*i+301)
        row=P[part];s=row[:,0]
        for side in [-1,1]:
            group='Skirt%02d'%i
            c=['41583F','636F45','6D7560','4E5960','97B5CC','CADCE5','DBE6ED','E4EFF6'][i//4]
            strips=[]
            for j,(w,drop) in enumerate([(0,0),(1,.24),(5,2.3),(12,7),(21,19),(32,38),(43,80)]):
                fluct=(np.sin(s*.032+side)+.47*np.sin(s*.17)+.22*np.sin(s*.713))
                # Compress flanks smoothly on sharp bends. The exterior edge
                # stays on the same side of the tangent as its walkable edge.
                raw=w*(1+fluct*.099)
                reach=raw/(1+(raw/edge[part])**6)**(1/6)
                r=side*(row[:,7]+reach)
                # Alternating convex spurs and shallow side gullies. The
                # trail edge, clear strip and flat CP platforms never move.
                relief=features[part]*side
                lift=(0,.06,3.9,11.8,14.5,6.,0.)[j]*relief
                floor=row[:,2]-drop*(1+.24*fluct)+lift
                x=row[:,1]+r*row[:,6];z=row[:,3]-r*row[:,5]
                if i==31 and side==-1:
                    # The steeper final approach bends toward the balcony.
                    # Shape a lee-side gully solely outside the walk strip.
                    ceiling=landforms.optical_ceiling(P,x,z,17)
                    w0=np.clip((reach-2)/9,0,1)*np.clip((s-23716)/115,0,1)
                    floor-=np.maximum(0,floor-ceiling)*w0
                strips.append(np.stack([x,z,floor],axis=1))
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
    slopes=[ravine.terraces(buckets,''),ravine.terraces(detail,'Mid'),ravine.terraces(detail,'Far')]
    for i in range(22,9564,8):
        frame(i,'Flora%02d'%(i//300))
        R.seed(882122+i*21)
        side=R.choice([-1,1]);w=P[i,7]
        if byways.fork(i):side=-byways.trails[i//300][0]
        if crossings.occupied(i):side=-crossings.sites[i//300][0]
        for j in range(2):
            size=rnd(.7,2.7)
            x=side*(w+size*1.7)
            limit=4320+225*sin(i*.024)+94*sin(i*.19)+rnd(-235,235)
            c=R.choice(['435450','545B54','625D50'] if i<limit else ['7493AE','BBD1DF','DAECF4'])
            rock(c,(x,rnd(-2,2),-.82*size),(size,size*1.8,size*1.4),i+j)
        if i<2130 and (i<1500 or sin(i*2.339)>(i-1500)/360-1):
            for j in [-1,1]:
                px=j*(w+rnd(5,11));py=rnd(-3,3);ph=rnd(8,21)*(1-.38*i/2130);pk=R.choice([0,1,1,2,3])
                xy=(O+M@v(px,py,0))[:2]
                soil=[ravine.elevation(level,xy)-O[2] for level in slopes]
                # Trees keep their shape above the local surface. Extend
                # only the buried stem to cover independent terrain LODs.
                z=soil[0]-.18
                root=min(soil)-.36
                top=pine(px,py,z,ph,pk,root_drop=z-root)
                nv,nt=detail[('Mid'+group,'345B47' if pk<3 else 'A67635')]
                base=O+M@v(px,py,root);tip=O+M@top
                off=len(nv)
                nv.extend([base+v(cos(tau*k/4)*.22*ph,sin(tau*k/4)*.22*ph,0) for k in range(4)]+[tip])
                nt.extend([(off+k,off+(k+1)%4,off+4) for k in range(4)])
        if 4220<i<5100 and not byways.fork(i):
            for j in (-1,1):
                taper=max(0,min(1,(i-4250)/305,(5070-i)/211))
                ridge=taper*(.59+.29*sin(i*.056+j*2.53)+.19*sin(i*.136+j))
                if ridge<.137:continue
                height=13*ridge
                reach=rnd(3.5,6.31)
                gap=rnd(2.31,5.2)
                talus.shelf(sys.modules[__name__],i,j,w+gap+reach,height,reach)
    R.seed(897246)
    for i in range(1,32):
        frame(i*300,'Rest%02d'%i)
        banner((-3.94,1.6,0),3.98,-1)
        for y in [-1.8,-.48]:box(iron,(-3.81,y,.23),(.5,.14,.46))
        for j in range(3):box(planks[j],(-4+j*.19,-1.14,.48),(.17,1.96,.09))
        box(cedar,(-4.12,-1.14,.81),(.1,1.96,.24))
        for y in [-1.8,-.48]:box(iron,(-4.12,y,.537),(.08,.092,.686))
        # The handrail sits inside the narrowest 4.7 m half-width landing.
        for y in (-2.42,-.1,2.22):
            box(cedar,(-4.37,y,.53),(.119,.117,1.06))
            box(iron,(-4.37,y,.093),(.157,.155,.186))
            box(amber,(-4.37,y,.927),(.128,.126,.081))
        for z in (.30,.65):box(iron,(-4.37,-.1,z),(.049,4.64,.055))
        box(planks[1],(-4.37,-.1,1.101),(.154,4.79,.088))
def instruments():
    pending=[]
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
            # Each 42 cm detent centres one darker sample window. The two
            # wider end sleeves extend inside the brass rings. Two translucent
            # tones per separator keep the original sixteen tube sections.
            serial=0
            for j,count in enumerate((2,4,8,11,7,4)):
                mid=x+(j-2.5)*.42
                front=mid-(.23 if j==0 else .121)
                end=mid+(.23 if j==5 else .121)
                tube('135378' if j%2==0 else '0D4564',v(front,.85,1.55),v(end,.85,1.55),.311,n=32)
                if j<5:
                    for k,shade in enumerate(('62AFC7','A6DFE7')):
                        x0=end+.001+.089*k
                        tube(shade,v(x0,.85,1.55),v(x0+.088,.85,1.55),.311,n=32)
                # Exaggerated air inclusions for an opaque teaching model.
                # Stagger columns to keep the white caps visible from a low
                # eye. Keep the original number and order of random draws.
                columns=(count+3)//4
                for k in range(count):
                    col=k%columns
                    rows=(count+columns-1-col)//columns
                    dx=(col-(columns-1)/2)*.067+rnd(-.003,.003)
                    dz=(k//columns-(rows-1)/2)*.076+rnd(-.005,.005)
                    depth=sqrt(.317**2-dz**2)
                    rock(white,v(mid+dx,.85-depth,1.55+dz),(.020,.018,.021),serial%6)
                    serial+=1
            assert serial==36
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
                pending.append((a,b+up*rnd(.45,2.1),r,t,j))
        if cp==20:
            box('0B172E',(x,1.43,1.8),(2.93,.18,1.34))
            # Preserve the subsequent terrain stream from the previous field of dots.
            for _ in range(22*3):R.random()
            dipper.draw(geom,lettering.painter)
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

    return pending

def strata():
    global group,M,O
    M=np.eye(3);O=np.zeros(3)
    ranges.ranges(P,buckets)

    # Three circumferential ranges close the far clip under a downward-looking sky.
    for j in range(3):
        radii=[7780,9580,11600]
        n=480
        rs=[radii[j]+260*sin(k*tau*7/n+j*3)+430*sin(k*tau*4/n)+111*sin(k*tau*17/n+j) for k in range(n)]
        hs=[430+j*920+370*sin(k*tau*13/n+j)+270*sin(k*tau*31/n+3*j)-216*abs(cos(k*tau*47/n+1.65*j))+93*sin(k*tau*71/n+j) for k in range(n)]
        for i in range(n):
            southern=max(0,-sin(tau*i/n))**2
            hs[i]-=southern*(2990-200*j+360*cos(6*tau*i/n))
            # Scale only remote relief about lake level. Equipment remains 1:1.
            hs[i]=min(P[-1,2]-50,P[0,2]+(hs[i]-P[0,2])*4104.5/6400)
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
        if i<8 or i>=9592 or byways.raw(i):continue
        for side in (-1,1):
            if i<4500 and i%10>2:continue
            if i//300 in byways.snowfield and 10<i%300<290:continue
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

    # Orange-sleeved wands at blind approaches only. Distances on the main
    # route in metres, with side as seen uphill. Keep the unlined sections.
    turns=[(12.5,1),(2982.5,-1),(6925,1),(7025,1),(8225,1),(8975,1),
           (11625,1),(12175,-1),(12375,1),(12475,1),(12725,1),(14225,1),
           (14975,-1),(16175,1),(16475,1),(19775,-1),(20025,1),
           (20225,-1),(22025,1),(23225,1)]
    for distance,side in turns:
        i=round(distance/2.5)
        assert P[i,0]==distance
        frame(i,'Guides%02d'%(i//300))
        q=v(side*min(P[i,7]-.26,4.55),0,0)
        tube(navy,q-up*.045,q+up*1.34,.040,.025,5)
        box(amber,q+up*1.20,(.174,.152,.37))
        box(white,q+up*1.24,(.188,.163,.071))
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
        x,y=lettering.register(cp)
        box(navy,(x,y,2.085),(.64,.21,.14))
        box(gold,(x,y,2.299),(.545,.19,.038))
        for s in [-1,1]:box(iron,(x+s*.269,y,2.195),(.04,.18,.204))
    frame(0,'Mount00')
    frame_box(2.76,10.64,1.7,1.272,.98)
    # Stack the two clickable faces clear of the optical axis. The crown
    # is below the lowest sight ray from the start, even for a seated eye.
    frame_box(3.04,4.47,1.84,1.43,1.86)
    frame(0,'Board00')
    stroke,write=lettering.painter(3.04,4.525,1,geom)
    write('鏡影岳',-.763,2.086,.167)
    write('6553.5 m',-.161,2.081,.169,'F38F3A')
    # An inlaid chevron echoes the trail registers without another material.
    for z in (1.914,1.972):
        for side in (-1,1):
            stroke('F38F3A',(side*.790,z-.025),(side*.726,z+.016),.013)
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
    outer={}
    with OUT.open('wb') as f,(G/'Park.bin').open('rb') as src:
        assert src.read(4)==b'KAG1';f.write(b'KAG1')
        while h:=src.read(54):
            name,col,n,t=struct.unpack('<40s6sii',h);data=src.read(12*(n+t))
            if name.startswith((b'Signal_',b'West_',b'East_')):continue
            if name.startswith(b'Massif_'):
                # The source splits each band by a face colour. Recover
                # the original 40 m lattice. Retain all triangle positions,
                # their winding and their ordering within each band.
                band=name[:9]
                verts=np.frombuffer(data,'<f4',count=3*n).reshape(-1,3)
                idx=np.frombuffer(data,'<i4',offset=n*12).reshape(-1,3)
                outer.setdefault(band,[]).append(verts[idx])
                continue
            if name.startswith(b'Markers_'):
                if col==b'193340':
                    # Upper shaft caps in the source touch the much wider
                    # orange cap at exactly the same height. Inset the tip
                    # by 4 cm and omit the four hidden triangles per shaft.
                    vv=np.frombuffer(data,'<f4',count=3*n).reshape(-1,12,3).copy()
                    faces=np.frombuffer(data,'<i4',offset=n*12).reshape(-1,20,3)
                    assert len(vv)==len(faces) and np.all(faces[:,16:]%12>=6)
                    vv[:,6:,1]-=.04
                    data=vv.tobytes()+faces[:,:16].tobytes()
                    t=16*len(faces)
                name=name.rstrip(bytes(1))+b'_'+col
                h=struct.pack('<40s6sii',name,col,n,t)
            if name.startswith(b'Deck_'):
                k=int(name.split(bytes(1))[0][-2:])
                col=[b'93603B',b'906541',b'927956',b'888073',b'85939D',b'92AABA',b'93AFC0',b'B6CAD6'][k//4]
                if k in byways.wild|byways.snowfield:col=b'706E64'
                h=struct.pack('<40s6sii',name,col,n,t)
            if name.startswith(b'Lake'):
                vv=np.frombuffer(data,'<f4',count=3*n).reshape(-1,3).copy()
                vv[:,1]=-3201.45;data=vv.tobytes()+data[n*12:]
            f.write(h);f.write(data)
            count+=1;tri+=t
        assert len(outer)==10
        for label,parts in sorted(outer.items()):
            faces=np.concatenate(parts)
            vertices,index=np.unique(faces.reshape(-1,3),return_inverse=True,axis=0)
            assert len(vertices)<65535
            f.write(struct.pack('<40s6sii',label,b'71817E',len(vertices),len(faces)))
            f.write(vertices.astype('<f4').tobytes())
            f.write(index.astype('<i4').tobytes())
            count+=1;tri+=len(faces)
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
    camp();summit();falls();alpine();foothills();pending=instruments();strata();guides();balcony();backcountry();furniture()
    biomes.decorate(sys.modules[__name__])
    import icefield
    icefield.place(sys.modules[__name__],pending)
    icefield.bury(sys.modules[__name__])
    byways.stones(sys.modules[__name__])
    byways.install(sys.modules[__name__])
    crossings.install(sys.modules[__name__])
    lettering.install(P[::300],frame,box,geom)
    talus.seat(sys.modules[__name__])
    import sedges
    sedges.place(sys.modules[__name__])
    save()
