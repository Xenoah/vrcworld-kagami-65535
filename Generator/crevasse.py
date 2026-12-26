"""A pair of layered ice walls. Keep the complete landing and shoulder
polyline at the top. All geometry is visual and uses the existing ice atlas.
"""
from math import sin,cos
import numpy as np
import random


def wall(park,sign,edge):
    # These six points are the final, world-space approach vertices. Work
    # in the bridge frame only while placing the folded bands below them.
    transform=park.M
    origin=park.O
    row=(np.asarray(edge)-origin)@transform
    assert (np.diff(row[:,0])>0).all()
    assert np.max(np.abs(row[:,1]-sign*4.65))<1e-6
    steps=[6,6,6,9,5]
    rng=random.Random(2204+sign)
    cols=[]
    for j,count in enumerate(steps):
        for k in range(count):
            t=(k+(rng.uniform(-.21,.21) if k else 0.))/count
            cols.append((1.-t)*row[j]+t*row[j+1])
    cols.append(row[-1])
    # Local elevation of the lip changes with the section. The projection
    # stops at the trail edge, never above the flat four-metre approach.
    lip=[]
    for i,(x,y,h) in enumerate(cols):
        w=min(1.,max(0.,(abs(x)-2.12)*.74))
        phase=sign*1.73
        shape=.49+.29*sin(.93*x+phase)+.17*sin(2.57*x-.3)+rng.uniform(-.14,.14)
        ridge=w*(.45+1.68*shape)
        z=max(h-.18,min(h+ridge+abs(x-1.)*.49,2.82*shape-.39))
        if w==0:z=h-.13-.062*cos(1.65*x+phase)
        lip.append((x,y,z,w,shape,rng.uniform(-.065,.065)))
    palette=('BBD1DF','9BCADA','6EA6BC','9ACBDD','7CAABA',
             'AAD9E3','5797AC','396A88','274A6B','152F4E')
    rows=[]
    for j,depth in enumerate((0,.22,.49,.95,1.41,1.77,3.35,6.45,10.25,27.6)):
        line=[]
        for i,(x,y,crest,w,shape,shear) in enumerate(lip):
            # Keep x fixed within a column. Both sides narrow towards the
            # blue shadow below. The undercut differs on the two banks.
            drop=depth*(1.+.087*sin(x*.87+sign)+.044*cos(x*2.13))
            if j>=2:drop+=.045*sin(.9*x+j*.94)
            nose=.085+.12*w+.84*w*max(0.,shape)
            inset=nose+(.12+.23*w)*sin(1.24*j+x*1.53+sign)+shear
            if j==0:inset=.105
            elif j==1:inset=nose+.1
            elif j>=5:inset+=.028*depth
            line.append(origin+transform@park.v(x,y-sign*max(.057,inset),crest-drop))
        rows.append(line)
    old_group=park.group
    park.group='IceCut17'
    park.M=np.eye(3);park.O=np.zeros(3)
    # Use a fan at each of the five original edges. Do not split the
    # original boundary or leave any unmatched vertices on its neighbours.
    pts=list(edge)+rows[0]
    start=len(edge)
    tris=[]
    for j,n in enumerate(steps):
        m=start+n//2
        tris.append((j,j+1,m))
        for i in range(start,start+n):
            tris.append((j if i<m else j+1,i+1,i))
        start+=n
    park.geom(palette[0],pts,[tri[::-sign] for tri in tris])
    for j in range(1,len(rows)):
        a=len(rows[j])
        faces=[]
        for k in range(a-1):
            if (k+j)%3==1:faces.extend(((k,k+1,k+a),(k+1,k+a+1,k+a)))
            else:faces.extend(((k,k+1,k+a+1),(k,k+a+1,k+a)))
        park.geom(palette[j],rows[j-1]+rows[j],[tri[::-sign] for tri in faces])
    park.M=transform;park.O=origin;park.group=old_group
