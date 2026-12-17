from mesh import *
from random import Random
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import triangulate,unary_union
from shapely.geometry.polygon import orient
import shapely,underdeck,workshop,retail,north_facades
try:import furniture
except ImportError:furniture=None
HULL=['757982','978f84','625764','66929f','7c828b','646b7a','74777b','9b8277','96a5a1','424961','838280']
STEEL='394154';BLACK='182230';ICE='e2edf9';AMB='ffd194'
NEON=['62e8ff','ff4f36','ff9945','ff406c','8efed7','ffe079','78a5ff','f783cc']
def shell(g,poly,z,col):
 for t in shapely.constrained_delaunay_triangles(poly).geoms:
  pts=[(*p,z) for p in list(t.exterior.coords)[:3]]
  g.face(pts[::-1] if not t.exterior.is_ccw else pts,col,0,'snowbank')
def tile(g,x,y,z,w,h,c,e=0):g.panel(x,y,z,w,h,c,e)
def canopy(g,w,c,depth=1.08):
 g.box(0,-depth*.5,3.35,w,depth,.21,STEEL)
 g.box(0,-depth*.5,3.51,w+.02,depth+.06,.135,'c3d1df',0,'snowbank')
 g.box(0,-depth,3.31,w,.09,.11,c,1.9)
 g.box(0,-depth*.65,3.20,w*.91,.19,.04,'ffe4b5',2.4)
 for x in (-w*.4,w*.4):g.rod((x,-.05,3.18),(x,-depth*.9,2.98),.024,STEEL,sides=5)
def store(g,w,front,i,r):
 # Public entrance and workshop positions are held fixed when the rear expands.
 depth=retail.shell(g,w,i)
 _,kind,title,boards,posters=retail.PLAN[i]
 newer=i in retail.shopfront.THEMES
 if newer:retail.shopfront.facade(g,w,i)
 else:
  col=NEON[i%len(NEON)]
  for side in [-1,1]:
   g.box(side*(w/2-.09),-.025,1.6,.18,.24,3.15,BLACK)
   g.box(side*(w/2-.09),-.158,1.57,.06,.04,2.89,col,1.5)
   # Endcap displays, open central doorway.
   a=(w-2.946)/2
   x=side*(w*.5-a*.5-.15)
   g.box(x,.27,.53,a,.54,.86,'344256',collide=True)
   for t in range(4):g.sign(x+(.25*t-.375)*a,-.01,.51,a*.25-.045,.66,'S',(i+side+t)%8,.6)
   g.box(x,.26,1.01,a,.56,.06,ICE,.36)
   g.panel(x,-.04,1.99,a,1.95,'a6d7ee',0,'glass')
   for j in range(4):
    xx=x+(j-1.5)*a*.23
    g.box(xx,.27,1.27,.125,.15,.48,STEEL)
    g.box(xx,.2,1.44,a*.205,.07,.53,BLACK)
    g.sign(xx,.15,1.44,a*.19,.47,'P',(i+j)%8 if i==98 else posters[(j+side)%3],.85)
   g.box(x-side*a*.5,-.05,1.56,.071,.075,2.94,'c4d0d9')
 # Advance the exterior random sequence exactly as in the seven earlier racks.
 # Independent retail seeds prevent changes in shop stock shifting tower windows.
 for _ in range(210):r.random();r.randrange(7)
 if newer:retail.shopfront.detail(g,w,depth,i,front)
 else:workshop.detail(g,w,depth,i,front=front,header=boards[0],inset=retail.step(i,w),stock=retail.counter)
 retail.furnish(g,w,i,front)
 D['shops'].append(g.pt(0,1.85,0)[:2])
def feature(g,w,i,r,open_shop=False):
 if open_shop and i>=1000:
  canopy(g,w-.05,retail.shopfront.THEMES[i-1000][2])
  retail.shopfront.marquee(g,w,i-1000)
  return
 if i in (11,4):i=14 if i==11 else 6
 c=NEON[i%8]
 if not open_shop:
  g.box(0,-.06,1.71,w-.04,.13,3.36,BLACK)
  bays=max(2,round(w/2.45));step=w/bays
  for j in range(bays):
   x=-w/2+(j+.5)*step
   g.sign(x,-.136,1.53,step-.12,2.65,'S' if j%3!=1 else 'P',(i+j*3)%8,.53)
   g.box(x,-.19,.29,step-.05,.22,.33,STEEL)
   g.box(x-step/2+.05,-.2,1.58,.09,.15,3.05,'91a1ac')
   g.panel(x,-.24,1.68,step-.11,2.57,'7ab2e4',0,'glass')
   g.box(x,-.24,2.72,step,.06,.04,'f6e2c0',1.6)
   if j%3==0:g.box(x+.23,-.29,1.24,.038,.065,.63,ICE)
 canopy(g,w-.05,c)
 g.box(0,-.21,4.25,w-.12,.43,1.46,BLACK)
 g.sign(0,-.441,4.25,w-.21,1.36,'H',i%16,1.04)
 g.halo(0,-.48,4.14,w*1.6,3.8,c,.19)
 if i%3==0 or open_shop:g.light(0,-1.63,2.95,c,1.05,6.25)
def frame(a,b,name):
 return G(name,(b[0]+a[0])/2,(b[1]+a[1])/2,0,atan2(b[1]-a[1],b[0]-a[0]))
def elevation(g,w,h,bid,k,r,rich,level,active):
 c=NEON[(bid+k)%8];n=max(1,int(w/2.9));pitch=w/n
 levels=max(1,round((h-5)/3.16));step=(h-5)/levels
 if h<6:return
 for j in range(min(levels,25)):
  z=5+(j+.5)*step
  if z>h-.5:break
  if rich and j<6:g.box(0,-.092,z-step*.44,w,.23,.16,STEEL)
  if not rich and n>9:
   if j%3==0:g.panel(0,-.06,z,w*.955,step*.74,'20374a',.38)
   else:g.panel(0,-.06,z,w*.955,step*.74,'2c455c',.17)
   continue
  for t in range(n):
   x=(t+.5)*pitch-w/2
   if rich and j<5:
    g.sign(x,-.036,z,pitch-.28,step*.71,'W',r.randrange(8),r.choice([.08,.19,.43,.77]))
    g.box(x,-.12,z-step*.37,pitch-.2,.28,.09,'8a919e')
    if j<3:g.box(x,-.096,z,.055,.074,step*.69,'303a46')
   else:g.panel(x,-.031,z,pitch-.3,step*.67,r.choice(['9caeca','ffe1a5','7e99be','8faed1']) if r.random()<.23 else '253546',r.choice([.06,.17,.33]))
 if not rich:return
 if bid%3 or w<7:
  for x in [-w*.472,w*.475]:
   g.box(x,-.13,h*.48+.45,.115,.18,h*.91,'b1b7be')
   for z in range(3,int(min(h,18)),3):g.box(x,-.15,z,.18,.26,.08,STEEL)
 if level==2 and h>9:
  # Projecting blades carry independent signs on each face.
  t=(bid+3*k)%16;H=min(h-5.4,12.8);x=(w/2-.54)*(-1 if bid%2 else 1)
  g.box(x,-1.16,5+H/2,.32,1.91,H+.15,'222b39')
  for side in [-1,1]:g.at(x+.166*side,-1.16,0,side*pi/2).sign(0,0,5+H/2,1.82,H,'V',t,1.25)
  g.box(x,-2.132,5+H/2,.29,.035,H,c,1.3)
  if w>6.5:
   z=min(10.2,h-3.2);a=min(w*.53,7.8,h-5.1)
   g.box(-.07*w,-.26,z,a+.12,.37,a+.1,'27374a')
   # The listening campaign above the PC repair entrance at the crossing.
   if bid==183 and (bid+3*k)%8==0:
    g.sign(-.07*w,-.457,z,a,a,'A',3,.89)
   else:g.sign(-.07*w,-.457,z,a,a,'P',(bid+3*k)%8,.9)
   g.halo(-.07*w,-.481,z,a*1.5,a*1.26,c,.18)
  if w>10 and h>15:
   g.box(0,-.19,h-2.16,w-.24,.26,2.67,STEEL)
   tile_id=(bid+4*k+3)%16
   g.sign(0,-.337,h-2.16,w-.4,2.49,'H',6 if tile_id==4 else tile_id,1.28)
  if w>8:
   for j in range(2):
    g.box(-w*.36,-.5,6.56+3.6*j,1.51,1,2.41,BLACK)
    g.sign(-w*.36,-1.017,6.56+3.6*j,1.46,2.32,'V',(t+j+8)%16,.97)
 elif furniture and bid%2==1 and w>4 and level:
  for j in range(2):
   g.at(1.12*j-w*.36,-.215,5.27).box(0,0,-.06,.92,.51,.11,STEEL)
   furniture.condenser(g.at(1.12*j-w*.36,-.215,5.27))
def buildings(record=None):
 source=json.loads((ROOT/'geo/plateau/buildings.json').read_text())
 osm=json.loads((ROOT/'geo/osm/routes.json').read_text())
 walk=LineString(osm['walk']['line'])
 other=LineString(osm['walk_north_exit']['line'])
 way=unary_union([walk,other,LineString([(3,-58),(6,24),(14,125)]),LineString([(-67,-36),(-56,102)]),LineString([(-89,47),(35,40)]),LineString([(27,-13),(146,-14)])])
 core=box(-103,-65,149,119);surround=box(-159,-110,219,188)
 shells={b['id']:Polygon(b['ring']).buffer(0) for b in source if b['id'] not in (27,71,228,233) and surround.intersects(Polygon(b['ring']))}
 # Leave space at the west exit where an upper floor spans the walking route.
 shells[98]=shells[98].intersection(box(0,-40,113,70))
 shop_edges={98:0,46:3,57:1,155:1,183:3,204:6,128:4,200:3,43:0,158:1,106:6,247:4,173:0,224:4,191:4,12:1}
 north=north_facades.selection(source)
 detail_log=[]
 for b in source:
  i=b['id']
  if i not in shells:continue
  p=orient(shells[i],1);ring=list(p.exterior.coords)[:-1]
  h=b['height'];r=Random(i+507);base=r.choice(HULL);cx,cy=p.centroid.coords[0]
  sector='Zone%+03d%+03d'%(cx//28,cy//28)
  g=G(sector);rich=p.intersects(core);floor=p
  D['roofs'].append(ring)
  if i in north:continue
  shop=None
  if i in shop_edges:
   j=shop_edges[i];a,b0=b['ring'][j],b['ring'][(j+1)%len(b['ring'])]
   if i==98:b0=[112,-3.825]
   w=dist(a,b0);f=frame(a,b0,'Shop_%03d'%i);w=min(9.8,w-1.1)
   if i==98:f=f.at(11,0)
   for depth in [5.8,5,4,3.45]:
    cut=Polygon([f.pt(x,y,0)[:2] for x,y in [(-w/2,-.24),(w/2,-.24),(w/2,depth),(-w/2,depth)]])
    if w>=5.3 and p.intersection(cut).area>w*(depth-.21) and p.difference(cut).geom_type=='Polygon':
     expanded=retail.footprint(f,w,i)
     cut_floor=p.difference(expanded)
     # Only the 24 cm cutting apron may fall outside the footprint.
     if (expanded.difference(p).area>.24*w+.001 or cut_floor.geom_type!='Polygon'
         or not cut_floor.is_valid or cut_floor.interiors):
      raise ValueError('Invalid shop footprint '+str(i))
     floor=orient(cut_floor,1);shop=f;shop_width=w
     store(f,w,depth,i,r);break
  shell(g,p,h,ICE if rich else '8a94ac')
  if rich:
   D['walls'].append(list(floor.exterior.coords)[:-1])
   for a,b0 in zip(list(floor.exterior.coords),list(floor.exterior.coords)[1:]):
    w=dist(a,b0);f=frame(a,b0,sector)
    if record:record.lower(i,f,w)
    f.panel(0,0,1.6,w,3.24,base)
  for k,(a,b0) in enumerate(zip(ring,ring[1:]+ring[:1])):
   w=dist(a,b0);f=frame(a,b0,sector)
   if record:record.edge(i,k,f,w,h,base,shop,shop_width if shop else None)
   bottom=3.2 if rich else -.13
   f.panel(0,0,(bottom+h)/2,w,h-bottom,base)
   if w<1.55:continue
   mid=Point(f.pt(0,-1.6,0)[:2]);front=Point(f.pt(0,-6,0)[:2]);d=mid.distance(way)
   if any(p1.contains(mid) for num,p1 in shells.items() if num!=i and abs(p1.bounds[0]-mid.x)<80):continue
   if not rich or d>29:
    if w>4.5 and h>6:elevation(f,w,h,i,k,r,False,0,False)
    continue
   level=2 if d<17 and (front.distance(way)<d+1 or i in (98,46,57,155,114,247,173)) else 1
   if w<3.5 and w>1.55 and d<12 and h>5:
    f.box(0,-.21,1.7,w-.17,.29,3.4,'343e52')
    f.sign(0,-.371,1.75,w-.22,2.98,'V',(i+3)%16,.71)
   if w>4:
    f.box(0,-.06,h-.03,w,.23,.31,'b7c1d1',0,'snowbank')
   has_shop=shop is not None and abs(remainder(f.a-shop.a,2*pi))<.03 and hypot(f.x-shop.x,f.y-shop.y)<35
   if w>3.5 and h>5 and (level==2 or d<14 or has_shop):
    # Split off the exact width of an entrance. Treat the narrow remainder as a service bay.
    if has_shop:
     dx=(shop.x-f.x)*f.c+(shop.y-f.y)*f.s
     if -w*.5-.15<dx-shop_width/2 and dx+shop_width/2<w*.5+.15:
      feature(shop,shop_width,retail.PLAN[i][2],r,True)
      for side,lo,hi in ((-1,-w/2,dx-shop_width/2),(1,dx+shop_width/2,w/2)):
       gap=hi-lo
       if gap<.09:continue
       if gap<3.09:
        underdeck.trimmings(f.at((lo+hi)/2),gap,i)
       else:
        bays=max(1,round(gap/8.5))
        for q in range(bays):feature(f.at(lo+(q+.5)*gap/bays),gap/bays,(i+5*q+side*3+k)%16,r,False)
      elevation(f,w,h,i,k,r,True,level,True)
      continue
    bays=max(1,round(w/8.2));pitch=w/bays
    for side in range(bays):
     unitf=f.at((side+.5)*pitch-w/2)
     open_shop=has_shop and hypot(unitf.x-shop.x,unitf.y-shop.y)<pitch/2+4.9
     feature(unitf,pitch,retail.PLAN[i][2] if open_shop else (i+side*5+k)%16,r,open_shop)
   if w>2.2 and h>5:elevation(f,w,h,i,k,r,True,level,has_shop)
  if record:record.close()
  detail_log.append(dict(id=i,height=h,frontage=rich,open_shop=bool(shop)))
 detail_log.extend(north_facades.build(source,north,record))
 detail_log.sort(key=lambda record:record['id'])
 (ROOT/'checks/buildings.json').write_text(json.dumps(detail_log,indent=2))

