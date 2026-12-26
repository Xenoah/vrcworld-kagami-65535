import math as m,csv,json,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sin,cos,pi=m.sin,m.cos,m.pi
D=2.5
# All 33 gates keep their recorded altitude and chainage.
G=[308,410,500,552,590,616,603,525.5]
assert sum(G)==4104.5
alts=[2449+sum(G[:i]) for i in range(9)]
# Route 3. Each row describes one 3 km chapter. Entries are surface
# chainage within the chapter and the direction clockwise from north.
# These are original alignments, independent of the survey comparisons.
alignment=[
 # Lake shore, stream ford and western cirque
 [(0,0),(58,0),(113,-36),(217,-44),(303,-6),(375,-27),(458,-18),(562,10),(655,16),(864,38),(927,42),(1004,-18),(1120,-43),(1210,-32),(1320,-16),(1457,-10),(1650,-26),(1850,-52),(2050,-75),(2210,-113),(2350,-90),(2470,-55),(2650,-15),(2810,33),(2970,50)],
 # Waterfall bench, cinder ascent and three short reversals
 [(85,87),(254,39),(389,53),(490,120),(560,114),(640,98),(761,78),(852,84),(930,64),(1080,102),(1135,119),(1270,68),(1490,88),(1632,67),(1709,-86),(1857,-78),(1938,75),(2105,84),(2220,56),(2410,-76),(2520,-92),(2680,-59),(2770,-33),(2890,-64)],
 # Gully head, wind saddle and traverse above timberline
 [(95,-33),(200,-59),(280,-52),(423,-93),(510,-111),(650,-28),(760,11),(872,21),(955,30),(1110,-18),(1250,-23),(1320,-36),(1440,10),(1590,38),(1750,58),(1810,24),(1940,63),(2110,39),(2240,20),(2320,32),(2470,30),(2590,17),(2820,32),(2950,55)],
 # Cloud shoulder, back of the buttress and western moraine
 [(75,71),(212,90),(250,126),(360,144),(422,161),(512,117),(637,78),(785,27),(901,13),(970,38),(1120,-36),(1260,-96),(1330,-139),(1480,-83),(1700,-51),(1930,-31),(2140,-32),(2340,-18),(2410,-14),(2580,-44),(2660,-71),(2750,-104),(2860,-80)],
 # Ice apron and two straight landings below the cliff
 [(120,-61),(196,-79),(290,-72),(376,-96),(540,-90),(606,-61),(715,-45),(870,-37),(956,-23),(1090,-2),(1210,-2),(1390,31),(1550,59),(1680,69),(1740,75),(1880,55),(2030,63),(2160,48),(2315,32),(2420,35),(2480,34),(2690,34),(2850,44),(2930,61)],
 # Lee shoulder of the star pass and short rock steps
 [(107,117),(169,158),(310,112),(360,116),(440,82),(499,65),(558,71),(607,37),(775,-10),(920,-48),(992,-31),(1140,-40),(1220,-15),(1350,-32),(1560,-27),(1610,-2),(1830,-35),(1950,-70),(2020,-25),(2190,-26),(2348,-73),(2427,77),(2531,-64),(2694,82),(2930,14)],
 # Radio saddle, ridge and a long arc behind the survey tower
 [(70,12),(150,-17),(250,-9),(400,-48),(540,-68),(682,-73),(784,-72),(920,-56),(1020,-48),(1230,-27),(1365,-22),(1570,-5),(1670,33),(1825,72),(1920,99),(2000,68),(2145,122),(2260,151),(2440,138),(2635,98),(2800,74),(2910,52)],
 # Spur bypass and east arete into the level summit
 [(65,46),(175,39),(257,85),(357,100),(402,115),(508,100),(636,49),(701,33),(777,13),(900,-28),(1080,-59),(1110,-28),(1190,-54),(1330,-91),(1400,-36),(1455,-17),(1590,-72),(1788,-50),(1910,-26),(2040,-49),(2150,-25),(2210,-28),(2310,-65),(2470,-17),(2530,22),(2570,47),(2670,-16),(2810,-36),(2930,0),(3000,0)],
]
control=[(i*3000+s,b) for i,row in enumerate(alignment) for s,b in row]
from bisect import bisect_right
from landforms import banks
def bearing(s):
 i=min(bisect_right(control,(s,360))-1,len(control)-2)
 a,p=control[i];b,q=control[i+1]
 w=(s-a)/(b-a)
 angle=p+(q-p)*w*w*(3-2*w)
 for start,length,sweep in banks:
  if start>s:break
  if s>=start+length:continue
  t=(s-start)/length
  angle+=sweep*sin(2*pi*t)*sin(pi*t)*1.28
 return m.radians(angle)
# Relative grades at four intermediate points on the next rise. The two
# alpine traverses need matching grade either side of their landing decks.
profiles=[
 (7,8,12,11),(11,13,7,9),(6,9,14,13),(14,12,8,7),
 (10,7,8,15),(12,14,9,7),(8,14,15,10),(9,11,14,9),
 (9,14,9,6),(14,12,10,6),(6,8,13,15),(11,9,10,11),
 (9,7,10,14),(12,8,12,10),(11,10,9,10),(8,12,13,9),
 (13,9,8,12),(10,10,10,10),(8,9,13,11),(10,10,10,10),
 (9,13,9,8),(13,12,7,10),(13,11,8,9),(11,10,7,12),
 (10,8,12,10),(10,11,10,9),(8,11,12,10),(12,13,9,7),
 (10,14,10,8),(10,9,13,12),(13,9,7,12),(9,14,12,7)]
def weight(cp,i):
 a,b,c,d=profiles[cp]
 s=(i+.5)*D
 edge=max(0,min(1,(min(s,750-s)-19)/46))
 v=(a,b,c,d)
 p=max(0,min(3,(s-95)/185))
 j=min(2,int(p));u=p-j
 return (1-cos(pi*edge))*.5*(v[j]+(v[j+1]-v[j])*u*u*(3-2*u))
rises=[]
for cp in range(32):
 j,k=divmod(cp,4)
 length=G[j]*(1+(.05,-.045,.02,-.025)[(k+j)%4])/4
 weights=[weight(cp,i) for i in range(300)]
 total=sum(weights)*D
 rises.extend(length*w/total for w in weights)
x,y,z=0,-3200,0
P=[(x,y,z)]
for i in range(9600):
 s=(i+.5)*D
 b=bearing(s)
 a=rises[i]
 # Reintegrate horizontal travel after setting the rise for each step.
 h=D*m.sqrt(1-a*a)
 x+=h*sin(b);z+=h*cos(b);y+=a*D
 P.append((x,y,z))
dx,dz=(min(r[0] for r in P)+max(r[0] for r in P))*.5,z*.5
data=[]
for i,(x,y,z) in enumerate(P):
 s=i*D;b=bearing(s)
 q=min(s%750,750-s%750)
 w=2.2+.28*sin(s/113)+.18*cos(s/46)
 if q<=42:
  cap=14 if min(s,24000-s)<45 else 7 if min(s%3000,3000-s%3000)<45 else 4.7
  w=w+(cap-w)*.5*(1+cos(pi*max(0,q-14)/28))
 data.append([s,x-dx,y,z-dz,5649+y,sin(b),cos(b),w])
def ang(p,q):
 return m.degrees(m.atan2(q[1]-p[1],m.hypot(q[0]-p[0],q[2]-p[2])))
def vec(p,f):
 return [p[1]+p[6]*p[7]*f,p[2],p[3]-p[5]*p[7]*f]
def norm(p,q,r):
 u=[q[i]-p[i] for i in range(3)]
 v=[r[i]-p[i] for i in range(3)]
 n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
 return m.degrees(m.atan2(m.hypot(n[0],n[2]),n[1]))
nrm=[]
for p,q in zip(data,data[1:]):
 a,b,c,d=vec(p,-1),vec(p,1),vec(q,-1),vec(q,1)
 nrm.extend([norm(a,c,b),norm(b,c,d)])
assert max(nrm)<=22.4
assert abs(data[-1][4]-6553.5)<1.e-6
def dist(p,q):return m.dist(p[1:4],q[1:4])
stats={'surface_m':sum(dist(p,q) for p,q in zip(data,data[1:])), 'plan_m':sum(m.hypot(p[1]-q[1],p[3]-q[3])for p,q in zip(data,data[1:])), 'gain_m':sum(max(0,q[2]-p[2])for p,q in zip(data,data[1:])), 'lateral_m':[min(p[1] for p in data),max(p[1]for p in data)],'longitudinal_m':[-dz,dz],'width_min_m':min(p[7]*2 for p in data),'max_grade_deg':max(ang(p[1:4],q[1:4]) for p,q in zip(data,data[1:])),'max_surface_deg':max(nrm),'straight_m':dist(data[0],data[-1]),'triangles':len(nrm)}
print(stats)
for p in data[::1200]:print([round(x,1) for x in p])
for fn,rows in [('Route',data),('Stations',data[::300])]:
 with open(fn+'.csv','w',newline='') as f:
  w=csv.writer(f)
  w.writerow(['distance_m','x','y','z','altitude_m','forward_x','forward_z','halfwidth_m'])
  for row in rows:w.writerow([round(x,6) for x in row])
json.dump(stats,open('metrics.json','w'),indent=2)
