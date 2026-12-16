from blocks import *
import rolling,finish,underdeck,concourse,terminal,north_street,junk_detail,waymark
from shapely.geometry import Point
from random import Random
routes=json.loads((ROOT/'geo/osm/routes.json').read_text())
r=Random(82416)
D.update(route=routes['walk']['line'],spawns=[[126,11.4,.19,267],[125,10.3,.19,267],[124,12,.19,267],[123,10.6,.19,267]],snowBounds=[-95,-51,160.5,300],walk_bounds=[-95,-51,160.5,300],walk_ring=[[-95,-51],[160.5,-51],[160.5,108],[52,108],[52,300],[-95,300]],bridge=routes['rail_north_track']['line'],credits=['秋葉原駅西側　2026.12.16 取得　地図・建物を抽出し加工','© OpenStreetMap contributors　ODbL 1.0','https://www.openstreetmap.org/copyright','3D都市モデル（Project PLATEAU）千代田区（2025年度）／東京都・国土交通省　CC BY 4.0','建築物モデルを加工　駅・店内・看板は創作'])
def view(name,x,y,z,X,Y,Z):D['views'].append(dict(name=name,eye=[x,y,z],target=[X,Y,Z]))
view('駅前',112,-7.8,1.7,72,-13,5)
view('中央通り',12,-16,1.6,4,22,9)
view('高架下',-3,24,1.6,-10,45,5.7)
view('裏路地',-63,35,1.6,-59,62,6)
view('部品売場',98.1,-6.6,1.6,98.1,-.7,1.8)
view('街区案内',120.5,10.98,1.60,120.5,9.4,1.5)
view("電気街口",113,-14.5,1.6,122,-5.7,4.31)
view("自販機",105.75,-7.6,1.69,108,-4.97,1.19)
view("交差点",15,32,1.6,-6,20,5.1)
def guide():
 # street map faces north, just outside the west gate, behind the spawn.
 f=G('Guide',120.5,9.4,0,pi)
 f.box(0,0,1.5,2.14,.15,1.42,STEEL,collide=True)
 f.panel(0,-.085,1.50,2.04,1.36,'ffffff',1.05,'board')
 for s in (-1,1):f.box(s*.91,0,.38,.085,.085,.76,BLACK,collide=True)
 f.box(0,-.06,2.27,2.23,.34,.095,BLACK);f.box(0,-.14,2.216,2.05,.09,.025,ICE,2.2)
 f.light(0,-.8,2.17,'b7ebff',.5,3)
def street():
 g=G('Pavement')
 g.pad(0,0,-.003,640,630,'484f60',0,'asphalt',(0,0,80,78.75))
 for p,q in zip(D['walk_ring'],D['walk_ring'][1:]+D['walk_ring'][:1]):
  g.collide((p[0]+q[0])/2,(p[1]+q[1])/2,2.5,abs(p[0]-q[0])+.20,abs(p[1]-q[1])+.20,5)
 # Interpolate the reference centreline for lane stripes.
 west=LineString(routes['avenue_west_side']['line'])
 east=LineString(routes['avenue_east_side']['line'])
 def middle(y):
  cut=LineString([(-50,y),(90,y)])
  return (west.intersection(cut).x+east.intersection(cut).x)*.5
 for y in range(-72,96,3):
  x=middle(y);u=middle(y+3);s=g.at((x+u)/2,y+1.5,0,-atan2(u-x,3))
  for side in [-1,1]:
   s.pad(side*10.4,0,.008,.15,3.04,'c8cfce')
   if y not in [-18,-15,-12,21,24,36,39,87,90]:
    if y%2:
     for t in (3.6,7.1):s.pad(t*side,0,.008,.13,2.61,'c0c7c8')
    s.pad(.117*side,0,.008,.095,3.035,'d9a452')
   if y not in [-18,-15,-12,-9,15,18,21,24,27,30,33,36,39,42,87,90,93,96]:
    h=s.at(side*13.4,0)
    h.box(0,0,.044,4.9,3.025,.10,'656c7e',collide=True)
    h.box(-side*2.39,0,.071,.2,3.04,.081,'87909c')
    for j in range(5):
     h.pad(0,(j-2)*.6,.101,.29,.59,'ba9238')
     for q in [-1,0,1]:h.pad(q*.083,(j-2)*.6,.104,.045,.575,'e6b746')
    if y%3==0 and r.random()<.65:
     for j in range(11):h.pad(-side*2.16,(j-5)*.129,.114,r.uniform(.38,.56),.14,'c4d7eb',0,'snowbank')
 for y in [24.31,-12.9,39,90]:
  s=g.at(middle(y),y,0,-.099)
  for j in range(24):s.pad((j-11.5)*.91,0,.013,.49,4.18,'d2d4cf')
  for j in (-1,1):s.pad(j*5.53,3.43*j,.014,9.83,.39,'d6d3d0')
 # Station boulevard and tactile/storm drains.
 s=g.at(65,-13,0,-.015)
 for x in range(-42,62,4):
  s.pad(x,0,.012,2.61,.091,'daa64d')
  for side in [-1,1]:
   s.pad(x,side*3.35,.01,4.03,.143,'cacacd')
   s.box(x,side*5.4,.045,4,3.5,.105,'737887',collide=True)
   s.box(x,side*3.64,.079,4,.21,.073,'a6a8ab')
   s.pad(x,side*5.15,.102,3.99,.283,'e9b247')
   for k in [-1,0,1]:s.pad(x,side*5.15+.079*k,.109,3.94,.04,'ffcc5a')
   for j in range(5):s.pad(x-1.61+j*.8,side*5.4,.101,.015,3.44,'313848')
   for j in range(4):s.pad(x,side*(4.12+j*.8),.101,4,.019,'3f4751')
   if x%8==2:
    s.pad(x,side*3.56,.014,.77,.19,'1a1d27')
    for j in range(13):s.pad(x-.36+.06*j,side*3.56,.018,.016,.19,'545962')
   if side==1 and x<49:
    for j in range(8):s.pad(x+(j-3.5)*.48,side*3.9,.115,.48,r.uniform(.19,.51),ICE,0,'snowbank')
 for x in [26,59,110]:
  for j in range(8):s.pad(x-65,(j-3.5)*.85,.018,3.33,.42,'ced2d2')
 for a,b in [((-67,-23),(-57.49,81.2)),((-64,21),(-10,15)),((-66,47),(-5,40))]:
  L=dist(a,b);f=frame(a,b,'SideStreet')
  for side in (-1,1):
   f.pad(0,side*2.82,.009,L,.114,'b9bbc0')
   for k in range(int(L/3)):
    t=-L/2+1.5+3*k
    f.pad(t,side*3.16,.011,2.98,.37,'646674')
    if k%4==1:
     f.pad(t,side*3.16,.013,.74,.32,'202634')
     for j in range(10):f.pad(t+.069*(j-4.5),side*3.16,.016,.023,.32,'727984')
def station():
 g=G('WestExit',122,12,0,pi/2)
 # Concourse, wayfinding cut-through and high-level passage over the station.
 for low,high in [(-20,-2.48),(1.28,20)]:
  g.box((low+high)*.5,-8,3.22,high-low,.54,6.44,'363d4c',collide=True)
 g.box(-.6,-8,5.28,3.76,.54,2.32,'35475e')
 for j in range(-4,5):
  if j==0:continue
  x,w=(-4.36,3.68) if j==-1 else (j*4.1,3.95)
  g.box(x,-7.65,2.35,w,.28,4.6,'283547')
  g.at(x,-7.47,0,pi).sign(0,0,2.05,w-.46,2.82,'W',j%8,.94)
 g.box(2.2,0,5.72,40,17,.62,'798188')
 for j in range(-4,5):
  g.box(j*4.15,.1,5.21,.145,13.5,.25,'364052')
  g.box(j*4.15+.59,.1,5.19,.09,12.8,.13,'fff1cc',2.8)
  if abs(j)>1:g.box(j*4.15,6.32,2.63,.76,.76,5.27,'a1abb5',collide=True)
  if j%2==0:g.light(j*4.15,.7,4.39,'ffe3ba',1.5,7)
 for side in [-1,1]:
  s=g.at(2.3+side*20.14,.78,0,side*pi/2)
  s.box(0,0,5.23,15.8,1.11,2.31,'233043')
  s.sign(0,-.57,5.22,9.76,1.79,'L',0,1.35)
  s.box(0,-.65,4.05,12,.1,.07,'a7daf4',2.4)
  s.box(0,.28,6.53,16,1.84,.24,'d6dfef',0,'snowbank')
 f=g.at(0,4.52,0,pi);f.box(0,0,3.99,8.35,.21,1.57,BLACK);f.sign(0,-.12,3.99,8.1,1.45,'L',0,1.27)
 D["roofs"].append([[113.5,-5.8],[130.5,-5.8],[130.5,34.2],[113.5,34.2]])
 f.at(0,0,0,pi).sign(0,-.12,3.99,8.1,1.45,'L',0,1.07)
 for x in (-3.45,3.45):f.box(x,0,5.04,.076,.076,.54,'424e59')
 concourse.fit(g)
 guide()
def bridge():
 a=-atan(.103);g=G('Viaduct',4,24.02,0,a)
 for t in range(-19,20):
  f=g.at(t*15,0,0,name='Beam%+d'%(t//3))
  f.box(0,0,6.44,15,10.68,.59,'727580')
  f.box(0,0,6.89,15,10.79,.19,ICE,0,'snowbank')
  for side in (-1,1):
   if not (side==-1 and 7<=t<=10):
    f.box(0,side*5.18,6.48,15,.23,2.19,'506577')
    for z in [5.35,5.57,7.51,7.65]:f.box(0,side*5.18,z,15,.51,.108,'374758')
    for j in range(10):
     x=j*1.5-6.75
     f.box(x,side*5.35,6.45,.084,.15,1.98,'748491')
     f.box(x,side*5.04,8.18,.07,.071,1.06,'778699')
    for z in [8.09,8.66]:f.box(0,side*5.04,z,15,.065,.06,'87929f')
   for h in [1.54,2.56]:f.box(0,h*side,7.08,15,.083,.165,'373638')
   for j in range(5):f.box(3*j-6,side*2.4,5.39,.21,4.92,.35,STEEL)
   f.box(0,side*2,5.69,15,.33,.91,'354252')
   f.box(0,side*1.58,5.2,3.86,.16,.078,'fff2ce',2.82)
  f.box(0,0,5.75,15,.56,.91,'354858')
  if t not in (-1,0,1,7,8,9,10):
   for side in (-1,1):
    f.box(0,side*3.69,2.71,1.26,1.23,5.46,'68737b',collide=True)
    f.box(0,side*3.69,.38,1.55,1.43,.71,'596372')
    f.box(0,side*3.69,4.92,2.53,1.74,.9,'576678')
    for j in range(6):f.box(0,side*3.69,.87+j*.22,1.28,1.26,.19,'ebaf26' if j%2 else BLACK)
  f.light(0,0,4.79,'ffce8a',1.44,8)
  if t%2==0:
   for dy in ([4.25] if 7<=t<=10 else [-4.25,4.25]):f.box(0,dy,10.01,.16,.18,6.08,STEEL)
   f.box(0,0,13.14,.16,8.97,.15,STEEL)
  for dy in [-2,2]:f.box(0,dy,12.17,15,.033,.035,BLACK)
 # Extend the viaduct beyond both train extremities. The two rail heads meet
 # the tyre plane at 7.19 m. Each joint strip is paired with the PCM event.
 track=g.at(0,0,0,name='RunningRail')
 for u in (-1.54,-2.56):
  track.box(0,u,7.17625,585,.092,.0275,'a3b1b6')
  length=504*hypot(1,.103)
  for i in range(20):
   j=(i+.34)*length/20+.76*sin(1.81*i)
   for repeat in (-1,0,1):
    q=j+repeat*length-250*hypot(1,.103)
    if abs(q)<292.4:
     track.pad(q,u,7.1906,.027,.094,'1d2d34')
     for side in (-1,1):track.box(q,u+side*.058,7.096,.48,.028,.089,'49535a')
 underdeck.bridge_markets(g)
 rolling.build(g.at(-250*sqrt(1+.103**2),-2.06,7.19,name='Train',override='train'))
def props():
 if furniture is None:return
 for j,(x,y,a) in enumerate([(108,-4.97,-.02),(78,-4.42,-.02),(53,-4.12,-.03),(23.0,2.84,-pi/2),(20.55,-26,-pi/2),(-58,51, -pi/2),(-63.47,65,pi/2),(-39.934,17.496,pi-.11),(-47,41.41,-.1)]):
  f=G('Drinks%02d'%j,x,y,.11,a);furniture.vending(f,j%4);f.collide(0,0,.94,1.11,.81,1.89);f.light(0,-.87,1.08,'ffad58',1.74,3.5);f.halo(0,-.49,1.02,2,2.9,'ffc984',.34)
  D['vending'].append(f.pt(0,-.49,1))
 for side in [-1,1]:
  for j,y in enumerate([-24,-3,17,31,57,78,99]):
   x=4.5+.085*y+side*11.75
   f=G('StreetLights',x,y,0,0 if side<0 else pi);f.rod((0,0,0),(0,0,8.6),.114,'323f53');f.collide(0,0,2.6,.29,.29,5.2)
   f.box(1.09,0,8.57,2.37,.135,.135,'43576c');f.box(2.2,0,8.52,1.25,.56,.19,STEEL);f.box(2.22,0,8.401,1.15,.5,.067,'e5faff',4);f.halo(2.28,-.34,8.39,3.2,1.42,'b6e4ff',.6)
   f.light(2,0,7.82,'bfdfff',2.1,10)
  for y in (19.61,28.07,-9,-17):
   f=G('Crossing',4.45+.085*y+side*11.38,y,0,-side*pi/2);furniture.traffic(f);f.collide(0,0,1.92,.2,.2,3.84)
 for i in range(6):
  f=G('CableRun',-70.12+i*1.99,-14+i*21,0,-.09)
  furniture.pole(f);f.collide(0,0,2,.36,.36,4)
  if i<5:
   for x in [-.95,0,.95,-.59,.59]:
    z=9.65 if abs(x)!=.59 else 8.1
    def sag(t):return (x,t*21-.25,z-.5*sin(t*pi))
    for k in range(8):f.rod(sag(k/8),sag((k+1)/8),.013,'1c2031',sides=4)
 for j,(x,y,a) in enumerate([(69,-4.3,-.05),(57,-4.18,.16),(-58.2,45,1.5),(-58.4,47,1.7),(-65.3,50,1.51),(-65,49,1.52),(87,-20,0)]):
  f=G('Cycles',x,y,.12,a);furniture.bike(f);f.collide(0,0,.49,1.71,.41,.99)
if __name__=='__main__':
 street();station();bridge();props();buildings();finish.finish();underdeck.winter_strip();terminal.build();north_street.build();junk_detail.build();waymark.build()
 import mobility
 mobility.populate(D)
 import marquees
 marquees.build();save()

