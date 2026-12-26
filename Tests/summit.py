"""Distances in the horizontal plane at the four summit controls."""
from access import objects,station,obstacles,effort,work
from sightlines import scene,stations
import numpy as np

def check():
    row=stations[32]
    basis=np.array([[row[6],0,-row[5]],[0,1,0],[row[5],0,row[6]]])
    geometry=[]
    for name,v,f in scene('Park.bytes'):
        if v[:,1].max()<row[2]+.055:continue
        local=(v-row[1:4])@basis.T
        tri=local[f]
        slab=tri[(tri[:,:,1].max(axis=1)>=.055)&(tri[:,:,1].min(axis=1)<1.92)]
        if len(slab):geometry.append((name,slab.min(axis=1)[:,[0,2]],slab.max(axis=1)[:,[0,2]]))
    for pose in ['layout','active']:
        items=[b for b in objects(work/(pose+'.tsv')) if station(b)==32]
        deck=next(b for b in items if b.name=='Spur C')
        assert abs(deck.extent[0]-5.60)<.001
        seen=set()
        for button in items:
            if button.kind!='button' or button.p[2]>row[3]-30:continue
            seen.add(button.name)
            stand=button.p+(1 if button.name=='Summit | transmit' else -1)*button.rotation[2]*1.26
            stand[1]=row[2]
            offset=((stand-row[1:4])@basis.T)[[0,2]]
            edge=(deck.extent-np.abs((stand-deck.p)@deck.rotation.T))[[0,2]].min()
            clear=[(edge,'deck edge')]
            for name,a,b in geometry:
                distance=np.linalg.norm(np.maximum(np.maximum(a-offset,offset-b),0),axis=1).min()
                clear.append((distance,name))
            for b in obstacles(items):clear.append((effort(b,stand[None],0)[0],b.name))
            radius,nearest=min(clear)
            print(pose,button.name,'radius %.3f m, spare %.3f m to'%(radius,radius-.32),nearest)
            assert radius>=.55
        assert seen=={'X','Y','ASSIST','Summit | transmit'}
    print('PASS four summit stands in both poses. Conservative bounds for nearby triangles and fixtures.')
if __name__=='__main__':check()
