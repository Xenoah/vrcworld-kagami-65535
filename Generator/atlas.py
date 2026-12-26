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
        pitch=height*.774
        if anchor=='center':x-=len(text)*pitch*.5
        for ch in text:
            if ch!=' ':
                if ch in GLYPHS:parts=paths(ch)
                else:
                    parts=[[(int(s[i],16)/15,1-int(s[i+1],16)/15) for i in range(0,len(s),2)] for s in LETTERS[ch].split()]
                for pen in parts:
                    for (a,b),(u,v) in zip(pen,pen[1:]):
                        stroke(x+pitch*a,y+height*b,x+pitch*u,y+height*v,max(1,round(height*.043)),c)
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
    # Place the major leaders below the route ink. Pick the remaining
    # callout rectangles against the occupied map rather than obscuring a bend.
    for cp,(x,y) in enumerate(line[::300]):
        if cp%4:continue
        sy=866 if (cp//4)%2==0 else 302
        stripe=1 if sy>y else -1
        stroke(x,y+stripe*13,x,sy-stripe*21,1,FROST)
        rect(x-48,sy-18,96,36,INK)
        label('CP%02d'%cp,x,sy-12,24,GOLD)
    curve(line[::4],5,INK);curve(line[::4],2,LIGHT)
    paths_on_map=[]
    for key,cp in zip('ABC',sorted(trails)):
        a,b,_,_=track(route,cp)
        path=project((a+b)*.5)
        curve(path[::2],2,GOLD)
        paths_on_map.append((key,cp,path))
    alpine=[]
    for key,cp in zip('DE',sorted(crossings.sites)):
        origin,_,_,parts=crossings.track(route,cp)
        pair=[project((a+b)*.5) for a,b in parts]
        for linepart in pair:curve(linepart,2,FROST)
        center=project(origin[None,:])[0]
        alpine.append((key,cp,center,pair))
    used=np.zeros((H,W),bool)
    for points in [line]+[p for _,_,p in paths_on_map]:
        for x,y in np.rint(points).astype(int):used[y-4:y+5,x-4:x+5]=True
    for x,y in np.rint(line[::300]).astype(int):used[y-13:y+14,x-13:x+14]=True
    for _,_,_,pair in alpine:
        for values in pair:
            for x,y in np.rint(values).astype(int):used[y-4:y+5,x-4:x+5]=True
    def callout(x,y,side,large):
        width=21 if large else 17
        height=21 if large else 14
        score=float('inf')
        for r in ([51,64,76,88] if large else [27,33,41,52]):
            for j in range(16):
                v=np.array([np.sin(np.pi*j/8),np.cos(np.pi*j/8)*side])
                u,w=np.rint(np.array([x,y])+r*v).astype(int)
                if u<32 or u>W-32 or w<347 or w>823:continue
                cost=(used[w-height:w+height,u-width:u+width].sum()*30+
                      r+min(j,16-j)*2)
                if cost<score:
                    score=cost;target=u,w,v
        u,w,v=target
        used[w-height:w+height,u-width:u+width]=True
        stroke(x+v[0]*9,y+v[1]*9,u,w,1,INK)
        return u,w
    for key,cp,center,_ in alpine:
        x,y=center
        a,b=callout(x,y,-crossings.sites[cp][0],True)
        disc(a,b,19,INK)
        label(key,a,b-13,26,FROST)
        disc(x,y,6,INK);disc(x,y,4,FROST)
    for key,cp,path in paths_on_map:
        x,y=path[len(path)//2]
        a,b=callout(x,y,-trails[cp][0],True)
        disc(a,b,18,INK)
        label(key,a,b-12,24,GOLD)
    for cp,(x,y) in enumerate(line[::300]):
        major=cp%4==0
        disc(x,y,12 if major else 7,INK)
        disc(x,y,8 if major else 4,GOLD if major else LIGHT)
        if not major:
            a,b=callout(x,y,1 if cp%2 else -1,False)
            rect(a-15,b-12,30,24,INK)
            label('%02d'%cp,a,b-9,18)
    label('KAGAMI  /  R3',295,933,42,anchor='center')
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
