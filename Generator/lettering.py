"""Hand-drawn, single stroke lettering for the outdoor park signs.
Pairs of hexadecimal digits give x/y on a 16 by 16 grid, from the upper left.
A space lifts the pen. The line strokes become geometry, no font dependency.
"""

NAMES=('鏡湖','裏見の滝','風の草原','白雲','氷河','星見峠','無線局','測量','鏡影岳')
GLYPHS={
    '山':'262ddd d6de 717d 2d2e',
    '頂':'1262 323d2e1d 71f1 b1a4 747bebe474 77e7 79e9 9c6e ccfe',
    'へ':'1955a9fd',
    '光':'7176 2345 d3b5 17e7 575b3d1e 979ebeecec',
    '通':'1124 17474b1e 4b7dee 62d298 7486 6c66e6ecdc 68e8 6aea a6ac',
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
    '北':'1464 616e 0c6a a1acbeeeec f4a7',
    '斗':'4274 1769 b1be 1bf8',
    '七':'19f5 515c6edeea',
    '×':'33cc c33c',
    '星':'31c1c63631 34c4 471b 39d9 3bcb 1eee 777e',
    '峠':'161b5b56 313c 8187 94d4 67f7 999f 99db',
    '無':'421505 32d2 06f6 1beb 434b 737b a3ab d3db 2c0f 5c6f 9caf dcef',
    '線':'310334 452729 092865 383f 2a0d 4b6d a082 82e2e88882 85e5 7a9a8c6e b8beaf e9cb badcfe',
    '局':'32d2d53532 353a2e1f 37e7eecf 69b9bc6c69',
    '測':'1123 0526 0e39 42929b4b42 4595 4898 5c3e 8cae b3bb e1eece',
    '量':'31c1c53531 33c3 06f6 38c8cc3c38 3aca 777e 2ddd 0fff',
    '影':'1191951511 1393 5657 07a7 29999b2b29 5b5f4f 3d1e 7d9e f1b5 f6b9 fbaf',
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
    '模':'0444 232e 250a 2649 52e2 7074 c0c4 65d5d96965 67d7 5beb 999b8d5e abdefe',
    '擬':'0434 212e0d 0a37 4172 7253 414674 4777 595c3e 3a7a 5c7d 91e1b4 94c6 86f6e8 b6be 9bdb 999c8e 9bbdfe',
    '信':'5117 353e 9182 52f2 64d4 67d7 69d9dd6d69',
    '号':'32c2c63632 08f8 584bdbddceae',
    '直':'12e2 7084 54c4cb5b54 57c7 59c9 262ded',
    '接':'0444 212e0d 0a47 91a2 52e2 6385 d3b5 45f5 b8ae c99d5e 48f8 979a7bde',
    '尾':'1e2932d2d535 c667 49d8 4ceb 878d9eeefc',
    '根':'0545 212e 250b 2649 6e62d2d868 65d5 6eac 89bdfe d9ab',
    '陰':'1e12 124436485a4b2b 5491f5 75c5 57d7b9 997a 5bfb 9b6ede bcfe',
    'で':'14d2 927457486b7cbd c4d6 e3f5',
    '弱':'1262662629696e4e 0a2b 0e4c 92d2d69699d9debe 8aab 8ecc',
    'い':'23464a5c6a b4d6ea',
    '中':'24d4da2a24 717e',
    '継':'310334 452729 092865 383f 2a0d 4b6d 717dee b2bb 8496 d4c6 88e8 b88b b8eb',
    '受':'d132 3355 7485 d3b5 1615e5e7 37c79c5d1e 487a9ccdfe',
    'し':'51595c7dacd9',
    'て':'24e2 a284666979abbd',
    '再':'12e2 2e25d5debe 728b 39c9 0bfb',
    '送':'1224 0747494b0e 4b7dfe 6284 c2a4 54d4 98badd 48e8 94988b5c',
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

def painter(x,y,side,geom):
    import numpy as np
    label='FAECD0'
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
    return stroke,write

def direction(i,side):
    assert 0<=i<=32 and side in (-1,1)
    destination='山頂へ' if side>0 else '鏡湖へ'
    return (NAMES[i//4] if i%4==0 else destination),(.75*(32-i if side>0 else i)),side

def spur():
    for i,x in enumerate([-3.35,-5.17,-7,-9,-11,-13,-15,-17,-19,-21]):
        yield x,[.48,.48,1.23,1.94][min(3,i)],-1,0
    for i in range(12):yield -22,.75-3*i,0,-1

def altitude_label(height):
    # Match Mathf.RoundToInt on a decimetre value, including half-even ties.
    return ('%.1f'%(round(float(height)*10)/10)).removesuffix('.0')

def register(i):
    # Clear the sight fan from the arrival apron to all four portal buttons.
    return (-4.60,3.70) if i==0 else (3.14 if i==32 else -3.14,.08)

def install(stations,frame,box,geom):
    dark='143440';accent='F38F3A';wood='884932'
    for i,row in enumerate(stations):
        frame(i*300,'Board%02d'%i)
        x,y=register(i)
        for j in [-1,1]:
            box(wood,(x+j*.86,y,.61),(.097,.108,1.22))
            box(dark,(x+j*.86,y,.14),(.135,.14,.28))
        box(wood,(x,y,1.51),(2.13,.17,.91))
        box(dark,(x,y,1.51),(2.09,.19,.876))
        box(accent,(x,y,1.99),(2.19,.221,.048))
        for side in [-1,1]:
            stroke,write=painter(x,y,side,geom)
            write('CP %02d'%i,-.948,1.64,.213,accent)
            title,remain,arrow=direction(i,side)
            write(title,-.07,1.63,.223 if i%4==0 else .245)
            stroke(accent,(-.949,1.52),(.937,1.52),.01)
            height=altitude_label(row[4])
            write(height+' m',-.946,1.209,.158 if '.' in height else .194)
            # Destination and distance are relative to this side of the sign.
            if remain==0:
                write('KAGAMI',.095,1.212,.177,accent)
            else:
                for shift in [-.036,.036]:
                    base=1.331+shift
                    for end in [-.045,.14]:
                        stroke(accent,(end,base-.04*arrow),(.049,base+.04*arrow),.023)
                write('%.2f km'%remain,.216,1.238,.135)
    # Japanese cap above the English Unity sign. Strokes face the arrival.
    frame(9600,'Board32')
    box(dark,(-9,3.52,1.812),(2.2,.19,.54))
    box(accent,(-9,3.52,2.105),(2.23,.205,.046))
    stroke,write=painter(-9,3.52,1,geom)
    write('光通信',-.36,1.637,.366)
    for q in [(-.66,1.955),(-.66,1.663),(-.46,1.809)]:
        stroke(accent,(-.912,1.809),q,.044)
    # Low enamel strips along the spur. Amber points to the mirror,
    # ivory to CP32. Both routes pass south of the survey monument.
    frame(9600,'Lookout')
    for x,y,dx,dy in spur():
        for side,c in [(1,'FF691D'),(-1,'FAECD0')]:
            a=x-dy*.32*side;b=y+dx*.32*side
            box(dark,(a,b,.011),(.47,.47,.018))
            for s in (-1,1):
                pts=[(a+side*(dx*k-dy*s*w),b+side*(dy*k+dx*s*w),.022)
                     for k,w in [(.151,0),(-.055,.16),(-.159,.16),(.047,0)]]
                geom(c,pts,[(0,1,2,3)[::s]])
    # The two routes are permanently visible with the volume down. A separate
    # Udon-driven marker sits to the left of the currently selected row.
    frame(7200,'Lab24')
    x=6.08;y=.63
    for a in [-.58,.58]:
        box(wood,(x+a,y,.55),(.10,.125,1.1))
        box(dark,(x+a,y,.12),(.17,.18,.24))
    box(wood,(x,y,1.704),(1.598,.155,1.736))
    box(dark,(x,y,1.704),(1.558,.19,1.702))
    box(accent,(x,y,2.585),(1.66,.24,.045))
    stroke,write=painter(x,y,1,geom)
    write('模擬信号',-.324,2.326,.149)
    stroke(accent,(-.702,2.25),(.702,2.25),.012)
    stroke('6D9597',(-.702,1.582),(.702,1.582),.009)
    for level,tone,title in [(2.058,accent,'直接  尾根の陰で弱い'),(1.386,'8BE6EB','中継局  受信して再送')]:
        write(title,-.553,level,.109,tone)
        h=level-.303
        def line(c,a,b,w=.014):stroke(c,(a[0],a[1]+h),(b[0],b[1]+h),w)
        for side in [-1,1]:
            t=side*.586
            line('FAECD0',(t,-.068),(t,.122))
            line('FAECD0',(t-.043,-.068),(t,.057))
            line('FAECD0',(t+.043,-.068),(t,.057))
            line('FAECD0',(t-.033,.105),(t+.033,.105))
        for a,b in [((-.394,-.063),(-.119,.111)),((-.119,.111),(-.069,.098)),
                    ((-.069,.098),(0,.146)),((0,.146),(.282,-.063)),
                    ((.179,.016),(.318,.074)),((.318,.074),(.419,-.063))]:
            line('6D9597',a,b,.016)
        if level>2:
            line(tone,(-.50,.064),(-.188,.064),.021)
            for j in range(3):
                line(tone,(.236+.097*j,.064),(.293+.082*j,.064),.017)
            for sign in [-1,1]:line(tone,(-.188,.064),(-.242,.064+sign*.041))
        else:
            line(tone,(-.5,.081),(0,.237),.021)
            line(tone,(0,.237),(.505,.081),.021)
            line('FAECD0',(0,.15),(0,.248))
            line('FAECD0',(-.035,.219),(.035,.219))
            for sign in [-1,1]:line(tone,(.505,.081),(.434,.103+sign*.043))
