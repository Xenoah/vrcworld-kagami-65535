"""Star chart at CP20. Original art, J2000 facts in Tools/Star-chart.md."""
from math import sin,cos,tau,radians
import numpy as np

# Degrees. Project Mizar A, without resolving the still closer Mizar B.
sky=[["Dubhe",165.93267,61.75111],
     ["Merak",165.45996,56.38233],
     ["Phecda",178.45725,53.69472],
     ["Megrez",183.85604,57.03261],
     ["Alioth",193.50679,55.95983],
     ["Mizar",200.98142,54.92536],
     ["Alkaid",206.88563,49.31331],
     ["Alcor",201.30642,54.98797]]
def plate():
    # Gnomonic projection about (RA 185, Dec +56), east left, rotated 17 deg clockwise.
    centre=radians(56)
    angle=radians(-17)
    v=[]
    for name,ra,dec in sky:
        p=radians(185-ra)
        d=radians(dec)
        w=sin(centre)*sin(d)+cos(centre)*cos(d)*cos(p)
        x=cos(d)*sin(p)/w
        y=(cos(centre)*sin(d)-sin(centre)*cos(d)*cos(p))/w
        v.append([x*cos(angle)-y*sin(angle),y*cos(angle)+x*sin(angle)])
    a=np.array(v)
    scale=1.84/np.ptp(a[:,0])
    field=(a-(a.max(0)+a.min(0))*.5)*scale+(3.278,1.77)
    diff=(field[7]-field[5])*8
    return field,np.array((4.655,1.76))+np.array([-diff,diff])

def draw(geom,painter):
    field,inset=plate()
    ink='B1DDEE'
    # Use one existing material and an independent stroke plane above the backdrop.
    trace,write=painter(0,1.433,1,geom)
    def disc(point,r,n):
        x,z=point
        pts=[(x,1.327,z)]+[(x+r*cos(tau*i/n),1.327,z+r*sin(tau*i/n)) for i in range(n)]
        geom(ink,pts,[(0,i+1,1+(i+1)%n) for i in range(n)])
    for point,r in zip(field[:7],[.020,.016,.015,.012,.020,.008,.019]):
        disc(point,r,12)
    disc(inset[0],.029,18)
    for j,k in [(0,1),(1,2),(2,3),(3,0),(3,4),(4,5),(5,6)]:
        p=field[j];q=field[k]
        d=(q-p)/np.linalg.norm(q-p)
        trace(ink,p+.034*d,q-.034*d,.0035)
    def ring(c,r,n,width):
        for i in range(n):
            p,q=(tau*i/n,tau*(i+1)/n)
            corners=[(c[0]+d*cos(t),1.333,c[1]+d*sin(t)) for d,t in
                [(r-width,p),(r,p),(r,q),(r-width,q)]]
            geom(ink,corners,[(0,1,2,3)])
    ring(field[5],.079,24,.005)
    ring((4.655,1.76),.263,44,.006)
    # Same shape for the main field and the detail, no fictitious secondary stars.
    write('北斗七星',2.365,1.454,.091,ink)
    write('×16',4.564,2.064,.075,ink)
    for level in [field[5],np.array([4.655,1.76])]:
        radius=.079 if level[0]<3 else .263
        for offset in [(0,-1),(-1,0),(0,1),(1,0)]:
            d=np.array(offset)
            trace(ink,level+d*(radius+.007),level+d*(radius+.028),.007)
    for mark,pt,dx,dz in [('M',inset[0],-.002,-.107),('A',inset[1],-.046,.044)]:
        write(mark,pt[0]+dx,pt[1]+dz,.059,ink)
