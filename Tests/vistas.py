"""Scan surroundings at eye level with Blender's BVH, before all shading.
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tests/vistas.py
"""
import sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0,str(Path.cwd()/'Tests'))
from sightlines import scene

def tree():
    points=[];cells=[];index=[];start=0
    for name,p,f in scene('Park.bytes'):
        points.append(p)
        cells.append(f+start)
        start+=len(p)
        index.append(np.full(len(f),name.startswith('Cloud'),bool))
    locator=BVHTree.FromPolygons(np.concatenate(points),np.concatenate(cells),all_triangles=True)
    imap=np.concatenate(index)
    print('triangle count',len(imap),flush=True)
    return locator,imap

def fan(heights,step):
    yaw,pitch=np.meshgrid(np.deg2rad(np.arange(0,360,step)),np.deg2rad(heights))
    return 14000*np.stack((np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)),axis=-1)

def scan(route,every=50):
    loc,imap=tree()
    step=4
    rays=fan(np.arange(-25,5,3),step)
    span=18
    width=rays.shape[1]
    scores=[]
    for mark in range(8900,23000,every):
        if min(mark%750,750-mark%750)<55:continue
        p=route[round(mark/2.5),1:4]+[0,1.6,0]
        cloudy=np.zeros(rays.shape[:2],float)
        near=cloudy.copy()
        for i,row in enumerate(rays):
            for j,ray in enumerate(row):
                _,_,ident,metres=loc.ray_cast(p,ray,14000.)
                if ident is not None:
                    cloudy[i,j]=imap[ident]
                    near[i,j]=metres<18.
        score=cloudy.mean(0)-.25*near.mean(0)
        total=sum(np.roll(score,i) for i in range(-span//2,span//2+1))/(span+1)
        j=total.argmax()
        scores.append((round(float(total[j]),4),mark,int(j*step),round(float(p[1])+5649-1.6,1)))
    print('locations',len(scores),'rays',len(scores)*rays.size//3,flush=True)
    assert len(scores)==225 and len(scores)*rays.size//3==202500
    chosen,=[row for row in scores if row[1]==9550]
    assert chosen[0]>.20 and abs(chosen[2]-220)<=4
    print('PASS 225 trail viewpoints and 202500 rays. Geometry before transparency, no Unity occlusion.')
    for group in range(8,23):
        ranked=sorted([v for v in scores if v[1]//1000==group],reverse=True)
        print(group,ranked[:2],flush=True)
if __name__=='__main__':
    route=np.loadtxt('Generator/Route.csv',skiprows=1,delimiter=',')
    scan(route)
