"""Optional trails. The original meshes and all checkpoint gates stay intact.
A fork is joined by the exact shared edge of the primary trail at both ends.
"""
import numpy as np
from math import sin,cos,tau
import random,crossings

# CP segment, side, maximum lateral separation in metres, vertical excursion.
trails={11:(1,39,4.7),14:(-1,30,2.4),25:(1,32,2.3)}
wild={9,10,11,13,14,15,16,17,18,19,21,22,25,26,29,30}
# Retain every original orange pin on the last two snow saddles.
snowfield={27,28}
begin,end=40,260
landing=9

def fork(i):
    return i//300 in trails and begin-7<=i%300<=end+7

def raw(i):
    return i//300 in wild and 10<i%300<290

def track(route,cp):
    side,reach,rise=trails[cp]
    row=route[cp*300+begin:cp*300+end+1]
    u=np.clip((np.arange(len(row))-landing)/(end-begin-2*landing),0,1)
    bulge=np.sin(np.pi*u)**2
    bulge[[0,-1]]=0
    gap=reach*bulge*(1+.24*np.sin(tau*u)+.13*np.sin(tau*3*u+cp))
    level=rise*bulge*(1+.39*np.cos(tau*2*u+cp))
    width=3.42+.27*np.sin(tau*5*u+.5*cp)+.14*np.cos(tau*9*u)
    right=np.column_stack((row[:,6],-row[:,5],np.zeros(len(row))))*side
    foot=row[:,[1,3,2]].copy();foot[:,2]+=level
    inner=foot+right*(row[:,7]+gap)[:,None]
    outer=inner+right*width[:,None]
    return inner,outer,right,gap

def install(park):
    v=park.v;up=park.up
    for cp,(side,reach,rise) in trails.items():
        inner,outer,right,gap=track(park.P,cp)
        park.M=np.eye(3);park.O=np.zeros(3)
        park.group='Byway%02d'%cp
        def strip(a,b,sign,col):
            pts=np.stack((a,b),axis=1).reshape(-1,3)
            faces=[]
            for i in range(0,len(pts)-2,2):
                faces.extend([(i,i+1,i+2)[::sign],(i+1,i+3,i+2)[::sign]])
            park.geom(col,pts,faces)
        strip(inner,outer,side,'776D61' if cp<15 else 'A6BDCE')
        # Tuck both sides into the hillside. The inside toe never crosses
        # into the original walk. A bevel is widest where the trails diverge.
        park.group='Berm%02d'%cp
        far=outer+right*2.9-up*1.66
        strip(outer,far,side,'73766A')
        strip(far,outer+right*14-up*38,side,'73766A')
        blend=np.minimum(1,gap*.132)[:,None]
        toe=inner-right*(.28*gap[:,None])-up*(.11+blend*8)
        strip(inner,toe,-side,'73766A')
        strip(toe,toe-up*32-right*(.41*gap[:,None]),-side,'73766A')
        # A graded stone bank returns the spur to the original hillside.
        # This sits below the landing. The only level entry is the shared seam.
        for i,step in [(0,-1),(-1,1)]:
            a=outer[i];b=far[i];c=outer[i]+right[i]*14-up*38
            along=v(-right[i,1],right[i,0],0)*side*step
            last=inner[i]
            for length,drop in [(1.5,.86),(4.6,4.7),(7.1,12.3),(9.2,29.9)]:
                r=inner[i]+along*length-up*(drop+.46)
                q=r+right[i]*(3.66-.184*length)
                edge=q+right[i]*3-up*1.36
                foot=q+right[i]*10-up*38
                park.geom('73766A',[a,b,c,q,edge,foot,r,last],
                    [face[::side*step] for face in [(0,1,4,3),(1,2,5,4),(7,0,3,6)]])
                a,b,c,last=q,edge,foot,r
        rng=random.Random(3321+cp)
        park.group='Flora%02d'%cp
        rock=['435450','545B54','625D50'] if cp==11 else ['7493AE','BBD1DF','DAECF4']
        for i in range(11,len(outer)-10,2):
            if rng.random()<.19:continue
            sign=rng.choice([-1,1]);s=rng.uniform(.32,1.31)
            if sign<0 and gap[i]<2.5:continue
            p=(inner[i] if sign<0 else outer[i])+sign*right[i]*(s*.71+.051)-up*s*.26
            for j in range(rng.choice([1,1,2])):
                h=rng.uniform(.72,1.37)*s
                along=v(-right[i,1],right[i,0],0)
                q=p+along*rng.uniform(-.67,.63)
                pts=[q+right[i]*(s*cos(tau*k/5))+along*h*sin(tau*k/5)-up*s*.78 for k in range(5)]
                pts.extend([q+right[i]*(s*.56*cos(tau*k/3))+along*h*.71*sin(tau*k/3)+up*h*rng.uniform(.42,1.20) for k in range(3)])
                park.geom(rng.choice(rock),pts,[(0,1,5),(1,2,6,5),(2,3,6),(3,4,7,6),(4,0,5,7),(5,6,7)])
        # Slightly wider bands identify the two junctions.
        # Twin amber blazes mark the loop, single orange poles mark the
        # primary. These are outside the standing envelope.
        park.group='Guides%02d'%cp
        for i in range(4,len(outer)-2,10):
            base=outer[i]-.218*right[i];axis=right[i]
            for high in (.78,1.03):park.box('FFCC7B',base+up*high,(.168,.168,.164 if i in (4,214) else .117))
            park.box('193643',base+up*.557,(.102,.102,1.114))
        # Reuse the two wide-band posts as the feet for the diagrams.
        # The last post is six samples in from the upper mouth, not four.
        for i,d in [(4,1),(214,-1)]:
            a=outer[i]-.218*right[i]
            along=v(-right[i,1],right[i,0],0)*side*d
            axis=right[i]*side*d
            park.beam('193643',a+up,a+up*1.97,.097)
            # A diagram, visible from either end. White main, amber bypass.
            for turn in (1,-1):
                ax=axis*turn;fwd=along*turn
                center=a+right[i]*.091+up*1.606
                if turn==1:park.box('193643',center,(1.31,.112,.776),[axis,along,up])
                p=center-fwd*.064-ax*(.315*side*d*turn)
                park.beam('F2F6F8',p-up*.29,p+up*.29,.035)
                way=[p-up*.23,p+right[i]*.51-up*.11,p+right[i]*.51+up*.11,p+up*.23]
                for q,r in zip(way,way[1:]):park.beam('FF691D',q,r,.054)
                for s in [-1,1]:
                    park.beam('F2F6F8',p+up*.303,p+up*.197+axis*.09*s,.032)

def stones(park):
    rng=random.Random(8271)
    for cp in sorted(wild):
        for j in range(16,288,3):
            i=cp*300+j
            # Keep both mouths and their entire flanks empty.
            side=-trails[cp][0] if fork(i) else rng.choice((-1,1))
            if crossings.occupied(i):side=-crossings.sites[cp][0]
            park.frame(i,'Flora%02d'%cp)
            edge=park.P[i,7]
            for k in range(rng.choice([1,2,3])):
                size=rng.uniform(.12,.59)
                x=side*max(1.43+size*1.39,edge+rng.uniform(-.8,.58))
                y=rng.uniform(-1.4,1.4)
                z=-.047-max(0,abs(x)-edge)*.23
                col=rng.choice(['435450','545B54','625D50'] if i<4400 else ['7493AE','BBD1DF','DAECF4'])
                # Irregular five-sided, half buried slab, 8 triangles.
                pts=[]
                for a in range(5):
                    r=size*rng.uniform(.72,1.18)
                    pts.append(park.v(x+r*cos(tau*a/5),y+r*sin(tau*a/5),z-size*.92))
                pts.extend([park.v(x+size*.54*cos(tau*a/3),y+size*.54*sin(tau*a/3),z+size*rng.uniform(.15,.77)) for a in range(3)])
                park.geom(col,pts,[(0,1,5),(1,2,6,5),(2,3,6),(3,4,7,6),(4,0,5,7),(5,6,7)])
