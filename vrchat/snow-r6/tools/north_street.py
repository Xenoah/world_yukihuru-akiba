"""OSM street ribbons are separate from building assets. East, north, metres."""
from mesh import *
from random import Random
from shapely import LineString, Point, Polygon, box, union_all
import finish
EXT=json.loads((ROOT/'geo/osm/extension.json').read_text())
ROADS={t['id']:t for t in json.loads((ROOT/'geo/osm/roads.json').read_text())}
def populate():
 D['junk']=EXT['loop'];D['cut']=EXT['cut']
 D['views'].extend(dict(name=n,eye=[x,y,1.60],target=[a,b,z],lens=ln) for n,x,y,a,b,z,ln in [
 ('旧終点',-57.49,81.2,-54.8,110,4.4,22),('神田明神通り',-57.42,148.34,-60,169.8,4.4,22),
 ('ジャンク通り',-73.94,177.3,-73.8,193.7,3.61,21),('北の曲がり角',-67.14,285.87,-41,283.8,4,22),
 ('帰り道',-32.72,216.01,2,213,3.86,22)])

# Index intervals are inclusive in r4's road extract. Keep intersection nodes,
# even where the two adjacent sections happen to be collinear.
TRACKS={228766720:(2,7),46982301:(3,12),46982708:(0,1),41260712:(2,10),
 41519045:(0,5),46982270:(0,6),32122590:(0,2),23260460:(3,8),1144431725:(0,1),
 1144431726:(0,1),1144431724:(0,1),41519052:(0,1),46982712:(0,1),89220059:(5,7),
 622945974:(0,3)}
def roadline(k):
 i,j=TRACKS[k];return ROADS[k]['line'][i:j+1]
def pair(points):return zip(points,points[1:])
def frame(a,b,name):
 return G(name,(a[0]+b[0])/2,(a[1]+b[1])/2,0,atan2(b[1]-a[1],b[0]-a[0]))
def along(k,y):
 p=roadline(k);a,b=next((a,b) for a,b in pair(p) if min(a[1],b[1])<=y<=max(a[1],b[1]))
 x=a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
 return G('Masts%02d'%(y//55),x,y,0,atan2(b[1]-a[1],b[0]-a[0])+(pi if b[1]<a[1] else 0))
def grating(f):
 f.pad(0,0,.016,.78,.22,'1b2430')
 for j in range(11):f.pad((j-5)*.069,0,.018,.021,.207,'74828a')
 for t in [-.105,.105]:f.pad(0,t,.018,.78,.015,'939aab')
def aperture(k,a,b):
 # Shoulder trim and props are omitted where a crossing street joins the road.
 surface=LineString([a,b])
 return any(w!=k and other.distance(surface)<rad+.36 for w,(other,rad) in centerlines.items())
def edge_decals(f,w,L,k,r):
 for side in [-1,1]:
  n=max(1,ceil(L/1.15))
  for j in range(n):
   s=f.at(((j+.5)/n-.5)*L,side*w*.5);l=L/n
   if aperture(k,s.pt(-l/2,0,0)[:2],s.pt(l/2,0,0)[:2]):continue
   if k in [23260460,1144431724,1144431725,1144431726] and s.x>0:continue
   if k not in [46982712,622945974,46982708,41519052]:
    s.pad(0,0,.010,l,.103,'b2b6b9')
   s.pad(0,.191*side,.013,l-.012,.25,'60697a' if j%4 else '626b7c')
   if j%6==3 and l>.78:grating(s.at(0,.19*side))
   if j%9==3 and l>.85 and k!=46982301:
    finish.drift(s.at(0,.19*side,.015),l*.95,.18,.09,17*j+side)
def crossing(a,b,width=3.75):
 f=frame(a,b,'Pavement_Crossings');L=dist(a,b)
 n=max(1,int(L/.92))
 for i in range(n):f.pad(((i+.5)/n-.5)*L,0,.031,L/n*.46,width,'d5dadd')
 for t in [-1,1]:
  g=f.at(t*(L/2+.37))
  g.pad(0,0,.037,.46,width*.79,'a97830')
  for j in range(4):g.pad(j*.1-.15,0,.041,.048,width*.78,'e5ad4d')
def sidewalk(a,b,t=3.08,h=.086):
 f=frame(a,b,'Pavement_Promenade');L=dist(a,b)
 f.box(0,0,h/2-.008,L+.027,t,h+.016,'697582',collide=True)
 n=max(1,round(L/1.1))
 for j in range(n):
  x=((j+.5)/n-.5)*L
  f.pad(x,0,h+.003,L/n-.016,t-.02,['737e91','697686','71788c'][j%3])
  f.pad(x,0,h+.006,L/n-.022,.291,'b28033')
  for m in [-1,0,1]:f.pad(x,m*.080,h+.008,L/n-.03,.04,'d8a747')
 for side in [-1,1]:
  f.pad(0,side*(t*.5-.09),h+.005,L,.155,'a0a7b2')
  f.pad(0,side*t*.27,h+.004,L,.02,'394660')
def avenue():
 west=LineString(ROADS[1410539144]['line']+ROADS[1410539141]['line'][1:])
 east=LineString(ROADS[328531802]['line'])
 def mid(y):
  cut=LineString([(-10,y),(55,y)])
  return ((west.intersection(cut).x+east.intersection(cut).x)/2,y)
 for y in range(96,309,3):
  f=frame(mid(y),mid(y+3),'Pavement_Avenue%02d'%(y//66));L=dist(mid(y),mid(y+3))
  if not (129<=y<=174 or 207<=y<=216 or 273<=y<=285):
   for side in (-1,1):
    f.pad(0,.12*side,.01,L+.013,.092,'d8a565')
    for t in [3.6,7.1]:
     if y%2==1:f.pad(0,t*side,.01,2.55,.146,'b6bdca')
    f.pad(0,10.4*side,.01,L+.03,.136,'c0c7c9')
    if side<0:
     s=f.at(0,13.37*side)
     s.box(0,0,.041,L+.028,4.89,.108,'73798c',collide=True)
     s.pad(0,0,.099,L,.29,'c39731')
     s.pad(0,2.34,.099,L,.19,'a3adb7')
  if y%15==0 and not 135<=y<=165 and y not in (210,285):
   for side in (-1,1):lantern(f.at(0,11.45*side,0,pi if side<0 else 0),8.1)
 # Actual west-side walk follows each point of the pedestrian rather than vehicle way.
 for k in [1160631540,437407922,550638585,550638587]:
  for a,b in pair(ROADS[k]['line']):
   if max(a[1],b[1])>309:continue
   if k==437407922 and a[0]<-55.6:continue
   if k==437407922 and a[0]<0:continue
   sidewalk(a,b,3.66)
 for k in (317149289,321403304):
  l=ROADS[k]['line'];crossing(l[0],l[-1],4.42)
 for k in (321403305,550638586,550638588):
  l=ROADS[k]['line'];crossing(l[0],l[-1],3.26)
 for k in (437407922,685204930,685204931,550637363):
  for a,b in pair(ROADS[k]['line']):
   if min(a[0],b[0])< -178 or max(a[0],b[0])< -75 or max(a[0],b[0])>4:continue
   if k==685204930 and a[0]>-56:continue
   sidewalk(a,b,3.09,.093)
 crossing([-57.42,148.34],[-55.54,167.14],4.22)
 crossing([-77.67,169.04],[-70.51,168.42],2.72)
 crossing([-47.42,147.29],[-55.02,148.08],2.72)
 for x,y in [(-60.3,147.1),(-52.8,168.23),(-4.5,165.2),(-.46,142.9)]:
  f=G('SignalsNorth',x,y,0,-.09 if y>154 else pi-.09)
  f.rod((0,0,0),(0,0,4.75),.076,'3a4556');f.collide(0,0,2.3,.2,.2,4.6)
  f.box(0,0,3.2,.43,.37,.82,'232937')
  f.box(0,0,3.67,.48,.47,.11,'c1d0e3',0,'snowbank')
  for i in (0,1):
   f.box(0,-.215,3.37-.34*i,.285,.084,.305,'1d363b')
  for u,v,w,h in [(0,.093,.057,.057),(0,.01,.052,.1),(.031,-.067,.039,.083),(-.036,-.067,.037,.076),(-.05,.02,.105,.026)]:
   f.panel(u,-.26,3.03+v,w,h,'64f6c4',3)
  f.halo(0,-.27,3.03,.65,.57,'88fed7',.36)
def lantern(f,h=6.32):
 f.rod((0,0,0),(0,0,h),.071,'414b5b',sides=7);f.collide(0,0,h*.5,.206,.206,h)
 f.box(0,0,.33,.19,.19,.65,'364457')
 for i in range(3):f.box(0,0,.55+.148*i,.163,.163,.07,'f1ab3a',.21)
 f.rod((0,0,h-.76),(0,-.81,h),.038,'73818a',sides=6)
 f.box(0,-.58,h,.112,1.47,.13,'69717d')
 f.box(0,-1,h,.44,.97,.19,'455566')
 f.box(0,-1,h+.12,.46,1.01,.093,'c4d3de',0,'snowbank')
 f.box(0,-1,h-.103,.35,.885,.039,'d6f1ff',3.4)
 f.light(0,-1,h-.28,'badaff',2.23,8)
 for a in [0,pi]:
  f.at(0,-1,h-.2,a+pi/2).halo(0,-.31,0,1.58,1.31,'bde3ff',.42)
def streetlights():
 # Fittings in building setbacks, never through the connector or crosswalks.
 for k,west,east in [(46982301,[173,188,211,237.4,259,279],[180.2,201,225,253.5,270]),
           (228766720,[104,130,142],[111,127,140]),(46982270,[222,233,261,277],[225,265,274])]:
  for side,values in [(1,west),(-1,east)]:
   poles=[]
   for y in values:
    f=along(k,y).at(0,(2.74 if k==46982270 else 2.86)*side,0,0 if side==1 else pi)
    if Point(f.x,f.y).distance(LineString(D['junk']))<1.28:continue
    if Point(f.x,f.y).distance(LineString(EXT['cut']))<1.35:continue
    lantern(f)
    if k!=46982301 or side!=1:continue
    f.box(0,0,6.77,.108,.13,1.84,'414b5b')
    f.box(0,-.2,7.26,.127,1.61,.098,'6f7c91')
    for v in (-.72,-.22,.32):
     f.box(0,v,7.34,.078,.082,.11,'9598a5')
    f.box(.07,-.16,4.13,.48,.38,.75,'525c6c')
    f.box(.07,-.16,4.56,.5,.4,.15,'9caac0',0,'snowbank')
    poles.append(f)
   for a,b in pair(poles):
    for e in [-.72,-.22,.32]:
     def wire(t):
      p=a.pt(0,e,7.39);q=b.pt(0,e,7.39)
      return (p[0]*(1-t)+q[0]*t,p[1]*(1-t)+q[1]*t,7.39-.58*sin(pi*t))
     for j in range(8):G(a.name).rod(wire(j/8),wire((j+1)/8),.018,'1c252f',sides=4)
 for y in [172,186.4,195.6,203.3,214,224,234.5,245.9,257.6,269.8,281.3]:
  for side in [1,-1]:
   f=along(46982301,y).at(0,2.66*side,.013)
   finish.drift(f,1.9,.21,.128,round(y)*side)
def build():
 populate()
 global centerlines
 centerlines={k:(LineString(roadline(k)),ROADS[k]['width']/2) for k in TRACKS}
 assert len(D['views'])==20 and D['junk'][0]==D['route'][-1]
 for j,k in enumerate(TRACKS):
  path=roadline(k);w=ROADS[k]['width'];r=Random(k)
  z=.001+.00042*j
  for a,b in pair(path):
   f=frame(a,b,'Road%09d'%k);L=dist(a,b)
   # Quads meet on the surveyed centreline. Keep a world-continuous asphalt UV.
   for side in [-1,1]:
    f.pad(0,w*side*.25,z,L,w*.5,'474e60',0,'asphalt')
    ar=streams[(f.name,'asphalt')]
    for i in range(len(ar)-72,len(ar),12):
     ar[i+6]=40+ar[i]/8;ar[i+7]=39.375+ar[i+1]/8
   g=f.at(name='Pavement_Detail%02d'%(j//4))
   edge_decals(g,w,L,k,r)
   if k==23260460:
    for i in range(round(L/4)):
     t=i*4+1.98-L/2
     if abs(g.pt(t,0,0)[0]+56.48)>4:g.pad(t,0,.011,2.66,.10,'dda856')
   if k in (46982301,228766720,46982270,41260712,41519045):
    # Manhole covers and paired curb studs, low-poly with a laid-in ring.
    for m in range(int(L/14)):
     t=-L/2+7+14*m;s=g.at(t,.88*(-1 if m%2 else 1))
     for i in range(14):
      u=i*2*pi/14;v=(i+1)*2*pi/14
      def p(t,r):return (r*cos(t),r*sin(t),.0115)
      s.face([(0,0,.0115),p(u,.283),p(v,.283)],'30384a')
      s.face([p(u,.283),p(u,.32),p(v,.32),p(v,.283)],'778393')
     for a in range(5):s.pad(0,(a-2)*.078,.013,.41-abs(a-2)*.055,.02,'5e6571')
 avenue();streetlights();junctions()
def junctions():
 # A strip of warm pavement light on each side of the crossing, dedicated
 # pedestrian signals and the same amber winter edge as the south district.
 for x,y in [(-66.4,166.62),(-45,165.36),(-84,149.1),(-34,147.49),(-21,163.17),(-11,144.99)]:
  f=G('StreetLightsNorth',x,y,0,-.082+(pi if y<156 else 0))
  lantern(f,7.13)
  f.light(0,1.27,4.12,'f7bc8a',1.53,6.3)
  finish.drift(f.at(0,.27,.092),3.82,.29,.17,round(x))
  for t in (-1,1):
   finish.guard(f.at(t*2.13,-.31,.089),3.29)
 for x,y,ang in [(-80.5,222.93,-.076),(-60,220.99,-.084),(-21,218,-.073),(-18,282,-.064),(-39.8,286.51,-.07)]:
  f=G('StreetLightsNorth',x,y,0,ang);lantern(f,6.29)
  finish.drift(f.at(1,-.09,.012),3.43,.26,.14,21)
 # Boundary markers are set on the inner side of the actual outer collider.
 edges=[(-66.27,299.74,0),(-25.65,299.74,0),(-94.76,286.95,-pi/2),
        (-94.76,255.06,-pi/2),(-94.76,221.9,-pi/2),(-94.76,199.75,-pi/2),
        (-94.76,161.14,-pi/2),(-94.76,120.41,-pi/2)]
 for x,y,a in edges:
  f=G('SnowFence',x,y,0,a)
  for sign in (-1,1):
   g=f.at(sign*1.94)
   g.box(0,0,.675,3.69,.127,.25,'e5e5d4')
   g.box(0,0,.829,3.71,.138,.06,'dceaf4',0,'snowbank')
   g.collide(0,0,.42,3.77,.2,.84)
   for side in [-1,1]:
    g.box(side*1.54,0,.36,.132,.115,.72,'717885')
    g.box(side*1.54,0,.052,.46,.34,.104,'323844')
   for t in range(6):
    bar=(t-2.5)*.598
    g.face([(bar-.24,-.072,.55),(bar+.058,-.072,.55),(bar+.24,-.072,.799),(bar-.058,-.072,.799)],'d68135',.43)
   finish.drift(g.at(0,-.15),3.66,.29,.29,132)
 # Accumulated pockets between the open stalls, away from the walking centreline.
 for y,side in [(175.3,1),(185.85,-1),(190.8,1),(200.3,1),(208,-1),(215.5,1),(227,-1),(241,1),(268,1),(275,1)]:
  f=along(46982301,y).at(0,side*2.87,.013)
  finish.drift(f,2.04,.24,.178,int(y))
