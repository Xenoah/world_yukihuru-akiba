"""Extra human-scale municipal details for the core only. No third-party imagery."""
from mesh import *
import winter,motors,furniture
from random import Random
from shapely.geometry import Polygon
import shapely
R=Random(581376)
INK='1a2334';IRON='536070';SALT='becce3';COPPER='967e6a'
def drift(f,length,radius=.42,h=.31,seed=4):
 r=Random(seed);n=max(8,round(length/.32));last=None
 for j in range(n+1):
  t=j/n;root=sin(pi*t)**.32
  x=length*(t-.5);y=radius*r.uniform(-.13,.13)
  q=[(x,y+radius*dy*root*r.uniform(.87,1.13),max(.003,h*dz*root*r.uniform(.77,1.23))) for dy,dz in [(-1,0),(-.7,.43),(-.21,.92),(.12,1),(.59,.68),(1,0)]]
  if not last is None:
   for i in range(len(q)-1):
    c=r.choice(['cbd8ed','cfdbed','d1dbe8','c8d9ed','d3ddeb']) if i not in (0,4) else r.choice(['9eaabe','a2afc3','a5b0c4'])
    if j>1:f.face([last[i],q[i],last[i+1]],c,0,'snowbank')
    if j<n:f.face([last[i+1],q[i],q[i+1]],c,0,'snowbank')
  last=q
def street_snow():
 g=G('Banks')
 b=g.at(65,-13,.1,-.015)
 for j,x in enumerate(range(-40,60,6)):
  for t in [-1,1]:
   if min(abs(x+65-k) for k in [26,59,90,110])<3.4:continue
   drift(b.at(x,t*3.77,0),R.uniform(3.1,5.57),R.uniform(.26,.55),R.uniform(.14,.33),j+t)
 for j,y in enumerate(range(-46,103,6)):
  if min(abs(y-k) for k in [-12,24,39,90])<6:continue
  for side in [-1,1]:
   drift(g.at(4.32+.083*y+side*11.48,y,.097,1.49),R.uniform(3.1,5.6),.44,R.uniform(.18,.42),j*18+side)
 for j,y in enumerate(range(-22,100,5)):
  if min(abs(y-k) for k in [4,8,21,46,51,67,95])<4:continue
  for side in [-1,1]:
   length,height=R.uniform(2.7,4.8),R.uniform(.18,.37)
   if side<0 and abs(y-65)<4:continue
   drift(g.at(-65.91+.096*y+side*3.34,y,0,1.472),length,.45,height,j+side)
def guard(f,l):
 for i in range(3):
  x=(i-1)*l/2;f.box(x,0,.46,.095,.095,.93,IRON)
  f.box(x,0,.83,.105,.105,.11,'c89032',.42)
  f.box(x,0,.985,.138,.138,.10,SALT,0,'snowbank')
 for z in [.29,.75]:
  f.rod((-l/2,0,z),(l/2,0,z),.041,'a7adb5',sides=6)
 f.collide(0,0,.49,l+.11,.11,.92)
def cabinets(f,num):
 f.box(0,0,.604,1.11,.56,1.21,'53616a',collide=True)
 f.box(0,0,1.235,1.19,.65,.089,SALT,0,'snowbank')
 for j in range(2):
  x=(j-.5)*.538;f.box(x,-.294,.648,.519,.034,1.079,'75828a')
  f.box(x+.173,-.32,.68,.037,.04,.14,INK)
  for k in range(5):f.box(x,-.32,.203+.035*k,.33,.029,.015,'404857')
  f.box(x-.05,-.33,.921,.19,.011,.105,'b79743')
def street_fittings():
 g=G('Fittings')
 for side in [-1,1]:
  for y in [-36,2,11,48,69,81]:
   guard(g.at(4.41+.084*y+side*11.68,y,.115,1.491),4.24)
 h=g.at(65,-13,.115,-.015)
 for x in [-30,-18,7,20,33,51]:
  for side in [-1,1]:guard(h.at(x,side*3.9,0),3.65)
 for j,(x,y,a) in enumerate([(30,-8.53,pi),(91,-8.66,pi),(20.7,-32,-pi/2),(-10,4,pi*.5),(-58.7,60.3,-pi/2),(-66.7,39,pi/2)]):
  cabinets(g.at(x,y,.12,a),j)
 # Narrow edge posts and electro-mechanical shoulder of the station.
 for x in [104.15,107.1,113.5,116.24,119.54,122.65]:
  s=g.at(x,-9.815,0)
  s.rod((0,0,0),(0,0,.766),.079,'848b99',sides=9)
  s.box(0,0,.68,.16,.16,.07,'ffb63a',.75)
  s.box(0,0,.756,.16,.16,.025,'a7b4bf')
  s.collide(0,0,.38,.17,.17,.76)
 # Directional signs in the street using three location labels.
 for i,x,y,a in [(1,35,-9.52,pi/2),(2,16.76,11.6,0),(3,-58.21,39.39,0)]:
  s=g.at(x,y,0,a)
  s.rod((0,0,0),(0,0,3.78),.081,'455570',sides=8)
  s.collide(0,0,1.8,.18,.18,3.6)
  s.box(-1.19,0,3.24,2.69,.135,.62,INK);s.sign(-1.19,-.077,3.24,2.61,.56,'L',i,.64)
  s.box(-1.19,0,3.58,2.78,.17,.066,SALT,0,'snowbank')
 # Overhead cables, independent utility banks, junctions.
 for part in range(4):
  s=g.at(-67.7+part*1.98,-5+part*21.4,0,-.104)
  for j in range(4):
   z=6.53+j*.185
   def w(t):return (t*12-1.89,.14*cos(t*4+j*.3),z-(.85+j*.069)*sin(t*pi))
   for k in range(9):s.rod(w(k/9),w((k+1)/9),.017,'131927',sides=4)
 # Grounded parked vehicles, no player interaction or collisions in moving scenery.
 for i,(x,y,a,kind) in enumerate([(78,-15.06,1.552,0),(46,-15.5,1.552,2),(55,-10.87,-1.62,1),(12.31,-35,-.092,0),(-3.83,3.8,3.07,2),(-.6,55.3,3.07,0),(21.44,77,-.095,1),(-64.4,76.35,3.05,2),(4.82,120,3.08,0),(16,134,-.1,0),(8,112,3.02,2)]):
  s=G('Fleet_%02d'%i,x,y,.013,a);motors.vehicle(s,kind)
  s.collide(0,0,.94,1.81,[4.39,4.78,4.23][kind],1.85)
  s.pad(0,0,.006,1.85,4.4,'111821')
  if i%2==0:s.light(0,-2.4,.62,'fff2c5',.43,3.5)
 for j,(x,y,z,a) in enumerate([(84,-5.11,.105,-1.71),(106,-5.25,.10,1.56),(94,-19,0,2.11),(63,-5.37,.102,-2.2),(33,-5.22,.1,3.0),(38,-17.39,.107,1.55),(-67,50.47,.01,-1.28),(-56.88,55,.005,1.15),(-58.17,66,.005,.6),(-58,66.73,.01,2.89),(-9.09,7.4,.096,-1.6),(-6.73,56.1,.11,-2.6),(20.4,50.5,.109,1.8),(116.28,22.4,0,.2),(114.4,-2.82,0,1.7),(124.9,-2.52,0,-1.98)]):
  s=G('People_%02d'%j,x,y,z,a);winter.walker(s,j+28);s.collide(0,0,.86,.52,.47,1.7)
def shadowline():
 # Far skyline from actual filtered survey, never fills the real road with a flat wall.
 raw=json.loads((ROOT/'geo/plateau/buildings.json').read_text())
 for b in raw:
  if b['id'] in D.get('north_promoted',()):continue
  p=Polygon(b['ring'])
  if p.intersects(shapely.box(-159,-110,219,188)):continue
  g=G('FarBuildings%+d%+d'%(p.centroid.x//145,p.centroid.y//145))
  h=b['height'];a=b['ring']
  for v,w in zip(a,a[1:]+a[:1]):
   if dist(v,w)<.8:continue
   g.face([(*v,0),(*w,0),(*w,h),(*v,h)],R.choice(['36465d','344561','263656','5b6678']))
   if dist(w,v)>6 and (v[0]-w[0])*(v[1]-30)+(w[1]-v[1])*v[0]<0:
    f=g.at((v[0]+w[0])/2,(v[1]+w[1])/2,0,atan2(w[1]-v[1],w[0]-v[0]))
    for z in range(5,min(55,int(h)),4):
     if R.random()<.63:f.panel(0,-.08,z,dist(v,w)*.94,1.41,R.choice(['ffe1ca','a9b7d3','72a7ee','737db1']),R.uniform(.174,.71))
 # Lenticular rooftop over-runs extracted from LOD2 of the modeled foreground buildings.
 outlines=json.loads((ROOT/'geo/plateau/lod2.json').read_text())
 towers=0
 for b in raw:
  x,y=b['ring'][0]
  if b['id'] in (27,71,228,233) or not (-118<x<143 and -61<y<148):continue
  g=G('Rooftops%+d%+d'%(x//65,y//65))
  roof=outlines[str(b['id'])]['roof']
  for q in roof:
   m=min(z for xx,yy,z in q)
   if m<=b['height']+.24:continue
   p=Polygon([v[:2] for v in q]).buffer(0)
   if p.geom_type!='Polygon' or p.area<1.5:continue
   towers+=1
   for tri in shapely.constrained_delaunay_triangles(p).geoms:
    g.face([(*v,m) for v in list(tri.exterior.coords)[:3][::-1]],'c7d3e5',0,'snowbank')
   for a,c in zip(q,q[1:]+q[:1]):
    if dist(a[:2],c[:2])>.15:g.face([(*a[:2],b['height']),(*c[:2],b['height']),(*c[:2],m),(*a[:2],m)],'647385')
 print('LOD2 upper plates',towers)
def finish():
 street_snow();street_fittings();shadowline()

