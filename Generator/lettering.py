"""Hand-drawn, single stroke lettering for the outdoor park signs.
Pairs of hexadecimal digits give x/y on a 16 by 16 grid, from the upper left.
A space lifts the pen. The line strokes become geometry, no font dependency.
"""

NAMES=('鏡湖','裏見の滝','風の草原','白雲','氷河','星見峠','無線局','測量','鏡岳')
GLYPHS={
    '0':'42a2c4cbad4d2b2442',
    '1':'35727d 3dbd',
    '2':'2342a2c4c68a2dcd',
    '3':'2342a2c5a777 a7c9cbad4d2c',
    '4':'a22aea a2ad',
    '5':'c22227a7c9cbad4d2c',
    '6':'c342262b4dadcbc9a727',
    '7':'22c25d',
    '8':'42a2c4c5a747252442 47a7c9cbad4d2b2947',
    '9':'27a8c7c4a2422427 c7cbad4d',
    '鏡':'053061 1454 0757 343d 091b 695b 0e6c a0a2 72e2 8395 d3c5 65f5 87e7eb8b87 89e9 9b9d7f cbceeeff',
    '湖':'1123 0526 0e39 4575 514b 39898d3d39 a2e2efcf a2abae9f a6e6 aaea',
    '裏':'7182 12e2 34c4ca3a34 37c7 748b 1bec 7b0e 5c5f9d bb8d 8bcede',
    '見':'32c2ca3a32 34c4 37c7 5a4c2e0f 9a9deefd',
    'の':'8377584c2b19264683a3d5e8ebcd9e',
    '滝':'1123 0526 0e39 80a2 42e2 5365 d3c5 35f5 57d7dc5c57 59d9 969eedfe',
    '風':'22d2ddfffd 222b1d0f a46545 48a8ab4b48 757d 3eac aace',
    '草':'12e2 5054 a0a4 36c6ca3a36 38c8 0dfd 7a7f',
    '原':'2c3a32e2 2b1e0f a385 55d5da5a55 58d8 9a9f7e 6c3e ccfe',
    '白':'7064 34c4ce3e34 38c8',
    '雲':'31c1 1614e4e6 7178 3555 3757 95b5 97b7 39c9 1beb 6b3eae cdfe',
    '氷':'3153 707e5d 16554a1d 77acde d498',
    '河':'1123 0526 0e39 42f2 d2debf 55a5ab5b55',
    '星':'31c1c63631 34c4 471b 39d9 3bcb 1eee 777e',
    '峠':'161b5b56 313c 8187 94d4 67f7 999f 99db',
    '無':'421505 32d2 06f6 1beb 434b 737b a3ab d3db 2c0f 5c6f 9caf dcef',
    '線':'310334 452729 092865 383f 2a0d 4b6d a082 82e2e88882 85e5 7a9a8c6e b8beaf e9cb badcfe',
    '局':'32d2d53532 353a2e1f 37e7eecf 69b9bc6c69',
    '測':'1123 0526 0e39 42929b4b42 4595 4898 5c3e 8cae b3bb e1eece',
    '量':'31c1c53531 33c3 06f6 38c8cc3c38 3aca 777e 2ddd 0fff',
    '岳':'c17233 3339 35d5 a5a9 19e9 2b2eee ebee 797e',
    'C':'c342242b4dcc',
    'P':'1d1231b1d3d7b919',
    'G':'c442242b4dcdca8a',
    'I':'31b1 717e 3ebe',
    'A':'1e72de 39b9',
    'L':'212ddd',
    'T':'11d1 717e',
    'K':'212e d12a 67de',
    'M':'2e2278c2ce',
    'm':'252d 272553677d 7764a3c5cd',
    'k':'212d 2869b4 679d',
    '.':'7c7e',
}

def paths(character):
    for s in GLYPHS[character].split():
        assert len(s)>=4 and len(s)%2==0,(character,s)
        yield [(int(s[i],16)/15,1-int(s[i+1],16)/15) for i in range(0,len(s),2)]

def outside(poly,quad):
    # Difference of convex polygons. The pieces are disjoint, so letter
    # junctions do not generate coplanar fragments or self-shadowing dots.
    for a,b in zip(quad,quad[1:]+quad[:1]):
        dx,dz=b[0]-a[0],b[1]-a[1]
        def half(p):return dx*(p[1]-a[1])-dz*(p[0]-a[0])
        inside=[];rest=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            u=half(p);w=half(q)
            (inside if u>=0 else rest).append(p)
            if (u<0)!=(w<0):
                r=p+(q-p)*(u/(u-w))
                inside.append(r);rest.append(r)
        if len(rest)>2:yield rest
        if len(inside)<3:break
        poly=inside

def install(stations,frame,box,geom):
    import numpy as np
    dark='143440';label='FAECD0';accent='F38F3A';wood='884932'
    for i,row in enumerate(stations):
        frame(i*300,'Board%02d'%i)
        x=3.14 if i==32 else -3.14;y=3.49 if i==0 else .08
        for j in [-1,1]:
            box(wood,(x+j*.86,y,.61),(.097,.108,1.22))
            box(dark,(x+j*.86,y,.14),(.135,.14,.28))
        box(wood,(x,y,1.51),(2.13,.17,.91))
        box(dark,(x,y,1.51),(2.09,.19,.876))
        box(accent,(x,y,1.99),(2.19,.221,.048))
        for side in [-1,1]:
            ink=[]
            def stroke(color,p,q,thick):
                p=np.array(p);q=np.array(q);d=q-p
                size=np.linalg.norm(d)
                if size<1.e-5:return
                u=d/size*thick*.39
                n=np.array((-d[1],d[0]))*(thick*.5/size)
                quad=[p-u-n,q+u-n,q+u+n,p-u+n]
                lo=np.min(quad,axis=0);hi=np.max(quad,axis=0)
                pieces=[quad]
                for left,right,prev in ink:
                    if left[0]>=hi[0] or left[1]>=hi[1] or right[0]<=lo[0] or right[1]<=lo[1]:continue
                    pieces=[chunk for poly in pieces for chunk in outside(poly,prev)]
                ink.append((lo,hi,quad))
                for poly in pieces:
                    pts=[(x+side*a,y-side*.102,z) for a,z in poly]
                    tris=[]
                    for j in range(1,len(poly)-1):
                        a,b=poly[j]-poly[0],poly[j+1]-poly[0]
                        if a[0]*b[1]-a[1]*b[0]>1.e-7:tris.append((0,j,j+1))
                    if tris:geom(color,pts,tris)
            def write(text,left,base,h,color=label):
                for ch in text:
                    if ch==' ':
                        left+=h*.29;continue
                    w=h*(.697 if ch.isascii() else 1)
                    for pen in paths(ch):
                        path=[(left+w*a,base+h*b) for a,b in pen]
                        for p,q in zip(path,path[1:]):
                            stroke(color,p,q,h*(.086 if ch.isascii() else .065))
                    left+=w*1.115 if ch!='.' else w*.74
            write('CP %02d'%i,-.948,1.64,.213,accent)
            title=NAMES[i//4] if i%4==0 else 'KAGAMI'
            write(title,-.07,1.63,.223 if i%4==0 else .2)
            stroke(accent,(-.949,1.52),(.937,1.52),.01)
            write('%d m'%round(row[4]),-.946,1.209,.194)
            # Destination and distance are relative to this side of the sign.
            ascending=side==1
            remain=24-i*.75 if ascending else i*.75
            if remain==0:
                write('KAGAMI',.095,1.212,.177,accent)
            else:
                for shift in [0,.071]:
                    stroke(accent,(-.045,1.26+shift),(.049,1.34+shift),.023)
                    stroke(accent,(.049,1.34+shift),(.14,1.26+shift),.023)
                write('%.2f km'%remain,.216,1.238,.135)
