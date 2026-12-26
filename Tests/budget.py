"""Static tier cost at the real route samples, independent of the viewing azimuth.
Counts submitted mesh triangles/renderers before frustum or occlusion rejection.
Does not include editor primitives, particles, text, shadows, passes or batching.
"""
from pathlib import Path
import csv,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
route=np.loadtxt(root/'Generator/Route.csv',delimiter=',',skiprows=1)[::20,1:4]
def estimate(source,fov):
    values=np.zeros((len(route),2),int)
    claimed={}
    for row in csv.reader(Path(source).open(),delimiter='\t'):
        name=row[0]
        center=np.array(row[1:4],float)
        size,cutoff=map(float,row[4:6])
        count=np.array(row[6:8],int)
        assert (count>0).all() and size>0 and 0<=cutoff<=1
        seen=claimed.setdefault(name,np.zeros(len(route),bool))
        distance=np.maximum(.1,np.linalg.norm(route-center,axis=1))
        chosen=(size/(2*distance*np.tan(np.radians(fov)/2))>=cutoff)&~seen
        values[chosen]+=count
        seen|=chosen
    assert claimed['Always'].all()
    return values
for fov in [60,90]:
    result=estimate(root/'work/budget.tsv',fov)
    print('FOV',fov,'degrees,',len(route),'stations every 50 m. Triangles and renderers before frustum rejection.')
    print('Mean',result.mean(axis=0).round(1),'max',result.max(axis=0),'peak triangle point',result[:,0].argmax()*50,'m')
    if len(sys.argv)>1:
        earlier=estimate(sys.argv[1],fov)
        print('Reference mean',earlier.mean(axis=0).round(1),'max',earlier.max(axis=0))
        print('Largest single-site differences',(result-earlier).max(axis=0))
        print('Sites with higher triangle count',np.count_nonzero(result[:,0]>earlier[:,0]))
        assert (result[:,0]<=earlier[:,0]).all()
    for cp,n in enumerate(result[::60]):print('CP%02d'%(4*cp),*n)
