"""Check registered copy, avoid accidental sign or guide image replacement,
and verify geometry placements in the independently exported city streams.
The hash pins the artwork reviewed in this release. Re-review modified art.
"""
from pathlib import Path
from collections import Counter
import hashlib, json, numpy as np, re
from PIL import Image
R=Path(__file__).resolve().parents[1]
DOC=R/'docs'
tex=R/'Unity/Assets/City/Textures'
panels=json.loads((DOC/'PRINT-tiles.json').read_text())
board=json.loads((DOC/'PRINT-guide.json').read_text())
scene=json.loads((R/'art/city.json').read_text())
data=np.memmap(R/'art/city.bin',dtype='<f4',mode='r').reshape(-1,12)
pins={'Print': '9d8d2d43495aa8dbb510ed98f3f4cfa495a1aa19793e91bbac545ff565e78cfd',
      'Guide': '0e39990e75cf5a34f5ab007aa4aa4c9ef1a88b46b34271c61f581fc2c61a46b9'}
for key,record,size in [('Print',panels,(4096,4096)),('Guide',board,(3072,2048))]:
 p=tex/(key+'.png');im=Image.open(p)
 assert im.mode=='RGB' and im.size==size
 im.verify()
 assert hashlib.sha256(p.read_bytes()).hexdigest()==record['sha256']==pins[key],key
# Short literal lists are intentionally maintained independently of the generator.
# One-character tokens are used for upright columns.
approved="冬の電気街 電子部品 抵抗・端子 音響機器 試聴室 真空管・無線 中古品 真空管 工具・計測器 精密工具 測定器 珈琲・軽食 二階席 珈琲店 中古カメラ 買取受付 中古写真機 基板製作 少量対応 基板加工 模型・工作 塗装用品 模型工作 映像機器 展示中 修理受付 見積相談 照明・電球 交換部品 照明器具 麺類・定食 食券制 定食 自作部品 組立相談 組立部品 古本・雑誌 専門書 古書 配線材料 量り売り 遊技場 三階 試聴できます 高音質・密閉型 超広角 交換レンズ 低音再生 二層構造 整備・調整 設計・試作 両面実装 入力機器 配列・打鍵感 修理・調整 点検承ります 受信機 組立用部品 円 抵抗 接点 端子 金具 部品 お茶 紅茶 水 炭酸 果汁 白湯 珈琲 温かいお茶 飲み物 あたたかい 冷・温 お茶と水 販売中 返却 取出口 出入口 電気街口 大通り 中央通り 歩道 高架下 道順 路地案内 のりば 秋葉原 構内売店".split()
valid=set(approved)|set(''.join(approved));tokens=set()
tiles={}
for key,info in panels['tiles'].items():
 x,y,w,h=[info[k] for k in ['x','y','w','h']]
 tiles[x+8,y+8,w-16,h-16]=key
 for s in info['strings']:
  assert s in valid or re.fullmatch(r'[0-9]{2,4}',s), (key,s)
  tokens.add(s)
assert len(tiles)==73
txt=[s['text'] for s in board['strings']]
credits=['© OpenStreetMap contributors','https://www.openstreetmap.org/copyright','ODbL 1.0',
         '3D都市モデル（Project PLATEAU）千代田区（2025年度）','東京都・国土交通省都市局',
         'CC BY 4.0','creativecommons.org/licenses/by/4.0/','2026.12.16 取得']
assert set(credits)<=set(txt)
city_credits=' '.join(scene['credits'])
for label in [credits[0],credits[1],credits[2],credits[3],credits[5],'2026.12.16']:assert label in city_credits,label
for i,a in enumerate(board['strings']):
 for b in board['strings'][i+1:]:
  x,y,X,Y=a['box_px'];u,v,U,V=b['box_px']
  assert min(X,U)<=max(x,u) or min(Y,V)<=max(y,v), (a,b)
def lum(c):
 lin=np.array(bytes2rgb(c))/255
 return ((np.where(lin<.04045,lin/12.92,((lin+.055)/1.055)**2.4))*np.array([.2126,.7152,.0722])).sum()
def bytes2rgb(c):return list(bytes.fromhex(c.strip('#')))
dark=lum('10293b')
contrast=min((lum(a['ink'])+.05)/(dark+.05) for a in board['strings'] if a['box_px'][1]>=1462)
assert contrast>=7
# Chiller doors crop six rows out of the existing four drinks drawings.
# Accept only the twelve predefined rectangles nested inside those tiles.
crops={(320*i+33,3584+37+j*74,254,64):'D'+str(i) for i in range(4) for j in range(3)}
assert all(k in tiles.values() for k in crops.values())
arrows={(401,285,70,70):'R0',(522,285,70,70):'R1'}
shelf={(4*512+17+int(i*486/9),2560+7+int(496*(j+1)/5)-14,34,12):'S4' for i in range(9) for j in range(5)}
shelf[(43,3930,106,25)]='D0'
for location,owner in {**arrows,**shelf,**crops}.items():
 x,y,w,h=location
 rec=panels['tiles'][owner]
 assert rec['x']<=x and x+w<=rec['x']+rec['w'] and rec['y']<=y and y+h<=rec['y']+rec['h']
usage=Counter();meshboard=0;shelf_tri=0;chiller_tri=0;arrow_tri=0
for m in scene['meshes']:
 material=m['material'];s=m['offset']//48
 arr=data[s:s+m['count']]
 if material=='board':
  meshboard+=1
  assert len(arr)==6
  np.testing.assert_allclose(arr[:,:3].mean(0),[120.5,9.485,1.5],atol=1e-4)
  np.testing.assert_allclose(arr[:,0],121.52-arr[:,6]*2.04,atol=1e-4)
  np.testing.assert_allclose(arr[:,2],.82+arr[:,7]*1.36,atol=1e-4)
 if material not in ['print','board']:continue
 tri=arr.reshape(-1,3,12);edge1,edge2=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
 n=np.cross(edge1[:,:3],edge2[:,:3]);det=edge1[:,6]*edge2[:,7]-edge1[:,7]*edge2[:,6]
 assert (np.sum(n*tri[:,0,3:6],axis=1)>0).all(),m
 assert (det>0).all(),m
 if material!='print':continue
 for uvs in tri[:,:,6:8]:
  uv=np.rint(uvs*4096).astype(int);a,b=uv.min(0);A,B=uv.max(0)
  region=(a,4096-B,A-a,B-b)
  if region in shelf:
   usage[shelf[region]]+=1;shelf_tri+=1
  elif region in arrows:
   usage[arrows[region]]+=1;arrow_tri+=1
  elif region in crops:
   usage[crops[region]]+=1;chiller_tri+=1
  else:usage[tiles[region]]+=1
for j,art in enumerate(['winter','cafe','parts','music','photo']):
 key='A'+str(j)
 assert usage[key]>=2 and usage[key]%2==0
 assert panels['tiles'][key]['svg_sha256']==hashlib.sha256((R/'tools/posters'/(art+'.svg')).read_bytes()).hexdigest()
assert usage['A5']>=2
assert meshboard==1 and chiller_tri==168 and arrow_tri==4 and shelf_tri==322 and all(usage['R'+str(i)]>0 for i in range(4))
report=dict(source='art/city.bin and art/city.json',reviewed_png_sha256=pins,merchandise_tokens_checked=len(tokens),
            guide_labels_checked=len(txt),guide_type_bounds_no_overlap=True,guide_credit_minimum_contrast_srgb=round(contrast,1),
            guide_face_correct_north_orientation=True,guide_minimum_type_em_mm=board['minimum_em_size_mm'],
            placement_triangles_checked=sum(usage.values())+2,atlas_triangles_by_tile=dict(sorted(usage.items())),
            station_shelf_triangles=shelf_tri,rotated_arrow_triangles=arrow_tri,chiller_crop_triangles=chiller_tri,atlas_tiles_in_scene=len(usage),original_panels=73,reference_only_tiles=sorted(set(tiles.values())-usage.keys()),
            mirrored_uv_triangles=0,guide_credits_in_scene=True,render_test='Numerical UV/contrast test, not a Unity or headset reading test.')
(DOC/'PRINT-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='atlas_triangles_by_tile'},ensure_ascii=False,indent=2))
