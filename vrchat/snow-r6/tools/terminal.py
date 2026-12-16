"""Two linked levels of a fictional winter station, in east/north metres.
The stair profile, platform, railings, walk inspection path and tramway
share a single rigid frame. Nothing here claims a surveyed station layout.
"""
from mesh import *
import shapely as sh
import paid_hall,platform_hall
F=8.28
Y=-8.80
GOLD='f1bb56'; DARK='203141'; STEEL='667987'; ALLOY='abbac2'; LAMP='fff0c9'
def board(g,w,i,turn=False):
 h=w/4
 g.box(0,0,0,w+.075,.133,h+.078,DARK)
 g.sign(0,-.068,0,w,h,'R',i,1.44)
 if turn:
  # Reuse only the arrow patch at quarter turn, leaving the copy horizontal.
  # The UV axes use the same right-handed winding as a whole sign.
  px=436 if i==0 else 45
  depth=-.072; dx=w/496; dz=h/112
  x=(px-256)*dx; rad=35*dx; t=35*dz
  offset=i*512+px
  g.face([(x+rad,depth,-t),(x+rad,depth,t),(x-rad,depth,t),(x-rad,depth,-t)],'ffffff',1.44,'print',
         ((offset-35)/4096,1-355/4096,(offset+35)/4096,1-285/4096))
 g.box(0,-.009,-h/2-.046,w-.03,.077,.019,'dae8f4',.93)
def hall(track):
 g=G('WestExitPaidShell')
 g.pad(145.14,8.86,.001,29.74,25.28,'7b878e',.07)
 shell=sh.box(130.27,-3.78,160,21.5)
 # The shaft is an actual cutout in the mesh. Its perimeter is lined below.
 hole=sh.Polygon([track.pt(u,y,0)[:2] for u,y in ((134,-10.55),(151.60,-10.55),(151.60,-7.05),(134,-7.05))])
 assert shell.contains(hole)
 for tri in sh.constrained_delaunay_triangles(shell-hole).geoms:
  points=list(sh.orient_polygons(tri).exterior.coords)[:-1]
  g.face([(x,y,5.48) for x,y in points],'5a687a')
  g.face([(x,y,5.30) for x,y in reversed(points)],'87939b',.113)
 D['roofs'].append([[130,-4],[160,-4],[160,22],[130,22]])
 for y in (-3.90,21.62):
  g.box(145.135,y,2.74,29.73,.24,5.48,'5d6c7a',collide=True)
 g.box(160.12,8.86,2.74,.24,25.76,5.48,'4e5a6a',collide=True)
 for i in range(24):
  x=130.89+i*1.236
  g.box(x,-3.743,2.32,1.227,.07,4.64,'819199',.04)
  g.box(x,-3.69,.237,1.231,.064,.46,STEEL)
  g.box(x,-3.69,2.29,1.231,.064,.156,'b3d4cb')
 for j in range(8):
  x=132.2+j*3.68
  g.box(x,-3.59,4.01,3.4,.19,.133,DARK)
  g.box(x,-3.56,3.94,3.15,.117,.027,LAMP,2.3)
 # Unmarked northern office block in the background beyond the tracks.
 o=g.at(140.9,27.945,0,name='WestExitNorth')
 o.box(0,0,8.05,21.8,12.17,16.10,'536176',collide=True)
 o.box(0,0,16.23,22.08,12.47,.24,'c2d5e3',0,'snowbank')
 for side in (0,pi):
  wall=o.at(a=side)
  for z in (7.95,11.15,14.35):
   wall.box(0,-6.17,z-.98,21.93,.32,.13,STEEL)
   for i in range(14):
    x=(i-6.5)*1.508
    wall.box(x,-6.135,z,1.44,.098,1.84,DARK)
    wall.sign(x,-6.187,z,1.31,1.68,'W',(i+round(z))%8,.48)
  for x in [-10.73,-1.5,10.73]:wall.box(x,-6.3,8,.129,.44,16,ALLOY)
 for x,y,i,a in [(135.9,11.33,0,-pi/2),(133.3,8.7,1,0)]:
  s=g.at(x,y,3.26,a)
  board(s,3.1,i)
  for u in (-1.034,1.034):s.box(u,0,1.207,.064,.064,1.65,STEEL)
 # Corner beacon and tactile continuation into the stair lane.
 g.pad(133.30,1.845,.021,.57,.57,'b98842',.18)
 for i in range(-3,4):
  for j in range(-3,4):g.pad(133.3+i*.078,1.845+j*.078,.026,.036,.036,'ffcd67',.22)
 for i in range(8):
  x=131.23+.3*i
  track.pad(x,Y,.021,.291,.303,'c29649')
  for j in (-1,0,1):track.pad(x,Y+j*.086,.028,.249,.041,GOLD,.1)
 # The area alongside and behind the stairwell is service space.
 track.box(146.15,-6.96,2.65,23.92,.15,5.3,'788490',.06,collide=True)
 track.box(155.06,Y,2.65,6.92,3.56,5.3,'647486',.06,collide=True)
def railing(h,length,track=False):
 h.collide(0,0,1.73,length,.114,3.46)
 n=ceil(length/1.5)
 d=length/n
 h.box(0,0,.084,length,.134,.168,STEEL)
 h.box(0,0,1.117,length,.094,.079,ALLOY)
 h.box(0,0,1.074,length,.071,.018,'ebbd68',.39)
 for j in range(n+1):
  x=j*d-length*.5
  h.box(x,0,.59,.079,.116,1.14,'537083')
  h.box(x,0,.13,.15,.15,.26,ALLOY)
  if j==n:continue
  if track:
   h.box(x+d/2,0,.459,d-.062,.083,.573,'3f5262')
   h.box(x+d/2,0,.473,d-.145,.088,.438,'85929b')
   h.box(x+d/2,0,.662,d-.145,.093,.037,'c4dfda',.14)
   h.box(x+d/2,0,.779,d-.067,.1,.083,ALLOY)
   for k in range(3):h.box(x+d/2+(k-1)*.139,0,.371,.096,.094,.036,DARK)
   if j%3==0:h.box(x,0,1.154,.166,.078,.025,'f1a241',1.25)
  else:
   for k in range(6):h.box(x+d*(k+.5)/6,0,.622,.029,.042,.92,STEEL)
def platform(track):
 g=track.at(z=F,name='PlatformSlabs')
 for u0,u1,y0,y1 in [(111,134,-11.2,-3.98),(134,151.6,-11.2,-10.55),(134,151.6,-7.05,-3.98),(151.6,156,-11.2,-3.98)]:
  g.box((u0+u1)/2,(y0+y1)/2,-.194,u1-u0,y1-y0,.388,'79858c',.089,collide=True)
 for i in range(60):
  u=111.375+i*.75
  lo=-7.05 if 133.5<u<152.0 else -11.2
  for j in range(9 if lo<-10 else 4):
   dy=(-3.98-lo)/(9 if lo<-10 else 4)
   g.pad(u,-3.98-(j+.5)*dy,.002,.743,dy-.007,('89949b','909a9f','929a9f','89939b')[(i+3*j+i*j)%4],.08)
 for i in (111.08,155.92):railing(g.at(i,-7.59,0,pi/2,name='PlatformEnds'),7.22)
 railing(g.at(133.5,-11.122,name='PlatformRear'),45)
 railing(g.at(133.5,-4.067,name='PlatformEdge'),45,True)
 railing(g.at(133.94,Y,0,pi/2,name='PlatformShaft'),3.5)
 for y in (-10.615,-6.985):
  railing(g.at(142.8,y,name='PlatformShaft'),17.6)
 g.box(133.936,Y,-1.432,.124,3.5,2.864,'4b6278')
 for u,v,w,a,z in [(111.21,-6.036,2.73,pi/2,1.47),(142.00,-10.688,3.41,pi,1.974)]:
  b=g.at(u,v,z,a,name='PlatformPlace')
  board(b,w,2)
  for x in (-w*.358,w*.358):b.box(x,.078,-z*.5,.065,.066,z,STEEL)
 platform_hall.fit(track)
def stairs(track):
 g=track.at(name='PlatformStair')
 path=[[126,11.4,0],[131,11.4,0],[133.3,11.06,0],[133.3,1.845,0],g.pt(133.5,Y,0)]
 for j in range(11):
  for h in range(2):
   for t,z in [(133.43,.022),(151.82,F+.022)]:
    g.pad(t+h*.262,Y+(j-5)*.264,z,.254,.253,'bf8b39',.2)
    for k in (-1,0,1):
     for l in (-1,0,1):g.pad(t+h*.262+k*.076,Y+(j-5)*.264+l*.076,z+.006,.034,.034,'f1bd62',.26)
 for sign in (-1,1):
  y=Y+1.769*sign
  g.box(142.8,y,3.952,17.60,.033,7.904,'89969e',.109,collide=True)
  for i in range(22):
   x=134.4+i*.8
   g.box(x,y-sign*.023,3.951,.785,.024,7.91,'94a2a7' if i%4 else '87969c',.105)
  for i in range(14):g.box(142.8,y-sign*.043,.57*i+.235,17.60,.02,.018,'697c86')
 # Egress marker hanging over the first tread faces the arrival.
 a=g.at(133.61,Y,3.39,-pi/2)
 board(a,2.86,0,True)
 b=g.at(151.43,Y,10.928,pi/2,name='PlatformDescent')
 board(b,2.62,1,True)
 for k in (-.97,.97):b.box(k,0,.578,.048,.048,.72,STEEL)
 for y in (-.96,.96):a.box(y,0,1.1,.062,.062,1.6,STEEL)
 x=134.
 z=0.
 for flight,n in enumerate([17,18,17]):
  start,base=x,z
  for i in range(n):
   z+=F/52
   u=x+.15
   g.box(u,Y,z*.5,.30,3.5,z,'71818a',.087,collide=True)
   g.pad(u,Y,z+.001,.299,3.437,'a7b0ac' if i%3 else 'b6bdbb',.11)
   for k in range(3):g.pad(x+.021+.025*k,Y,z+.002,.014,3.409,'414951')
   g.box(x+.012,Y,z-.032,.021,3.44,.054,'fed377' if i==0 or i==n-1 else 'dcded3',.211)
   if i%4==0:
    for side in (-1,1):
     v=Y+1.59*side
     g.box(u,v,z+.442,.056,.062,.881,ALLOY)
     g.box(u,v,z+.089,.087,.088,.168,DARK)
     g.box(u,v,z+.76,.055,.27,.043,STEEL)
   path.append(g.pt(u,Y,z))
   x+=.30
  for sign in (-1,1):
   v=Y+1.587*sign
   for h,r,c in [(.879,.043,'a1744c'),(.641,.028,ALLOY)]:
    g.rod((start,v,base+h+.08),(x,v,z+h+.08),r,c)
    if flight!=2:g.rod((x,v,z+h+.08),(x+1,v,z+h+.08),r,c)
   v=Y+1.686*sign
   g.rod((start,v,base+.344),(x,v,z+.344),.048,STEEL)
   g.rod((start,v-sign*.024,base+.374),(x,v-sign*.024,z+.374),.027,'ffd694',1.9)
   if flight!=2:
    g.box(x+.50,v,z+1.672,.121,.105,1.306,DARK)
    g.box(x+.50,v-sign*.061,z+1.672,.080,.051,1.213,'fff0cd',2.4)
  g.light((start+x)*.5,Y,base+3.51,'ffebcd',1.74,5)
  if flight<2:
   g.box(x+.5,Y,z*.5,1,3.5,z,'98a3a8',.12,collide=True)
   for q in (-1,0,1):g.pad(x+.5+q*.329,Y,z+.002,.319,3.421,'aeb8b6',.095)
   path.append(g.pt(x+.5,Y,z))
   x+=1
 assert abs(x-151.6)<1e-8 and abs(z-F)<1e-8
 for u,v in [(153.2,Y),(153.2,-5.6),(112.9,-5.6)]:path.append(g.pt(u,v,F))
 D['station_walk']=path
 D['cafe_walk']=[[147.6,11.45],[150.168,11.45],[150.168,15.20],[152.36,15.20],[152.36,18.63],[139.89,18.63],[139.89,11.45],[147.6,11.45]]
def build():
 track=G('Platform',4,24.02,0,-atan(.103))
 hall(track)
 paid_hall.fit()
 platform(track)
 stairs(track)
 def view(name,p,t,lens=22,**kw):D['views'].append(dict(name=name,eye=p,target=t,lens=lens,**kw))
 view('改札',(118.8,13.8,1.6),(127.6,11.1,2.32),23)
 view('駅構内',(135.29,11.22,1.6),(145.12,12.55,1.94),21)
 view('構内売店',(148.3,10.85,1.6),(154.3,12.34,1.22),21)
 view('階段',track.pt(131.35,Y,1.60),track.pt(141,Y,4.8),19.3)
 view('ホーム',track.pt(135.7,-5.47,9.88),track.pt(128.8,-6.68,10.05),21,floor=F,time=39.0)
 view('店内奥',(98.174,-.262,1.71),(97.168,2.73,1.36),22)

