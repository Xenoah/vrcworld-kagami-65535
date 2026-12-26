"""Spruce crowns, wet ledges and a split cascade for the lower valley."""
import random
from math import pi,sin,cos,tau
import numpy as np

def terraces(meshes,prefix):
    # Keep the actual triangle diagonals. The coarse shelf does not have
    # the same height as the full-detail shelf at the same horizontal point.
    out=[]
    for (group,color),(vertices,triangles) in meshes.items():
        if group.startswith(prefix+'Skirt') and int(group[-2:])<8:
            out.append(np.asarray(vertices,dtype=np.float32)[triangles])
    faces=np.concatenate(out).astype(float)
    return faces,faces[:,:,:2].min(axis=1),faces[:,:,:2].max(axis=1)

def elevation(terrain,xy):
    faces,lo,hi=terrain
    x,y=xy
    f=faces[(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)]
    a,b,c=f.transpose(1,0,2)
    def cross(u,v):return u[:,0]*v[:,1]-u[:,1]*v[:,0]
    u=b-a;v=c-a;p=xy-a[:,:2]
    d=cross(u,v)
    s=cross(p,v)/d;t=cross(u,p)/d
    inside=(s>=0)&(t>=0)&(s+t<=1)
    if not inside.any():raise ValueError(('No hillside under tree',xy))
    return (a[:,2]+s*u[:,2]+t*v[:,2])[inside].max()

def crown(g,p,h,k,near,widths,root_drop=0.):
    # A light, downward sweep at the ends of each bough. Crown tiers are
    # staggered rather than arranged in parallel horizontal cones.
    rng=random.Random(11219+int(100*h)+int(abs(p[0]*820+p[1]*107)))
    colors=[('123737','1F5141'),('1B4241','336047'),('284840','426A51'),('754225','D68A32')][k%4]
    # Budget extra tiers on both approaches to the falls by reducing
    # angular detail in the same trail sections, away from the viewpoint.
    approach=g.group in ('Flora03','Flora04')
    dense=near or (approach and np.linalg.norm(g.O-g.P[1200,[1,3,2]])<66)
    whorls=9 if near else (7 if dense else 5)
    n=16 if near else (14 if dense else (8 if approach or (g.group=='BC' and abs(p[0])>85) else 10))
    drift=g.v(rng.uniform(-.044,.058),rng.uniform(-.047,.038),0)*h
    tree=lambda t:p+g.up*(t*h)+drift*t*t
    if not g.group.startswith('Flora'):
        g.tube('553D32',p-g.up*root_drop,tree(.88),h*.019,h*.005,5)
    phase=rng.random()*tau
    scale=rng.uniform(.84,1.13) if k!=3 else .81
    if g.group.startswith('Flora'):
        # A folded branch has a dark central spine, two drooping sides
        # and two triangles. Use the previous triangle budget per tree.
        # Only the near trail LOD changes. Keep the original terminal bud
        # in both the close mesh and the simplified distant silhouette.
        top=(whorls-1)/whorls
        tip=tree(min(1.01,.138+.81*top+((.162-.061*top)*9/whorls if dense else .245-.098*top)))
        foot=p-g.up*root_drop
        g.tube('553D32',foot,tip,h*.017,h*.0015,5)
        # Enclose each branch in a disk about the trunk foot. Any point
        # on the main trail is on a segment with half length <= 1.25 m.
        # At the nearest projection, Pythagoras bounds the distance to
        # the closer endpoint. Reserve a little extra for float conversion.
        x,y,_=g.O+g.M@foot
        nearest2=np.min((g.P[:,1]-x)**2+(g.P[:,3]-y)**2)
        limit=(nearest2-1.26**2)**.5-2.015
        assert limit>3
        count=whorls*n
        step=tau*.38196601125
        for j in range(count):
            t=j/(count-1)
            angle=phase+j*step+rng.uniform(-.11,.11)
            d=g.v(cos(angle),sin(angle),0)
            r=g.v(-sin(angle),cos(angle),0)
            w=h*(.206-.170*t**1.2)*scale*widths[j%len(widths)]
            z=.216+.055*rng.random()
            z=z+(1-z)*t
            # Root every bough on the stem axis, including the leader.
            delta=(p[2]+(tip[2]-p[2])*z-foot[2])/(tip[2]-foot[2])
            spine=foot+delta*(tip-foot)
            curl=w*(.46+.39*t+rng.uniform(-.05,.21))
            end=spine+d*w+r*rng.uniform(-.15,.15)*w-g.up*curl
            left=end-r*rng.uniform(.98,1.28)*w-g.up*(.34*w)
            right=end+r*rng.uniform(.98,1.28)*w-g.up*(.34*w)
            verts=[spine,left,end,right]
            reach=max(np.linalg.norm((q-foot)[:2]) for q in verts)
            if reach>limit:
                # Homothety about the root on the stem preserves that
                # connection, the angle of the fold and all four UVs.
                offset=np.linalg.norm((spine-foot)[:2])
                factor=(limit-offset)/(reach-offset)
                assert .5<factor<1
                verts=[spine+factor*(q-spine) for q in verts]
            color=colors[1 if j==count-1 or (j%3 and t>.07) else 0]
            g.geom(color,verts,[(0,2,3),(0,1,2)])
        return tip
    for j in range(whorls):
        t=j/whorls
        distance=(.138+.81*t)
        ctr=tree(distance)
        w=h*(.162-.127*t)*widths[j%len(widths)]*scale
        ring=[]
        for i in range(n):
            angle=(i+rng.uniform(-.17,.17))*tau/n+phase+2.4*j
            radius=w*(rng.uniform(.83,1.24) if i%2 else rng.uniform(.37,.65))
            hang=w*(rng.uniform(-.37,-.07) if i%2 else rng.uniform(.055,.32))
            ring.append(ctr+g.v(cos(angle)*radius,sin(angle)*radius,hang))
        pitch=(.245-.098*t if not dense else (.162-.061*t)*9/whorls)
        high=tree(min(1.01,distance+pitch))
        upper=[(i,(i+1)%n,n) for i in range(n)]
        lower=[((i+1)%n,i,n) for i in range(n)]
        g.geom(colors[1 if j%3 or t>.77 else 0],ring+[high],upper)
        g.geom(colors[0],ring+[ctr-g.up*(.19*w)],lower)

    return high

def cascade(g):
    rng=random.Random(2904)
    g.frame(1200,'Falls')
    water=['87CEDE','9CCFDE','C3EBF5','DAF5FF']
    # For each ribbon, horizontal travel follows time and the drop follows
    # time squared. A varying lip breaks the sheet into separate curtains.
    def ribbon(x,y,width,h,travel,shade,steps,fan):
        phase=rng.uniform(-pi,pi)
        pts=[];faces=[]
        for j in range(steps+1):
            t=j/steps
            d=t*t
            center=g.v(x+travel*t+.09*sin(8*t+phase),y+fan*t+.115*sin(11*t+phase),h-(h+4.1)*d)
            span=width*(.84+.31*d+.22*sin(14*d+phase))
            for side in [-1,0,1]:
                pts.append(center+g.v(.18*span*abs(side)+.055*sin(23*t+phase+side),span*side,.16*side*sin(18*t)))
            if j:
                for k in [0,1]:
                    a=3*(j-1)+k
                    f=(a,a+3,a+4,a+1)
                    faces.extend([f,f[::-1]])
        g.geom(shade,pts,faces)
    # Use the established source positions and the original random stream
    # for the splash pool so no downstream plant or marker gets re-seeded.
    feeders=[]
    for i in range(60):
        feeders.append((g.rnd(7.7,11),g.rnd(-6,10),g.R.choice(water),g.rnd(.06,.3),g.rnd(.07,.56)))
    for i in range(30):
        g.rock(water[2],(g.rnd(7,12),g.rnd(-4,10),-4.8),(1,1.8,1.5),i)
    for j in range(21):
        y=-7.4+j*.89
        if j in (4,12,17):continue
        h=32.5+1.81*sin(.7*j)
        x=7.87+.52*sin(1.41*j)+rng.uniform(-.12,.16)
        ribbon(x,y,rng.uniform(.33,.75),h,rng.uniform(1.45,2.24),water[j%2],16,rng.uniform(-.7,.7))
        for k in range(2):
            ribbon(x-.24-.18*k,y+rng.uniform(-.41,.41),rng.uniform(.018,.14),h,1.64-.19*k,
                   water[2+(j+k)%2],12,rng.uniform(-.8,.8))
    # Debris fan and fern patches at breaks in the cliff. Keep the art stream
    # local so the vegetation and route in other stations do not move.
    save=g.R.getstate()
    g.R.seed(4922)
    try:
        for j in range(17):
            g.rock(('364143','2A4840','505C52')[j%3],(6.5,-9+1.35*j,33.1),(2.1,2.15,2.48),j)
        for i in range(52):
            side=-1 if i%2 else 1
            y=2+side*rng.uniform(8.5,17)
            x=rng.uniform(9.7,14)
            z=rng.uniform(-3,15)
            a=rng.uniform(1.35,3.2)
            g.rock(('354841','364143','2A4840','505C52')[i%4],(x,y,z),(a*.66,a*1.13,a),i)
            if i%3==1:
                g.rock('567643',(x-.23*a,y,z+.71*a),(a*.65,a,.21*a),i)
                fern(g,rng,g.v(x-.51*a,y,z+.76*a),.71)

        for i in range(13):
            y=-14.3+2.29*i
            x=-rng.uniform(8.8,10.5)
            z=rng.uniform(-1.45,.25)
            g.rock('354841',(x,y,z-.69),(2.11,2.52,1.57),i)
            g.rock('567643',(x+.34,y,z+.36),(1.93,2.45,.43),i)
            for xoff in (.65,1.23):
                fern(g,rng,g.v(x+xoff,y,z+.57),rng.uniform(.45,.94))
        # Rock buttresses support the side ledges down to the plunge pool.
        for i in range(12):
            y=-17+i*3.56
            g.rock(('364143','354841','2A4840')[i%3],(15.15,y,12.8),(4.35,5.48,24.5),i)
        for s in [-1,1]:
            for i in range(5):
                y=2+s*(9.9+i*2.72)
                g.rock('364143',(12.6,y,3.2),(3.78,4.24,14.83),i)
        for i,(y,h) in enumerate([(-4.62,4.33),(.98,.19),(5.37,2.09),(8.57,6.44)]):
            g.rock('354841',(10.6,y,h-1.73),(3.02,2.36,2.17),i)
            g.rock('2A4840',(11.68,y,h-4.6),(3.43,2.71,4.77),i)
            for k in range(6):
                g.rock(water[2+k%2],(8.24+rng.uniform(-.27,.5),y+rng.uniform(-1,1),h+.23),
                       (rng.uniform(.33,.68),.44,rng.uniform(.17,.5)),k)
            # Flat fans of spray follow short parabolic arcs after impact.
            for k in range(13):
                source=g.v(8.39,y+rng.uniform(-1.21,1.21),h+.18)
                velocity=g.v(-rng.uniform(.63,1.81),rng.uniform(-1.72,1.72),rng.uniform(.5,3.12))
                pts=[];faces=[]
                for j in range(6):
                    t=j*.185
                    point=source+velocity*t-g.up*4.905*t*t
                    radius=(.096-.014*j)*rng.uniform(.4,1.8)
                    pts.extend([point-g.fwd*radius,point+g.fwd*radius])
                    if j:
                        a=j*2
                        q=(a-2,a,a+1,a-1)
                        faces.extend([q,q[::-1]])
                g.geom(water[2+k%2],pts,faces)
    finally:g.R.setstate(save)
    # Elongated drops over the aerated lower part of the water.
    for i in range(240):
        x,y,color,w,l=feeders[i%60]
        c=g.v(x-rng.uniform(.08,.49),y+rng.uniform(-.18,.18),rng.uniform(-3.9,5.4))
        size=.2*w
        d=.33*l
        g.geom(color,[c+g.up*d,c+g.right*size,c+g.fwd*size,c-g.right*size,c-g.up*d],
               [(0,1,2),(0,2,3),(0,3,1),(4,2,1),(4,3,2),(4,1,3)])
    # Brass sluice guides clear the entire gate stroke and rotor.
    for y in (-1.39,1.09):
        g.box(g.navy,(6.47,y,.80),(.23,.125,1.60))
        g.box(g.gold,(6.47,y,1.625),(.24,.14,.05))
    g.box(g.cedar,(6.47,-.15,1.55),(.225,2.54,.11))

def fern(g,rng,p,size):
    for i in range(8):
        a=tau*(i+rng.uniform(-.23,.23))/8
        d=g.v(cos(a),sin(a),0);side=g.v(-sin(a),cos(a),0)
        length=size*rng.uniform(.61,1.1)
        tip=p+length*(d+.32*g.up)
        elbow=p+length*(.4*d+.62*g.up)
        g.geom('739456' if i%2 else '426A51',[p,elbow-side*.082*length,tip,elbow+side*.082*length,elbow+.034*g.up],
            [(j,(j+1)%4,4) for j in range(4)]+[(4,(j+1)%4,j) for j in range(4)])
