"""Optional trails. The original meshes and all checkpoint gates stay intact.
A fork is joined by the exact shared edge of the primary trail at both ends.
"""
import numpy as np
from math import sin,cos,tau
import random

# CP segment, side, maximum lateral separation in metres, vertical excursion.
trails={11:(1,39,4.7),14:(-1,30,2.4),25:(1,32,2.3)}
wild={9,10,11,13,14,15,16,17,18,19,21,22,25,26,29,30}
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
        for i in [0,-1]:
            q=outer[i];r=inner[i];b=far[i]
            park.geom('73766A',[r,q,b,b-up*34,r-up*34],[(0,1,2,3,4)[::(-side if i==0 else side)]])
        # Twin amber blazes mark the loop, single orange poles mark the
        # primary. These are outside the standing envelope.
        park.group='Guides%02d'%cp
        for i in range(4,len(outer)-2,10):
            base=outer[i]-.218*right[i];axis=right[i]
            for high in (.78,1.03):park.box('FFCC7B',base+up*high,(.153,.153,.117))
            park.box('193643',base+up*.557,(.102,.102,1.114))
        for i,d in [(4,1),(-5,-1)]:
            a=outer[i]-.226*right[i]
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
                for q,r in zip(way,way[1:]):park.beam('FFCC7B',q,r,.032)
                for s in [-1,1]:
                    park.beam('F2F6F8',p+up*.303,p+up*.197+axis*.09*s,.032)

def stones(park):
    rng=random.Random(8271)
    for cp in sorted(wild):
        for j in range(16,288,3):
            i=cp*300+j
            # Keep both mouths and their entire flanks empty.
            side=-trails[cp][0] if fork(i) else rng.choice((-1,1))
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
