"""Side trails for two optional, reversible crossings. The straight landings
and edge widths are also the source for the Unity control frames and cameras.
Generator coordinates are east, north, up. Routes retain the original CP gates.
"""
import numpy as np
from math import sin,cos,tau
import random

# Segment, side, offset, vertical ladder height, half-span of the ice bridge
sites={17:(-1,44.,0.,4.65),19:(1,38.,7.2,0.)}
def occupied(i):return i//300 in sites and 32<=i%300<=268

def track(route,cp):
    side,reach,lift,span=sites[cp]
    q=route[cp*300+40:cp*300+261]
    mid=110
    z=np.array([0.,0.,1.])
    along=np.array([q[mid,5],q[mid,6],0.])
    along/=np.linalg.norm(along)
    across=np.cross(along,z)
    lateral=np.column_stack([q[:,6],-q[:,5],np.zeros(len(q))])
    n=np.arange(len(q))-mid
    # Join the main trail at nine consecutive edges at both ends.
    s=np.minimum(1,abs(n)/101)
    offset=reach*(1+np.cos(np.pi*s))*.5
    width=3.78+.26*np.sin(n*.117+.5*cp)
    inner=q[:,[1,3,2]]+side*(q[:,7]+offset)[:,None]*lateral
    outer=inner+side*width[:,None]*lateral
    origin=(inner[mid]+outer[mid])*.5
    # A straight, level landing extends 7 m behind each lip.
    result=[]
    cut=2 if span else 0
    for d in (-1,1):
        ii=np.where(d*n>=cut)[0]
        t=abs(n[ii])-cut
        f=np.clip((t-3)/19,0,1)
        f=(f*f*(3-2*f))[:,None]
        base=origin+d*(span+2.34*t)[:,None]*along
        ramp=np.maximum(t-3,0)
        height=origin[2]+d*lift*.5+(ramp/(101-cut-3))*(q[mid+d*101,2]-origin[2]-d*lift*.5)
        edge=[]
        for k,src in [(-1,inner),(1,outer)]:
            a=f*src[ii]+(1-f)*(base+2.12*side*k*across)
            a[:,2]=np.where(abs(n[ii])>=101,q[ii,2],height)
            edge.append(a)
        result.append(tuple(edge))
    return origin,across,along,result

def install(park):
    for cp,(side,_,lift,span) in sites.items():
        origin,r,f,parts=track(park.P,cp)
        up=park.up
        rng=random.Random(964+cp)
        park.M=np.eye(3);park.O=np.zeros(3)
        ice=cp==17
        for name,(a,b) in zip(('A','B'),parts):
            def strip(a,b,sign,shade):
                pt=np.stack([a,b],axis=1).reshape(-1,3)
                faces=[]
                for k in range(0,len(pt)-2,2):
                    faces.extend([(k,k+1,k+2)[::sign],(k+1,k+3,k+2)[::sign]])
                park.geom(shade,pt,faces)
            park.group='Pass%d%s'%(cp,name)
            strip(a,b,side,'BBD1DF' if ice else '918A79')
            out=(b-a)/np.linalg.norm(b-a,axis=1)[:,None]
            park.group='Rampart%d'%cp
            # Sloping berms sit under each exposed edge. The inner toe stops
            # before the trail when the two surfaces share a common edge.
            ids=np.arange(len(a))
            if name=='B':ids=ids[::-1]
            # Fan the scree across the true gap to the main climb. A
            # nearly vertical curtain would leave a trench here. At the
            # landing both edges stay exactly flush with the main trail.
            height=.13+.075*np.sin(ids*.51)
            sep=sites[cp][1]*.5*(1-np.cos(np.pi*np.maximum(0,ids-9)/101))
            spread=.257+.046*np.cos(ids*.21)+.026*np.cos(ids*.66)
            e=a-out*(sep*spread)[:,None]-up*(height+sep*(.184+.033*np.sin(ids*.29)))[:,None]
            toe=a-out*(sep*.79)[:,None]-up*(1.7+sep*.68)[:,None]
            ridge=1.02*np.sin(ids*.133)+.74*np.cos(ids*.388)+.33*np.sin(ids*1.07)
            noise=ridge*np.clip((len(a)-ids-4)/8,0,1)
            g=b+out*(3.37+noise+.58*np.sin(ids*.33))[:,None]-up*(1.02-.37*noise)[:,None]
            stone='7398AD' if ice else '595958'
            strip(a,e,-side,stone)
            # Fold the shoulder itself. A ridge vertex belongs to both adjacent
            # panels, so neither an open bottom nor an overlapping cap is visible.
            # Two raised sections replace each former four-triangle wedge.
            spine = {}
            for j in range(10,len(a)-6,4):
                if j%5==0:continue
                k=j if name=='A' else len(a)-1-j
                amount=.81+.41*cos(j*.88)+.25*sin(j*.37)
                for q,scale in ((k,1.),(k+1,.65+.28*sin(j*.57))):
                    t=.53+.18*sin(q*.36)+.067*cos(q*1.2)
                    spine[q]=b[q]+(g[q]-b[q])*t+up*amount*scale
            pts=list(b)+list(g)
            index={q:len(pts)+i for i,q in enumerate(spine)}
            pts.extend(spine.values())
            faces=[]
            for i in range(len(b)-1):
                # Split a panel on its existing outer-to-inner diagonal.
                j=i+1
                u,v=i+len(b),j+len(b)
                left=[(i,index[i],j),(index[i],u,j)] if i in index else [(i,u,j)]
                right=[(u,v,index[j]),(u,index[j],j)] if j in index else [(u,v,j)]
                if i in index and j in index:
                    # Follow the high crest through the panel instead of
                    # cutting across its base with the old diagonal.
                    left=[(i,index[i],j),(index[i],index[j],j)]
                    right=[(index[i],u,index[j]),(u,v,index[j])]
                faces.extend(tri[::side] for tri in left+right)
            park.geom(stone,pts,faces)
            strip(g,g+out*(13+2.84*noise)[:,None]-up*39,side,stone)
            strip(e,toe,-side,stone)
            park.group='Guides%d'%cp
            for j in range(5,len(a)-3,10):
                k=j if name=='A' else -1-j
                p=b[k]-out[k]*.182
                park.box('193643',p+up*.614,(.119,.119,1.228))
                for h in (.78,1.0,1.22):
                    park.box('97F6EB',p+up*h,(.16,.16,.116))
                # A ladder silhouette marks the entrance from both directions.
                if j==5:
                    x=out[k]
                    y=np.cross(up,x)
                    p=p+up*1.77
                    park.box('193643',p,(.77,.13,1.12),[x,y,up])
                    for d in (-1,1):
                        center=p+y*.080*d
                        for sign in (-1,1):park.box('FFCC7B',center+x*.16*sign,(.052,.03,.851),[x,y,up])
                        for z in np.linspace(-.31,.31,5):
                            park.box('F2F6F8',center+up*z,(.27,.033,.043),[x,y,up])
        park.M=np.column_stack((r,f,up));park.O=origin
        park.group='Cross%d'%cp
        box=park.box;beam=park.beam;tube=park.tube;v=park.v
        silver='CFDEE4';rubber='283A43';rope='FA7E25';clip='FFD276'
        if ice:
            # Three interlocked aluminium ladder sections, doubled across
            # the span. In Unity a separate collider covers the rung gaps.
            for x in (-.322,.322):
                for j in range(3):
                    center=(j-1)*span*2/3
                    for dx in (-.285,.285):
                        box(silver,(x+dx,center,-.063),(.060,3.098,.122))
                    for i in range(10):
                        y=center+(i-4.5)*.31
                        box(silver,(x,y,-.033),(.539,.064,.052))
                        box(rubber,(x,y,-.006),(.39,.039,.012))
                for y in (-1.55,1.55):
                    for dx in (-.285,.285):
                        box(rubber,(x+dx,y,-.078),(.075,.39,.094))
                        for t in (-.14,.14):box(clip,(x+dx,y+t,-.071),(.086,.042,.13))
            for side in (-1,1):
                x=side*.772
                for y in (-span,span):
                    tube(silver,(x,y,-.25),(x,y,1.22),.035,n=6)
                    box(rope,(x,y,1.079),(.095,.095,.17))
                    tube(rubber,(x,y,-.19),(x,y,.19),.066,n=6)
                    anchor=(side*1.91,y*1.51,.02)
                    beam(rope,(x,y,1.10),anchor,.027)
                    tube(silver,anchor,np.array(anchor)+up*.22,.055,n=6)
                for h in (.58,1.12):
                    chain=[v(x,s*span,h-.148*(1-s**2)) for s in np.linspace(-1,1,10)]
                    for a,b in zip(chain,chain[1:]):beam(rope,a,b,.026)
            # Contrasting chasm walls with sheared blue layers and splintered lips.
            park.group='IceCut17'
            for d in (-1,1):
                xs=np.linspace(-14,14,29)
                previous=None
                for j,(depth,color) in enumerate([(0,'D4E7EF'),(.51,'9ACBDD'),(1.7,'7CAABA'),
                        (2.04,'AAD9E3'),(3.87,'5797AC'),(7.4,'396A88'),(11.5,'274A6B'),(28.,'152F4E')]):
                    row=[]
                    for x in xs:
                        t=max(0,min(1,(abs(x)-2.12)*.32))
                        h=-depth*(1+.1*sin(x*.845+depth*.2))-.07-t*rng.uniform(.1,1.6)
                        offset=t*rng.uniform(-.89,.85)+min(1.,depth*.38)*rng.uniform(-.87,.57)
                        row.append(v(x,d*(span+offset),h))
                    if previous is not None:
                        park.geom(color,previous+row,[(j,j+1,j+30,j+29)[::-d] for j in range(28)])
                    previous=row
                for x in (-12,-9,-6,-4,4,6,9,12):
                    p=v(x,d*(span+2.47),-1.59)
                    park.rock(rng.choice(['BBD1DF','6EA6BC','9BCADA']),p,(1.6,3,rng.uniform(1.7,3.2)),1)
        else:
            base=-lift*.5
            # A single bolted flight with hand extensions above the upper lip.
            for d in (-1,1):
                x=.42*d
                box(silver,(x,-.38,.61),(.078,.115,lift+1.22))
                for z in np.linspace(base+.33,-base-.31,6):
                    box(rubber,(x,-.18,z),(.12,.37,.069))
                    box(silver,(x,-.055,z),(.205,.055,.227))
                    tube(clip,(x,-.132,z),(x,-.075,z),.038,n=6)
                box(rope,(x,-.38,-base+.79),(.096,.129,.75))
                beam(silver,(x,-.38,-base+1.19),(x,.74,-base+1.19),.074)
                beam(silver,(x,.74,-base+1.19),(x,.74,-base),.074)
            for i in range(24):
                z=base+(i+.5)*.3
                tube(silver,(-.4,-.38,z),(.4,-.38,z),.029,n=7)
                box(rubber,(0,-.38,z+.026),(.55,.04,.011))
            for d in (-1,1):
                for h in (.12,1.02):
                    beam(rope,(d*.51,.106,-base+h),(d*2.01,.106,-base+h),.039)
                beam(silver,(d*2,.106,-base),(d*2,.106,-base+1.1),.07)
            park.group='Scarp19'
            # Curved, fractured escarpment. Keep the central ladder clear.
            for j in range(11):
                a=j-5
                x=2.02*a
                y=1.5+max(0,abs(a)-1)*.43
                height=lift*.5-.08 if abs(a)<2 else lift*.5+.37*abs(a)
                if abs(a)>1:height+=rng.uniform(.28,2.9)
                box(rng.choice(['575852','767065','605F5C']),(x,y,-17), (2.18,2.95,34+2*height))
                if abs(a)>1:
                    for k in range(6):
                        p=v(x+rng.uniform(-.51,.5),y-1.55,rng.uniform(-4,height))
                        park.rock(rng.choice(['575852','767065','474F52']),p,(1.34,1.61,rng.uniform(1.1,2.77)),k)
            # The centre slab backs the fixings without protruding at the top.
            box('575852',(0,.068,-.036),(4.24,.136,lift-.072))
            # Fold the cliff face around the standoffs. Leave a recessed
            # centre for the anchor plates, with ledges and narrow snow seams.
            rng=random.Random(13591)
            previous=None
            for j in range(14):
                band=[]
                for x in np.linspace(-3.58,3.58,14):
                    shade=min(1,max(0,(abs(x)-.56)*1.49))
                    z=base+.025+(lift-.05)*j/13
                    if j not in (0,13):z+=.164*sin(1.58*x+.37*j)+rng.uniform(-.135,.135)
                    y=-.022-shade*(.094+.054*sin(x*3+j*.98)+rng.uniform(.004,.092))
                    if j==13:y=-.005
                    band.append(v(x+rng.uniform(-.108,.108),y,z))
                if previous is not None:
                    for i in range(13):
                        color=rng.choice(['575852','605F5C','767065'] if j%3 else ['474F52','575852'])
                        park.geom(color,[previous[i],previous[i+1],band[i+1],band[i]],[(0,1,2,3)])
                        if i not in (5,6,7) and j in (3,7,10,13) and rng.random()>.27:
                            p=band[i];q=band[i+1]
                            tip=(p+q)*.5+v(-.08,-.084,-.048 if j!=13 else -.012)
                            park.geom('BBD1DF',[p,q,tip,p-up*.076,q-up*.04],[(0,2,1),(0,3,2),(3,4,2),(2,4,1)])
                previous=band
