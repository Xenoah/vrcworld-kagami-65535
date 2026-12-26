"""Alpine species, eroded meadow terraces and glacial strata.
The shared KAG1 coordinate system is station-relative X/right, Y/front, Z/up.
This module uses independent seeds so decoration cannot alter the path.
"""
from math import sin,cos,tau,pi
import random
import numpy as np

def serac(emit,a,b,r,t,k):
    # Slightly offset rings suggest broken ice with compressed bands.
    rng=random.Random(5199+k)
    n=7
    angles=[tau*(i+rng.uniform(-.21,.21))/n+.7*k for i in range(n)]
    radii=[rng.uniform(.81,1.17) for _ in angles]
    slope=rng.uniform(-.43,.7)
    q=rng.uniform(.43,.75)
    previous=None
    for j,h in enumerate([0,q-.018,q,1]):
        center=a*(1-h)+b*h
        ring=[]
        for angle,rad in zip(angles,radii):
            f=angle+.125*h
            width=(r*(1-h)+t*h)*rad
            dz=(slope*width*cos(f)+rng.uniform(-.45,.58)) if j==3 else .24*sin(2*angle+k)
            p=center+np.array([width*cos(f),width*sin(f),dz])
            # Blunt fragments break unevenly but the crest must not fold
            # back through the narrow, pale compression seam below it.
            if j==3:p[2]=max(p[2],previous[len(ring)][2]+.105)
            ring.append(p)
        if previous:
            for i in range(n):
                m=(i+1)%n
                col=('#2C627C','#5CABC5','#438AA9','#6EC5D9')[(i+k)%4] if j==1 else '#ACECF0' if j==2 else ('#84CDD9','#9AD5E3','#BEE5EF')[(i+k)%3]
                emit(col[1:],[previous[i],previous[m],ring[m],ring[i]],[(0,1,2,3)])
        previous=ring
    top=[p+np.array([.035,-.033,.11]) for p in ring]
    emit('E7F6FC',ring+top,[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]+[list(range(n,2*n))])

def decorate(park):
    P=park.P
    v=park.v;emit=park.geom
    seed=random.Random(823741)
    u=seed.uniform
    # Shared-coordinate grid following the road, with a graded return at each end.
    for cp in [8,16]:
        idx=cp*300
        park.frame(idx,'Meadow' if cp==8 else 'Glacier')
        inv=park.M.T
        def across(i,x):
            row=P[idx+i]
            q=row[[1,3,2]]-park.O+x*np.array([row[6],-row[5],0])
            return inv@q
        for side in [-1,1]:
            cols=[-.12,.5,1.4,2.7,4.5,7,10,14,19,25,32,41,51]
            rows=list(range(-34,36))
            grid=[]
            for i in rows:
                edge=P[idx+i,7]
                fade=min(1,(i-rows[0])/9,(rows[-1]-i)/9)
                row=[]
                for j,x in enumerate(cols):
                    p=across(i,side*(edge+x))
                    phase=.15*i+side*1.78
                    if cp==8:
                        h=(.19*x+min(1,x*.28)*(.44*sin(i*.49+x*.31)+.92*sin(phase+.29*x))
                           +max(0,x-7)*(.17+.12*sin(phase*1.61)) +u(-.11,.11))
                        h-=max(0,x-32)**1.47
                    else:
                        h=-.5*x-.18*x*sin(phase)+u(-.28,.28)
                        if j in (4,5):h-=4.6
                        if j>5:h+=u(2.2,6.6)
                    p[2]+=(-.065 if j==0 else h*fade-(1-fade)*x*1.72)
                    row.append(p)
                grid.append(row)
            for k in range(len(rows)-1):
                for j in range(len(cols)-1):
                    quad=[grid[k][j],grid[k][j+1],grid[k+1][j+1],grid[k+1][j]]
                    if cp==8:color=['768541','8B934E','77884A'][int(1.5+1.37*sin(.37*k+.6*j))]
                    else:color=('24586C' if j in [3,4] else '73C3D3' if j==5 else 'DCEFF6')
                    emit(color,quad,[(0,1,2,3)[::side]])
            if cp==16:
                for i in range(-16,17):
                    if i%4==0:continue
                    edge=P[idx+i,7]
                    q=across(i,(edge+u(.58,1.35))*side)
                    for j in range(3):
                        a=q+v(u(-.23,.23),u(-.67,.67),-.64)
                        b=a+v(.21*side,u(-.25,.25),u(.74,1.46))
                        serac(emit,a,b,u(.16,.36),u(.08,.22),400+i*6+j+501*side)
                continue
            # Scatter on a triangle of the actual terrace rather than an arbitrary height.
            def on_ground():
                k=seed.randrange(20,50)
                j=seed.choices(range(1,10),weights=[1,1,2,2,2,3,3,3,1])[0]
                a,b,c,d=grid[k][j],grid[k][j+1],grid[k+1][j+1],grid[k+1][j]
                if side<0:a,b,c,d=d,c,b,a
                if seed.random()<.5:b=d
                r,s=seed.random(),seed.random()
                if r+s>1:r,s=1-r,1-s
                return a+r*(b-a)+s*(c-a)
            for i in range(1010):
                base=on_ground()
                h=u(.24,.85)
                # Lean and color are correlated so the wind reads in bands.
                lean=.58+.35*sin(.72*base[1]+base[0]*.83)
                palette=['536833','98A34E','C4AB52','DDC173']
                for j in range(4):
                    p=base+v(u(-.27,.27),u(-.27,.27),-.13)
                    a=u(0,tau)
                    width=u(.024,.062)*v(cos(a),sin(a),0)
                    end=p+v(h*lean+u(-.09,.09),u(-.18,.17),h*u(.61,1.27))
                    bend=(p+end)*.5+v(-.09,0,.093)
                    emit(seed.choice(palette),[p-width,p+width,bend+.56*width,bend-.56*width,end],[(0,1,2,3),(3,2,4)])
                if i%4==0:
                    bud=base+v(h*lean*.78,0,h*1.18)
                    emit('536833',[base-v(.021,0,.07),base+v(.021,0,-.07),bud],[(0,1,2)])
                    tone=seed.choice(['FFE1B1','F9AE47','A797D9','FFE1B1'])
                    for j in range(5):
                        a=tau*j/5
                        d=v(cos(a),sin(a),.34)
                        width=.026*v(-sin(a),cos(a),0)
                        emit(tone,[bud,bud+.088*d-width,bud+.089*d+width],[(0,1,2)])
                    emit('DF8730',[bud+v(.024*cos(a),.024*sin(a),.018) for a in (0,2.1,4.2)],[(0,1,2)])
            # Finer blades grow in streaks near the footpath. They are batched by
            # colour with the other meadow plants and culled together beyond 180 m.
            for i in range(2980):
                k=seed.randrange(29,42) if i%3 else seed.randrange(19,48)
                j=seed.choices(range(1,7),weights=[2,3,5,5,3,2])[0]
                p,q,t=grid[k][j],grid[k][j+1],grid[k+1][j+(side>0)]
                a,b=u(0,1),u(0,1)
                if a+b>1:a,b=1-a,1-b
                base=p+(q-p)*a+(t-p)*b
                h=u(.19,.57)
                lean=.33+.18*sin(base[1]*1.42+.6*base[0])
                for leaf in range(3):
                    point=base+v(u(-.085,.085),u(-.085,.085),-.063)
                    across_leaf=v(u(.014,.044),u(-.028,.028),0)
                    tip=point+v(lean*h+u(-.15,.19),u(-.16,.12),h*u(.67,1.3))
                    emit(seed.choice(palette),[point-across_leaf,point+across_leaf,tip],[(0,1,2)])
                if i%10==0:
                    bud=base+v(.085,.032,h*1.33)
                    width=v(.014,.014,0)
                    emit('536833',[base-width,base+width,bud],[(0,1,2)])
                    shade=seed.choice(['A797D9','F7A68D','FFE1B1','C29EE1'])
                    for j in range(5):
                        a=tau*j/5;d=v(cos(a),sin(a),.35)
                        width=.042*v(-sin(a),cos(a),0)
                        emit(shade,[bud,bud+.093*d-width,bud+.093*d+width],[(0,1,2)])
                    emit('DF8730',[bud+v(.033*cos(a),.033*sin(a),.029) for a in (0,2.1,4.2)],[(0,1,2)])
