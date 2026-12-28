"""Rasterise the walking meshes and the actual 12 m relief grid into a park map.
RGBA, row 0 is the south-east corner in texture coordinates, north points right.
No geographic source, font or texture files are required.
"""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from lettering import paths,GLYPHS
import crossings
from byways import track,trails

W,H=2048,1024
INK='102F38';LIGHT='FFF1CC';GOLD='FFAC4B';FROST='8FE5EB'
LETTERS={
 'B':'221dddcbca977727 2292c4c697',
 'D':'222daDcbC4A222'.lower(),
 'E':'d2222ddd 2797','F':'2d22d2 2787',
 'H':'222d d2dd 27d7','J':'42c2 c2caad5d2b',
 'N':'2d22ddD2'.lower(),'O':'32b2d4dbbd3d1b1432',
 'R':'2d22b2d4d6b828 88dd','S':'c442242647a9cbbc4d2b',
 'U':'121b3dbddbd2','V':'127dd2','W':'123d77cde2',
 'X':'22dd d22d','Y':'2177d1 777d','Z':'22d22ddd',
 '+':'17d7 717d','-':'17d7','/':'1ed1',
}
def rgb(color):return tuple(bytes.fromhex(color))
def uv(x,z):return .5+z/13920,.57-x/6960

# Hand-set in 2048 x 1024 chart coordinates for the third alignment.
# Leave space around all six routes for the moving pointer and chevron.
# Tests/atlas.py remeasures the printed result using the exported decks.
BADGE='0A222C'
CHECKPOINTS=[
    (110,866), (173,725), (262,483), (240,774),
    (414,866), (507,770), (327,507), (485,377),
    (548,866), (600,769), (646,525), (775,706),
    (823,866), (752,365), (975,375), (1036,440),
    (946,866), (1014,826), (1186,808), (1246,774),
    (1370,866), (1319,370), (1384,415), (1444,714),
    (1481,866), (1553,774), (1711,809), (1829,698),
    (1636,300), (1715,333), (1824,368), (1959,470),
    (1941,866),
]
EXCURSIONS={'A':(713,457), 'B':(886,658), 'C':(1616,797), 'D':(1093,845), 'E':(1282,701)}

def render(route,xs,zs,h,output):
    plot=np.empty((H,W,4),np.uint8);plot[:]=(*rgb(INK),255)
    def rect(x,y,w,h,c):
        plot[max(0,int(y)):int(y+h),max(0,int(x)):int(x+w),:3]=rgb(c)
    def stroke(x,y,a,b,r,c):
        n=int(max(abs(x-a),abs(y-b)))+2
        u=np.rint(np.linspace(x,a,n)).astype(int);v=np.rint(np.linspace(y,b,n)).astype(int)
        dx,dy=np.mgrid[-r:r+1,-r:r+1].reshape(2,-1)
        keep=dx*dx+dy*dy<=r*r
        plot[(v[:,None]+dy[keep]).clip(0,H-1),(u[:,None]+dx[keep]).clip(0,W-1),:3]=rgb(c)
    def disc(x,y,r,c):stroke(x,y,x,y,r,c)
    def label(text,x,y,height,c=LIGHT,anchor='center'):
        pitch=height*(.774 if text.isascii() else 1.125)
        if anchor=='center':x-=len(text)*pitch*.5
        for ch in text:
            if ch!=' ':
                if ch in GLYPHS:parts=paths(ch)
                else:
                    parts=[[(int(s[i],16)/15,1-int(s[i+1],16)/15) for i in range(0,len(s),2)] for s in LETTERS[ch].split()]
                for pen in parts:
                    for (a,b),(u,v) in zip(pen,pen[1:]):
                        stroke(x+pitch*a,y+height*b,x+pitch*u,y+height*v,max(1,round(height*(.043 if ch.isascii() else .024))),c)
            x+=pitch

    # North is to the right. The header and altitude profile leave a
    # rectangular area for all the actual samples of the 12 m grid.
    xx,yy=np.meshgrid(np.arange(28,W-28),np.arange(328,840))
    world_x=(.57-yy/H)*6960
    world_z=(xx/W-.5)*13920
    height=map_coordinates(h,[(world_z-zs[0])/12,(world_x-xs[0])/12],order=1,mode='nearest')
    level=np.clip((height+3200)/4104.5,0,1)
    palette=np.array([rgb(c) for c in ['1A4948','366555','7B845B','847459','7B8689','87AFBB','BDD7DF','DFEDF1']])
    color=np.stack([np.interp(level,np.linspace(0,1,len(palette)),c) for c in palette.T],axis=-1)
    dy,dx=np.gradient(height,13920/W)
    shade=.79+.34*(1+.74*dx-.51*dy)/np.sqrt(1+dx*dx+dy*dy)
    contours=(np.abs(((height+5649+100)%200)-100)<3.1)
    shade[contours]*=.73
    plot[yy,xx,:3]=np.clip(color*shade[...,None],0,255).astype('u1')
    def project(q):
        u,v=uv(q[:,0],q[:,1])
        return np.column_stack((u*W,v*H))
    def curve(p,r,col):
        for s,t in zip(p,p[1:]):stroke(*s,*t,r,col)
    line=project(route[:,[1,3]])
    trails_on_map={}
    locations={}
    for key,cp in zip('ABC',sorted(trails)):
        a,b,_,_=track(route,cp)
        path=project((a+b)*.5)
        trails_on_map[key]=[path[::2]]
        locations[key]=path[len(path)//2]
    for key,cp in zip('DE',sorted(crossings.sites)):
        origin,_,_,parts=crossings.track(route,cp)
        trails_on_map[key]=[project((a+b)*.5) for a,b in parts]
        locations[key]=project(origin[None,:])[0]

    def leader(p,q,major):
        # Draw beneath all paths. The stroke is visible against both ice
        # and forest. A waypoint dot always covers its attachment.
        stroke(*p,*q,3 if major else 2,INK)
        stroke(*p,*q,1 if major else 0,FROST if major else LIGHT)
    for cp,point in enumerate(line[::300]):leader(point,CHECKPOINTS[cp],cp%4==0)
    for key,point in locations.items():leader(point,EXCURSIONS[key],False)
    curve(line[::4],5,INK)
    curve(line[::4],2,LIGHT)
    for key,parts in trails_on_map.items():
        ink=GOLD if key in 'ABC' else FROST
        for path in parts:curve(path,2,ink)
        p=locations[key]
        disc(*p,7,INK)
        disc(*p,4,ink)
        x,y=EXCURSIONS[key]
        disc(x,y,24,BADGE)
        label(key,x,y-15,30,ink)
    for cp,p in enumerate(line[::300]):
        major=cp%4==0
        disc(*p,12 if major else 7,INK)
        disc(*p,8 if major else 4,GOLD if major else LIGHT)
        x,y=CHECKPOINTS[cp]
        if major:
            rect(x-49,y-19,98,38,BADGE)
            label('CP%02d'%cp,x,y-13,26,GOLD)
        else:
            rect(x-23,y-17,46,34,BADGE)
            label('%02d'%cp,x,y-13,26)
    label('鏡影岳',132,927,56,anchor='center')
    label('KYOEIDAKE   /   R3',446,939,30,anchor='center')
    label('CP  CAMP PORTAL',896,935,28,GOLD)
    label('A B C  SIDE TRAILS',1472,935,28,GOLD)
    label('N',1861,928,36,FROST)
    stroke(1909,948,1989,948,3,FROST)
    for d in (-1,1):stroke(1989,948,1964,948+d*14,3,FROST)
    rect(34,896,1980,2,'728A81')
    # Profile uses true surface distance, independent of the plan view.
    def profile(p):return np.stack([96+p[:,0]*1856/24000,91+(p[:,4]-2449)/4104.5*158],axis=1)
    q=profile(route[::8])
    for a,b in zip(q,q[1:]):
        rect(a[0],89,b[0]-a[0]+1,a[1]-89,'285459')
    curve(q,3,LIGHT)
    for i,(x,y) in enumerate(profile(route[::1200])):
        stroke(x,81,x,y,1,GOLD);disc(x,y,7,GOLD)
        label('%02d KM'%(3*i),x,32,24)
    label('2449 M',148,150,27,FROST)
    label('6553.5 M',1863,259,27,FROST)
    # Both the camp panels and the hand map include the shortcuts.
    rect(79,232,25,25,'FF691D')
    label('HERE',169,231,26,LIGHT)
    rect(253,232,25,25,'97F6EB')
    label('TARGET',360,231,26,LIGHT)
    label('MAP    J  /  L GRIP X2',741,230,27,FROST)
    label('D  ICE BRIDGE',1160,231,25,FROST)
    label('E  CLIFF LADDER',1510,231,25,FROST)
    Path(output).write_bytes(plot.tobytes())
    return plot
