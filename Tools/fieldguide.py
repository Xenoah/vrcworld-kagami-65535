"""Create the offline M38 field guide from the R3 route and Cycles views."""
import csv,math,struct,zipfile
from html import escape
import io
import re

VIEWS = ["gallery","ravine","cirque","pocket","rungmap","valley","overlook","firgrove","woodline","haze","before","snowbend","chute","fallreturn","stonebed","oldbed","heathsoil","bluesnow","pre14","post14","cedar","oldcedar","begin","lab00","map00","map16","oldrung","cove","banks","barebank","oldstart","arrival","seated","register00","previous","kiosk","ready","bareheath","shelter","reedline","tawny","grassfall","uppergrass","icefall","lab16","bridge","oldice","core0","midspan","return","oldbridge","oldreturn","ahead","lowstep","whitebend","quietbend","driftcrest","skyopen","stars","powder","foot","crestwalk"]

LABS=[f'{state}{cp:02d}' for cp in range(0,33,4) for state in ('idle','read')]
NEW={'bank':'powder','bend':'crestwalk','soil':'stonebed'}
SIGNAL=['reply','auto','lowblue','lowauto','amber','standby']
VIEWS+=LABS+list(NEW)+SIGNAL

LOOPS=[('A',11,'岩場'),('B',14,'雪渓'),('D',17,'氷の裂け目'),('E',19,'岩壁'),('C',25,'雪の稜線')]
FORKS=[k+d+suffix for k,_,_ in LOOPS for d in ('up','down') for suffix in ('','map')]
VIEWS+=FORKS

def side_paths(payload):
    """Read the exact collision strips from the provided Worlds archive."""
    with zipfile.ZipFile(io.BytesIO(payload)) as bundle:
        body=io.BytesIO(bundle.read('Assets/Kagami/Editor/Park.bytes'))
    assert body.read(4)==b'KAG1'
    traces={}
    while h:=body.read(54):
        key,_,n,t=struct.unpack('<40s6sii',h)
        key=key.split(b'\x00')[0].decode().split('_')[0]
        if key.startswith(('Byway','Pass')):
            assert key not in traces and n%2==0 and 200<n<450
            traces[key]=[((x+a)*.5,(z+c)*.5,(y+b)*.5)
                for x,y,z,a,b,c in struct.iter_unpack('<6f',body.read(n*12))]
        else:body.seek(n*12,1)
        body.seek(t*12,1)
    assert set(traces)=={'Byway11','Byway14','Byway25','Pass17A','Pass17B','Pass19A','Pass19B'}
    return traces

def fork_plan(route,paths,letter,cp):
    """Rigid plan view, no exaggeration. Local chord runs left to right."""
    line=[(float(row['x']),float(row['z']),float(row['y'])) for row in route[cp*300:cp*300+301]]
    extra=letter in 'DE'
    if extra:
        low=paths[f'Pass{cp}A']
        high=paths[f'Pass{cp}B']
        loop=low+high
        assert abs(math.dist(low[-1],high[0])-(9.30 if letter=='D' else 7.20))<.002
    else:loop=paths['Byway'+str(cp)]
    assert len(loop)=={'D':218,'E':222}.get(letter,221)
    # Include the two short lateral walks between the centres at the
    # junctions. The bridge and the vertical ladder count once each.
    chain=[line[40]]+loop+[line[260]]
    distance=200+sum(math.dist(p,q) for p,q in zip(chain,chain[1:]))
    dx=line[-1][0]-line[0][0]
    dz=line[-1][1]-line[0][1]
    r=math.hypot(dx,dz)
    assert r>100
    dx,dz=dx/r,dz/r
    def plane(p):
        x,z,_=p
        return x*dx+z*dz,x*dz-z*dx
    allpoints=[plane(p) for p in line+loop]
    a,b=zip(*allpoints)
    scale=min(640/(max(a)-min(a)),184/(max(b)-min(b)))
    def at(p):
        x,y=plane(p)
        return 388+(x-(max(a)+min(a))*.5)*scale,159+(y-(max(b)+min(b))*.5)*scale
    def stroke(points,width,colour):
        nums=' '.join('%.2f,%.2f'%at(p) for p in points)
        return f'<polyline stroke-width="{width}" stroke="{colour}" stroke-linejoin="round" stroke-linecap="round" fill="none" points="{nums}"/>'
    out=f'<svg viewBox="0 0 776 310" role="img" aria-label="{letter} の分岐。CP{cp:02d} から CP{cp+1:02d}。本線が緑、分岐が橙です。">'
    out+='<rect width="776" height="310" fill="#e6ece5" rx="5"/>'
    out+=f'<path d="M26 30h{100*scale:.2f}" stroke="#154e4a" stroke-width="3"/><text x="{36+100*scale:.2f}" y="37">100 m</text>'
    out+=f'<text x="675" y="37">N</text><path d="M-21 0H21M10 -7L21 0L10 7" stroke="#154e4a" fill="none" stroke-width="3" transform="translate(731,32) rotate({math.degrees(math.atan2(-dx,dz)):.3f})"/>'
    out+=stroke(line,5,'#135956')+stroke(chain,4,'#ad490c')
    for i,pos in enumerate((line[0],line[-1])):
        u,v=at(pos)
        out+=f'<circle cx="{u:.2f}" cy="{v:.2f}" r="7" fill="white" stroke="#135956" stroke-width="3"/>'
        out+=f'<text x="{u:.2f}" y="296" text-anchor="middle">CP{cp+i:02d}</text>'
    for p in (line[40],line[260]):
        u,v=at(p)
        out+=f'<circle cx="{u:.2f}" cy="{v:.2f}" r="6" fill="#ad490c" stroke="white" stroke-width="2"/>'
    if extra:
        u,v=at(low[-1])
        out+=f'<rect x="{u-6:.2f}" y="{v-6:.2f}" width="12" height="12" fill="#19446f" stroke="white" stroke-width="2"/>'
    return out+'</svg>',round(distance)

def image_path(name):
    if name in FORKS:return 'Blender/Views/Kagami-M38-'+name+'.webp'
    if name in LABS:return 'Blender/Views/Kagami-M37-'+name+'.webp'
    if name in NEW or name in SIGNAL:return 'Blender/Views/Kagami-M37-'+NEW.get(name,name)+'.png'
    if name in ('powder','foot','crestwalk'):return 'Blender/Views/Kagami-M36-'+name+'.png'
    return _original_path(name).removesuffix('.png')+'.webp'


def _original_path(name):
    if name in ('skyopen','stars'):return 'Blender/Views/Kagami-M35-'+name+'.png'
    if name in ('whitebend','quietbend','driftcrest'):return 'Blender/Views/Kagami-M34-'+name+'.png'
    if name in ('ahead','lowstep'):return 'Blender/Views/Kagami-M33-'+name+'.png'
    if name=='oldice':return 'Blender/Views/Kagami-M29-icefall.png'
    if name in ('lab16','core0'):return 'Blender/Views/Kagami-M31-'+name+'.png'
    if name=='icefall':return 'Blender/Views/Kagami-M30-icefall.png'
    if name=='oldbridge':return 'Blender/Views/Kagami-M30-bridge.png'
    if name=='oldreturn':return 'Blender/Views/Kagami-M31-return.png'
    if name in ('bridge','midspan','return'):return 'Blender/Views/Kagami-M32-'+name+'.png'
    if name=='bareheath':return 'Blender/Views/Kagami-M22-heathsoil.png'
    if name in ('heathsoil','shelter','reedline','tawny','grassfall','uppergrass'):return 'Blender/Views/Kagami-M29-'+name+'.png'
    if name in ('cove','banks','cedar'):return 'Blender/Views/Kagami-M26-'+name+'.png'
    if name=='barebank':return 'Blender/Views/Kagami-M24-cedar.png'
    if name in ('map00','map16'):return 'Blender/Views/Kagami-M25-'+name+'.png'
    if name=='oldrung':return 'Blender/Views/Kagami-M18-rungmap.png'
    if name=='oldstart':return 'Blender/Views/Kagami-M24-begin.png'
    if name in ('begin','arrival','kiosk','ready'):return 'Blender/Views/Kagami-M28-'+name+'.png'
    if name=='previous':return 'Blender/Views/Kagami-M27-arrival.png'
    if name in ('seated','register00'):return 'Blender/Views/Kagami-M27-'+name+'.png'
    if name=='lab00':return 'Blender/Views/Kagami-M24-'+name+'.png'
    if name=='oldcedar':return 'Blender/Views/Kagami-M15-cedar.png'
    if name in ('before','snowbend','chute','fallreturn'):return 'Blender/Views/Kagami-M21-'+name+'.png'
    if name in ('stonebed','oldbed','bluesnow'):return 'Blender/Views/Kagami-M22-'+name+'.png'
    if name in ('pre14','post14'):return 'Blender/Views/Kagami-M25-'+name+'.png'
    if name=='valley':return 'Blender/Views/Kagami-M16-ravine.png'
    if name=='haze':return 'Blender/Views/Kagami-M19-ravine.png'
    edition='M25' if name in ('pocket','rungmap') else 'M20' if name in ('ravine','firgrove','woodline') else 'M19'
    return 'Blender/Views/Kagami-'+edition+'-'+name+'.png'

STYLE = """
:root{color-scheme:light;--ink:#123435;--green:#135956;--paper:#f6f4ec;--orange:#f8ab5a;--rust:#914009;--line:#c9d3ca}
*{box-sizing:border-box}
html{font:16px/1.85 "Yu Gothic",system-ui,sans-serif;background:var(--paper);color:var(--ink);scroll-padding:18px}
body,h1,h2,h3,p,figure{margin:0}h1,h2,h3{line-height:1.4;text-wrap:balance}
h1{font-size:clamp(1.8rem,4.7vw,3.8rem);letter-spacing:.04em;margin:12px 0}
h2{font-size:clamp(1.55rem,3.6vw,2.55rem);margin:6px 0 16px}
h3{font-size:1.3rem;margin:6px 0 12px}p{max-width:53em;margin:8px 0}
a{color:inherit;text-underline-offset:.3em}a:focus-visible{outline:4px solid #de8a2e;outline-offset:3px}
a:hover{text-decoration-color:var(--rust)}
.wrap,main{width:min(1160px,90%);margin:auto}
header,footer{background:var(--ink);color:var(--paper);padding:36px 0}
small,.stamp{font:700 .87rem/1.65 ui-monospace,monospace;letter-spacing:.08em;color:var(--rust)}
header .stamp,footer .stamp{color:var(--orange)}
.hero,.half,.tiles,.post,.facts{display:grid;gap:24px}
.hero{grid-template-columns:1fr 1fr;align-items:center}
.half{grid-template-columns:repeat(2,minmax(0,1fr));margin-top:20px}
.tiles{grid-template-columns:repeat(3,minmax(0,1fr));margin-top:24px}
.post{grid-template-columns:minmax(0,2fr) minmax(0,3fr);align-items:start;border-top:1px solid var(--line);padding:24px 0}
.post:target{background:#e4ebe0;outline:10px solid #e4ebe0}
.post .pair{margin:0}.post svg{margin:14px 0}.post .pair label{padding:11px 12px;margin:6px 5px 12px 0;background:#e3e8df;border-radius:4px}
.post .pair label:has(input:checked){background:var(--green);color:white}.post .pair input{accent-color:var(--orange)}
.post h3{font-size:1.6rem}.post .title{font-weight:700;color:var(--green)}
.facts{grid-template-columns:repeat(4,minmax(0,1fr));border-bottom:1px solid var(--line);padding:24px 0}
.facts strong{display:block;font-size:clamp(1.15rem,2.1vw,1.65rem);font-variant-numeric:tabular-nums}
nav{display:flex;gap:10px 22px;flex-wrap:wrap;margin-top:22px;font-weight:600}
figure a,img{display:block;width:100%;height:auto}
figcaption{font-size:.88rem;line-height:1.65;margin-top:7px}
img{background:#acc1c4}
.pair{min-width:0;margin:18px 0 0;padding:0;border:0}
.pair legend{font-size:1.1rem;font-weight:700}
.pair label{cursor:pointer;display:inline-block;padding:11px 14px 11px 0}
.pair input{margin:0 .45rem 0 0;accent-color:var(--green)}
.pair label:has(input:checked){color:var(--green);font-weight:700}
.pair label:has(input[value="new"]:checked)~div:not(.current),
.pair label:has(input[value="sky"]:checked)~div:not(.haze),
.pair label:has(input[value="old"]:checked)~div:not(.prior){display:none}
.pair figure{margin:0}
section{padding:44px 0;border-bottom:1px solid var(--line)}
svg{width:100%;height:auto;display:block}
.camps{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));gap:4px}
.camps a{display:flex;flex-direction:column;align-items:center;justify-content:center;background:#dfe9de;
text-decoration:none;padding:10px 3px;font-size:.93rem;line-height:1.6}
.camps a:hover{background:#f6d5ad}.camps span{font-size:.81rem}
article{min-width:0}footer{overflow-wrap:anywhere}
details{margin-top:20px;border:1px solid var(--line);padding:14px}
summary{cursor:pointer;font-weight:bold}
table{width:100%;border-collapse:collapse;text-align:left;font-variant-numeric:tabular-nums;font-size:.92rem}
th,td{padding:6px 4px;border-bottom:1px solid var(--line)}td:nth-child(n+2),th:nth-child(n+2){text-align:right}
@media(max-width:940px){.camps{grid-template-columns:repeat(3,1fr)}.tiles{grid-template-columns:1fr 1fr}.hero{grid-template-columns:1fr}}
.plan{overflow-x:auto;margin:22px 0}.plan svg{min-width:770px}.plan text{font:bold 16px ui-monospace,monospace}.plan a:hover circle,.plan a:focus circle{fill:#ee8736}
.post svg{border-radius:4px;background:#e6ece5}.post svg text{font:bold 14px ui-monospace,monospace}
@media(max-width:680px){.post,.half,.tiles{grid-template-columns:1fr;gap:20px}.facts{grid-template-columns:repeat(2,1fr);gap:10px}section{padding:28px 0}header,footer{padding:23px 0}.post{gap:14px}.wrap,main{width:91%}details{padding:9px}th,td{padding:5px 2px}.camps a{font-size:.87rem}.camps span{font-size:.78rem}}
.switches{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}
.switches a,.choice label{display:inline-block;background:#dfe9de;color:var(--ink);padding:9px 12px;border-radius:5px}
.choice{display:grid;grid-template-columns:minmax(0,43fr) minmax(0,57fr);gap:26px;padding:28px 0;border-top:1px solid var(--line)}
.choice:target{background:#eaf0e6;outline:8px solid #eaf0e6}
.choice .pair{margin:0}.choice .pair label{padding:8px 10px;margin:5px 4px 10px 0}
.choice .pair label:has(input:checked){background:var(--green);color:white}.choice input{accent-color:var(--orange)}
.choice svg{margin:16px 0 8px}.choice svg text{font:700 25px ui-monospace,monospace;fill:#123435}
.pair label:has(input[value="four"]:checked)~div:not(.reverse){display:none}
@media(max-width:940px){.choice{grid-template-columns:1fr;gap:12px}}
@media print{.post,figure{break-inside:avoid}nav{display:none}.wrap,main{width:100%}}
"""

def plan(rows,start,end,overview=False):
    """Keep a constant horizontal scale and face the summit to the right."""
    width,height=(1040,358) if overview else (480,260)
    region=rows[start*300:end*300+1]
    x=[float(row['z']) for row in region]
    y=[float(row['x']) for row in region]
    rate=min((width-84)/(max(x)-min(x)),(height-136)/(max(y)-min(y)))
    mx,my=(min(x)+max(x))/2,(min(y)+max(y))/2
    xy=[(width/2+rate*(a-mx),height/2+11+rate*(b-my)) for a,b in zip(x,y)]
    line=' '.join('%.2f,%.2f'%p for p in xy)
    name='本線の平面図' if overview else f'CP{start:02d} から CP{end:02d} までの平面図'
    fig=f'<svg viewBox="0 0 {width} {height}" role="group" aria-label="{name}。右が北です。">'
    fig+=f'<rect width="{width}" height="{height}" rx="5" fill="#e6ece5"/>'
    scale=1000 if overview else 250
    fig+=f'<path stroke="#597773" d="M18 20h{scale*rate:.2f}" stroke-width="3"/><text x="{24+scale*rate:.2f}" y="25" fill="#214645">{scale} m</text>'
    fig+=f'<text x="{width-18}" y="25" text-anchor="end" fill="#214645">N →</text>'
    fig+=f'<polyline points="{line}" fill="none" stroke="#154e4a" stroke-linecap="round" stroke-linejoin="round" stroke-width="3.5"/>'
    for j,(px,py) in enumerate(xy[::300],start):
        camp=j%4==0
        if not camp and overview:
            fig+=f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2.5" fill="#fcf4e4" stroke="#154e4a"/>'
            continue
        label=f'CP{j:02d}'
        radius=7 if camp else 4
        ink='#ef944e' if camp else '#fffdf0'
        if overview:
            # Keep labels apart even where the route doubles back.
            tx=48+118*(j//4)
            ty=height-21 if (j//4)%2==0 else 52
        else:
            tx=40+100*(j-start)
            ty=height-18 if (j-start)%2==0 else 53
        if camp:fig+=f'<a href="#cp{j:02d}" aria-label="{label} の観測方法">'
        y1=ty-18 if ty>py else ty+5
        fig+=f'<path stroke="#718982" d="M{px:.2f} {py:.2f} L{tx} {y1}"/>'
        fig+=f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{radius}" fill="{ink}" stroke="#154e4a" stroke-width="2"/>'
        if camp:fig+=f'<rect x="{tx-31}" y="{ty-23}" width="62" height="33" rx="6" fill="#d2e1d6"/>'
        fig+=f'<text x="{tx}" y="{ty}" text-anchor="middle" fill="#154e4a">{label}</text>'
        if camp:fig+='</a>'
    return fig+'</svg>'

def field_guide(data,rev):
    assert re.fullmatch('[a-f0-9]{40}',rev)
    def read(key):
        return list(csv.DictReader(io.StringIO(data['Design/'+key+'.csv'].decode())))
    stations,route=read('Stations'),read('Route')
    assert len(stations)==33 and len(route)==9601
    assert stations==route[::300] and float(stations[-1]['altitude_m'])==6553.5
    labels=[
      ('鏡湖','光を受け取る','受光器を開いて山頂からの光を待ちます。信号の到着後にもう一度 OPEN を押すと、山頂に青い返信が届きます。'),
      ('裏見の滝','水量と電力を比べる','水門で流量を変えてから LOAD で負荷を調整します。落差 5 m、効率 60% なら、流量 3 L/s で約 88.3 W。25 W の電灯を何灯点けられるでしょうか。'),
      ('風の草原','風上を見つける','吹流しの先端が風下です。WIND を押すと風向計が 60 度ずつ回ります。矢印を風上に向けると、風速 6 m/s の表示が現れます。'),
      ('白雲デッキ','雲から出ている峰を数える','CLOUDS で白い雲の層を上げます。模型には高さの違う五つの峰があります。雲の上に残った数を表示と比べてください。'),
      ('氷河の書庫','氷の中の気泡を探す','ICE を押すと、上下の目印が右に一つ進みます。白い気泡を数えて、上の表示と比べてみてください。'),
      ('星見峠','淡い星を浮かべる','SKY で遮光板を開閉します。光を遮ったときだけ見える星はどこにあるでしょうか。'),
      ('雷鳥無線局','尾根を越えて受信する','RADIO を押して直接受信と中継を切り替えます。尾根の陰で直接の信号が弱くなる想定です。白い印が下段へ移ると、中継局が信号を受け取って再送します。模擬信号を使い、実際の電波は送受信しません。'),
      ('測量の鞍部','山頂までを測る','SURVEY で照準を重ねます。山頂への直線距離は約 1,979 m。曲がりながら登る道の残り 3 km と比べてみてください。'),
      ('鏡岳山頂','鏡湖へ光を送る','石標の先から木道を左へ。湖畔を見るときは、床の真鍮の目盛りから南の柵に少し近づきます。展望台で X と Y、または ASSIST で照準を合わせて鏡を押します。受光器で手動返信があると青く点灯します。再送は 15 秒後です。')]
    def altitude(row):
        return format(round(float(row['altitude_m'])*10)/10,',.1f').removesuffix('.0')
    seen=set()
    def photo(name,caption):
        assert name in VIEWS
        navigation=name in ('pocket','rungmap','pre14','post14','map00','map16','oldrung')
        path=image_path(name)
        assert path in data and name not in seen
        seen.add(name)
        w,h=(1920,1080) if name in ('powder','foot','crestwalk','whitebend','quietbend','driftcrest','skyopen','stars','ahead','lowstep','icefall','lab16','bridge','oldice','core0','oldbridge','oldreturn','midspan','return','cedar','oldcedar','begin','lab00','cove','banks','barebank','oldstart','arrival','seated','register00','previous','kiosk','ready') else (1440,810) if navigation else (1280,720)
        if name in LABS or name in FORKS:w,h=1440,810
        if name in NEW or name in SIGNAL:w,h=1920,1080
        lazy='' if name=='gallery' else ' loading="lazy"'
        return (f'<figure><a href="{path}"><img{lazy} src="{path}" width="{w}" height="{h}" '
                f'alt="{escape(caption)}"></a><figcaption>{escape(caption)}</figcaption></figure>')


    def scale(row):
        return 40+float(row['distance_m'])*.04,191-(float(row['altitude_m'])-2449)/26
    line=' '.join('%.2f,%.2f'%scale(row) for row in route)
    page=f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>鏡岳自然技術公園　6,553.5 m ｜ 登山と観測の手引き</title>
<style>{STYLE}</style></head><body>
<header id="top"><div class="wrap"><div class="hero">
<div><div class="stamp">KAGAMI　 /　 FIELD GUIDE　 03　 ·　 M38</div>
<h1>鏡岳自然技術公園</h1><p>鏡湖から標高 6,553.5 m の頂へ。水車の電力を測り、氷の層をのぞき、最後は湖畔の仲間と光で合図を交わします。</p>
<p>本線 24 km の道のりとキャンプごとの観測方法をまとめました。足元の踏み跡、登りと下りの道標、谷の森、雲海、携帯地図を Blender Cycles で撮影しました。撮影は計 {len(VIEWS)} 枚です。分岐の 10 か所では、同じ位置で地図を開く前と後を比べられます。Unity と VRChat の動作は未確認です。</p>
</div>{photo('gallery','氷壁の間を通る本線　11.33 km・標高 '+altitude(route[4532])+' m')}</div>
<nav aria-label="目次"><a href="#profile">行程</a><a href="#map">地図と移動</a><a href="#trail">沿道と分岐</a><a href="#forks">5 本の分岐</a><a href="#ladder">梯子</a><a href="#labs">9 つの観測地点</a><a href="#signal">光の返信</a><a href="#files">導入と検査</a></nav>
</div></header><main><div class="facts"><div>出発<strong>2,449 m</strong></div><div>到着<strong>6,553.5 m</strong></div><div>高低差<strong>4,104.5 m</strong></div><div>本線の長さ<strong>24.00 km</strong></div></div>
<section id="profile"><div class="stamp">01　 /　 PROFILE</div><h2>750 m ごとに道標を確認</h2>
<p>橙の標識をたどると、3 km おきに観測キャンプに着きます。標識の反対側には下山方向と鏡湖までの距離が書かれています。図の下のキャンプを選ぶと、観測方法へ移動します。</p>
<div class="plan" tabindex="0" aria-label="横に移動できる本線図">{plan(route,0,32,True)}</div>
<p>平面図は右が北です。橙の丸は観測キャンプ、白い丸は途中の道標を示します。小さな画面では左右にスクロールできます。下のグラフは歩く距離と標高の関係です。</p>
<svg viewBox="0 0 1040 250" role="img" aria-label="本線の標高断面図。横軸は斜面に沿った距離、縦軸は標高。">
<polygon points="40,213 {line} 1000,213" fill="#dce7df"/><polyline points="{line}" fill="none" stroke="#185958" stroke-width="4"/>'''
    links=[]
    rows=[]
    for i,row in enumerate(stations):
        x,y=scale(row)
        major=i%4==0
        if major:
            page+=f'<path d="M{x} {y:.2f} V213" stroke="#819e90" stroke-width="2"/>'
            page+=f'<text x="{x}" y="242" text-anchor="middle" fill="#123435" font-size="22">{i*3//4} km</text>'
            links.append(f'<a href="#cp{i:02d}"><small>CP{i:02d}</small>{labels[i//4][0]}<span>{altitude(row)} m</span></a>')
        radius,ink=(8,'#a94816') if major else (3,'#185958')
        page+=f'<circle cx="{x}" cy="{y:.2f}" r="{radius}" fill="{ink}"/>'
        rows.append(f'<tr><td>CP{i:02d}</td><td>{i*.75:.2f}</td><td>{altitude(row)}</td><td>{24-i*.75:.2f}</td></tr>')
    page+='</svg><div class="camps">'+''.join(links)+'</div>'
    page+='<details><summary>33 地点の標高と残りの距離</summary><table><thead><tr><th>地点</th><th>本線 km</th><th>標高 m</th><th>残り km</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></details>'

    page+='''</section><section id="map"><div class="stamp">02　 /　 ORIENTATION</div>
<h2>現在地を見て、キャンプへ戻る</h2>
<p>地形図は右が北です。橙が現在地、水色が選んだキャンプです。PREV と NEXT で行き先を選び、OPEN を確かめて WARP を押すと自分だけが移動します。未訪問先の LOCKED、現在地の HERE、読み込み中の LOADING では動きません。</p>'''

    page+='''<h3>携帯地図を開く</h3>
<p>正面に空間がある所で、PC は J キー、VR は左グリップを 0.42 秒以内に 2 回押します。キャンプの MAP からも開けます。NEAR は最寄りの地点、BEST は最高到達地点です。同じ操作で閉じるか、表示した所から 3 m を超えて離れると閉じます。</p>
<p>登るときは緑の UP、下るときは青の DOWN を見ます。どちらも足元の道、向かう方向、次の CP までの道のりを表します。AHEAD は前、LEFT は左、RIGHT は右、BEHIND は後ろです。鏡湖に着くと青の欄に BASE CAMP、山頂に着くと緑の欄に SUMMIT が出ます。</p>
<p>分岐に入ると A〜E の道名に変わり、合流後の距離も含めて表示します。梯子のそばで USE AT LIP が出たら足場のボタンを使います。CHECK MARKERS が出たときは、周囲の道標を確認してください。地図を見ても到達記録は変わりません。</p>'''

    page+='<p>橙の四角が現在地で、隣の水色の矢印は顔を向けた方角です。右が北です。頭を回しても紙面はその場に残ります。真上や足元を向いたときは体の向きを使います。NEAR は近くの地点、BEST は順番に通過した最高地点で、梯子の途中では異なる番号が出ることがあります。</p>'
    page+='<div class="half">'+photo('pocket','CP14 から正面へ約 750 m で CP15、後ろへ約 750 m で CP13。顔はほぼ西を向いています。')+photo('map16','氷河のキャンプ CP16。水色の四角は行き先、橙色の四角は現在地です。')+'</div>'
    page+='''<fieldset class="pair ladder"><legend>梯子の途中で E の記号と顔の向きを見分ける</legend>
<label><input name="chevron" type="radio" value="new" checked>引き線付きの地図</label>
<label><input name="chevron" type="radio" value="old">改修前の地図</label>'''
    page+='<div class="current">'+photo('rungmap','M25　岩壁の 12 段目。E の丸印と、現在地の水色の矢印が離れています。')+'</div>'
    page+='<div class="prior">'+photo('oldrung','M18　同じ向きで撮影した旧地図。矢印と E が重なっています。')+'</div></fieldset>'
    page+='<p>青い欄には出発側へ戻る操作が出ます。CP20 の方が近くても、通過記録は CP19 です。</p>'
    page+='''<h3>鏡湖の出発地点で地図を見つける</h3>
<p>正面に登山道があります。左手の地図台で、地形図の下に並ぶ四つのボタンを探してください。右手の再開操作と光通信は別の装置です。</p>'''
    page+='''<fieldset class="pair launch"><legend>到着地点で正面を向く</legend>
<label><input name="launch" type="radio" value="new" checked>縦に並べた操作盤</label>
<label><input name="launch" type="radio" value="old">以前の操作盤</label>'''
    page+='<div class="current">'+photo('arrival','M28　右の操作盤の下段が AUDIO です。目の高さ 1.65 m、垂直画角約 60 度。')+'</div>'
    page+='<div class="prior">'+photo('previous','M27　同じ位置から見ると、出発の案内と音量操作の一部は画面の外にあります。')+'</div></fieldset>'
    page+='''<fieldset class="pair return"><legend>右の操作盤で確認できること</legend>
<label><input name="restart" type="radio" value="new" checked>はじめての登山</label>
<label><input name="restart" type="radio" value="old">山頂までの記録あり</label>'''
    page+='<div class="current">'+photo('kiosk','START が出たら正面の登山道へ。ボタンを押さずに出発できます。')+'</div>'
    page+='<div class="prior">'+photo('ready','記録を復元した例です。上段を選ぶと CP32 から再開し、下段を選ぶと自分の音量だけが変わります。')+'</div></fieldset>'
    page+='<p>自動では移動しません。AUDIO は ON、LOW、OFF の順に変わります。写真は登山の記録と音量を別々に変えた例です。</p>'
    page+=photo('seated','地図台を見るには左へ約 30 度。目の高さ 1.10 m。')
    page+='''<fieldset class="pair start"><legend>左後方から地図と操作盤の見え方を比べる</legend>
<label><input name="start" type="radio" value="new" checked>移設後</label>
<label><input name="start" type="radio" value="old">移設前</label>'''
    page+='<div class="current">'+photo('begin','M28　案内板の右に、地形図と四つのボタンが見えます。')+'</div>'
    page+='<div class="prior">'+photo('oldstart','M24　同じ場所から見ると、案内板が地形図とボタンの一部に重なります。')+'</div></fieldset>'
    page+=photo('map00','鏡湖の地図台。PREV と NEXT で行き先を選びます。OPEN のときだけ WARP が使えます。')
    page+='''<fieldset class="pair gate"><legend>CP14 を越えるときの表示</legend>
<label><input name="gate" type="radio" value="new" checked>手前 10 cm</label>
<label><input name="gate" type="radio" value="old">通過後 10 cm</label>'''
    page+='<div class="current">'+photo('pre14','登りの目標は CP14。緑の UP 欄に 5 m 未満と出ます。')+'</div>'
    page+='<div class="prior">'+photo('post14','CP14 は青い DOWN 欄へ移り、登りの目標は CP15 に切り替わります。')+'</div></fieldset>'
    page+='<p>この 2 枚では、地図を開いたまま 20 cm 進みました。紙面は同じ位置に残ります。NEAR は最寄り、BEST は保存済みの最高地点です。案内だけでは通過記録は進みません。</p>'
    page+='''<h3>再参加と落下復帰</h3>
<p>再参加時は鏡湖から始まります。保存記録の読み込み後に RESUME を選ぶと、順に通過した最高地点に戻れます。第 3 ルートの記録は旧版と別に保存します。キャンプ間の移動と梯子の使用で最高到達地点は変わりません。落下時は最後の有効な地点や梯子の足場へ戻ります。</p></section>'''
    page+='''<section id="trail"><div class="stamp">03　 /　 THE TRAIL</div><h2>林縁から雪の稜線へ</h2>
<p>整備された路肩が途切れても、橙の杭を目印に進めます。金色の二本線の先は岩や雪の分岐道です。A は CP11 の先で右に入る岩場、B は CP14 の先で左に入る雪渓、C は CP25 の先で右に入る稜線です。どの道も次のチェックポイントの手前で本線に合流します。看板の残り距離は本線換算です。</p>'''
    page+='''<h3 id="forks">どちらの入口から入る？</h3>
<p>次の CP までの本線はすべて 750 m です。どの分岐も、本線をたどって最初の約 100 m で選べます。携帯地図の上端には、入口の約 60 m 手前から赤茶色の帯が出ます。FACING UP は山頂、FACING DOWN は鏡湖に向いたときの左右です。HERE が出たら足を止め、地図を閉じて標識を探してください。</p>
<p>図では低い CP を左、高い CP を右にそろえました。緑が本線、橙が分岐、青の四角が梯子です。北の向きは図ごとに変わります。距離は両端の CP 間で、歩道の中心から分岐へ渡る短い横移動と梯子の長さを含む目安です。</p>
<div class="switches" aria-label="分岐を選ぶ">'''
    for k,cp,name in LOOPS:
        page+=f'<a href="#fork{k}">{k}　{name}</a>'
    page+='</div>'
    paths=side_paths(data['Kagami-Worlds-Import.zip'])
    for k,cp,name in LOOPS:
        chart,metres=fork_plan(route,paths,k,cp)
        above,below=('右','左') if k in 'ACE' else ('左','右')
        advice={'A':'白い縦線と橙の回り道を描いた看板を探します。',
            'B':'雪渓に沿って金色の目印をたどります。',
            'C':'稜線の外側に立つ二本線の杭と看板が目印です。',
            'D':'水色の三本線と梯子の絵が目印です。氷の裂け目を 9.30 m の梯子橋で渡ります。',
            'E':'梯子の絵から進むと高さ 7.20 m の岩壁に着きます。24 段の足場で一段ずつ移動できます。'}[k]
        page+=f'''<article id="fork{k}" class="choice"><div><div class="stamp">CP{cp:02d} – CP{cp+1:02d}　 /　 約 {metres} m</div>
<h3>{k}　{name}</h3><p><strong>登りは{above}、下りは{below}。</strong>{advice}</p>{chart}
<a href="#forks">分岐を選び直す</a></div><fieldset class="pair fork"><legend>入口の 10 m 手前、眼高 1.60 m</legend>'''
        views=[('up','old','prior','登り'),('upmap','new','current','登りの地図'),('down','sky','haze','下り'),('downmap','four','reverse','下りの地図')]
        for suffix,val,group,label in views:
            chosen=' checked' if val=='old' else ''
            page+=f'<label><input type="radio" name="fork{k}" value="{val}"{chosen}>{label}</label>'
        for suffix,val,group,label in views:
            climb=suffix.startswith('up')
            offset=90 if climb else 660
            station=cp if climb else cp+1
            toward=above if climb else below
            position=route[cp*300+offset*2//5]
            caption=f'{label}　CP{station:02d} から本線を 90 m 進んだ地点、標高 {altitude(position)} m。{k} は進行方向の{toward}側です。'
            page+=f'<div class="{group}">'+photo(k+suffix,caption)+'</div>'
        page+='</fieldset></article>'
    page+='<p><a href="QA/mouths.txt">分岐標識への視線検査</a>　<a href="QA/forkviews.txt">携帯地図の文字の大きさ</a></p>'
    page+='''<h3>足元の踏み跡と道幅</h3>
<p>本線 10,020 m 地点で少し下を向き、石の間を通る踏み跡を見てください。土や岩が顔を出す区間でも足元には歩ける余裕があります。狭く見える跡に沿って一列で進む必要はありません。</p>
<fieldset class="pair gravel"><legend>岩壁の手前で足元を比べる</legend>
<label><input name="pebbles" type="radio" value="new" checked>石と踏み跡</label>
<label><input name="pebbles" type="radio" value="sky">斜面を調整する前</label>
<label><input name="pebbles" type="radio" value="old">元の路面</label>'''
    page+='<div class="current">'+photo('soil','M37　石の粒が残る中央から左の斜面へ、光の変化をたどれます。')+'</div>'
    page+='<div class="haze">'+photo('stonebed','M22　標高 3,851.7 m。石が露出する路肩と踏み固めた部分を見比べてください。')+'</div>'
    page+='<div class="prior">'+photo('oldbed','M21　同じ地点で撮影した旧路面。')+'</div></fieldset>'
    page+='''<h3>草原から岩場へ</h3>
<p>風の草原を過ぎたら、土の色と草丈の変化を見てください。7,015 m 地点からは、左に穂のついた草、右に橙の道標が見えます。</p>
<fieldset class="pair heath"><legend>標高 3,346 m の路肩を見比べる</legend>
<label><input name="sedges" type="radio" value="new" checked>穂のある草原</label>
<label><input name="sedges" type="radio" value="old">草を加える前</label>'''
    page+='<div class="current">'+photo('heathsoil','M29　岩の手前に風になびく草の葉。本線の中央を歩けます。')+'</div>'
    page+='<div class="prior">'+photo('bareheath','M22　同じ目線から見た土の路肩。')+'</div></fieldset>'
    page+='<div class="half">'
    for view,metres,text in [('reedline',5892.5,'草原の入口'),('shelter',6522.5,'草原の先の丘'),
                              ('tawny',6945,'土の斜面に続く穂'),('grassfall',7722.5,'岩の間を登る'),
                              ('uppergrass',8670,'分岐に沿う短い草'),('bluesnow',17535,'雪道を下る')]:
        row=route[int(metres/2.5)]
        page+=photo(view,f"{text}　{metres:,.0f} m 地点・標高 {altitude(row)} m")
    page+='</div><p><a href="QA/heath.txt">草の位置と地中の岩を測った記録</a></p>'
    page+='<p><a href="QA/treads.txt">39 面の踏み跡と境界の検査記録</a></p>'
    page+='''<h3>下山するときの目印を探す</h3>
<p>CP22 から CP21 に下る途中、本線 16,195 m で左に曲がる手前です。進行方向を向いて橙と白の目印を探してください。道を見失ったら、足を止めて携帯地図で青い DOWN の方向を確かめられます。</p>
<fieldset class="pair way"><legend>雪の折り返しを同じ視点で比べる</legend>
<label><input name="wand" type="radio" value="new" checked>目印あり</label>
<label><input name="wand" type="radio" value="old">追加前</label>'''
    page+='<div class="current">'+photo('snowbend','M21　20 m 先に白帯のある橙の目印。進行方向を向いたまま、左右の雪面を見比べてください。')+'</div>'
    page+='<div class="prior">'+photo('before','M20　既存の標識は折り返しの先です。')+'</div></fieldset>'
    page+='''<h3>雪の中で目印を見つける</h3>
<p>CP22 から下る同じ曲がり角で、画面を切り替えながら正面の杭を探してください。続く稜線の写真は CP27 から測量所へ向かう途中です。</p>
<fieldset class="pair weather"><legend>標高 5,061 m・眼高 1.10 m</legend>
<label><input name="flurry" type="radio" value="new" checked>雪が舞うとき</label>
<label><input name="flurry" type="radio" value="old">雪が止んだとき</label>'''
    page+='<div class="current">'+photo('whitebend','降雪中の構図　16,195 m 地点')+'</div>'
    page+='<div class="prior">'+photo('quietbend','休止中の構図　同じ位置・同じ画角')+'</div></fieldset>'
    page+='''<h3>足跡が消えたら、橙の杭を探す</h3>
<p>CP27 から測量所を経て CP29 へ。風で雪がかぶると、足跡はところどころ途切れます。杭の白い帯が次の目印です。進行方向に迷ったら、携帯地図で次の番号と自分の向きを確かめてください。</p>
<fieldset class="pair snowtrack"><legend>標高 5,976 m の稜線・眼高 1.60 m</legend>
<label><input name="snowtrack" type="radio" value="new" checked>雪に残る足跡</label>
<label><input name="snowtrack" type="radio" value="sky">光の境目を直す前</label>
<label><input name="snowtrack" type="radio" value="old">以前の縁取り</label>'''
    page+='<div class="current">'+photo('bank','M37　左の青い氷の手前で、斜面から登山道にかけて影の境目が薄くなります。')+'</div>'
    page+='<div class="haze">'+photo('powder','M36　測量所へ続く斜面。足元から遠くの杭に目を移します。')+'</div>'
    page+='<div class="prior">'+photo('driftcrest','M34　同じ 20,652.5 m 地点で左右の縁取りがあったとき。')+'</div></fieldset>'
    page+='<div class="half">'+photo('foot','20,622.5 m　浅く残る爪先とかかと。現地のプレイヤーの履歴とは無関係です。')+photo('crestwalk','20,660 m　青い氷と白帯のついた杭が見えてきます。')+'</div>'
    page+='<div class="half">'+photo('bend','M37　同じ 20,660 m 地点です。左の崖と道のつながりを見比べてください。')+'''<article><h3>稜線の雪の光り方</h3>
<p>道の両側にあった濃い線は、道と斜面の境目で光の当たり方を別々に計算していたためです。M37 では境界の頂点で法線をそろえました。道幅や崖の位置は同じです。</p>
<p><a href="QA/shoulders.txt">2 枚の雪道を測った結果</a></p></article></div>'''
    page+='''<article><h3>地図を開くと雪が止まります</h3><p>PC は J を 1 回、VR は左グリップを続けて 2 回押すと携帯地図を開けます。表示中は降雪が止まり、閉じると再び現地の天候に戻ります。チェックポイントと梯子の近くでも自動で止まります。</p>
<p>各キャンプの SNOW で降雪を自分だけオフにできます。VISTA は雲と遠景の切り替えです。</p>
<p>上の比較と稜線の写真は、Unity 用の発生量・大きさ・落下速度を使って Blender で撮影した静止画です。実機の雪の動きとステレオでの見え方は未確認です。</p></article>'''
    page+='<div class="half">'+photo('chute','氷壁の縁から登る　本線 11,602.5 m')+photo('fallreturn','滝の広場へ下る　本線 3,015 m')+'</div>'
    page+='<p><a href="QA/waymarks.txt">道標の見通しを検査した記録</a>　霧やほかの人による遮り方は実機での確認が必要です。</p>'
    page+='<div class="tiles">'
    for view,index,text in [('cirque',4008,'岩壁を回る道'),('overlook',3820,'南西の雲を望む')]:

        row=route[index]
        page+=photo(view,f"{text}　{float(row['distance_m'])/1000:.2f} km・標高 {altitude(row)} m")
    page+='''<article><h3>休むとき</h3><p>途中のチェックポイントにはベンチと背後の手すりがあります。下りの標識を見て進むときも、最高到達記録は維持されます。</p><a href="QA/forks.txt">分岐の接続と通行幅を見る</a></article></div>
<fieldset class="pair sky"><legend>谷沿いで樹林と雲を見比べる</legend>
<label><input name="sky" type="radio" value="new" checked>現在の森</label>
<label><input name="sky" type="radio" value="sky">雲だけ変更</label>
<label><input name="sky" type="radio" value="old">調整前</label>'''
    page+='<div class="current">'+photo('ravine','M20　橙色の木と谷の奥の針葉樹。枝の縁にある葉の隙間を探してください。')+'</div>'
    page+='<div class="haze">'+photo('haze','M19　谷の上の雲を透かし、奥の山の輪郭を見せています。')+'</div>'
    page+='<div class="prior">'+photo('valley','M16　同じカメラで撮影した調整前の雲。')+'</div>'
    page+='''</fieldset><p>出発から 1,885 m、標高約 2,634 m。木の枝と、画面の左上から中央に続く雲の縁を見てください。写真を選ぶと拡大できます。</p>
<p><a href="QA/clouds.txt">雲の輪郭を測った記録</a>　<a href="QA/needles.txt">葉の重なりを測った記録</a></p>'''
    page+='''<h3>出発前に鏡湖を眺める</h3>
<p>出発地点から左手の山小屋を過ぎ、木の床の端で湖の方を向きます。水面の手前に、緑の針葉樹と赤褐色の木が見えます。樹冠のすき間から見える空と、下へしなる枝を比べてください。</p>
<fieldset class="pair shore"><legend>湖畔の林と岩を同じ位置から比べる</legend>
<label><input name="islands" type="radio" value="new" checked>現在の湖畔</label>
<label><input name="islands" type="radio" value="sky">枝葉を追加</label>
<label><input name="islands" type="radio" value="old">以前の樹冠</label>'''
    page+='<div class="current">'+photo('cedar','M26　枝の下の岩に、苔と石の筋が見えます。')+'</div>'
    page+='<div class="haze">'+photo('barebank','M24　鏡湖のほとり。岩に根を張り、枝先の間から光が差し込む。')+'</div>'
    page+='<div class="prior">'+photo('oldcedar','M15　枝葉の改修前。目の高さ 1.62 m、焦点距離 22 mm。')+'</div></fieldset>'
    page+='<p>桟橋の後ろの手すりまで戻ると、両側から島のふもとを眺められます。水際では石が濡れて色が濃く、上向きの面には苔が残ります。</p>'
    page+='<div class="half">'+photo('cove','西側の入江。水面と接する岩の縁に注目。')+photo('banks','東側の島。斜面の向きと緑の分布を比べてみてください。')+'</div>'
    page+='<div class="half">'+photo('register00','鏡湖の案内板。標高 2,449 m、山頂まで本線を歩くと 24 km。')+photo('lab00','湖畔の光通信装置。山頂からの合図に手動で返信できます。')+'</div>'
    page+='<div class="half">'+photo('woodline','本線 1,425 m 　CP02 手前の森')+photo('firgrove','本線 3,425 m 　滝の先に続く樹林')+'</div>'
    page+='''<h3>標高 4,219 m で氷の層を探す</h3>
<p>雪が長い時間をかけて氷になると、粒のすき間にあった空気の一部が閉じ込められます。CP16 では気泡を大きく表した模型を観察できます。ICE / SLIDE を押すと次の層に移ります。上下の橙の間に見える白い粒を数え、上の BUBBLES の数字と比べてください。個数は展示用に設定しています。</p>
<fieldset class="pair specimen"><legend>氷の中に残った空気</legend>
<label><input name="sample" type="radio" value="new" checked>3 回押した後</label>
<label><input name="sample" type="radio" value="old">最初の位置</label>'''
    page+='<div class="current">'+photo('lab16','4 層目は 11 個。気泡が 8 個以上の層を選ぶと、台の手前で 3、4 層目の下が水色に光ります。')+'</div>'
    page+='<div class="prior">'+photo('core0','1 層目は 2 個。6 層目の次はここに戻ります。')+'</div></fieldset>'
    page+='''<fieldset class="pair seracs"><legend>CP16 から 17.5 m 登った地点</legend>
<label><input name="icefield" type="radio" value="new" checked>氷の割れ目と白い縁</label>
<label><input name="icefield" type="radio" value="old">変更前</label>'''
    page+='<div class="current">'+photo('icefall','M30　目の高さ 1.60 m。氷塔の上面と、層を横切る割れ目。')+'</div>'
    page+='<div class="prior">'+photo('oldice','M29　先の細かった氷塔。')+'</div></fieldset>'
    page+='<p><a href="QA/seracs.txt">氷塔と小さな氷片を斜面に合わせた記録</a></p>'
    page+='''<h3>星見峠で 8 番目の星を探す</h3>
<p>標高 4,809 m の CP20 で、SKY / SHADE を押すと遮光板が動きます。北斗七星の柄の先から 2 番目、小さな円の中を探してください。どこにもう一つ星が現れますか。</p>
<fieldset class="pair starplate"><legend>遮光板を開いた状態から始めます</legend>
<label><input name="starplate" type="radio" value="new" checked>遮光板を開く</label>
<label><input name="starplate" type="radio" value="old">遮光板を閉じる</label>'''
    page+='<div class="current">'+photo('skyopen','7 個の星が見えます。右の円は 2 星の間隔を 16 倍に拡大した模型です。')+'</div>'
    page+='<div class="prior">'+photo('stars','M はミザール。遮光板を閉じると、左上の A に暗い星のアルコルが現れます。')+'</div></fieldset>'
    page+='<p>2 星の見かけの間隔は約 11.81 分角です。この展示では、周囲の余分な光を遮ると暗い星を見つけやすくなることを模型で表しています。<a href="Source/Tools/Star-chart.md">座標の出典と図の作り方</a></p>'
    page+='''</section>
<section id="ladder"><div class="stamp">04　 /　 CROSSINGS</div><h2>水色の三本線が梯子への目印</h2>
<p>橙の本線は徒歩で通れます。梯子は任意の別ルートです。分岐は CP 通過から約 100 m 先、合流は次の CP の約 100 m 手前です。どちらもボタンを押した本人だけが移動します。実際の登山方法を解説する展示ではありません。</p>'''
    page+='<p>D は CP17 の先を左へ。9.30 m の梯子橋を歩くか、両岸の CROSS で対岸へ移動できます。E は CP19 の先を右へ。岩壁の高さは 7.20 m です。緑のボタンでは一段ずつ、橙では上下の足場へ一度に移動できます。</p>'

    page+='''<fieldset class="pair crossout"><legend>登り側から対岸を眺める</legend>
<label><input name="across" type="radio" value="new" checked>新しい氷壁</label>
<label><input name="across" type="radio" value="old">以前の氷壁</label>'''
    page+='<div class="current">'+photo('bridge','M32　足場の縁から氷が下に続きます。橙色の短い線が梯子の端です。')+'</div>'
    page+='<div class="prior">'+photo('oldbridge','M30　対岸の足場と氷の間に 7 cm の隙間がありました。')+'</div></fieldset>'
    page+=photo('midspan','右の梯子で 11 本目の踏み桟から足元を見下ろす。目の高さは 1.60 m。')
    page+='''<fieldset class="pair crossback"><legend>渡り終えて振り返る</legend>
<label><input name="behind" type="radio" value="new" checked>帰りの足場</label>
<label><input name="behind" type="radio" value="old">以前の足場</label>'''
    page+='<div class="current">'+photo('return','M32　こちらの CROSS を押すと来た側へ戻れます。')+'</div>'
    page+='<div class="prior">'+photo('oldreturn','M31　同じ位置から見た改修前の橋。')+'</div></fieldset>'
    page+='<p><a href="QA/crossings.txt">足場の継ぎ目と 60 本の滑り止めを照合した記録</a></p>'
    page+='''<h3>E　自分のペースで 24 段を上り下りする</h3>
<p>緑の 24 STEP を選ぶと、最初の段で岩壁に向きます。1 段の高さは 30 cm。止まっている間は進みません。最終段でもう一度操作すると反対側の足場に移ります。</p>
<div class="half"><article><h3>デスクトップ</h3><p><strong>K</strong> で 1 段、<strong>L</strong> で出発側へ戻ります。地図は <strong>J</strong> で開閉します。</p></article>
<article><h3>VR</h3><p><strong>右グリップ</strong>を短く握って離すと 1 段進みます。0.8 秒以上握って離すと出発側に戻ります。地図は左グリップを 2 回握ります。</p></article></div>'''

    page+='''<fieldset class="pair progress"><legend>12 段目から案内を見る</legend>
<label><input name="steps" type="radio" value="new" checked>上り　PC の案内</label>
<label><input name="steps" type="radio" value="old">下り　VR の案内</label>'''
    page+='<div class="current">'+photo('ahead','上りの 12 段目。目の高さ 1.60 m。K で次の段、L で出発側へ。')+'</div>'
    page+='<div class="prior">'+photo('lowstep','下りの 12 段目。目の高さ 1.10 m で少し上を向いた構図。右グリップを 0.8 秒以上握って離すと出発側へ戻ります。')+'</div></fieldset>'
    page+='<p>下りは 24 から 1 へ進みます。最終段で NEXT が EXIT に変わります。どちらも Blender で撮影した操作例です。</p>'
    page+='''<p>実機での足場への接地と視点移動は未検証です。</p></section><section id="labs"><div class="stamp">05　 /　 FIELD STATIONS</div>
<h2>9 つのキャンプで試すこと</h2><p>調べたい装置に照準を合わせると操作案内が出ます。各図には観測地点の間を結ぶ 3 km の本線を示しています。右が北で、縮尺は図ごとに異なります。橙の丸を選ぶと、その地点の説明に移ります。</p>'''
    page+='''<p>各装置で「操作する前」と「試した結果」を選ぶと、同じ場所で撮った 2 枚を切り替えられます。写真を選ぶと拡大します。操作例は初期状態からの回数です。水門と光通信は他の人と共有するため、途中で参加すると表示が変わっていることがあります。</p>'''
    states=[
        ('OPEN で受光器を開きます。','信号が届いてから OPEN でもう一度応答すると、REPLY SENT と表示されます。'),
        ('流量は 0 L/s。電灯 3 個が負荷としてつながっています。','水門を 3 回、LOAD を 1 回操作。出力は 88.3 W で、接続した電灯 1 個が光ります。'),
        ('目盛り 0 度から始めます。','WIND を 3 回。180 度で風上を向き、風速 6 m/s を読み取れます。'),
        ('雲の上に 5 座すべてが出ています。','CLOUDS を 3 回。雲が 51 cm 上がり、2 座が残ります。'),
        ('左端の第 1 層で気泡は 2 個です。','ICE を 3 回。第 4 層の白い気泡は 11 個です。'),
        ('遮光板が開いていると北斗七星の 7 個が見えます。','SKY を 1 回。遮光板を閉じると、ミザールの左上にアルコルが見えます。'),
        ('尾根に遮られた上段の経路です。','RADIO を 1 回。下段の中継経路が選ばれ、受信を示す印が光ります。'),
        ('二つの印が左右にずれています。','SURVEY を 3 回。目盛り 4 で照準が重なり、斜距離 1,979 m が表示されます。'),
        ('CP32 を通過して、展望台で照準を合わせます。','ASSIST を押してから鏡を押し、湖畔で手動返信したときの青い表示です。')]
    for k,(name,title,body) in enumerate(labels):
        i=k*4
        row=stations[i]
        idle,active=states[k]
        page+=f'''<article class="post" id="cp{i:02d}">
<div><small>CP{i:02d}　 /　 {3*k} km　 /　 {altitude(row)} m</small><h3>{name}</h3>
<p class="title">{title}</p><p>{body}</p>{plan(route,min(i,28),min(i+4,32))}
<a href="#profile">行程に戻る</a></div>
<fieldset class="pair lab"><legend>{name}の操作例</legend>
<label><input type="radio" name="lab{i:02d}" value="old" checked>操作する前</label>
<label><input type="radio" name="lab{i:02d}" value="new">試した結果</label>
<div class="prior">{photo(f'idle{i:02d}',idle)}</div>
<div class="current">{photo(f'read{i:02d}',active)}</div>
</fieldset></article>'''
    page+='''</section><section id="signal"><div class="stamp">06　 /　 LIGHT LINK</div>
<h2>山頂から見た青い返信</h2>
<p>湖畔と山頂の光路は約 13.06 km。山頂からの送信後 6.4 秒で湖畔の表示が変わります。湖畔で「受信しました」と出たら OPEN を押します。送信から 15 秒になる前に手動返信が受理されると、山頂の光と照準盤が青く点灯します。早く押した操作は予約されません。返信がなければ 8.8 秒で自動受信の表示に変わり、青は点きません。時間は展示用の演出です。</p>
'''

    page+='''<p>写真を切り替える前に、中央から少し右下を探してみてください。点灯と消灯を見比べるには、画像を開いて原寸で見ると分かりやすくなります。</p>'''
    for lit,dark,caption,left,right in [
        ('amber','standby','鏡湖・目高 1.65 m','待機中','山頂の送信光'),
        ('reply','auto','山頂・右へ 1.50 m・目高 1.65 m','返信なし','湖畔の手動返信'),
        ('lowblue','lowauto','山頂・左へ 2.25 m・目高 1.10 m','低い目線で返信なし','低い目線で手動返信')]:
        page+=f'''<fieldset class="pair beam"><legend>{caption}</legend>
<label><input name="{lit}" type="radio" value="old" checked>{left}</label>
<label><input name="{lit}" type="radio" value="new">{right}</label>
<div class="prior">{photo(dark,caption+'　'+left)}</div>
<div class="current">{photo(lit,caption+'　'+right)}</div></fieldset>'''
    page+='''<p>3 組とも垂直視野 60 度で、視線を水平方向に 10 度、上下に 5 度ずらしています。霧と光点は Blender による近似です。Unity での描画、通信と VR での見え方は未検証です。</p>
<p><a href="QA/photometry.txt">光点の大きさと色の比較</a>　<a href="QA/beacons.txt">観測位置の遮蔽検査</a></p></section>
<section id="files"><div class="stamp">07　 /　 WORKSHOP</div><h2>制作データを開く</h2>
<p>まず <a href="README.md">導入手順</a> を確認します。新しい Worlds プロジェクトには <a href="Kagami-Worlds-Import.zip">インポート用 ZIP</a> の Assets/Kagami を展開します。既存の Unity を終了したり、別のプロジェクトの上に展開したりしないでください。</p>
<p><a href="Blender/Kagami-6553p5.blend">Blender ファイル</a> には 98 台のカメラがあります。展示を切り替えるときは「01 Arrival」と「02 Experiment」の片方だけを表示します。</p>
<p><a href="Design/Stations.csv">33 地点の座標</a>　<a href="QA/elevation.txt">標高と光路</a>　<a href="QA/entry.txt">操作と復帰</a>　<a href="QA/crossings.txt">梯子と足場</a>　<a href="QA/access.txt">通行と操作範囲</a>　<a href="QA/hillside.txt">斜面の境界</a>　<a href="QA/seracs.txt">氷の柱</a>　<a href="QA/trees.txt">木と斜面の接地</a>　<a href="QA/talus.txt">岩と氷の接地</a>　<a href="QA/arrivals.txt">着地点</a>　<a href="QA/heading.txt">方位表示</a>　<a href="QA/cost.txt">描画量の試算</a>　<a href="SHA256.json">ファイル照合表</a></p>
<p>検証範囲は出力メッシュ、Blender、Mono による簡易 API 上での試験、SDK 公開情報との静的照合です。Unity の物理挙動、Udon への変換、Build &amp; Test、VRChat での同期と実機性能は未確認です。</p></section></main>'''
    assert seen==set(VIEWS)
    page+=f'''<footer><div class="wrap"><div class="stamp">KAGAMI 65535　 /　 M38　 /　 ROUTE 3</div>
<p>作品識別名は KAGAMI 65535、山頂標高は 6,553.5 m です。</p>
<p>ソース　{rev}</p><a href="#top">先頭へ戻る</a></div></footer></body></html>'''
    return page.encode('utf-8')
