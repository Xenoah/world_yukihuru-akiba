"""East, north, up in metres. Surfaces emitted as flat triangle streams."""
from pathlib import Path
from math import *
from functools import lru_cache
from array import array
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'art'
D=dict(meshes=[],boxes=[],walls=[],roofs=[],spawns=[],vending=[],shops=[],lights=[],views=[],route=[],credits=[])
streams={}
@lru_cache(None)
def rgb(c):
 if isinstance(c,str):return tuple(v/255 for v in bytes.fromhex(c.lstrip('#')))
 return tuple(c)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
 k=hypot(*a)
 return tuple(v/(k or 1) for v in a)
from portrait_layout import REGIONS
def rect(t,i):
 x,y,w,h={'R':(i%2*512,256+i//2*128,512,128),'H':(i%4*1024,i//4*256,1024,256),'V':(i*192,1024,192,1024),'P':(i*512,2048,512,512),'S':(i*512,2560,512,512),'W':(i*512,3072,512,512),'D':(i*320,3584,320,512),'L':(1280+i%2*1408,3584+i//2*256,1408,256)}[t] if t!="A" else REGIONS[i]
 return (x+8)/4096,1-(y+h-8)/4096,(x+w-8)/4096,1-(y+8)/4096
class G:
 def __init__(self,name='Base',x=0,y=0,z=0,a=0,override=None):
  self.name=name;self.x=x;self.y=y;self.z=z;self.a=a;self.c=cos(a);self.s=sin(a);self.override=override
 def pt(self,x,y,z):return self.x+x*self.c-y*self.s,self.y+x*self.s+y*self.c,self.z+z
 def at(self,x=0,y=0,z=0,a=0,name=None,override=None):return G(name or self.name,*self.pt(x,y,z),self.a+a,override or self.override)
 def face(self,pts,col,e=0,mat='solid',uv=(0,0,1,1)):
  q=[self.pt(*p) for p in pts]
  n=unit(cross(sub(q[1],q[0]),sub(q[2],q[0])))
  if n==(0.,0.,0.):return
  m=self.override or mat;k=(self.name,m)
  if k not in streams:streams[k]=array('f')
  out=streams[k];end=(*rgb(col),e)
  u,v,U,V=uv
  a,b,c=(*q[0],*n,u,v,*end),(*q[1],*n,U,v,*end),(*q[2],*n,U,V,*end)
  out.extend(a+b+c)
  if len(q)==4:out.extend(a+c+(*q[3],*n,u,V,*end))
 def box(self,x,y,z,w,d,h,col,emission=0,mat='solid',collide=False):
  X=x+w/2;Y=y+d/2;Z=z+h/2;x0=x-w/2;y0=y-d/2;z0=z-h/2
  q=((x0,y0,z0),(X,y0,z0),(X,Y,z0),(x0,Y,z0),(x0,y0,Z),(X,y0,Z),(X,Y,Z),(x0,Y,Z))
  for f in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(0,3,2,1)):self.face([q[i] for i in f],col,emission,mat)
  if collide:self.collide(x,y,z,w,d,h)
 def collide(self,x,y,z,w,d,h):
  D['boxes'].append(dict(center=self.pt(x,y,z),size=[w,d,h],angle=degrees(self.a)))
 def light(self,x,y,z,col,power=1,radius=6):
  D['lights'].append(dict(position=self.pt(x,y,z),rgb=rgb(col),power=power,radius=radius))
 def panel(self,x,y,z,w,h,col,e=0,mat='solid',uv=(0,0,1,1)):
  self.face([(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],col,e,mat,uv)
 def sign(self,x,y,z,w,h,t,i,emission=1.2):self.panel(x,y,z,w,h,'ffffff',emission,'print',rect(t,i))
 def pad(self,x,y,z,w,d,col,e=0,mat='solid',uv=(0,0,1,1)):
  self.face([(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z)],col,e,mat,uv)
 def rod(self,a,b,radius,col,emission=0,sides=8):
  axis=unit(sub(b,a));u=unit(cross(axis,(0,1,0) if abs(axis[2])>.8 else (0,0,1)));v=cross(axis,u)
  def ring(p):return [tuple(p[j]+radius*(cos(2*pi*i/sides)*u[j]+sin(2*pi*i/sides)*v[j]) for j in range(3)) for i in range(sides)]
  r=ring(a);s=ring(b)
  for i in range(sides):self.face([r[i-1],r[i],s[i],s[i-1]],col,emission)
 def halo(self,x,y,z,w,h,col,e=.32):self.panel(x,y,z,w,h,col,e,'halo')
def save():
 with (OUT/'city.bin').open('wb') as f:
  for (name,material),data in streams.items():
   D['meshes'].append(dict(name=name+'_'+material,material=material,offset=f.tell(),count=len(data)//12))
   data.tofile(f)
 (OUT/'city.json').write_text(json.dumps(D,ensure_ascii=False,separators=(',',':')))
 print('triangles',sum(m['count']//3 for m in D['meshes']),'meshes',len(D['meshes']),'lights',len(D['lights']),'shops',len(D['shops']))

