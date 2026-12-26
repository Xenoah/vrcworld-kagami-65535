"""Union of the occupied boxes at each discrete laboratory position.

Combining the occupied regions is conservative for walking, aiming and approach:
a route usable with every position present is also usable with any one of them.
The waterwheel additionally uses an analytic envelope for its continuous spin.
"""
from access import objects,station,work
from sightlines import scene,stations
import numpy as np
import access,approach

def basis(cp):
    r=stations[cp]
    return np.array([[r[6],0,-r[5]],[0,1,0],[r[5],0,r[6]]])

def turbine(items):
    frame=basis(4)
    def local(p):return (p-stations[4,1:4])@frame.T-[4.8,1.51,0]
    rotor=np.concatenate([local(v) for n,v,t in scene('Park.bytes') if n.startswith('Rotor_')])
    radius=np.linalg.norm(rotor[:,:2],axis=1).max()
    half=np.abs(rotor[:,2]).max()
    assert 1.44<radius<1.48
    body=next(b for b in items if b.name=='Turbine boundary')
    clearance=body.extent-np.abs(local(body.p))-[radius,radius,half]
    assert np.min(clearance)>.025,clearance
    for gate in [b for b in items if b.name=='Sluice']:
        ext=gate.extent@np.abs(gate.rotation@frame.T)
        d=np.maximum(0,np.abs(local(gate.p))-ext)
        gap=np.linalg.norm(d[:2])-radius
        assert np.all(body.extent>np.abs(local(gate.p)-local(body.p))+ext)
        print('Sluice bottom %.3f m / swept separation %.3f m'%(local(gate.p)[1]+1.51-ext[1],gap))
        assert gap>.12 and local(gate.p)[1]+1.51-ext[1]>.03
    print('Rotor radius %.3f m, full revolution contained in boundary'%radius)

def check():
    allboxes={}
    for stem in ['layout','active']+['phase%02d'%i for i in range(25)]:
        for b in objects(work/(stem+'.tsv')):
            if b.kind in ['text','trigger']:continue
            key=(b.kind,b.name,tuple(b.p),tuple(b.rotation.ravel()),tuple(b.extent))
            allboxes[key]=b
    items=list(allboxes.values())
    for cp,name,n in [(4,'Sluice',4),(4,'Pointer',12),(8,'Wind arrow',6),(12,'Cloud shelf',6),
                      (16,'Scanning beam',6),(20,'Shade',2),(24,'Receiver needle',2),(24,'Radio selection',2),
                      (28,'Adjustable',6),(32,'Pointer',25)]:
        targets=[b for b in items if b.name==name and station(b)==cp]
        assert len(targets)==n,(cp,name,len(targets),n)
        print('CP%02d'%cp,name,len(targets),'unique transforms')
    turbine(items)
    access.check(items)
    approach.check(items)
    print('PASS union of',len(items),'boxes. Discrete state coverage and swept wheel, no Unity or player simulation.')

if __name__=='__main__':check()
