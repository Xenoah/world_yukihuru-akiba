"""Geographic legend and large-type street guide for the north-facing station board.
Edition uses OSM-only geometry in its street diagram. It separately credits both of
the world's independent geographic sources. No names or text come from a map API.
"""
import os,json,math,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
ROOT=Path(__file__).resolve().parents[1]
TEX=ROOT/'Unity/Assets/City/Textures/Guide.png'
DOC=ROOT/'docs'
font=Path(os.environ.get('CITY_FONTS','/usr/share/fonts/opentype/noto'))/'NotoSansCJK-Bold.ttc'
cmap=TTFont(str(font),fontNumber=0).getBestCmap()
routes=json.loads((ROOT/'geo/osm/routes.json').read_text())
roads=json.loads((ROOT/'geo/osm/roads.json').read_text())
source=json.loads((ROOT/'geo/plateau/source.json').read_text())
assert source['year']==2025 and all(f['download_finished_utc'].startswith('2026-12-16') for f in source['source_files'])
assert '2026-12-16' in (ROOT/'geo/osm/README.md').read_text()
S=2;X,Y=3072,2048
blue='#10293b';ink='#112f3d';paper='#f7f3e6';water='#ccf2ea';muted='#466168';mint='#8be4ca'
green='#075851';red='#c42d24';orange='#ffd274';gray='#9cafa9';base='#9ebcb4';white='#fffdf6';back='#ebecdf'
im=Image.new('RGB',(X*S,Y*S),blue);d=ImageDraw.Draw(im)
proof=[]
def co(p):return tuple(round(v*S) for v in p)
def rect(b,c,r=0,out=None,t=1):d.rounded_rectangle(co(b),round(r*S),c,out,width=round(t*S))
def ln(points,c,t=2):d.line([co(p) for p in points],c,round(t*S),joint='curve')
def disk(x,y,r,c):d.ellipse(co((x-r,y-r,x+r,y+r)),c)
def poly(points,c):d.polygon([co(p) for p in points],c)
def tx(s,x,y,size,c,anchor='lm',maxw=None):
 assert all(ord(q) in cmap for q in s),s
 f=ImageFont.truetype(str(font),size*S,index=0)
 while maxw and d.textlength(s,f)>S*maxw:
  size-=1;f=ImageFont.truetype(str(font),size*S,index=0)
 xy=co((x,y));b=d.textbbox(xy,s,font=f,anchor=anchor)
 assert b[0]>=0 and b[1]>=0 and b[2]<=X*S and b[3]<=Y*S
 d.text(xy,s,c,font=f,anchor=anchor)
 proof.append({'text':s,'size_px':size,'box_px':[int(j/S) for j in b],'ink':c})
def badge(x,y,i,r=54):
 disk(x,y,r+8,white);disk(x,y,r,red if i==1 else green)
 tx(str(i),x,y-6,round(r*1.38),white,'mm')
def top(x,y):return 795+8*x,1110-8*y
# Geographic inset. Thick strokes are an illustrative key, not surveyed road widths.
rect((35,274,X-35,1462),paper)
rect((36,35,X-36,275),blue)
rect((78,82,251,228),mint,12)
tx('01',164,144,104,blue,'mm')
tx('街区案内',307,133,155,white)
ln([(1012,77),(1012,226)],mint,4)
tx('秋葉原駅 西側',1070,138,109,white)
tx('電気街口 周辺',2937,136,84,mint,'rm')
# Diagram area clips around the station approach and central avenue.
rect((78,322,2040,1420),'#c7d8ce')
for x in range(155,2050,160):ln([(x,322),(x,1420)],'#b8cec4',1)
for y in range(470,1420,160):ln([(78,y),(2040,y)],'#b8cec4',1)
# Use a separate clipped layer so no cartography extends into attribution.
def lines(path,color,width):
 pts=[top(*p) for p in path]
 ln(pts,color,width)
 for x,y in pts:disk(x,y,width/2,color)
underlay=im.copy()
for b in roads:
 if b['kind'] in {'rail','footway','steps','path'}:continue
 lines(b['line'],white,185 if b['kind']=='trunk' else 55 if b['kind'] in ['tertiary','secondary'] else 42)
for a in ['avenue_west_side','avenue_east_side']:lines(routes[a]['line'],white,118)
for b in roads:
 if b['kind'] not in {'footway','path'}:continue
 lines(b['line'],'#e7ede3',12)
for a in ['avenue_west_side','avenue_east_side']:lines(routes[a]['line'],'#acbcb5',4)
rail=routes['rail_north_track']['line']
lines(rail,'#64868b',93);lines(rail,'#75989a',75)
for x in range(-100,180,5):
 t=top(x,26.5-.103*x)
 ln([(t[0]-4,t[1]+23),(t[0]+4,t[1]-51)],'#456a70',10)
for a in ['rail_north_track','rail_south_track']:lines(routes[a]['line'],'#dae6df',8)
poly([top(114,47),top(158,53),top(158,-28),top(126,-24)],'#6d8d98')
for i,y in enumerate([44,32,20,8,-4,-16]):
 tl=top(126-.103*y,y);ln([tl,(2107,tl[1]-19)],'#8fa8ad',9)
crop=co((78,322,2040,1420));underlay.paste(im.crop(crop),(78*S,322*S));im=underlay;d=ImageDraw.Draw(im)
# The first leg runs down the station walkway to the first turn.
walk=routes['walk']['line'];route=[[120.5,9.4],*walk[2:]]
lines(route,white,46);lines(route,red,27)
def arrow(x,y,a):
 t=top(x,y)
 poly([(t[0]+u*math.cos(a)-v*math.sin(a),t[1]+u*math.sin(a)+v*math.cos(a)) for u,v in [(36,0),(-21,-26),(-10,0),(-21,26)]],red)
for x,y,a in [(70,-6.91,math.pi),(19.5,7,-math.pi/2),(-39,19.5,math.pi),(-61,48,-math.pi/2-.1)]:arrow(x,y,a)
# Map key labels and route stops
def tag(label,x,y,c=ink):
 rect((x-14,y-47,x+len(label)*69+16,y+48),white,8)
 tx(label,x,y-4,69,c)
badge(*top(120.5,9.4),1);tag('現在地',1583,857,red)
badge(*top(19.2,-5.74),2);tag('中央通り',1000,1272)
badge(*top(-.27,24.39),3);tag('高架下',561,696)
badge(*top(-57.49,81.2),4);tag('裏路地',436,466)
tx('駅',1933,819,92,white,'mm')
ln([(1678,891),(1738,993)],red,9)
# Compass and scale, north up.
disk(178,450,77,white);poly([(178,386),(144,470),(178,454),(212,470)],green)
tx('北',178,487,48,ink,'mm')
rect((102,1253,593,1397),white,8)
for x in [145,345,545]:ln([(x,1339),(x,1365)],blue,6)
ln([(145,1356),(545,1356)],blue,9)
tx('0',145,1297,48,blue,'mm');tx('25',345,1297,48,blue,'mm');tx('50 m',522,1297,48,blue,'mm')
rect((78,322,2040,1420),None,0,ink,4)
# Itinerary and on-foot reading cues.
tx('散策の道順',2136,370,88,ink)
ln([(2139,462),(2955,462)],green,5)
for i,(title,sub) in enumerate([('電気街口','南へ出て、右に曲がる'),('中央通り','歩道を高架に向かって北へ'),('高架下','横断歩道を渡り、西へ'),('裏路地','細い通りを右に曲がる')]):
 y=577+198*i;badge(2191,y,i+1,50)
 tx(title,2293,y-26,78,ink);tx(sub,2293,y+64,51,muted,maxw=679)
ln([(2141,1328),(2298,1328)],red,20);poly([(2256,1302),(2306,1328),(2256,1354)],red)
tx('散策路',2339,1323,56,ink)
tx('約300 m',2948,1323,59,green,'rm')
# Attribution is intentionally full sized, with no names borrowed from POI tags.
rect((35,1462,X-35,Y-34),blue)
tx('地理資料',79,1518,62,mint)
tx('2026.12.16 取得',400,1517,60,white)
tx('駅・店内・看板は創作です。図は作品内の散策用です。',2972,1519,52,water,'rm',1894)
ln([(77,1581),(2988,1581)],'#6b8a91',3)
ln([(1413,1611),(1413,1966)],'#6b8a91',3)
tx('道路・線路を抽出し、経路図に加工',79,1643,57,mint,maxw=1270)
tx('© OpenStreetMap contributors',77,1729,70,white,maxw=1285)
tx('https://www.openstreetmap.org/copyright',77,1815,60,white,maxw=1290)
tx('ODbL 1.0',78,1910,61,orange)
tx('建築物の形状と高さを抽出し、街並みに加工',1485,1643,57,mint,maxw=1496)
tx('3D都市モデル（Project PLATEAU）千代田区（2025年度）',1483,1729,62,white,maxw=1506)
tx('東京都・国土交通省都市局',1484,1815,62,white)
tx('CC BY 4.0',1485,1910,61,orange)
tx('creativecommons.org/licenses/by/4.0/',1822,1910,53,white,maxw=1156)
im=im.resize((X,Y),Image.Resampling.LANCZOS)
TEX.parent.mkdir(exist_ok=True,parents=True)
im.save(TEX,compress_level=8)
record={'file':TEX.name,'image_px':[X,Y],'board_m':[2.04,1.36],'centre_world_m':[120.5,9.4,1.50],'map_north_up':True,'map_source':['geo/osm/roads.json','geo/osm/routes.json'],'map_layers':'Original graphic, street inset uses OSM only. Building dataset is credited for the surrounding 3D scene.','source_time':'2026-12-16 JST','strings':proof,'sha256':hashlib.sha256(TEX.read_bytes()).hexdigest(),'minimum_em_size_mm':min(i['size_px'] for i in proof)*2040/X}
(DOC/'PRINT-guide.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
print('guide',record['sha256'],'minimum text em (mm)',record['minimum_em_size_mm'])
