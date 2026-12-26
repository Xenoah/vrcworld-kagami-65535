"""The trail alignment, close rock banks and the wider slope model share metre units."""
import numpy as np
from scipy.ndimage import gaussian_filter1d,minimum_filter1d,minimum_filter

# Surveyed in this fictional park by chainage, length and signed deflection.
# Each contour crosses one side drainage or wraps one projecting spur.
# The terrain constructor uses these same sections to cut or raise the bank.
banks=[
 (107,70,23),(211,89,-33),(333,109,-28),(469,146,36),(554,82,16),(841,136,22),(1101,80,-30),(1183,133,37),(1297,129,17),(1405,54,14),(1570,78,-21),(1611,201,-32),(1831,141,34),(2030,110,-24),(2365,139,38),(2531,196,-27),(2771,144,-31),
 (3121,100,26),(3283,130,-32),(3442,122,29),(3615,77,-17),(3853,129,-40),(3970,90,-19),(4168,171,32),(4337,86,-33),(5028,111,-28),(5488,155,35),(5692,95,-27),(5795,100,25),
 (6140,123,24),(6253,89,-24),(6364,138,-34),(6536,110,27),(6864,113,-21),(7022,145,-33),(7284,115,23),(7632,121,-16),(7790,85,-26),(7959,128,30),(8100,61,-15),(8358,103,7),(8468,130,-12),(8630,182,-12),
 (9090,96,21),(9206,111,-26),(9369,155,-21),(9533,103,-31),(9860,101,26),(10040,106,-31),(10176,89,27),(10336,88,22),(10614,138,-10),(10826,210,13),(11043,145,12),(11296,61,-20),(11369,143,-36),(11543,138,34),(11721,159,-28),(11887,66,15),
 (12062,64,-17),(12103,163,24),(12319,114,28),(12428,105,-29),(12565,84,23),(12656,45,13),(12843,180,-10),(13212,144,10),(13587,124,32),(13750,102,17),(13880,122,-28),(14033,104,27),(14118,64,-19),(14376,152,11),(14701,168,-11),
 (15130,170,-19),(15284,103,29),(15479,116,26),(15605,76,-15),(15869,150,-25),(16031,84,18),(16115,128,-35),(16300,103,27),(16629,142,29),(16780,103,-26),(16909,112,33),(17046,113,-17),(17800,118,25),
 (18105,100,28),(18201,68,-23),(18310,95,-22),(18429,175,31),(18705,79,13),(18911,146,-10),(19154,166,9),(19329,90,9),(19595,100,31),(19717,91,-34),(19851,116,-26),(20003,137,30),(20169,96,-28),(20330,126,24),(20483,113,-32),(20600,144,34),(20764,126,-27),(20852,61,15),
 (21096,149,-30),(21227,95,21),(21322,116,-26),(21449,129,24),(21701,48,12),(21852,92,-24),(21975,90,29),(22088,111,-21),(22209,122,27),(22338,95,23),(22600,145,-21),(22736,89,23),(22843,138,-26),(22995,141,29),(23152,47,13),(23363,85,-25),(23448,120,23),(23611,120,-29),(23747,126,23),(23870,76,-17),
]

def valley(route,z):
    # Several heights can now occur at the same northing. Only interpolate
    # the low, slowly varying regional trend. Every local fit is done in 2D.
    cells=np.arange(-6400,6601,80.)
    level=np.full(len(cells),np.inf)
    np.minimum.at(level,np.rint((route[:,3]-cells[0])/80).astype(int),route[:,2])
    ok=np.isfinite(level)
    level=np.interp(cells,cells[ok],level[ok])
    return np.interp(z,cells,gaussian_filter1d(level,2.3))

def optical_ceiling(route,x,z,clearance):
    a,b=route[0],route[-1]
    t=(z-a[3])/(b[3]-37.21-a[3])
    y=a[2]+1.7+(b[2]+3.45-a[2]-1.7)*t
    centre=a[1]+(b[1]-22.24-a[1])*t
    # Leave a natural notch below the communication sightline. Keep a
    # level channel wider than the diagonal of a distant terrain cell.
    return y-clearance+np.maximum(0,abs(x-centre)-64)*1.7

def buttresses(route):
    # Direction is measured clockwise from north. The toe of an inside
    # bank must end before adjacent sections meet on a short return.
    angle=np.unwrap(np.arctan2(route[:,5],route[:,6]))
    turn=np.diff(angle)/np.linalg.norm(np.diff(route[:,[1,3]],axis=0),axis=1)
    speed=np.abs(turn)
    limit=np.r_[speed,0];limit[1:]=np.maximum(limit[1:],speed)
    radius=.89/np.maximum(limit,.0001)
    radius=minimum_filter1d(radius,5)
    radius=np.minimum(radius,.93*gaussian_filter1d(np.minimum(radius,120),2.4))
    # At every reversal both sides taper progressively. A single global
    # calculation prevents different CP chunks from separating at a join.
    s=route[:,0]
    relief=np.zeros_like(s)
    for start,width,sweep in banks:
        alpha=np.clip((s-start)/width,0,1)
        relief+=np.sin(np.pi*alpha)**2*np.clip(sweep/27,-1.,1.)
    cp=s//750
    distance=np.minimum(s%750,750-s%750)
    protected=np.isin(cp,[11,14,17,19,25])|(abs(s-12000)<158)
    relief*=np.where(protected,0,np.clip((distance-46)/37,0,1))
    return np.maximum(radius-route[:,7],5),relief

def hillside(route,ix,dist,x,z,h):
    elevation=route[ix,2]
    s=route[ix,0]
    direction=(x-route[ix,1])*route[ix,6]-(z-route[ix,3])*route[ix,5]
    # At treeline the valley floor falls away on one side. The glacial
    # trough is broader. The saddle and east arete narrow progressively.
    signed=(direction/np.maximum(dist,1.))
    side=np.interp(s,[0,1300,2600,4000,5000,6400,8100,9800,11700,13400,14500,16300,18500,20100,22400,24000],
                       [0,-1,.65,1,-.2,-1,.7,1,-.9,-.35,.66,-1,.3,.94,-.52,0])
    slope=np.interp(s,[0,1800,4300,6200,8800,11600,13300,15200,17300,18900,20500,22200,24000],
                       [.2,.6,.9,.38,.48,.82,.21,.6,.84,.47,.79,.84,1.02])
    front=np.minimum(dist,175.)
    shift=front*(.81-slope+.44*side*signed)*np.clip((dist-25)/65,0,1)
    # Blend over the nearest-track partition before adding lateral relief.
    h=h+gaussian_filter1d(gaussian_filter1d(shift,1.8,axis=0),1.8,axis=1)
    # Continuous flutes down both sides of the glacier.
    pocket=np.exp(-((s-13240)/1270)**2)
    h-=pocket*66*np.exp(-((dist-146)/67)**2)
    h=np.minimum(h,elevation-13+np.maximum(dist-32,0)*.64)
    h=np.minimum(h,optical_ceiling(route,x,z,22))
    # Erode high cells on either side of a cut. This cannot raise ground
    # or open a break at a seam. Bound the actual step even at close passes.
    assert np.isfinite(h).all()
    for _ in range(2+int(np.ptp(h)/44)):
        clip=minimum_filter(h,3)+44.
        if np.all(h<=clip):break
        h=np.minimum(h,clip)
    else:raise ValueError('terrain slope')
    return h
