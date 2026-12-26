"""Two-scale trail shape statistics on metric plan coordinates. No GPS or terrain assumptions."""
import numpy as np
def align(plan,step):
    cumulative=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(plan,axis=0),axis=1))]
    assert np.diff(cumulative).min()>0
    samples=np.arange(0,cumulative[-1],step)
    return cumulative[-1],np.stack([np.interp(samples,cumulative,t) for t in plan.T],axis=1)

def reversals(points,metres):
    # Incoming and outgoing 20 m chords centred at -metres and +metres.
    h=metres//5
    vec=points[4:]-points[:-4]
    b=np.arctan2(vec[:,0],vec[:,1])
    turn=np.abs(np.rad2deg(np.angle(np.exp(1j*(b[2*h:]-b[:-2*h])))))
    peak=(turn>=110)&(turn>np.r_[0,turn[:-1]])&(turn>=np.r_[turn[1:],0])
    marked=[]
    for k in np.argsort(-turn):
        if turn[k]<110:break
        if peak[k] and all(abs(k-idx)>=2*h for idx in marked):marked.append(k)
    return ((np.sort(np.array(marked,dtype=int))+2+h)*5)
def longturn(x,h=60):
    # Each chord is 60 * 5 m. Keep only the strongest turn per 300 m.
    vec=x[h:]-x[:-h]
    b=np.arctan2(vec[:,0],vec[:,1])
    turn=np.abs(np.rad2deg(np.angle(np.exp(1j*(b[h:]-b[:-h])))))
    marked=[]
    for k in np.argsort(-turn):
        if turn[k]<100:break
        if all(abs(k-idx)>h for idx in marked):marked.append(k)
    return (np.sort(np.array(marked,dtype=int))+h)*5
def stats(p):
    length,x=align(p,5)
    wheels=[]
    for window in (35,125):wheels.append(reversals(x,window))
    _,y=align(p,25)
    v=np.diff(y,axis=0)
    b=np.unwrap(np.arctan2(v[:,0],v[:,1]))
    curvature=np.degrees(np.abs(np.diff(b))).sum()/(length/1000)
    # Sliding 100 m window, checked at 5 m spacing. Require monotone
    # projection along the chord and a transverse error no larger than 3 m.
    q=np.stack([x[i:i+len(x)-20]-x[:-20] for i in range(21)],axis=1)
    v=q[:,-1]
    d=np.abs(q[:,:,0]*v[:,1,None]-q[:,:,1]*v[:,0,None])/np.linalg.norm(v,axis=1)[:,None]
    straight=(d.max(axis=1)<=3)&((np.diff(q,axis=1)*v[:,None,:]).sum(axis=2).min(axis=1)>0)
    stretch=np.flatnonzero(np.diff(np.r_[False,straight,False])).reshape(-1,2)
    longest=int(95+5*np.diff(stretch,axis=1).max()) if len(stretch) else 0
    return dict(large=longturn(x),length=length,direct=np.linalg.norm(p[-1]-p[0])/length,small=wheels[0],broad=wheels[1],curvature=curvature,straight=straight.mean()*100,longest=longest)
def report(label,p):
    a=stats(p)
    print(label,'%.1fm, chord ratio %.3f, %d/%d bends, %.2f deg/km, %.2f%% straight, %d m longest zone'%(a['length'],a['direct'],len(a['small']),len(a['broad']),a['curvature'],a['straight'],a['longest']))
    print('broad',a['broad'])
    return a
if __name__=='__main__':
    from pathlib import Path
    import sys
    p=np.loadtxt(Path(__file__).resolve().parents[1]/'Generator/Route.csv',delimiter=',',skiprows=1)
    plan=p[:,[1,3]]
    a=report('R3',plan)
    assert len(a['large'])==4 and len(a['small'])==4 and len(a['broad'])==13
    assert 483<a['curvature']<485 and 17<a['straight']<18 and a['longest']==305
    assert .52<a['direct']<.54
    assert np.ptp(p[:,3])>12400 and np.max(abs(p[:,1]))<1150
    for start,stop in [(4500,5000),(17000,17250)]:
        assert np.sum((a['small']>=start)&(a['small']<stop))==2
    for path in sys.argv[1:]:
        curve=np.loadtxt(path,delimiter=',',skiprows=1 if Path(path).name=='Route.csv' else 0)
        trace=curve[:,[1,3]] if curve.shape[1]==8 else curve
        assert trace.shape[1]==2
        record=report(Path(path).name,trace)
        print('large',record['large'])
    print('PASS 4 broad returns and two short pairs. 305 m longest run of straight windows.')
