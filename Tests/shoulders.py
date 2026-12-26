"""Paired Cycles test of two views of the snow saddle.

Run on the M37 dual Blender model with -- DIRECTORY
containing the untouched M36 and M37 powder and crestwalk PNGs.
Both pairs use seed 2026, 18 samples, OIDN and identical cameras.
"""
import bpy,sys,math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
root=Path(sys.argv[sys.argv.index('--')+1])
trail=scene.objects['Deck_27'].data
bank=next(o.data for o in scene.objects if o.name.startswith('Skirt27_'))
surface=np.array([v.co[:] for v in trail.vertices]).reshape(-1,2,3)
def bvh(m):
    return BVHTree.FromPolygons([v.co[:] for v in m.vertices],[p.vertices[:] for p in m.polygons],all_triangles=True)
tv,bv=map(bvh,[trail,bank])

def read(edition,key):
    image=bpy.data.images.load(str((root/('Kagami-M%d-%s.png'%(edition,key))).resolve()))
    assert tuple(image.size)==(1920,1080)
    values=np.empty(1920*1080*4,dtype=np.float32)
    image.pixels.foreach_get(values)
    return values.reshape(1080,1920,4)[:,:,:3]@np.array([.2126,.7152,.0722])

def unit(a):return a/np.linalg.norm(a)
def cross(i,x=0):
    left,right=map(Vector,surface[i])
    return .5*(left+right)+x*(right-left).normalized()
def photometry(key,distance,offset,lead):
    i=round((distance-20250)/2.5)
    eye=cross(i,offset)+Vector((0,0,1.60))
    target=cross(i+round(lead/2.5))+Vector((0,0,.20))
    rotation=(target-eye).to_track_quat('-Z','Y').to_matrix()
    turn=np.array(rotation)
    f=1920*21/36
    def project(point):
        x,y,z=turn.T@(point-np.array(eye))
        assert z<0
        return np.array([960-f*x/z,540-f*y/z])
    def direction(x,y):return Vector(turn@unit(np.array([(x-960)/f,(y-540)/f,-1.])))
    def surface_at(p):
        v=direction(*p)
        # Keep only pixels on the visible bank and trail near the observer.
        a=tv.ray_cast(eye,v,22)[3]
        b=bv.ray_cast(eye,v,22)[3]
        if a is None and b is None:return ''
        return 'bank' if a is None or (b is not None and b<a) else 'trail'
    samples=[]
    for side in [0,1]:
        for j in range(i+1,i+9):
            a=project(surface[j,side])
            b=project(surface[j+1,side])
            right=unit((b-a)[::-1]*[1,-1])
            for point in np.linspace(a,b,math.ceil(np.linalg.norm(b-a)),endpoint=False):
                if not (6<point[0]<1914 and 6<point[1]<1074):continue
                points=np.array([point-2*right,point+2*right]).astype(int)
                if {surface_at(p+.5) for p in points}=={'trail','bank'}:samples.append(points)
    sample=np.unique(samples,axis=0)
    assert len(sample)>160,(key,len(sample))
    scores=[]
    for edition in (36,37):
        im=read(edition,key)
        values=im[sample[:,:,1],sample[:,:,0]]
        jump=np.abs(values[:,1]-values[:,0])
        scores.append(np.quantile(jump,[.5,.9]))
        print('M%d'%edition,key,len(sample),'pairs, absolute luminance step at 4 px, median and p90',np.round(scores[-1],5))
    assert np.all(scores[1]<scores[0]),scores
for view in [('powder',20652.5,-.12,32),('crestwalk',20660.,.11,7.5)]:photometry(*view)
print('PASS smaller median and p90 jumps in both snow views. Local deck and bank ray mask only. No Unity colour test.')
