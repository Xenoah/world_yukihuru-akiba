"""Fictional substructure, utility services and small traders below the surveyed tracks."""
from mesh import *
from random import Random
COLD='36424f'; BLUE='536677';DARK='13202b'; IVORY='fde7cd'
def bridge_markets(g):
 r=Random(63677)
 for n,(xc,span) in enumerate([(-82.2,12.7),(-52.5,12.6),(-37.5,12.6),(-23.72,10.31),(25,7.9),(37.5,12.6),(52.5,12.6),(67.5,12.6),(82.5,12.6)]):
  f=g.at(xc,0,0,name='TrackSide%+d'%(xc//35))
  f.box(0,0,2.56,span,7.48,5.12,COLD,collide=True)
  for t in (-1,1):
   s=f.at(0,3.75*t,0,pi if t>0 else 0)
   s.box(0,-.52,3.62,span,1.1,.18,'495868')
   s.box(0,-1.04,3.58,span,.18,.14,'b9aca6')
   s.box(0,-.35,4.59,span,.059,.12,'221f21')
   for k in range(2):
    w=span/2-.16
    u=s.at(span*(k-.5)/2,0)
    closed=(k+n+t+1)%4==1
    index=r.choice([0,2,3,6,7,9,12,14])
    u.box(0,-.075,1.72,w,.12,3.4,DARK)
    u.sign(0,-.158,3.01,w-.08,.74,'H',index,.24 if closed else .96)
    u.box(0,-.556,3.46,w*.7,.18,.055,IVORY,.06 if closed else 2.42)
    if closed:
     u.panel(0,-.148,1.27,w-.15,2.47,'65727a')
     for j in range(21):u.panel(0,-.163,.11+j*.117,w-.19,.026,'353a3b')
     u.box(0,-.215,.14,w-.12,.11,.1,'373e42')
     u.sign(.31,-.17,1.45,.77,.82,'P',index%8,.08)
    else:
     for a in range(3):
      x=w*(a-1)/3
      u.sign(x,-.167,1.51,w/3-.13,2.06,'S' if a!=1 else 'P',(index+a)%8,.72)
      u.box(x-w/6+.02,-.22,1.47,.075,.17,2.18,'707881')
      u.panel(x,-.303,1.48,w/3-.13,1.92,'729cc6',0,'glass')
     u.box(0,-.236,.31,w,.21,.52,'514537')
     for a in range(3):u.box(0,-.242,.5+a*.59,w,.123,.045,'b5b09d')
     u.box(0,-.244,2.52,w-.1,.12,.06,'ffd295',2.22)
     if k==0:u.light(0,-1.64,2.81,IVORY,.58,5)
  for t in [-1,1]:
   s=f.at(t*(span/2+.01),0,0,pi*.5*t)
   s.box(0,-.076,2.13,7.39,.15,4.16,'243441')
   s.sign(0,-.168,3.56,6.98,.97,'H',r.choice([0,2,6,9,14]),1.07)
   for a in range(4):
    x=(a-1.5)*1.79
    s.sign(x,-.162,1.64,1.67,2.37,'S' if a%3==0 else 'P',(a+n)%8,.63)
    s.box(x-.86,-.205,1.48,.06,.12,2.79,'7f898f')
   s.box(0,-.227,2.91,7.3,.106,.074,'ffce99',2)
 # Cross-beam between the outer west and east abutments. All details above clearance.
 for x in [-17.61,19.45]:
  s=g.at(x,0,0,name='Gussets')
  for sign in (-1,1):
   y=sign*3.42
   s.box(0,y,2.48,1.02,1.49,4.96,'586673',collide=True)
   s.box(0,y,4.72,1.92,1.95,.7,'495867')
   for a in range(7):s.box(0,y,.61+.179*a,1.03,1.51,.167,'c99f3e' if a%2 else '2c3134')
  s.box(0,0,5.08,1.73,9.26,.55,'475663')
 for j in range(-6,7):
  s=g.at(15*j,0,0,name='Gussets')
  for side in [-1,1]:
   for k in range(3):s.box(0,(2.69+.19*k)*side,5.24,15,.102,.115,['21313f','a69888','634535'][k])
   for k in range(5):
    x=-6+k*3
    s.box(x,side*3.03,5.19,.061,1.32,.096,'445058')
    # Gusset knee braces, splice plates and fasteners.
    s.rod((x-1.41,side*5.352,5.63),(x,side*5.352,7.43),.062,'485768',sides=4)
    s.rod((x+1.41,side*5.352,5.63),(x,side*5.352,7.43),.062,'485768',sides=4)
    for z in (5.79,7.32):
     s.panel(x,side*5.45,z,.29,.27,'33424d')
     for dx in (-.092,.092):s.panel(x+dx,side*5.46,z,.05,.046,'838c90')
def trimmings(g,w,i):
 # Copper conduit, meter box and service louvers in the gaps beside an open shop.
 g.box(0,-.068,1.62,w-.02,.124,3.22,'515561')
 g.box(0,-.146,.177,w-.035,.074,.32,'343948')
 if w>1.43:
  g.box(0,-.21,1.58,w-.31,.142,2.87,'232a38')
  g.sign(0,-.29,1.73,min(1.89,w-.43),2.27,'P',i%8,.54)
  g.box(0,-.307,2.98,w-.23,.11,.065,'ffe1b5',1.8)
 elif w>.36:
  for j in (0,1):
   x=(j-.5)*.173
   g.rod((x,-.207,.16),(x,-.207,3.21),.045,['8c989d','b08364'][j],sides=6)
   for z in (.73,1.84,2.58):g.box(x,-.208,z,.106,.127,.04,'323a48')
  g.box(0,-.23,1.31,min(.41,w-.03),.19,.62,'a6a599')
  for j in range(4):g.panel(0,-.33,1.112+.046*j,min(.28,w-.1),.019,DARK)


def winter_strip():
 # Northward view. Bare branches are built in 3-D, with a few bands of snow on the crotches.
 rng=Random(7715);g=G('Avenue')
 for side,yy in [(-1,[13,35,47.2,59.4,71,82.9,103,122,143]),(1,[47,60.9,70.7,84.2,104,125,141])]:
  for y in yy:
   f=g.at(4.43+y*.083+11.96*side,y,.108,1.486)
   f.box(0,0,.014,1.73,.91,.03,'2c3435')
   f.collide(0,0,1.35,.42,.42,2.7)
   for t in range(14):f.pad((t-6.5)*.118,0,.032,.028,.86,'727276')
   k=rng.uniform(-.3,.3);b=(k,0,2.24);f.rod((0,0,.02),b,.132,'433f46')
   f.rod((0,0,.09),(.09*k,0,.28),.174,'363238')
   for j in range(3):
    a=j*2.1+y;dx,dy=cos(a),sin(a)
    p=k+.65*dx,.61*dy,rng.uniform(3.13,3.84);q=k+.88*dx,1.09*dy,rng.uniform(4.01,5.48)
    f.rod(b,p,.082,'4c4648',sides=5);f.rod(p,q,.052,'524549',sides=5)
    f.rod((k,0,2.34),(p[0],p[1],p[2]+.096),.041,'c3c8d4',sides=4)
    for _ in range(3):
     u=rng.uniform(-1.47,1.47)+a
     v=q[0]+.86*cos(u),q[1]+.87*sin(u),q[2]+rng.uniform(.66,1.46)
     f.rod(q,v,.027,'55494b',sides=4)
     for m in (-1,1):
      f.rod(v,(v[0]+rng.uniform(-.71,.71),v[1]+m*.44,v[2]+rng.uniform(.36,.86)),.014,'53474b',sides=3)
 for y in (92.8,174.5,-67.6):
  s=g.at(4.44+.084*y,y,0,-.086)
  for side in [-1,1]:
   s.rod((11.72*side,0,0),(11.72*side,0,7.28),.136,BLUE)
   if y==92.8:s.collide(11.72*side,0,2.1,.31,.31,4.2)
   s.box(5.56*side,0,6.85,6.7,.28,2.04,COLD)
   f=s.at(5.56*side,-.15,0)
   f.sign(0,0,6.89,6.32,1.45,'L',1 if side<0 else 3,.74)
   f.box(0,0,7.92,6.73,.52,.105,'b3c7da',0,'snowbank')
   # Small suspended triplet of stop lights.
   f.box(0,0,5.26,1.48,.28,.46,'272e37')
   for j in (-1,0,1):
    f.box(j*.45,-.151,5.26,.29,.067,.263,'61d6ae' if j==-1 else '142427',2.33 if j==-1 else 0)
    f.box(j*.45,-.202,5.43,.31,.25,.039,'1a2732')
   f.box(0,.12,5.68,.21,.19,.43,'303746')
  for z in (6.27,7.22):s.box(0,.35,z,23.49,.18,.21,'687789')
  for j in range(25):s.rod((j*.92-11.5,.35,6.29),((j+1)*.92-11.5,.35,7.21),.049,'626878',sides=4)
 for y in range(111,245,16):
  for side in (-1,1):
   s=g.at(4.44+y*.084+side*11.73,y,0,0 if side<0 else pi)
   s.box(0,0,4.1,.184,.184,8.2,BLUE)
   s.box(1,0,8.12,2.1,.19,.18,BLUE)
   s.box(2,0,8.1,1.11,.53,.154,'ffedce',3.6)
