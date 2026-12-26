"""Build the Japanese M8 visitor guide from verified data and photographs."""
import io
import csv,re
from html import escape
def field_guide(data,rev):
    stations=list(csv.DictReader(io.StringIO(data['Design/Stations.csv'].decode())))
    route=list(csv.DictReader(io.StringIO(data['Design/Route.csv'].decode())))
    assert len(stations)==33 and len(route)==9601
    def scale(row):return 32+float(row['distance_m'])*.04,180-(float(row['altitude_m'])-2449)/43
    line=' '.join('%.1f,%.1f'%scale(r) for r in route)
    title='鏡岳自然技術公園'
    labels=[
      ('鏡湖','光を受け取る','受光器を開いて山頂からの光を待ちます。信号の到着後にもう一度 OPEN を押すと、山頂に青い返信が届きます。写真は返信直後です。'),
      ('裏見の滝','水量と電力を比べる','水門で流量を変えてから LOAD で負荷を調整します。落差 5 m、効率 60% なら、流量 3 L/s で約 88.3 W。25 W の電灯を何灯点けられるでしょうか。'),
      ('風の草原','風上を見つける','吹流しの先端が風下です。WIND を押すと風向計が 60 度ずつ回ります。矢印を風上に向けると、風速 6 m/s の表示が現れます。'),
      ('白雲デッキ','雲から出ている峰を数える','CLOUDS で白い雲の層を上げます。模型には高さの違う五つの峰があります。雲の上に残った数を表示と比べてください。'),
      ('氷河の書庫','氷の中の気泡を探す','ICE で光のスリットを一つずつ移します。青い層に浮かぶ小さな気泡を探して、外の氷壁の縞と見比べてください。'),
      ('星見峠','淡い星を浮かべる','SKY で遮光板を開閉します。光を遮ったときだけ見える星はどこにあるでしょうか。'),
      ('雷鳥無線局','尾根を越えて受信する','RADIO を押して直接受信と中継を切り替えます。尾根の陰で直接の信号が弱くなる想定です。白い印が下段へ移ると、中継局が信号を受け取って再送します。模擬信号を使い、実際の電波は送受信しません。'),
      ('八千の鞍部','山頂までを測る','SURVEY で照準を重ねます。山頂への直線距離は約 1,686 m。曲がりながら登る道の残り 3 km と比べてみてください。'),
      ('鏡岳山頂','鏡湖へ光を送る','石標の先から木道を左へ。湖畔を見るときは、床の真鍮の目盛りから南の柵に少し近づきます。展望台で X と Y、または ASSIST で照準を合わせて鏡を押します。受光器で手動返信があると青く点灯します。再送は 15 秒後です。')]
    def photo(name,caption):
        path='Blender/Views/Kagami-M6-'+name+'.png'
        assert path in data
        return f'<a href="{path}"><img loading="lazy" src="{path}" width="1280" height="720" alt="{escape(caption)}"></a>'
    page='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>鏡岳自然技術公園｜9つの観測地点</title>
<style>
*{box-sizing:border-box}html{background:#f7f4eb;color:#193738;font:16px/1.85 "Yu Gothic",system-ui,sans-serif}body{margin:0}header,footer{background:#113335;color:#f7f4eb}main,.wrap{width:min(1160px,91%);margin:auto}.wrap{padding:30px 0}
h1,h2,h3,p,figure{margin:0}h1{font-size:clamp(1.8rem,4vw,3.4rem);letter-spacing:.06em;line-height:1.35}h2{font-size:clamp(1.6rem,3vw,2.6rem);line-height:1.3;margin:9px 0 18px}h3{font-size:1.15rem;margin:12px 0 4px}p{max-width:56em}header p,footer p{margin:8px 0}b,.num{font:700 .86rem/1.8 ui-monospace,monospace;letter-spacing:.1em;color:#9b4215}header b,footer b{color:#ffba72}img{width:100%;height:auto;display:block}a{color:inherit;text-underline-offset:5px}a:focus-visible,a:hover{outline:3px solid #ee8d39;outline-offset:3px}.cover{display:grid;grid-template-columns:1.7fr 1fr;gap:3.5%;align-items:center}header .cover{margin-top:18px}nav{display:flex;gap:10px 18px;flex-wrap:wrap;padding-bottom:22px}nav a{font-size:.94rem;text-decoration:none;border-bottom:1px solid #9aaea6}article{padding:40px 0;border-top:1px solid #97a9a1}article:target h2{border-left:6px solid #ec8a3b;padding-left:.45em}.extra{display:flex;gap:16px;margin-top:18px}.extra figure{flex:1}figcaption{font-size:.9rem;margin-top:6px}.back{display:inline-block;margin-top:18px;font-size:.86rem}svg{display:block;width:100%;height:auto;margin:10px 0 16px}footer{margin-top:15px}footer a{margin-right:1em}article .cover>div{padding-right:.5rem}
@media(max-width:760px){.cover{display:block}.cover>div{margin-top:20px}.extra{display:block}.extra figure{margin-top:1rem}article{padding:26px 0}p{font-size:.95rem}.wrap{padding:22px 0}svg text{font-weight:bold}}@media print{article{break-inside:avoid}.back{display:none}}
fieldset,details{margin:1.4rem 0 0;padding:1rem;border:1px solid #9aaea6;min-width:0}summary,legend{font-weight:700}summary,label,input{cursor:pointer}details p{margin:1rem 0}table{width:100%;max-width:48rem;font-variant-numeric:tabular-nums;border-collapse:collapse}th,td{text-align:left;border-bottom:1px solid #bdcac4;padding:.45rem}#locked:checked~.ready,#ready:checked~.locked,#direct:checked~.relay,#relay:checked~.direct,#manual:checked~.auto,#auto:checked~.manual{display:none}fieldset figure{margin-top:1rem;max-width:900px}input{accent-color:#1b6163}label{margin-right:1rem;padding:.24rem}input:checked+label{color:#fff;background:#245954}fieldset{max-width:935px}@media(max-width:500px){td,th{font-size:.78rem;padding:.2rem}details,fieldset{padding:.65rem}}@media print{#direct:checked~.relay,#relay:checked~.direct,#manual:checked~.auto,#auto:checked~.manual{display:block}}
</style>
<header><div class="wrap"><b>KAGAMI 8849　/　M8　　BLENDER CYCLES</b><h1>鏡岳自然技術公園</h1><div class="cover">'''+photo('begin','鏡湖の登山口から見る上り道')+'''<div><b>2,449 m　→　8,849 m</b><h2>鏡湖から山頂へ</h2><p>橙の道標を追って、全長 24 km の登山道へ。750 m ごとの休憩地点をたどると、3 km ごとに観測装置が現れます。</p><p>梯子と地図、ポータルの写真は M8、展示と登山道は M6 と比較用の M5 の記録です。すべて Blender の静止画です。文字と照明は撮影用で、装置の状態はオフラインの操作試験に基づきます。Unity と VRChat での動作は未検証です。</p></div></div></div></header>
<main><h3 id="trail">標高と登山道の距離</h3><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 223" role="img" aria-label="登山道24キロメートルの標高断面。後半に向かって勾配が増す。">'''
    page+=f'<polygon points="32,186 {line} 992,186" fill="#d2e1d9"/><polyline points="{line}" stroke="#21635d" stroke-width="3" fill="none"/>'
    nav=sections=''
    for i,(name,headline,copy) in enumerate(labels):
        cp=i*4
        tag=f'CP{cp:02}'
        row=stations[cp]
        x,y=scale(row)
        altitude=round(float(row['altitude_m']))
        page+=f'<line x1="{x}" x2="{x}" y1="{y}" y2="186" stroke="#71968c"/><circle cx="{x}" cy="{y}" r="6" fill="#c75d24"/><g text-anchor="middle" font-size="20" fill="#173e3e"><text x="{x}" y="{y-13}">{altitude:,}</text><text x="{x}" y="213">{3*i} km</text></g>'
        nav+=f'<a href="#{tag}"><b>{tag}</b>　{name}</a>'
        sections+=f'<article id="{tag}"><div class="cover">{photo("lab%02d"%cp,name+"の操作盤")}<div><b>{tag}　/　{altitude:,} m　/　{3*i} km</b><h2>{name}</h2><h3>{headline}</h3><p>{copy}</p><a class="back" href="#trail">観測地点一覧に戻る ↑</a></div></div>'
        extra={0:[('cedar','湖岸の針葉樹と奥の尾根')],4:[('flume','水門と発電機の表示'),('spray','岩棚に砕ける飛沫')],8:[('wildflower','風に傾く草の間に咲く花')],16:[('moraine','氷河の間を進む上り道')],32:[('terrace','幅 11.2 m に広げた観測台と反射鏡')]}
        if cp in extra:
            views=extra[cp]
            sections+='<div class="extra">'+''.join(f'<figure>{photo(key,detail)}<figcaption>{detail}</figcaption></figure>' for key,detail in views)+'</div>'
        if cp==4:
            measured={}
            for j in range(12):
                text=data['QA/Positions/phase%02d.tsv'%j].decode()
                flow,power,on,load=re.search(r'([0-3]) L/s   ([0-9.]+) W[|]([0-3]) / ([1-3])   x 25 W',text).groups()
                measured[int(flow),int(load)]=(power,int(on))
            assert len(measured)==12
            sections+='<details><summary>水量と負荷の 12 通りを比較する</summary><p>水門の各段階で、何灯まで点くかを表にしました。電力は条件から計算した模型の値です。</p><table><thead><tr><th>流量</th><th>発電量</th><th>1 灯接続</th><th>2 灯接続</th><th>3 灯接続</th></tr></thead><tbody>'
            for flow in range(4):
                sections+=f'<tr><th>{flow} L/s</th><td>{measured[flow,1][0]} W</td>'+''.join(f'<td>{measured[flow,k][1]} 灯</td>' for k in range(1,4))+'</tr>'
            sections+='</tbody></table></details>'
        if cp==24:
            sections+='<fieldset><legend>白い印の位置を切り替えて比べる</legend><input type="radio" checked id="direct" name="mode"><label for="direct">直接受信</label> <input type="radio" name="mode" id="relay"><label for="relay">中継局を経由</label>'
            sections+='<figure class="direct">'+photo('direct','上段の白い印と途切れた矢印')+'<figcaption>上段では尾根が信号を遮ります。</figcaption></figure>'
            sections+='<figure class="relay">'+photo('relay','下段の白い印と中継経路')+'<figcaption>下段では尾根の中継局から受信側へ信号を送ります。</figcaption></figure></fieldset>'
        if cp==32:
            sections+='<details><summary>山頂と湖畔で試すときの手順</summary><p>山頂からの信号は 6.4 秒後に湖畔へ届きます。送信から 15 秒が経つ前に湖畔の人が返信すると、山頂で青く点灯します。送信から 15 秒後に次の送信ができます。自動受信だけでは青く点灯しません。2 クライアントでの確認は未実施です。</p><p>送信 10 秒後の山頂から見た光を Blender で近似しました。目高 1.65 m、中心から横に 1.50 m 移動し、水平 10°、上下 5° のずれをつけています。画面中央の少し右下を見比べてください。</p>'
            sections+='<fieldset><legend>山頂からの眺めを切り替える</legend><input type="radio" checked id="auto" name="response"><label for="auto">返信なし</label> <input type="radio" id="manual" name="response"><label for="manual">手動返信</label>'
            for state,file,caption in [('auto','auto','自動受信のみ。青い光は現れません。'),('manual','reply','手動で返信したとき。青い点が遠くの稜線のすぐ上に現れます。')]:
                uri='QA/Kagami-M6-'+file+'.png'
                sections+=f'<figure class="{state}"><a href="{uri}"><img src="{uri}" loading="lazy" alt="{caption}" width="1920" height="1080"></a><figcaption>{caption}</figcaption></figure>'
            sections+='</fieldset><a href="QA/photometry.txt">画素の比較</a></details>'
        sections+='</article>'
    page+='</svg><nav aria-label="観測地点一覧">'+nav+'</nav>'
    def chart(key,caption):
        path='Blender/Navigation/Kagami-M8-'+key+'.png'
        assert path in data
        return f'<figure><a href="{path}"><img loading="lazy" src="{path}" width="1600" height="900" alt="{escape(caption)}"></a><figcaption>{escape(caption)}</figcaption></figure>'
    page+='<article id="map"><b>M8　/　MAP</b><h2>キャンプで行き先を選ぶ</h2><div class="cover">'+chart('pocket','CP14、標高 4,784 m で開いた携帯地図。最高到達は CP32。')+'<div><h3>歩きながら現在地を調べる</h3><p>デスクトップでは J、VR では左グリップを素早く 2 回。同じ操作で閉じます。地図は開いた場所に残り、3 m を超えて離れると消えます。キャンプの MAP からも開閉できます。</p><p>橙が現在地、水色が選択先です。北は右、金色の A、B、C は歩いて回れる脇道、水色の D と E は梯子のある分岐です。下の折れ線は歩いた距離と標高の関係を表します。</p></div></div>'
    page+='<fieldset><legend>CP08 のポータルで CP12 を選んだとき</legend><input type="radio" checked id="locked" name="access"><label for="locked">未訪問</label> <input type="radio" name="access" id="ready"><label for="ready">到達済み</label>'
    page+=chart('map08','LOCKED の間は移動できません。').replace('<figure>','<figure class="locked">')+chart('open08','OPEN と水色のランプを確認して WARP を押します。').replace('<figure>','<figure class="ready">')+'</fieldset>'
    page+='<p>PREV と NEXT で行き先を選びます。移動するのは操作した本人だけです。移動先は落下時の復帰地点になります。最高到達は変わりません。</p><div class="extra">'+chart('map00','鏡湖の初期状態。まずは登山道を歩いて CP04 を目指します。')+chart('map32','山頂の案内板からは出発点の湖畔へ戻れます。')+'</div><a class="back" href="#trail">観測地点一覧に戻る ↑</a></article>'
    page+='<article id="ladders"><b>M8　/　D + E</b><h2>三本線の先にある二つの梯子</h2><p>水色の三本線と梯子のマークが入口です。分岐は各 CP の 100 m 先にあり、次の CP の 100 m 手前で元の道に合流します。橙の本線はそのまま歩けます。</p>'
    page+='<h3>D　CP17 を過ぎて左の氷河へ</h3><div class="extra">'+chart('bridge','ロープの間をまっすぐ渡る 9.30 m の梯子橋。')+chart('return','反対側からも CROSS で対岸へ移動できます。')+'</div><p>梯子は 2 列で、桟の間にも足を支える透明な床があります。両岸の CROSS を使うと、操作した人だけが対岸の足場に移ります。</p>'
    page+='<h3>E　CP19 を過ぎて右の岩壁へ</h3><div class="extra">'+chart('cliff','岩に固定された 24 段の梯子を見上げる。')+chart('lip','7.20 m 上の足場から見下ろす。')+'</div><p>崖下の UP、崖上の DOWN は、選んだときだけ反対側の足場へ移る操作です。到着後の向きはその先の登山道に合わせています。</p><p>梯子の足場に立つと一時的な落下復帰地点になります。次の有効な CP 通過、再開、ポータル移動、リスポーンで更新されます。最高到達 CP は梯子の操作では変わりません。VRChat 内の移動用に設計した仕組みです。</p><a class="back" href="#trail">観測地点一覧に戻る ↑</a></article>'
    def field(name,caption,series='M6'):
        key='Blender/Trail/Kagami-'+series+'-'+name+'.png'
        assert key in data
        return (f'<figure><a href="{key}"><img loading="lazy" width="1440" height="810" src="{key}" alt="{escape(caption)}"></a>'
                f'<figcaption>{escape(caption)}</figcaption></figure>')
    page+='<section><h2>橙の一本線と、金色の二本線</h2><p>一本線が本線、金色の二本線が再合流する道です。分岐標識は、白い矢印が本線で橙の線が迂回路です。戻るときは反対の面で左右が入れ替わります。どちらを歩いても、次の CP を通って登山記録を更新します。</p>'
    pairs=[
        ('junction','CP11 から 100 m 先の分岐','spur11','右の岩場を通る 565 m の道'),
        ('divide','CP14 から 100 m 先の分岐','spur14','左に離れる 553 m の雪渓'),
        ('spur25','CP25 から右の稜線に出る 559 m の道','down','下山時は鏡湖までの残り距離を確認')]
    for a,b,c,d in pairs:page+='<div class="extra">'+field(a,b)+field(c,d)+'</div>'
    page+='<div class="extra">'+field('fork','山頂の左手にある光通信の案内。橙で往路、白で復路')+'</div>'
    page+='<p>記録は読み込み後に有効になります。湖畔の RESUME で任意に最高到達地点へ移ります。空中で直近の接地高から 6 m を超えて落下した場合は、最後に通過した有効な CP に戻ります。梯子の足場での復帰については上の案内をご覧ください。</p></section>'
    page+='<section><h2>標高によって変わる足元と稜線</h2><div class="extra">'+field('timber','標高 2,690 m の針葉樹林')+field('snowline','標高 4,638 m の岩雪境界')+'</div>'
    page+='<p>下の 6 組は M5 と M6 の地形を同じ位置から撮影したものです。目の高さは 1.60 m、焦点距離は 22 mm。山肌と氷河、案内板、雲海の変化を比べてください。写真を選ぶと原寸で開けます。</p>'
    for key,alt,place in [('meadow','3,569','風の草原'),('rest','3,768','CP09 のベンチ'),('saddle','4,172','分岐手前の鞍部'),('icefall','5,209','氷河の入口'),('high','7,338','稜線から見た下山路'),('crest','8,557','雲を見下ろす尾根')]:
        title=f'{place}　{alt} m'
        page+='<details><summary>'+title+'</summary><div class="extra">'+field(key,'M5　'+title,'M5ref')+field(key,'M6　'+title)+'</div></details>'
    page+='</section><h2>9 か所の観測装置　M6 の写真</h2>'+sections+'</main>'
    page+='<footer><div class="wrap"><b>M8　/　'+rev[:10]+'</b><p>Blender では「01 Arrival」と「02 Experiment」を切り替えてください。Unity での導入と未実施の実機試験は README にまとめました。</p><a href="README.md">README</a><a href="Blender/Kagami-8849.blend">Blender</a><a href="Kagami-Worlds-Import.zip">Worlds 用データ</a><a href="QA/crossings.txt">梯子の検査</a><a href="QA/atlas.txt">地図の検査</a><a href="QA/forks.txt">分岐の検査</a><a href="QA/rests.txt">休憩所の検査</a><a href="QA/approach.txt">導線検査</a><a href="QA/beacons.txt">光通信の検査</a><a href="QA/cost.txt">描画量の推計</a></div></footer></html>'
    assert page.count('<img ')==50 and page.count('<article ')==11
    for link in re.findall('(?:src|href)="([^"]+)"',page):
        if link.startswith('#'):assert f'id="{link[1:]}"' in page
        else:assert link in data
    return page.encode()
