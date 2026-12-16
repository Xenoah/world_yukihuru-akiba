"""Build the offline illustrated district directory from the verified geometry.

Run from the extracted source with Python 3.10+, NumPy and Shapely 2.1+.
    python -B tools/stores.py
Optional end-to-end checks need playwright and the local browser executable.
    python -B tools/stores.py --browser /usr/bin/chromium
Writes only STORES.html and checks/stores.json. The optional test uses loopback only.
"""
from pathlib import Path
import argparse, hashlib, json, math
import numpy as np
import shapely as sh
from shapely import Point, Polygon, LineString, box
from shapely.ops import substring

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'STORES.html'
REPORT=ROOT/'checks/stores.json'
# Numbers are navigation aids, never business names or assertions about tenants.
CARDS=[
 (98,'駅前・北側','赤い「電子部品」の看板。通りの北側、メイドカフェの向かいにあります。','作業台の間を抜け、左右の基板棚をひと巡り。'),
 (200,'駅前・南側','駅前通りの南側。クリーム色と赤のひさしに「メイドカフェ」の文字が目印です。','入口のケーキケースの先は紅茶とパフェの並ぶテーブル席。奥のカーテンまで回れます。'),
 (224,'駅前通り・中ほど','自販機の並びで、緑の縁取りが光る「中古パソコン」を探してください。','検査台には基板と冷却ファンがむき出しのまま。棚の手前でノート機の画面を見比べられます。'),
 (46,'駅前通り・西端','中央通りの手前。通りの北側、黄色に黒い文字の「ディスカウント」が目印です。','値札を掲げたワゴンを回り、赤い棚に並んだ洗剤と紙製品のコーナーへ。'),
 (191,'中央通り・南','駅前通りから中央通りを南へ。東側の自販機の先にある「メイドカフェ」へ。','青緑のカーテンに金色の房飾り。背もたれの高い椅子と食器を横から眺められます。'),
 (106,'高架の北・中ほど','高架の北側を東へ。三角の旗が連なる「ディスカウント」へ。','奥行き13 m。藍色の棚とワゴンの間を歩くと、奥に日用品の棚があります。'),
 (158,'駅の北西','電気街口を出てすぐ北へ。高架を越えた先で西に折れると、緑の「中古カメラ」が見えます。','店の左右から展示台を一周ずつ。レンズを横からも見られます。'),
 (183,'中央通り・北','高架下の横断歩道を渡ったら北へ。通りの西側に「中古パソコン」の青い看板が見えます。','整備済みのノート機、タワー型の本体、動作確認台を見て回れます。'),
 (173,'高架の南・東端','中央通りから高架の南側を西へ。すぐ左手に小さな「古本・雑誌」の看板があります。','細長い棚に沿い、奥の通路を左から右へ横切ります。'),
 (247,'中央通り・南西','横断歩道から西側の歩道を南へ戻り、西の横道に入ります。紫の「中古パソコン」が目印です。','通電中の展示機を左右から眺めて奥へ進むと、動作確認の案内があります。'),
 (204,'高架の南・西端','高架沿いの分岐から東に戻ります。南側に掲げた青い「工具・計測器」が目印です。','電子部品の棚と中央の展示台を回る短いコースです。'),
 (12,'路地・南','高架沿いの分岐を南へ。路地の東側に、赤い「電子部品」の看板があります。','壁の形に合わせて奥が少し狭まる売場。左右の通路をたどります。'),
 (128,'高架の西','路地の分岐からさらに西へ。南側の「真空管・無線」が目印です。','奥行き4 mの小さな売場。奥の棚の前で左右に歩けます。'),
 (57,'路地・東の角','路地を北上し、東へ折れて自販機を探してください。近くの「ディスカウント」へ。','緑色の棚の前に日用品がぎっしり。ワゴンのキャスターやレジの手元まで見られます。'),
 (43,'路地・東の奥','路地を東へ進み、ディスカウントの先にある「メイドカフェ」へ。','ピンクのカーテンとリボンが目印。赤紫の絨毯に沿って奥のハートの前まで歩けます。'),
 (155,'路地・北','北へ続く路地で、向かいの自販機が見えたら西側の「音響機器」へ。','左右の展示台を巡り、奥の壁一面に並ぶ機器を眺めます。'),
 (0,'駅構内','電気街口から街と反対の東を向いて、幅の広い改札を直進。茶色い「構内売店」が目印です。','店内を抜け、北側の喫茶席を通る一周コースです。最後は売店の手前に戻ります。')]
CATEGORIES={'maid':'メイドカフェ','pc':'中古パソコン','discount':'ディスカウント','parts':'電子部品','books':'古本・雑誌','cameras':'中古カメラ','audio':'音響機器',
            'radio':'真空管・無線','computers':'パソコン','market':'売店・喫茶'}
SIGNS={'H0':'電子部品','H1':'音響機器','H2':'真空管・無線','H3':'工具・計測器','H5':'中古カメラ',
       'H8':'映像機器','H12':'自作部品','H13':'古本・雑誌','R3':'構内売店'}
def read(name):return json.loads((ROOT/name).read_bytes())
def sha(source):return hashlib.sha256((ROOT/source).read_bytes()).hexdigest()
def require(value,detail):
    if not value:raise ValueError(detail)
def round2(v):return round(float(v),2)
def xy(p):return [float(p[0]),float(p[1])]
def line(points):return [xy(p) for p in points]
def length(path):return sum(math.dist(xy(p),xy(q)) for p,q in zip(path,path[1:]))
def append(path,other):
    if not path:return list(other)
    require(math.dist(path[-1],other[0])<.0001,'route discontinuity')
    return path+other[1:]
def polygons(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from polygons(p)
def contour(g):
    # Background drawing only. Routing coordinates retain their full precision.
    parts=[]
    def f(a):return f'{a:.2f}'.rstrip('0').rstrip('.')
    for p in polygons(g):
        for r in [p.exterior,*p.interiors]:
            parts.append('M'+' '.join(f(x)+','+f(y) for x,y in list(r.coords)[:-1])+'Z')
    return ''.join(parts)
def floorbox(b):
    x,y,z=b['center'];w,h,t=b['size'];a=math.radians(b.get('angle',0))
    c,s=math.cos(a),math.sin(a)
    return Polygon([(x+u*c-v*s,y+u*s+v*c) for u,v in
                    ((w/2,h/2),(-w/2,h/2),(-w/2,-h/2),(w/2,-h/2))])
def layer(d,z):
    return sh.union_all([floorbox(b) for b in d['boxes']
                         if b['center'][2]+b['size'][2]/2>z+.16+1.e-8
                         and b['center'][2]-b['size'][2]/2<z+1.80],grid_size=.001)
def sign_panel(d,v,ident,front,tiles):
    """Confirm both the sign's location and its actual atlas rectangle."""
    name=('Shop_%03d'%ident if ident else 'ShopMarket')+'_print'
    m=next(m for m in d['meshes'] if m['name']==name)
    j=m['offset']//48
    faces=v[j:j+m['count']].astype(float).reshape(-1,6,12)
    centre=faces[:,:,:3].mean(axis=1)
    candidates=faces[(np.linalg.norm(centre[:,:2]-front,axis=1)<1.)&
                     (np.abs(centre[:,2]-(4.25 if ident else 3.515))<.01)]
    require(len(candidates)==1,f'cannot identify front panel for {name}')
    tile=[]
    u,v=candidates[0,:,6:8].T*4096
    measured=(int(round(u.min()-8)),int(round(4096-v.max()-8)),int(round(np.ptp(u)+16)),int(round(np.ptp(v)+16)))
    for key,row in tiles.items():
        if tuple(row[k] for k in ('x','y','w','h'))==measured:tile.append(key)
    require(len(tile)==1 and tile[0] in SIGNS,f'unknown sign {measured}')
    label=SIGNS[tile[0]]
    require(label in tiles[tile[0]]['strings'],'sign copy differs from print sheet')
    return tile[0],label

def marquee(d,v,meta,front,unit):
    """Verify the vector letter triangles on the actual front sign in city.bin."""
    ident=meta['id'];name='Shop_%03d_solid'%ident
    venue=next(x for x in d['venues'] if x['id']==ident)
    label=venue['name']
    require(venue['genre']==meta['category'] and CATEGORIES[meta['category']]==label,'incorrect venue')
    require(meta['front_board']==1000+ident,'bad marquee id')
    m=next(m for m in d['meshes'] if m['name']==name)
    j=m['offset']//48
    vertices=v[j:j+m['count']].astype(float)
    depth=(vertices[:,:2]-front)@unit
    letters=vertices[(abs(depth+.464)<.00003)&(abs(vertices[:,2]-4.25)<.58)]
    source=np.array(read('docs/StoreType.json')['plates'][label]).reshape(-1,2)
    scale=min(.911,(meta['width']-2.23)/len(label))/.183
    require(len(letters)==len(source),f'missing signage at {ident}')
    local=np.column_stack(((letters[:,:2]-front)@np.array([unit[1],-unit[0]]),letters[:,2]-4.25))
    require(np.max(abs(local-source*scale))<.00003,f'front sign displaced or mirrored at {ident}')
    return 'VEC'+str(ident),label

def build():
    d=read('art/city.json');w=read('checks/walk.json');station=read('checks/station.json')
    access=read('checks/walk-access.json')['summary']
    inputs={x:sha(x) for x in ('art/city.json','art/city.bin','checks/walk.json','checks/station.json',
                               'checks/walk-access.json','docs/PRINT-tiles.json','docs/StoreType.json','geo/osm/routes.json')}
    require(w['passed'] and access['passed'] and station['summary']['passed'],'verify the current model first')
    for val,other in [(w,w['visual_geometry']),(station,station),(access,access)]:
        require(val['city_sha256']==inputs['art/city.json'] and other['city_bin_sha256']==inputs['art/city.bin'],
                'model differs from verification reports')
    v=np.memmap(ROOT/'art/city.bin',dtype='<f4',mode='r').reshape(-1,12)
    tiles=read('docs/PRINT-tiles.json')['tiles']
    roads=read('geo/osm/routes.json')
    p=w['paths'];retail=d['retail'];named={s['id']:s for s in retail}
    require(len(d['shops'])==len(p['shops'])==17 and len(retail)==len(p['retail'])==16 and len(p['cafe'])==1,'missing destinations')
    for kind in ('route','shops','retail','cafe'):
        for leg in p[kind]:
            require(leg['passed'] and leg['mesh_clearance_m_capped_at_probe']>=.3 and leg['clearance_m']>=.3,leg['leg'])
            require(abs(length(leg['path'])-leg['length_m'])<.0001,'length drift '+leg['leg'])
    main=[xy(d['route'][0])];turns={tuple(main[0]):0}
    for leg in p['route']:
        main=append(main,line(leg['path']));turns[tuple(main[-1])]=len(main)-1
    require(main[0]==roads['walk']['line'][0],'main route origin differs from the source route')
    wall=sh.union_all([Polygon(q) for q in d['walls']],grid_size=.001)
    ground=layer(d,0);platform=layer(d,8.28)
    deck=sh.union_all([floorbox(b) for b in d['boxes'] if abs(b['center'][2]+b['size'][2]*.5-8.28)<1.e-5],grid_size=.0001)
    clips=box(-110,-62,178,109)
    stairs=sh.union_all([floorbox(b) for b in d['boxes'] if .15<b['center'][2]+b['size'][2]*.5<8.28-.01
                         and b['center'][0]>135 and abs(b['size'][1]-3.50)<.0001],grid_size=.001)
    items=[];audit=[]
    for number,(ident,area,tip,inside) in enumerate(CARDS,1):
        meta=named[ident] if ident else dict(category='market')
        i=retail.index(meta) if ident else 16
        leg=p['shops'][i]
        interior=next(k for k in (p['retail'] if ident else p['cafe']) if k['shop_index']==i)
        away=line(leg['path'][::-1]);room=line(interior['path'])
        require(room[0]==away[-1]==xy(d['shops'][i]),'route must meet inside the entrance')
        if ident:require(room==line(d['retail_walks'][i]),'retail geometry mismatch')
        else:require(room[0]==room[-1] and room==line(d['cafe_walk']),'market loop mismatch')
        idx=turns[tuple(away[0])];prefix=main[:idx+1]
        parts=[length(prefix),length(away),length(room)]
        whole=append(append(prefix,away),room)
        require(abs(length(whole)-sum(parts))<.00001,'invalid segment lengths')
        unit=np.subtract(room[1],room[0]);unit=unit/np.linalg.norm(unit)
        front=np.subtract(room[0],unit*(1.85 if ident else 2.20))
        if meta['category'] in ('maid','pc','discount'):
            tile,label=marquee(d,v,meta,front,unit)
        else:
            tile,label=sign_panel(d,v,ident,front,tiles)
            require(tile==('H'+str(meta['front_board']) if ident else 'R3'),'wrong entrance sign')
        if ident:
            width=meta['width'];depth=meta['depth'];left=meta['inset_left'];split=meta['inset_at']
            outline=[[-width/2,0],[width/2,0],[width/2,depth],[-width/2+left,depth]]
            if left:outline.extend([[-width/2+left,split],[-width/2,split]])
            footprint=Polygon([front+unit*y+np.array([unit[1],-unit[0]])*x for x,y in outline])
            require(abs(footprint.area-meta['floor_m2'])<.001,'incorrect store outline')
            require(footprint.buffer(.001).covers(LineString(room)),'interior crosses the fitted store boundary')
        else:
            rear=next(b for b in d['boxes'] if abs(b['center'][0]-159.687)<.01 and abs(b['center'][1]-11.391)<.01)
            depth=floorbox(rear).bounds[0]-front[0]
            footprint=box(front[0],5.437,front[0]+depth,17.1145)
        require(LineString(away).intersects(footprint.boundary),'entrance not crossed')
        entry=LineString(away).intersection(footprint.boundary)
        require(entry.geom_type=='Point','ambiguous doorway')
        entry=xy(entry.coords[0])
        items.append(dict(num=number,area=area,title=CATEGORIES[meta['category']],tip=tip,inside=inside,sign=label,
                          depth=round2(depth),turn=idx,shop=room[0],entry=entry,points=room,
                          inner=line(list(footprint.exterior.coords)),approach=away,metres=[round(t,5) for t in parts],
                          total=round(sum(parts),5)))
        audit.append(dict(number=number,model_id=ident if ident else 'station',checked_sign=tile,shop_ordinal=i+1,
                          route_leg=leg['leg'],inside_leg=interior['leg'],branch_waypoint=idx+1,
                          entrance_xy=[round2(val) for val in entry],depth_m=round(depth,4),
                          horizontal_m=[round(t,5) for t in parts],total_m=round(sum(parts),5)))
    require(len(set(q['shop_ordinal'] for q in audit))==17,'duplicate store number')
    station_route=line(d['station_walk']);profile=station['walks']['centre_up']
    require(abs(length(station_route)-profile['length_xy_m'])<.00001,'station path mismatch')
    low=profile['steps'][0]['s_m'];high=profile['steps'][-1]['s_m']+profile['min_run_m']
    vertical=LineString(station_route)
    legs=[line(substring(vertical,a,b).coords) for a,b in [(0,low),(low,high),(high,vertical.length)]]
    machine=[xy(p['xy']) for p in w['observation_points']['machine_front_85cm']]
    upper=[line(r['path']) for r in station['platform_displays']]
    require(len(machine)==9 and len(upper)==2 and len(station_route)==62,'unexpected station contents')
    left=roads['avenue_west_side']['line'];right=roads['avenue_east_side']['line']
    main_road=Polygon(left+right).buffer(0)
    if main_road.area<1000:main_road=Polygon(left+right[::-1]).buffer(0)
    data=dict(main=main,shops=items,station=legs,stair=contour(stairs),deck=contour(deck),
              upper=contour(platform.intersection(deck.buffer(.2))),upperMachines=upper,machines=machine,
              market=line(d['cafe_walk']),rail=d['bridge'],road=contour(main_road.intersection(clips)),
              street=contour(ground.intersection(clips)),blocks=contour(wall.intersection(clips)),
              total=round(length(station_route),5),stationMetres=[round(length(k),5) for k in legs])
    proof=dict(inputs=inputs,shops=audit,principal_route_m=round(length(main),5),station_legs_m=data['stationMetres'],
               station_xy_m=data['total'],vending_points=len(machine)+len(upper),entrances_verified=len(audit),
               verification='Footprint and entrance checks use the authored model, atlas UVs, vector letter geometry and walk reports. Distances are horizontal polyline lengths. No field or headset measurement.',
               generated='STORES.html')
    return data,proof

PAGE=r'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>電気街　散歩帖 ｜ 雪降る秋葉原</title>
<style>
:root{--ink:#eef6f4;--dim:#a3bdc9;--line:#254155;--gold:#ffd08a;--ice:#70e6d4;--night:#081622;--panel:#102333;--lilac:#d7bcff}
*{box-sizing:border-box}body{margin:0;background:var(--night);color:var(--ink);font:15px/1.65 system-ui,"Yu Gothic",Meiryo,sans-serif;font-variant-numeric:tabular-nums}
header,main,footer{width:min(1450px,94%);margin:0 auto}header,.heading,.actions,.between,.tools,.legend,.identity,.inline{display:flex;align-items:center;gap:14px}
header,.between,.tools,.identity,.heading{justify-content:space-between}
header{height:54px;letter-spacing:.08em;color:var(--dim);font-size:13px;border-bottom:1px solid var(--line)}
header a,.back{display:inline-flex;align-items:center;gap:9px;text-decoration:none}
a{color:var(--ice);text-underline-offset:4px}a:hover{color:#fff}
button,select{font:inherit;color:inherit;border:0;background:transparent;cursor:pointer}
button{transition:color .14s,background .14s;touch-action:manipulation}button:hover{color:white;background:#183748}
button:focus-visible,a:focus-visible,select:focus-visible,canvas:focus-visible{outline:3px solid #ffce79;outline-offset:3px;z-index:2}
button:disabled{opacity:.5;cursor:default}svg{flex:none}
.heading{padding:20px 0 22px}.title{display:flex;gap:18px;align-items:center}.title svg{width:52px;height:52px}
h1,h2,h3,p{margin:0}h1{font:600 clamp(29px,3.1vw,44px)/1.25 "Yu Mincho","Noto Serif CJK JP",serif;letter-spacing:.055em}
h1 span{margin-left:.3em;color:var(--gold)}.subtitle{margin-top:4px;color:var(--dim);font-size:13px;letter-spacing:.1em}
#platform{display:inline-flex;align-items:center;gap:9px;border:1px solid #40716f;padding:10px 16px;border-radius:6px;color:var(--ice);font-weight:600}
#platform[aria-pressed=true]{background:var(--ice);color:var(--night)}.actions a{font-size:13px;color:var(--dim)}
.layout{display:grid;grid-template-columns:minmax(0,1fr) clamp(340px,29%,406px);align-items:start;gap:24px}
.guide{min-width:0}.mapframe{border:1px solid #2b4658;border-radius:10px;overflow:hidden;background:#0d2030}
.tools{min-height:53px;padding:7px 13px;border-bottom:1px solid var(--line);background:#102737}
.modes{display:flex;gap:5px}.modes button,#vend{min-height:37px;padding:6px 15px;border-radius:5px;font-size:14px;font-weight:550;color:var(--dim)}
.modes button[aria-pressed=true]{color:#102331;background:var(--ice)}
#vend{display:flex;align-items:center;gap:7px;padding:6px 8px;font-size:13px;font-weight:500}
#vend[aria-pressed=true]{color:var(--gold);background:#3d3530}
.canv{position:relative;width:100%;height:clamp(345px,31vw,525px);overflow:hidden;background:#0a1b29}
canvas{display:block;width:100%;height:100%;touch-action:pan-y pinch-zoom}canvas:focus-visible{outline-offset:-4px}
#pop{position:absolute;display:none;pointer-events:none;background:#081621f5;padding:5px 12px;box-shadow:0 5px 18px #0005;border:1px solid #63829a;border-radius:5px;font-size:13px;white-space:nowrap}
.legend{padding:10px 15px;border-top:1px solid var(--line);font-size:12px;gap:22px;flex-wrap:wrap;color:#c5d5dc}
.legend span{display:inline-flex;gap:7px;align-items:center}.legend i{width:22px;display:inline-block;border-top:3px solid var(--ice)}
.legend span:nth-child(2) i{border-color:var(--gold)}.legend span:nth-child(3) i{border-color:var(--lilac);border-top-style:dashed}
.legend small{margin-left:auto;color:var(--dim);font-size:12px}
aside{min-width:0}
.listTop{padding:0 0 14px;border-bottom:1px solid var(--line);height:54px}
.listTop h2{font-weight:600;font-size:18px;letter-spacing:.06em}.listTop small{font-size:12px;color:var(--dim)}
#shops{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px 8px;margin-top:6px}
.place{display:flex;align-items:center;gap:10px;border-radius:5px;text-align:left;line-height:1.5;padding:9px 8px;position:relative}
.place::after{content:"";position:absolute;bottom:0;left:6px;right:6px;border-bottom:1px solid #203748}
.place[aria-pressed=true]{background:#16383f;box-shadow:inset 3px 0 var(--ice)}
.place[aria-pressed=true]::after{display:none}.place strong{display:block;font-size:14px;font-weight:600;letter-spacing:.015em}
.place small{display:block;color:var(--dim);margin-top:2px;font-size:12px;line-height:1.4}
.num,.stamp{font-family:ui-monospace,"Consolas",monospace;color:var(--gold);font-weight:550;letter-spacing:.045em;font-size:14px}
.place[aria-pressed=true] .num{color:var(--ice)}
#shops .place:last-child{grid-column:span 2}.place:last-child small{display:inline-block}
#shops .place:last-child::before{content:"駅構内";font-size:12px;position:absolute;right:8px;color:var(--gold);border:1px solid #615138;border-radius:4px;padding:2px 8px}
.hint{font-size:12px;color:var(--dim);margin:13px 4px;line-height:1.85}
.detail{padding:20px 3px 5px}.detail h2{font-size:clamp(20px,2vw,27px);font-weight:600;letter-spacing:.06em}
.stamp{display:flex;border:1px solid #c49e68;color:var(--gold);border-radius:50%;width:48px;height:48px;align-items:center;justify-content:center;font-size:19px}
#where{color:var(--dim);font-size:13px;letter-spacing:.04em}.distance{text-align:right;line-height:1.3;flex-shrink:0}
.distance small{color:var(--dim);font-size:12px}.distance div{color:var(--gold);font-size:14px}
#meters{font:500 30px/1.2 ui-monospace,"Consolas",monospace;letter-spacing:-.045em}
.parts{display:flex;flex-wrap:wrap;gap:7px 21px;margin:15px 0;border-bottom:1px solid var(--line);padding:0 0 15px;font-size:13px}
.parts span{display:inline-flex;gap:6px;align-items:baseline;color:#b8cbd6}.parts b{color:var(--ice);font-weight:600}.parts span[data-index="1"] b{color:var(--gold)}.parts span[data-index="2"] b{color:var(--lilac)}
#tip,#inside{font-size:15px;line-height:1.85}#inside{color:var(--dim)}
.explain{margin-top:25px;padding:15px 0;border-block:1px solid var(--line)}summary{font-size:14px;color:var(--ice);cursor:pointer;width:fit-content}
.explain p,footer{font-size:13px;color:var(--dim);line-height:1.9}.explain p{margin-top:8px}
footer{padding:20px 0 36px}footer p+p{margin-top:6px}
footer a{color:#c4dce5}#mobile,.tiny{display:none}
@media(max-width:1050px){.layout{gap:16px;grid-template-columns:minmax(0,1fr) 321px}.place{padding:9px 5px;gap:8px}.place small{font-size:11.5px}.legend{gap:15px}.legend small{display:none}.canv{height:345px}}
@media(max-width:870px){.layout{display:block}aside{display:none}#mobile{display:flex;gap:8px;align-items:stretch;margin:0 0 10px}#mobile button,#picker{min-height:44px;background:#132e40;border:1px solid #345065;border-radius:5px}
#mobile button{flex:0 0 44px;color:var(--ice);font-size:20px}#picker{flex:1;min-width:0;font-size:15px;padding:6px 12px;font-weight:600;max-width:100%}
.canv{height:clamp(270px,52vw,435px)}.legend{justify-content:center}.actions a{display:none}.heading{padding:17px 0}
.title svg{width:39px;height:39px}.title{gap:12px}.subtitle{letter-spacing:.03em}.hint,.wide{display:none}.tiny{display:inline}
header{height:47px;font-size:12px;letter-spacing:.03em}
}
@media(max-width:540px){header,footer,main{width:93%}.tools{padding:6px 6px;gap:3px;min-height:46px}.modes{gap:1px}.modes button{font-size:13px;padding:7px 9px}
#vend{font-size:12px;padding:6px 4px;gap:4px}.title svg{display:none}h1{font-size:26px}.subtitle{font-size:11px}
#platform{font-size:13px;padding:8px 10px;gap:5px;min-height:42px}.heading{gap:2px}.legend{gap:7px 11px;padding:9px 5px;font-size:11.5px}.legend i{width:15px}
.legend span{gap:4px}.canv{height:clamp(253px,69vw,325px)}.detail{padding:16px 0 4px}
.stamp{width:37px;height:37px;font-size:15px}.inline{gap:8px}.detail h2{font-size:20px}#where{font-size:11.5px;letter-spacing:0}
#meters{font-size:24px}.distance small{font-size:10.5px}.parts{gap:4px 12px;margin:11px 0 12px;padding-bottom:10px;font-size:12px}.parts span{gap:3px}
.identity{gap:4px}#tip,#inside{font-size:14px}.explain{margin-top:17px}.explain p,footer{font-size:12px}}
@media(max-width:365px){#where{display:block;max-width:157px}#platform{padding:8px}#platform svg{display:none}.subtitle{font-size:10.5px}.stamp{display:none}.detail h2{font-size:18px}.legend{font-size:11px}.modes button{padding:6px 7px}}
@media(min-width:871px) and (max-height:900px){
 header{height:43px}.heading{padding:13px 0 16px}h1{font-size:34px}.subtitle{margin-top:2px}
 .canv{height:clamp(307px,calc(100vh - 432px),485px)}.place{padding:6px 8px}.detail{padding-top:15px}
 .parts{margin:11px 0;padding-bottom:11px}.tools,.listTop{height:49px;min-height:49px}
 .listTop{padding-bottom:8px}.title svg{width:45px;height:45px}.legend{padding:8px 14px}
}
@media(max-width:540px){#picker{padding:4px 7px;font-size:14px}}
@media(max-width:365px){#mobile{gap:5px}#mobile button{flex-basis:38px}#picker{font-size:13px}}
#stationLink{font-size:14px;display:inline-block;margin-top:6px}#stationLink[hidden]{display:none}
@media(prefers-reduced-motion:reduce){button{transition:none}}
</style>
</head>
<body>
<header>
 <a class="back" href="OPEN.html"><svg width="22" height="15" viewBox="0 0 22 15" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M8 1 1.5 7.5 8 14M2 7.5H22"/></svg>雪降る秋葉原へ戻る</a>
 <span>AIで制作　／　創作の街<span class="wide">　　2026.12.16</span></span>
</header>
<main>
 <div class="heading">
  <div class="title"><svg viewBox="0 0 54 54" aria-hidden="true" fill="none" stroke="#74dcca" stroke-width="1.6" stroke-linejoin="round"><path d="M3 12 19 5l16 7 16-7v37l-16 7-16-7-16 7z"/><path d="M19 5v37m16-30v37" opacity=".46"/><path d="m9 32 8-5 9 2 7-9 11-3" stroke="#ffcf8a" stroke-dasharray="3 2"/><circle cx="9" cy="32" r="2.5" fill="#ffcf8a" stroke="none"/><circle cx="44" cy="17" r="3.5" fill="#ffcf8a" stroke="none"/></svg>
   <div><h1>電気街<span>散歩帖</span></h1><p class="subtitle">街の16店と駅の売店を巡る</p></div>
  </div>
  <div class="actions"><a href="checks/station.png">駅の断面図 ↗</a>
   <button id="platform" aria-pressed="false"><svg aria-hidden="true" width="19" height="20" viewBox="0 0 20 22" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="2.5" y="1" width="15" height="16" rx="4"/><path d="M3 5h14M3 11h14M10 5v6M7 17l-3 4m9-4 3 4M6 14h2m4 0h2"/></svg>駅・ホーム</button>
  </div>
 </div>
 <div class="layout">
 <article class="guide" aria-label="選んだ行き先">
  <div id="mobile">
   <button id="prev" aria-label="前の行き先">‹</button><select id="picker" aria-label="行き先"></select><button id="next" aria-label="次の行き先">›</button>
  </div>
  <section class="mapframe" aria-label="散策地図">
    <div class="tools">
     <div class="modes" role="group" aria-label="地図の範囲"><button aria-pressed="true">街全体</button><button aria-pressed="false">道順</button><button aria-pressed="false" id="room">店内</button></div>
     <button id="vend" aria-pressed="false" aria-label="自販機の位置を表示"><svg width="14" height="18" aria-hidden="true" viewBox="0 0 14 18" fill="none" stroke="currentColor" stroke-width="1.2"><rect x="1" y="1" width="12" height="16" rx="1.5"/><path d="M3 5h8M3 8h8M4 13h6"/></svg>自販機</button>
    </div>
    <div class="canv"><canvas id="map" role="img" tabindex="0" aria-describedby="tip inside">行き先を選ぶと、検査済みの道順が表示されます。</canvas><div id="pop"></div></div>
    <div class="legend" id="legend"></div>
  </section>
  <section class="detail" aria-live="polite" aria-atomic="true">
   <div class="identity">
    <div class="inline"><span id="code" class="stamp"></span><div><h2 id="name"></h2><p id="where"></p></div></div>
    <div class="distance"><small id="from"></small><div><span id="meters"></span> m</div></div>
   </div>
   <div id="split" class="parts"></div>
   <p id="tip"></p><p id="inside"></p><a id="stationLink" href="checks/station.png" hidden>駅の平面と断面を見る ↗</a>
  </section>
 </article>
 <aside>
  <div class="between listTop"><h2>行き先を選ぶ</h2><small>全 17 店</small></div>
  <div id="shops" role="group" aria-label="17店の一覧"></div>
  <p class="hint">地図の番号か一覧で店を選びます。地図や一覧にフォーカスを合わせると、矢印キーで行き先を変えられます。</p>
 </aside>
 </div>
 <details class="explain">
  <summary>地図の見方と距離の読み方</summary>
  <p>「街全体」で位置を確認し、「道順」で主経路から店への曲がり角を、「店内」で棚の間の巡り方を見られます。小さな丸が分岐、四角が入口、ひし形が店内経路の終点です。地図はすべて北が上です。</p>
  <p>店への距離は電気街口の散策路起点から、検査した主経路を通り、各店の入口寄りの地点を経て、店内経路をたどった合計です。店内経路の起点は入口から約1.85 m、駅売店では約2.2 m入った位置です。売店は喫茶席を通り売店に戻る一周を含みます。最短距離ではありません。</p>
  <p>ホームへの案内は第1出現地点から始まります。階段は高さ8.28 mまで52段。距離はすべてモデル上の水平距離です。奥行きは街の16店では設計値、構内売店では入口から奥の壁の内側までです。区間と合計は別々に丸めています。</p>
  <p>「自販機」で正面に立てる位置を示します。地上9台は店舗の地図、ホームの2台は駅の地図で確認できます。上階と地上を重ねた図では交差して見えても、その場所で階を移ることはできません。<a href="checks/station.png">駅の平面と断面を見る</a></p>
 </details>
</main>
<footer>
 <p>AIで制作した「雪降る秋葉原」の散策用です。建物や通路を加工し、駅構内・店舗・看板は創作しました。現地の案内には使えません。　<a href="checks/walk.png">歩行検査図</a>　<a href="checks/station.png">駅の断面図</a>　<a href="docs/SOURCES.md">素材台帳</a></p>
 <p>道路・線路の形状を抽出して加工　<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>　<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>　<a href="geo/osm/README.md">派生データと加工方法</a><br>
 建物の外形を抽出して加工　<a href="https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025">3D都市モデル（Project PLATEAU）千代田区（2025年度）</a>　東京都・国土交通省都市局　<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></p>
</footer>
<script>
'use strict';
const D=__GUIDE__;
const el=id=>document.getElementById(id),canvas=el('map'),ctx=canvas.getContext('2d'),pop=el('pop');
const modes=[...document.querySelectorAll('.modes button')];
const paths={};for(const id of ['blocks','street','road','upper','deck','stair'])paths[id]=new Path2D(D[id]);
const teal='#6bf3d2',gold='#ffd08a',orchid='#dfbaff',navy='#071826',paper='#eaf7fc';
const number=n=>String(n).padStart(2,'0'),metric=n=>n.toFixed(1);
const stationIndex=D.shops.length;
let chosen=0,previous=0,mode=0,showMachines=false,hot=[],hover=-1;
const atStation=()=>chosen===stationIndex;
const place=()=>D.shops[chosen];
function tag(index){
 if(index===stationIndex)return '駅・ホーム';
 const s=D.shops[index];return number(s.num)+'　'+s.title+' ／ '+s.area;
}
function go(index,focus=false){
 chosen=(index+stationIndex+1)%(stationIndex+1);
 const station=atStation(),s=place();
 if(!station)previous=chosen;
 el('picker').value=chosen;el('stationLink').hidden=!station;
 [...el('shops').children].forEach((b,i)=>b.setAttribute('aria-pressed',i===chosen));
 el('platform').setAttribute('aria-pressed',station);
 el('room').textContent=station?'ホーム':'店内';
 el('code').textContent=station?'駅':number(s.num);
 el('name').textContent=station?'改札からホームへ':s.title;
 el('where').textContent=station?'52 段　／　ホーム高 8.28 m':s.area+'　／　奥行き '+s.depth+' m';
 el('meters').textContent=metric(station?D.total:s.total);
 el('from').textContent=station?'第1出現地点から':'電気街口から';
 const labels=station?['改札・通路','階段区間','ホーム']:['主経路','売場まで',chosen===16?'喫茶を一周':'店内巡回'];
 const lengths=station?D.stationMetres:s.metres;
 el('split').replaceChildren();
 labels.forEach((label,k)=>{
   if(lengths[k]<.001)return;
   const part=document.createElement('span'),distance=document.createElement('b');
   part.dataset.index=k;part.append(label);distance.textContent=metric(lengths[k])+' m';part.append(distance);el('split').append(part);
 });
 el('tip').textContent=station?'出現地点で振り返り、広い改札を東へ抜けます。黄色い線を右へたどり、角を左に曲がると階段です。':s.tip;
 el('inside').textContent=station?'2か所の踊り場を通って上へ。階段を上り切ったら左、ホームに出たらもう一度左へ曲がります。':s.inside;
 canvas.setAttribute('aria-label',tag(chosen)+'の経路図。矢印キーで行き先を切り替えられます。');
 if(focus)(station?el('platform'):el('shops').children[chosen]).focus({preventScroll:true});
 setMode(mode);
}
function setMode(next){
 mode=next;hover=-1;pop.style.display='none';
 modes.forEach((b,i)=>b.setAttribute('aria-pressed',mode===i));
 const station=atStation();
 const key=station?['地上の通路','階段','ホーム']:['主経路','店まで',chosen===16?'売店・喫茶':'店内巡回'];
 el('legend').replaceChildren();
 key.forEach((name,i)=>{
  const s=document.createElement('span');s.append(document.createElement('i'),name);el('legend').append(s);
 });
 const note=document.createElement('small');
 note.textContent=showMachines?(station?'ホーム 2 台':'地上 9 台'):(mode===0?'番号を選んで行き先を変更':(mode===1?'分岐と経路を拡大':'売場周辺を拡大'));
 if(station&&!showMachines)note.textContent='階段とホームは高架上に接続';
 el('legend').append(note);draw();
}
function draw(){
 const station=atStation(),s=place();
 const W=canvas.clientWidth,H=canvas.clientHeight,small=W<540;
 if(W<=0||H<=0)return;
 const dpr=Math.min(3,window.devicePixelRatio||1);
 canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr);
 ctx.setTransform(dpr,0,0,dpr,0,0);ctx.lineCap='round';ctx.lineJoin='round';
 let fit,pad;
 if(mode===0){fit=[[-83,-43],[164,88]];pad=small?15:22}
 else if(station){fit=mode===1?D.station.flat():[...D.station[2],...D.upperMachines.flat(),[112,10],[157,-2]];pad=small?34:50}
 else if(mode===1){fit=[...s.approach,...s.inner,...s.points];pad=small?38:54}
 else {fit=[...s.inner,...s.points,s.entry];pad=small?33:43}
 const xs=fit.map(p=>p[0]),ys=fit.map(p=>p[1]),l=Math.min(...xs),r=Math.max(...xs),t=Math.max(...ys),b=Math.min(...ys);
 const z=Math.min((W-2*pad)/Math.max(1,r-l),(H-2*pad)/Math.max(1,t-b));
 const dx=W/2-z*(l+r)/2,dy=H/2+z*(b+t)/2,project=p=>[dx+p[0]*z,dy-p[1]*z];
 const visible=(xy,m=0)=>xy[0]>m&&xy[0]<W-m&&xy[1]>m&&xy[1]<H-m;
 function polygon(path,fill,edge,width=1){
   ctx.save();ctx.translate(dx,dy);ctx.scale(z,-z);
   if(fill){ctx.fillStyle=fill;ctx.fill(path,'evenodd')}
   if(edge){ctx.strokeStyle=edge;ctx.lineWidth=width/z;ctx.stroke(path)}
   ctx.restore()
 }
 function strip(xy,color,w,dash=[]){
   if(xy.length<2)return;
   ctx.save();ctx.beginPath();ctx.moveTo(...xy[0]);for(const p of xy.slice(1))ctx.lineTo(...p);
   ctx.strokeStyle=color;ctx.lineWidth=w;ctx.setLineDash(dash);ctx.stroke();ctx.restore()
 }
 const stroke=(pts,...args)=>strip(pts.map(project),...args);
 function zone(points,color,edge,w=1){
   const path=new Path2D();path.moveTo(...points[0]);for(const p of points.slice(1))path.lineTo(...p);
   path.closePath();polygon(path,color,edge,w)
 }
 function dot(p,size,fill,edge=navy,w=1.5){
   ctx.beginPath();ctx.arc(...p,size,0,2*Math.PI);ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=edge;ctx.lineWidth=w;ctx.stroke()
 }
 function text(p,value,color,size=12,weight=550,back=true,align='center'){
   ctx.font=weight+' '+size+'px system-ui,sans-serif';ctx.textAlign=align;ctx.textBaseline='middle';
   if(back){ctx.strokeStyle='#0b1b29';ctx.lineWidth=4;ctx.strokeText(value,...p)}
   ctx.fillStyle=color;ctx.fillText(value,...p)
 }
 function route(pts,col,dash=[],arrows=true){
   if(pts.length<2)return;
   const w=mode===0?(small?2.5:3.5):4.6;
   stroke(pts,navy,w+3);stroke(pts,col,w,dash);
   if(!arrows||mode===0)return;
   for(let i=1;i<pts.length;i++){
     const a=project(pts[i-1]),b=project(pts[i]),u=b[0]-a[0],v=b[1]-a[1],len=Math.hypot(u,v);
     if(len<27)continue;
     const n=Math.min(200,Math.max(1,Math.floor(len/85)));
     for(let j=0;j<n;j++){
       const x=a[0]+u*(j+.52)/n,y=a[1]+v*(j+.52)/n;
       if(!visible([x,y],9))continue;
       ctx.save();ctx.translate(x,y);ctx.rotate(Math.atan2(v,u));
       const h=[[-3.8,-4.5],[1.4,0],[-3.8,4.5]];strip(h,navy,4.3);strip(h,col,2.2);ctx.restore()
     }
   }
 }
 const base=ctx.createLinearGradient(0,0,W,H);base.addColorStop(0,'#0a1c2c');base.addColorStop(1,'#0a2230');
 ctx.fillStyle=base;ctx.fillRect(0,0,W,H);
 const pitch=mode===0?20:mode===1?5:2;
 for(let x=dx%(pitch*z);x<W;x+=pitch*z)strip([[x,0],[x,H]],'#153345',.65);
 for(let y=dy%(pitch*z);y<H;y+=pitch*z)strip([[0,y],[W,y]],'#153345',.65);
 if(!(station&&mode===2)){
   if(mode!==2){
   polygon(paths.road,'#193446','#295367',1.3);
   stroke([[2.1,-60],[14.9,92]],'#44717c',1,[6,7]);
   stroke([[19.6,-13],[125,-14.4]],'#152d3e',6*z);
   stroke([[19.6,-13],[125,-14.4]],'#446174',1,[6,6]);
   stroke(D.rail,'#1d3748',6.6*z);
   stroke(D.rail,'#436076',4.4*z,[1.5,Math.max(4,z*1.2)]);
   stroke(D.rail,'#102b3e',2.5*z);
   }
   polygon(paths.blocks,'#1c3546','#335266',.9);
   D.shops.forEach((q,i)=>zone(q.inner,!station&&chosen===i?'#755838':'#254257',!station&&chosen===i?gold:'#4a6977',i===chosen?1.6:.85));
   polygon(paths.street,'#344f60','#516f81',mode===0?.45:.85);
 }
 if(station){
   polygon(paths.deck,mode===2?'#263f51':'#395471bc','#668599',1.3);
   polygon(paths.upper,'#53677d','#607b8e',.8);
   polygon(paths.stair,'#6a5038','#b68650');
   if(mode!==0){
     const stairs=D.station[1];
     for(const v of stairs.slice(1,-1))stroke([[v[0]-.163,v[1]-1.65],[v[0]+.163,v[1]+1.65]],'#aa875d',.7)
   }
   if(mode!==2)route(D.station[0],teal);
   route(D.station[1],gold);
   route(D.station[2],orchid,[8,4]);
 }else{
   if(mode!==2){
     stroke(D.main,'#152635',4.8);stroke(D.main,'#67918f',1.65,[5,5]);
     route(D.main.slice(0,s.turn+1),teal,[],false);
   }
   route(s.approach,gold,[],mode!==2);
   route(s.points,orchid,mode===0?[]:[7,3],true)
 }
 const busy=[];hot=[];
 function occupy(x,y,w,h){busy.push([x-w/2,y-h/2,x+w/2,y+h/2])}
 function fits(x,y,w,h){
    return x-w/2>3&&x+w/2<W-3&&y-h/2>4&&y+h/2<H-4&&busy.every(k=>x+w/2<k[0]||x-w/2>k[2]||y+h/2<k[1]||y-h/2>k[3])
 }
 function label(p,str,col,side=1,prefer=1){
   const fs=small?11.5:13,w=fs*str.length+12,h=21;
   for(const [x,y] of [[p[0]+side*(w/2+9),p[1]+prefer*16],[p[0]-side*(w/2+9),p[1]+prefer*16],[p[0],p[1]-prefer*26],[p[0],p[1]+prefer*26],[p[0]+side*(w/2+9),p[1]-prefer*17],[p[0]-side*(w/2+9),p[1]-prefer*17]]){
     if(fits(x,y,w,h)){occupy(x,y,w,h);text([x,y],str,col,fs,600);return}
   }
 }
 function marker(point,shape,col){
   const p=project(point);if(!visible(p,3))return;
   ctx.save();ctx.translate(...p);
   ctx.fillStyle=col;ctx.strokeStyle=navy;ctx.lineWidth=2;
   if(shape==='circle')dot([0,0],mode===0?4:5,col,navy,2);
   else{
    if(shape==='diamond')ctx.rotate(Math.PI/4);
    const side=mode===0?4:5;
    ctx.fillRect(-side,-side,side*2,side*2);ctx.strokeRect(-side,-side,side*2,side*2)
   }
   ctx.restore();occupy(...p,13,13)
 }
 let visibleMachines=0;
 if(showMachines){
   const points=station?D.upperMachines.map(p=>p[0]):D.machines;
   if(station)D.upperMachines.forEach(p=>stroke(p,gold,1.6,[2,3]));
   for(const point of points){
     const p=project(point);if(!visible(p,8))continue;visibleMachines++;
     ctx.save();ctx.translate(...p);ctx.fillStyle='#ef9566';ctx.strokeStyle=navy;ctx.lineWidth=2;
     ctx.fillRect(-6,-9,12,18);ctx.strokeRect(-6,-9,12,18);ctx.fillStyle=navy;ctx.fillRect(-3,-5,6,4);ctx.fillRect(-3,4,6,1.5);ctx.restore();occupy(...p,16,22)
   }
 }
 if(!station&&mode===0){
   const radius=small?9:W<750?10.5:12.5;
   const order=[chosen,...D.shops.map((_,i)=>i).filter(i=>i!==chosen)];
   for(const i of order){
     const q=D.shops[i],home=project(q.shop);let p=home;
     const c=radius+(i===chosen?2:0);
     if(!fits(...home,c*2+1,c*2+1)){
       outer:for(let shift=4;shift<=54;shift+=3)for(let k=0;k<16;k++){
         const t=k*Math.PI/8;let attempt=[home[0]+shift*Math.cos(t),home[1]+shift*Math.sin(t)];
         if(fits(...attempt,c*2+1,c*2+1)){p=attempt;break outer}
       }
       strip([home,p],'#839cac',1.2)
     }
     hot.push({i,p,c});occupy(...p,c*2+1,c*2+1)
   }
   for(const {i,p,c} of hot.slice().reverse()){
     const pick=i===chosen;
     if(pick)dot(p,c+4,'#f5bd4938','#ffe3aa',1);
     dot(p,c,pick?gold:'#122c40',pick?navy:hover===i?teal:'#a7c1c9',hover===i?2:1.3);
     text(p,number(i+1),pick?navy:paper,small?10:12,700,false)
   }
   label(hot[0].p,s.title,gold,-1,-1)
 }
 if(station){
   if(mode!==2){marker(D.station[0][0],'circle',teal);label(project(D.station[0][0]),'出現地点',teal,-1,-1)}
   marker(D.station[2].at(-1),'diamond',orchid);label(project(D.station[2].at(-1)),'ホーム',orchid,-1,-1);
   label(project(D.station[1][26]),'52 段',gold,1,1);
   if(mode!==0&&showMachines)label(project(D.upperMachines[0][0]),'自販機',gold,-1,1)
 }else{
   if(mode!==2){
    marker(D.main[0],'circle',teal);
    marker(s.approach[0],'circle',gold);
    if(mode===1||!small)label(project(s.approach[0]),s.turn?'分岐':'起点',gold,1,-1)
   }
   if(mode!==0){
    marker(s.entry,'square',gold);label(project(s.entry),'入口',gold,-1,1);
    marker(s.points.at(-1),'diamond',orchid);label(project(s.points.at(-1)),chosen===16?'売店に戻る':'巡回の終点',orchid,1,-1);
    if(mode===1)label(project(s.shop),s.title,paper,1,1);
    if(chosen===16)label(project(s.points[5]),'喫茶席',paper,1,-1)
   }
 }
 if(mode===0&&!small){
   for(const [q,name] of [[[141,-4],'電気街口'],[[5,-31],'中央通り'],[[-57,74],'裏路地'],[[36,24],'高架下'],[[67,-14],'駅前通り']]){
     const p=project(q),w=name.length*13+8;if(fits(...p,w,21)){text(p,name,'#aac4d2',12,550);occupy(...p,w,21)}
   }
 }
 const N=W-25;
 ctx.save();ctx.beginPath();ctx.moveTo(N,13);ctx.lineTo(N+6,32);ctx.lineTo(N,28);ctx.lineTo(N-6,32);ctx.closePath();ctx.fillStyle=paper;ctx.fill();ctx.restore();
 text([N,43],'北',paper,11,600);
 const floorLen=[50,20,10,5,2,1,.5].find(num=>num*z<(small?59:84))||.25;
 const sx=18,sy=H-17;
 strip([[sx,sy-4],[sx,sy],[sx+floorLen*z,sy],[sx+floorLen*z,sy-4]],'#deedf3',1.5);
 text([sx,sy-14],floorLen+' m','#deedf3',11,500,true,'left');
 if(showMachines)text([W-13,H-18],visibleMachines?'自販機 '+visibleMachines+' 台':'自販機は範囲外','#ffc196',11,600,true,'right');
 canvas.dataset.scene=[chosen,mode,Number(showMachines)].join('/');
}
function nearest(e){
 const bounds=canvas.getBoundingClientRect(),x=e.clientX-bounds.left,y=e.clientY-bounds.top;
 let idx=-1,d=Infinity;
 for(const m of hot){
   const delta=Math.hypot(m.p[0]-x,m.p[1]-y);
   if(delta<d&&delta<=Math.max(m.c+4,15)){d=delta;idx=m.i}
 }
 return idx
}
function move(e){
 const i=nearest(e);if(hover===i)return;hover=i;canvas.style.cursor=i>=0?'pointer':'default';draw();
 if(i<0){pop.style.display='none';return}
 const marker=hot.find(h=>h.i===i);
 pop.textContent=tag(i);pop.style.display='block';
 pop.style.left=Math.min(Math.max(5,marker.p[0]-pop.offsetWidth/2),canvas.clientWidth-pop.offsetWidth-5)+'px';
 pop.style.top=Math.max(2,marker.p[1]-55)+'px';
}
canvas.onmousemove=move;
canvas.onmouseleave=()=>{if(hover>=0){hover=-1;pop.style.display='none';draw()}};
canvas.onclick=e=>{const i=nearest(e);if(i>=0)go(i)};
for(let i=0;i<=stationIndex;i++){
 const opt=document.createElement('option');opt.value=i;const short=['駅前北','駅前南','駅前中','駅前西','通り南','高架北','駅北西','通り北','高架南','南西','高架西','路地南','高架西','路地東','路地奥','路地北','構内'];
 opt.textContent=i===stationIndex?'駅・ホーム':number(i+1)+' '+D.shops[i].title+'  /  '+short[i];
 el('picker').append(opt);
 if(i===stationIndex)continue;
 const item=D.shops[i],b=document.createElement('button'),n=document.createElement('span'),wrap=document.createElement('span');
 const title=document.createElement('strong'),sub=document.createElement('small');
 n.textContent=number(item.num);n.className='num';title.textContent=item.title;
 sub.textContent=i===16?'改札の先・喫茶席へ':item.area;
 wrap.append(title,sub);b.append(n,wrap);b.className='place';b.onclick=()=>go(i);b.setAttribute('aria-label',tag(i));el('shops').append(b)
}
el('picker').onchange=e=>go(+e.target.value);
el('prev').onclick=()=>go(chosen-1);
el('next').onclick=()=>go(chosen+1);
el('platform').onclick=()=>{if(atStation())go(previous);else{go(stationIndex);setMode(1)}};
el('vend').onclick=e=>{showMachines=!showMachines;e.currentTarget.setAttribute('aria-pressed',showMachines);setMode(showMachines&&!atStation()?0:mode)};
modes.forEach((b,i)=>b.onclick=()=>setMode(i));
function keys(e){
 if(e.altKey||e.metaKey||e.ctrlKey)return;
 const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-2,ArrowDown:2}[e.key];
 if(!delta&&!['Home','End'].includes(e.key))return;
 e.preventDefault();
 const i=e.key==='Home'?0:e.key==='End'?stationIndex:chosen+delta;
 go(i,e.target!==canvas)
}
el('shops').onkeydown=keys;canvas.onkeydown=keys;el('platform').onkeydown=keys;
new ResizeObserver(draw).observe(canvas);
go(0);
</script>
</body></html>'''

def generate():
    data,proof=build()
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')
    html=PAGE.replace('__GUIDE__',payload)
    OUT.write_bytes((html+'\n').encode('utf-8'))
    proof.update(output_sha256=sha(OUT.name),output_bytes=OUT.stat().st_size)
    return data,proof

def load_local(page):
    """Serve one exact document over loopback. Stop serving before all interactions."""
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    from threading import Thread
    payload=OUT.read_bytes()
    class Serve(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path!='/STORES.html':return self.send_error(404)
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
    with ThreadingHTTPServer(('127.0.0.1',0),Serve) as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            url='http://127.0.0.1:%d/STORES.html'%server.server_port
            response=page.goto(url,wait_until='load',timeout=90000)
            require(response.status==200 and response.body()==payload,'wrong local response')
        finally:
            server.shutdown();t.join(timeout=3)
    page.context.set_offline(True)
    require(page.evaluate('!navigator.onLine'),'must be offline')
    return url

def browser_check(exe,data):
    """Exercise real button clicks, selection changes, keyboard controls and canvas pixels."""
    from playwright.sync_api import sync_playwright
    shots=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe),headless=True,args=['--disable-dev-shm-usage'],timeout=120000)
        engine=browser.version
        try:
            for width,height in [(1366,800),(390,844)]:
                page=browser.new_page(viewport={'width':width,'height':height},locale='ja-JP')
                page.set_default_timeout(15000)
                errors=[];requests=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('request',lambda req:requests.append(req.url))
                url=load_local(page)
                require(page.locator('#shops button').count()==17 and page.locator('#picker option').count()==18,'destination controls')
                require(page.locator('a[href="OPEN.html"]').count()==1 and page.locator('a[href="checks/station.png"]').count()>=1,'return links')
                for href in page.locator('a').evaluate_all("nodes=>nodes.map(n=>n.getAttribute('href'))"):
                    if not href.startswith('https://'):require((ROOT/href).is_file(),'broken relative link '+href)
                def snapshot(idx,mode,layer=0):
                    # Read only rendered pixels, visible text and public UI state.
                    state=page.evaluate("""()=>{
                      const $=id=>document.getElementById(id), c=$('map');
                      const pixels=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
                      let digest=2166136261,bright=0;
                      for(let i=0;i<pixels.length;i+=8){
                        digest=Math.imul(digest^((pixels[i]<<16)+(pixels[i+1]<<8)+pixels[i+2]),16777619);
                        if(pixels[i]>150||pixels[i+1]>165)bright++
                      }
                      return {digest,bright,scene:c.dataset.scene,name:$('name').textContent,
                         metres:+$('meters').textContent,tip:$('tip').textContent,chosen:+$('picker').value,
                         overflow:document.documentElement.scrollWidth>window.innerWidth,
                         pressed:document.querySelectorAll('#shops button[aria-pressed=true]').length,
                         station:$('platform').getAttribute('aria-pressed')==='true',
                         modes:document.querySelectorAll('.modes button[aria-pressed=true]').length};
                    }""")
                    require(state['scene']==f'{idx}/{mode}/{layer}',state)
                    require(not state['overflow'] and state['modes']==1 and state['chosen']==idx,state)
                    require(state['station']==(idx==17) and state['pressed']==int(idx!=17),state)
                    if idx!=17:
                        item=data['shops'][idx]
                        require(state['name']==item['title'] and item['tip']==state['tip'],state)
                        expected=item['total']
                    else:expected=data['total']
                    require(abs(state['metres']-expected)<.051 and state['bright']>=100,state)
                    return state['digest']
                hashes=[set(),set(),set()]
                for mode in range(3):
                    page.locator('.modes button').nth(mode).click()
                    for i in range(17):
                        if width>870:page.locator('#shops button').nth(i).click()
                        else:page.locator('#picker').select_option(str(i))
                        hashes[mode].add(snapshot(i,mode))
                    require(len(hashes[mode])==17,'non-distinct maps in view '+str(mode))
                page.locator('#platform').click()
                for j in range(3):
                    page.locator('.modes button').nth(j).click()
                    snapshot(17,j)
                page.locator('#vend').click();on=snapshot(17,2,1)
                page.locator('#vend').click();off=snapshot(17,2)
                require(on!=off,'upper machine switch')
                page.locator('#platform').click();snapshot(16,2)
                page.locator('#vend').click();on=snapshot(16,0,1)
                page.locator('#vend').click();off=snapshot(16,0)
                require(on!=off,'ground machine switch')
                page.locator('#map').focus()
                for key,idx in [('End',17),('Home',0),('ArrowRight',1),('ArrowDown',3),('ArrowUp',1),('ArrowLeft',0)]:
                    page.keyboard.press(key);snapshot(idx,0)
                if width<=870:
                    page.locator('#prev').click();snapshot(17,0)
                    page.locator('#next').click();snapshot(0,0)
                else:
                    page.locator('#shops button').nth(0).focus()
                    page.keyboard.press('ArrowRight');snapshot(1,0)
                # The marker projection is computed from model coordinates, independently of the JS handlers.
                canvas=page.locator('#map')
                canvas.scroll_into_view_if_needed()
                bounds=canvas.bounding_box()
                pad=15 if bounds['width']<540 else 22
                z=min((bounds['width']-2*pad)/247,(bounds['height']-2*pad)/131)
                x,y=data['shops'][16]['shop']
                page.mouse.click(bounds['x']+bounds['width']/2+(x-40.5)*z,
                                 bounds['y']+bounds['height']/2+(22.5-y)*z)
                snapshot(16,0)
                page.locator('summary').click()
                require(page.locator('details[open]').count()==1,'legend instructions')
                page.set_viewport_size({'width':320,'height':720})
                for _ in range(200):
                    if int(canvas.get_attribute('width'))<=320:break
                    page.wait_for_timeout(25)
                require(int(canvas.get_attribute('width'))<=320,'small-screen map did not reflow')
                snapshot(16,0)
                require(not errors,errors)
                require(requests==[url],requests)
                shots.append(dict(width=width,height=height,shops_per_view=[len(s) for s in hashes],
                                  platform_views=3,stations_and_shops=18,additional_width=320,
                                  keyboard=True,marker_click=True,vending_both_levels=True,layout_no_overflow=True,
                                  fetched_documents=1,external_requests=0,uncaught_errors=0))
                page.close()
        finally:browser.close()
    return dict(passed=True,entry='Exact saved HTML over 127.0.0.1, then server stopped and browser network offline. No direct file URL tested in this run.',
                engine_version=engine,views=shots)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--browser',type=Path,help='Chromium executable for offline end-to-end checks using Playwright')
    args=p.parse_args()
    data,proof=generate()
    proof['browser']=browser_check(args.browser,data) if args.browser else dict(tested=False)
    REPORT.write_bytes((json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:proof[k] for k in ('output_sha256','output_bytes','entrances_verified','browser')},indent=2))

if __name__=='__main__':main()
