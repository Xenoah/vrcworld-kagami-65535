"""Create the offline M15 field guide from the R3 route and Cycles views."""
import csv
from html import escape
import io
import re

VIEWS = ('begin lab00 lab04 lab08 lab12 lab16 lab20 lab24 lab28 lab32 direct relay meadow '
         'register32 map32 crest icefall pocket bridge cliff map00 open08 junction snowline timber '
         'return lip cedar spray wildflower windsock blueice moraine steps rung rungmap rungout').split()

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
.post{grid-template-columns:1.12fr 1fr;align-items:center;border-top:1px solid var(--line);padding:24px 0}
.post:target{background:#e4ebe0;outline:10px solid #e4ebe0}
.post h3{font-size:1.6rem}.post .title{font-weight:700;color:var(--green)}
.facts{grid-template-columns:repeat(4,minmax(0,1fr));border-bottom:1px solid var(--line);padding:24px 0}
.facts strong{display:block;font-size:clamp(1.15rem,2.1vw,1.65rem);font-variant-numeric:tabular-nums}
nav{display:flex;gap:10px 22px;flex-wrap:wrap;margin-top:22px;font-weight:600}
figure a,img{display:block;width:100%;height:auto}
figcaption{font-size:.88rem;line-height:1.65;margin-top:7px}
img{background:#acc1c4}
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
@media(max-width:680px){.post,.half,.tiles{grid-template-columns:1fr;gap:20px}.facts{grid-template-columns:repeat(2,1fr);gap:10px}section{padding:28px 0}header,footer{padding:23px 0}.post{gap:14px}.wrap,main{width:91%}details{padding:9px}th,td{padding:5px 2px}.camps a{font-size:.87rem}.camps span{font-size:.78rem}}
@media print{.post,figure{break-inside:avoid}nav{display:none}.wrap,main{width:100%}}
"""

def field_guide(data,rev):
    assert re.fullmatch('[a-f0-9]{40}',rev)
    def read(key):
        return list(csv.DictReader(io.StringIO(data['Design/'+key+'.csv'].decode())))
    stations,route=read('Stations'),read('Route')
    assert len(stations)==33 and len(route)==9601
    assert stations==route[::300] and float(stations[-1]['altitude_m'])==6553.5
    labels=[
      ('鏡湖','光を受け取る','受光器を開いて山頂からの光を待ちます。信号の到着後にもう一度 OPEN を押すと、山頂に青い返信が届きます。写真は返信直後です。'),
      ('裏見の滝','水量と電力を比べる','水門で流量を変えてから LOAD で負荷を調整します。落差 5 m、効率 60% なら、流量 3 L/s で約 88.3 W。25 W の電灯を何灯点けられるでしょうか。'),
      ('風の草原','風上を見つける','吹流しの先端が風下です。WIND を押すと風向計が 60 度ずつ回ります。矢印を風上に向けると、風速 6 m/s の表示が現れます。'),
      ('白雲デッキ','雲から出ている峰を数える','CLOUDS で白い雲の層を上げます。模型には高さの違う五つの峰があります。雲の上に残った数を表示と比べてください。'),
      ('氷河の書庫','氷の中の気泡を探す','ICE で光のスリットを一つずつ移します。青い層に浮かぶ小さな気泡を探して、外の氷壁の縞と見比べてください。'),
      ('星見峠','淡い星を浮かべる','SKY で遮光板を開閉します。光を遮ったときだけ見える星はどこにあるでしょうか。'),
      ('雷鳥無線局','尾根を越えて受信する','RADIO を押して直接受信と中継を切り替えます。尾根の陰で直接の信号が弱くなる想定です。白い印が下段へ移ると、中継局が信号を受け取って再送します。模擬信号を使い、実際の電波は送受信しません。'),
      ('測量の鞍部','山頂までを測る','SURVEY で照準を重ねます。山頂への直線距離は約 1,979 m。曲がりながら登る道の残り 3 km と比べてみてください。'),
      ('鏡岳山頂','鏡湖へ光を送る','石標の先から木道を左へ。湖畔を見るときは、床の真鍮の目盛りから南の柵に少し近づきます。展望台で X と Y、または ASSIST で照準を合わせて鏡を押します。受光器で手動返信があると青く点灯します。再送は 15 秒後です。')]
    def altitude(row):
        return format(round(float(row['altitude_m'])*10)/10,',.1f').removesuffix('.0')
    seen=set()
    def photo(name,caption):
        qa=name in ['auto','reply']
        path=('QA/' if qa else 'Blender/Views/')+'Kagami-M15-'+name+'.png'
        assert path in data and name not in seen
        seen.add(name)
        w,h=1920,1080
        lazy='' if name=='crest' else ' loading="lazy"'
        return (f'<figure><a href="{path}"><img{lazy} src="{path}" width="{w}" height="{h}" '
                f'alt="{escape(caption)}"></a><figcaption>{escape(caption)}</figcaption></figure>')
    def pair(*args):
        return '<div class="half">'+''.join(photo(*p) for p in args)+'</div>'
    def scale(row):
        return 40+float(row['distance_m'])*.04,191-(float(row['altitude_m'])-2449)/26
    line=' '.join('%.2f,%.2f'%scale(row) for row in route)
    page=f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>鏡岳自然技術公園　6,553.5 m ｜ 登山と観測の手引き</title>
<style>{STYLE}</style></head><body>
<header id="top"><div class="wrap"><div class="hero">
<div><div class="stamp">KAGAMI　 /　 FIELD GUIDE　 03　 ·　 M15</div>
<h1>鏡岳自然技術公園</h1><p>鏡湖から標高 6,553.5 m の頂へ。水車の電力を測り、氷の層をのぞき、最後は湖畔の仲間と光で合図を交わします。</p>
<p>本線 24 km の途中で見つかる観測装置と寄り道を、Blender Cycles で撮影しました。風景と操作の写真 37 枚、光の比較 2 枚はいずれも 1,920 × 1,080 です。Unity と VRChat での動作は未確認です。</p>
</div>{photo('crest','本線 22.925 km 地点から眺める雪の稜線')}</div>
<nav aria-label="目次"><a href="#profile">行程</a><a href="#map">地図と移動</a><a href="#trail">沿道と分岐</a><a href="#ladder">梯子</a><a href="#labs">9 つの観測地点</a><a href="#signal">光の返信</a><a href="#files">導入と検査</a></nav>
</div></header><main><div class="facts"><div>出発<strong>2,449 m</strong></div><div>到着<strong>6,553.5 m</strong></div><div>高低差<strong>4,104.5 m</strong></div><div>本線の長さ<strong>24.00 km</strong></div></div>
<section id="profile"><div class="stamp">01　 /　 PROFILE</div><h2>750 m ごとに道標を確認</h2>
<p>橙の標識をたどると、3 km おきに観測キャンプに着きます。標識の反対側には下山方向と鏡湖までの距離が書かれています。図の下のキャンプを選ぶと、操作方法へ移動します。</p>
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
    page+=pair(('begin','CP00　鏡湖の登山口'),('register32','CP32　山頂標識の標高は 6,553.5 m'))
    page+='''</section><section id="map"><div class="stamp">02　 /　 ORIENTATION</div>
<h2>現在地を見て、キャンプへ戻る</h2>
<p>地形図は右が北です。橙が現在地、水色が選んだキャンプです。PREV と NEXT で行き先を選び、OPEN を確かめて WARP を押すと自分だけが移動します。未訪問先の LOCKED、現在地の HERE、読み込み中の LOADING では動きません。</p>'''
    page+=pair(('map00','登山口で最初の行き先を確認'),('open08','風の草原で訪問済みのキャンプを選ぶ'))
    page+='''<h3>携帯地図を開く</h3>
<p>正面に空間がある所で、PC は J キー、VR は左グリップを 0.42 秒以内に 2 回押します。キャンプの MAP からも開けます。NEAR は最寄りの地点、BEST は最高到達地点です。同じ操作で閉じるか、表示した所から 3 m を超えて離れると閉じます。</p>
<p>緑の欄に道の名前、登り方向、次の CP までの概算距離が出ます。下の写真は本線で、正面が登り、CP15 まで約 750 m です。UP の後の AHEAD は前、LEFT は左、RIGHT は右、BEHIND は後ろを示します。下山中も登り方向を示します。</p>
<p>分岐に入ると A〜E の道名に変わり、合流後の距離も含めて表示します。梯子のそばで USE AT LIP が出たら足場のボタンを使います。CHECK MARKERS が出たときは、周囲の道標を確認してください。地図を見ても到達記録は変わりません。</p>'''
    page+=pair(('pocket','CP14　標高と次の地点への道案内'),('map32','CP32　鏡湖まで戻る行き先を確認'))
    page+='''<h3>再参加と落下復帰</h3>
<p>再参加時は鏡湖から始まります。保存記録の読み込み後に RESUME を選ぶと、順に通過した最高地点に戻れます。第 3 ルートの記録は旧版と別に保存します。キャンプ間の移動と梯子の使用で最高到達地点は変わりません。落下時は最後の有効な地点や梯子の足場へ戻ります。</p></section>'''
    page+='''<section id="trail"><div class="stamp">03　 /　 THE TRAIL</div><h2>林縁から雪の稜線へ</h2>
<p>整備された路肩が途切れても、橙の杭を目印に進めます。金色の二本線の先は岩や雪の分岐道です。A は CP11 の先で右に入る岩場、B は CP14 の先で左に入る雪渓、C は CP25 の先で右に入る稜線です。どの道も次のチェックポイントの手前で本線に合流します。看板の残り距離は本線換算です。</p>'''
    page+='<div class="tiles">'
    for view,index,text in [('timber',615,'林縁'),('meadow',2405,'草原'),('junction',3341,'岩場への分岐'),
                            ('snowline',4011,'雪の境界'),('icefall',4807,'氷河')]:
        row=route[index]
        page+=photo(view,f"{text}　{float(row['distance_m'])/1000:.2f} km・標高 {altitude(row)} m")
    page+='''<article><h3>休むとき</h3><p>途中のチェックポイントにはベンチと背後の手すりがあります。下りの標識を見て進むときも、最高到達記録は維持されます。</p><a href="QA/forks.txt">分岐の接続と通行幅を見る</a></article></div></section>
<section id="ladder"><div class="stamp">04　 /　 CROSSINGS</div><h2>水色の三本線が梯子への目印</h2>
<p>橙の本線は徒歩で通れます。梯子は任意の別ルートです。分岐は CP 通過から約 100 m 先、合流は次の CP の約 100 m 手前です。どちらもボタンを押した本人だけが移動します。実際の登山方法を解説する展示ではありません。</p>'''
    page+=pair(('bridge','D　CP17 の先を左へ。9.30 m の梯子橋を渡るか、両岸の CROSS で対岸へ。'),
               ('cliff','E　CP19 の先を右へ。岩壁の高さは 7.20 m。緑が一段ずつの移動、橙が上下の即時移動です。'))
    page+=pair(('return','D　上り側から振り返った橋。対岸の水色の標識を探してください。'),
               ('lip','E　上の足場から見る岩壁。ここから 24 STEP で下りるか、DOWN で下の足場へ移れます。'))
    page+='''<h3>E　自分のペースで 24 段を上り下りする</h3>
<p>緑の 24 STEP を選ぶと、最初の段で岩壁に向きます。1 段の高さは 30 cm。止まっている間は進みません。最終段でもう一度操作すると反対側の足場に移ります。</p>
<div class="half"><article><h3>デスクトップ</h3><p><strong>K</strong> で 1 段、<strong>L</strong> で出発側へ戻ります。地図は <strong>J</strong> で開閉します。</p></article>
<article><h3>VR</h3><p><strong>右グリップ</strong>を短く握って離すと 1 段進みます。0.8 秒以上握って離すと出発側に戻ります。地図は左グリップを 2 回握ります。</p></article></div>'''
    page+=pair(('steps','下の足場。ボタンを選ぶまで移動は始まりません。'),
               ('rung','上りの 12 段目。左の表示に下から数えた段番号が出ます。'))
    page+=pair(('rungmap','12 段目で右を向いて地図を開いたところ。次の段へ進むと閉じます。'),
               ('rungout','同じ足場から振り返った眺め。地図と足場は自分だけに表示されます。'))
    page+='''<p>画像は C# の操作試験の配置を Blender に読み込んだものです。実機での足場への接地と視点移動は未検証です。</p></section><section id="labs"><div class="stamp">05　 /　 FIELD STATIONS</div>
<h2>9 つのキャンプで試すこと</h2><p>操作する場所に照準を合わせ、操作案内を確認してください。以下はオフラインの C# 試験で各装置を動かし、その結果をもとに配置した展示です。画像を選ぶと元の大きさで開きます。</p>'''
    for k,(name,title,body) in enumerate(labels):
        i=k*4
        row=stations[i]
        page+=f'''<article class="post" id="cp{i:02d}">{photo('lab%02d'%i, name+'の操作後の表示')}
<div><small>CP{i:02d}　 /　 {3*k} km　 /　 {altitude(row)} m</small><h3>{name}</h3>
<p class="title">{title}</p><p>{body}</p><a href="#profile">行程に戻る</a></div></article>'''
        if i==4:
            page+=pair(('cedar','CP00　鏡湖を囲む針葉樹とキャンプの木組み。'),
                       ('spray','CP04　流れが岩に当たり、細かいしぶきに分かれます。'))
        if i==8:
            page+=pair(('wildflower','草の間に咲く花を低い目線から探します。'),
                       ('windsock','吹流しの向きと風向計を見比べます。'))
        if i==16:
            page+=pair(('blueice','氷壁に残る淡い層。方向の異なる氷の割れ目を探します。'),
                       ('moraine','氷河を抜ける道。左右の橙の杭が本線の目印です。'))
        if i==24:
            page+=pair(('direct','DIRECT　直接経路では尾根の陰で模擬信号が弱くなります。'),
                       ('relay','RELAY　中継局が受信して再送する経路を下段に示します。'))
    page+='''</section><section id="signal"><div class="stamp">06　 /　 LIGHT LINK</div>
<h2>山頂から見た青い返信</h2>
<p>湖畔と山頂の光路は約 13.06 km。山頂からの送信後 6.4 秒で湖畔の表示が変わります。15 秒になるまでに湖畔で OPEN を押すと山頂に青い光が届きます。返信がなければ自動受信となり、青は点きません。時間は展示用の演出です。</p>
<p>下は山頂で右へ 1.50 m 移動し、目の高さ 1.65 m、垂直視野角 60° で送信から 10 秒後を想定した比較です。画面中央の少し右下に注目してください。線形霧と補助光を Cycles で近似しています。</p>'''
    page+=pair(('auto','自動受信　青い光は消えたままです。'),('reply','手動返信　青い光と暗い外周を確認できます。'))
    page+='''<p><a href="QA/photometry.txt">光点の画素検査</a>　<a href="QA/beacons.txt">観測位置の遮蔽検査</a></p></section>
<section id="files"><div class="stamp">07　 /　 WORKSHOP</div><h2>制作データを開く</h2>
<p>まず <a href="README.md">導入手順</a> を確認します。新しい Worlds プロジェクトには <a href="Kagami-Worlds-Import.zip">インポート用 ZIP</a> の Assets/Kagami を展開します。既存の Unity を終了したり、別のプロジェクトの上に展開したりしないでください。</p>
<p><a href="Blender/Kagami-6553p5.blend">Blender ファイル</a> には 84 台のカメラがあります。展示を切り替えるときは「01 Arrival」と「02 Experiment」の片方だけを表示します。</p>
<p><a href="Design/Stations.csv">33 地点の座標</a>　<a href="QA/elevation.txt">標高と光路</a>　<a href="QA/entry.txt">操作と復帰</a>　<a href="QA/crossings.txt">梯子と足場</a>　<a href="QA/access.txt">通行と操作範囲</a>　<a href="QA/hillside.txt">斜面の境界</a>　<a href="QA/seracs.txt">氷の柱</a>　<a href="QA/trees.txt">木と斜面の接地</a>　<a href="QA/cost.txt">描画量の試算</a>　<a href="SHA256.json">ファイル照合表</a></p>
<p>検証範囲は出力メッシュ、Blender、Mono による簡易 API 上での試験、SDK 公開情報との静的照合です。Unity の物理挙動、Udon への変換、Build &amp; Test、VRChat での同期と実機性能は未確認です。</p></section></main>'''
    assert seen==set(VIEWS)|{'auto','reply'}
    page+=f'''<footer><div class="wrap"><div class="stamp">KAGAMI 65535　 /　 M15　 /　 ROUTE 3</div>
<p>作品識別名の数字は旧版に由来します。この版の山頂標高は 6,553.5 m です。</p>
<p>ソース　{rev}</p><a href="#top">先頭へ戻る</a></div></footer></body></html>'''
    return page.encode('utf-8')
