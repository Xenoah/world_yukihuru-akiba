"""Draw the original night retail atlas. All lengths are atlas pixels. No external images."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageColor,ImageOps
import numpy as np, random, math, os, json, hashlib, functools, re
from fontTools.ttLib import TTFont
BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'Unity/Assets/City/Textures/Print.png'
DOC=BASE/'docs'
FOLDER=Path(os.environ.get('CITY_FONTS','/usr/share/fonts/opentype/noto'))
faces=[FOLDER/('Noto'+s+'.ttc') for s in ('SansCJK-Bold','SansCJK-Regular','SerifCJK-Bold')]
tables=[TTFont(str(p),fontNumber=0) for p in faces]
cmap=[f.getBestCmap() for f in tables]
W='fff8df';Y='ffdf44';O='ff9648';C='42ecff';T='8cf6cc';B='124bc1';K='121938';R='e22b42';P='ff608e'
r=random.Random(204997);img=Image.new('RGB',(4096,4096));rng=np.random.default_rng(1735)
manifest={}
def color(hex):return ImageColor.getrgb('#'+hex) if type(hex)==str else hex
def mix(c,d,a):return tuple(int(v*(1-a)+w*a) for v,w in zip(color(c),color(d)))
def begin(id,rect,base):
 global tile,d,labels,pos,w,h,tid
 tid=id;x,y,w,h=rect;pos=(x,y);tile=Image.new('RGB',(w,h),color(base));d=ImageDraw.Draw(tile)
 labels=[];manifest[id]=dict(x=x,y=y,w=w,h=h,strings=labels)
def finish(gain=.12,led=False):
 # Slight lamp-edge fall-off, optional fixed grid. Keep roughness subtle at distance.
 a=np.asarray(tile).astype('f');y,x=np.ogrid[:h,:w]
 if gain>0:a*=np.maximum(.52,1-gain*((x*2/w-1)**4+(y*2/h-1)**4))[:,:,None]
 if led:a*=np.where((x%5==0)|(y%5==0),.88,1.)[:,:,None]
 a+=np.tile(rng.normal(0,.65,(8,8,1)).round(),(h//8,w//8,1))
 a=a.clip(0,255).astype('uint8')
 a[:8]=a[8];a[-8:]=a[-9];a[:,:8]=a[:,8:9];a[:,-8:]=a[:,-9:-8]
 img.paste(Image.fromarray(a),pos)
def box(x,y,X,Z,c=None,b=0,out=None,t=1):
 if X<x or Z<y:return
 d.rounded_rectangle((x,y,X,Z),radius=b,fill=color(c),outline=color(out),width=t)
def ellipse(x,y,X,Z,c=None,out=None,t=1):d.ellipse((x,y,X,Z),color(c),color(out),width=t)
def line(v,c,t=1):d.line(v,color(c),t,joint='curve')
def poly(v,c):d.polygon(v,color(c))
def ramp(x,y,X,Z,c1,c2,vert=True):
 n=int(Z-y if vert else X-x)+1
 for i in range(n):
  line((x,i+y,X,i+y) if vert else (x+i,y,x+i,Z),mix(c1,c2,i/max(1,n-1)))
@functools.lru_cache(maxsize=96)
def font(i,s):return ImageFont.truetype(str(faces[i]),s,index=0)
@functools.lru_cache(maxsize=1240)
def mask(txt,ww,hh,face,stroke):
 assert all(ord(c) in cmap[face] for c in txt),txt
 f=font(face,max(26,min(205,int(hh*1.22))));a,b,c,e=f.getbbox(txt,stroke_width=stroke)
 m=Image.new('L',(c-a,e-b));ImageDraw.Draw(m).text((-a,-b),txt,font=f,stroke_width=stroke,fill=255)
 return m.crop(m.getbbox()).resize((ww,hh),Image.Resampling.LANCZOS)
def text(txt,x,y,ww,hh,c,face=0,stroke=0,shadow=None,glow=None):
 if txt not in labels:labels.append(txt)
 m=mask(txt,int(ww),int(hh),face,stroke);x=int(x);y=int(y)
 if glow:
  M=ImageOps.expand(m,32)
  for blur in (17,5):
   tile.paste(color(glow),(x-32,y-32,x+ww+32,y+hh+32),M.filter(ImageFilter.GaussianBlur(blur)))
 if shadow:tile.paste(color(shadow),(x+5,y+6,x+5+ww,y+6+hh),m)
 tile.paste(color(c),(x,y,x+ww,y+hh),m)
def screen(offset,accent):
 for x in range(22,1010,16):
  y=offset+int(15*math.sin(x/46))
  line((x,offset+20,x,y),accent,5)
def screws():
 for x in (16,w-17):
  for y in (16,h-17):
   ellipse(x-4,y-4,x+4,y+4,'768a96','c7d1c8')
   line((x-2,y-1,x+2,y+1),'273035')
# Wording in the same index refers to the same merchandise type on both sign orientations.
# Main copy, side copy, upright copy, large background, text, accent, type style.
messages=[
 ('電子部品','抵抗・端子','電子部品','db2e32',W,Y,0),
 ('音響機器','試聴室','音響機器','0d2233','e5ffff',C,1),
 ('真空管・無線','中古品','真空管','fff0c8','18275a','cc2b33',2),
 ('工具・計測器','精密工具','測定器','1268bd',W,Y,3),
 ('珈琲・軽食','二階席','珈琲店','351f2a','ffdba0','ff9761',2),
 ('中古カメラ','買取受付','中古写真機','224e42','fffad9',T,0),
 ('基板製作','少量対応','基板加工','132e47',T,'4adba5',1),
 ('模型・工作','塗装用品','模型工作','ffce2e','242938','bc253b',3),
 ('映像機器','展示中','映像機器','642690',W,'ffa6eb',1),
 ('修理受付','見積相談','修理受付','ffefc5','ce2735','2046a2',3),
 ('照明・電球','交換部品','照明器具','1091aa',W,'fff9b1',0),
 ('麺類・定食','食券制','定食','9f242d','ffebbb','ffc05d',2),
 ('自作部品','組立相談','組立部品','1b2652',W,'fd607c',1),
 ('古本・雑誌','専門書','古書','e5dfc3','242c33','915042',2),
 ('配線材料','量り売り','配線材料','2078a4',W,'90ffe3',0),
 ('遊技場','三階','遊技場','df395b',W,Y,3)]
def head(i,a,b,v,bg,fg,accent,style):
 begin('H'+str(i),(i%4*1024,i//4*256,1024,256),bg)
 if style==0:
  box(27,32,196,224,accent,9)
  for n,ch in enumerate(b.replace('・','')):
   if len(b.replace('・',''))==4:
    text(ch,43+n%2*74,51+n//2*85,62,66,bg)
   else:text(ch,44+46*n,93,40,69,bg)
  text(a,236,48,742,157,fg,0,2,'20244a')
  for y in (22,231):line((224,y,995,y),fg,4)
 elif style==1:
  ramp(0,0,w,h,mix(bg,K,.35),bg);screen(195,mix(accent,bg,.51))
  line((17,29,790,29,809,48,995,48),accent,4)
  text(a,46,53,712,140,fg,0,0,None,accent);box(795,70,983,175,accent,8)
  text(b,811,95,155,52,bg)
  for j in range(14):box(798+j*13,187,806+j*13,199,accent)
 elif style==2:
  box(18,19,1005,236,None,8,accent,4);box(27,28,996,226,None,4,accent,1)
  text(a,68,57,690,132,fg,2,1)
  box(802,61,947,195,None,7,accent,4)
  for j,s in enumerate(b):text(s,817+j*(117//len(b)),85,108//len(b),78,accent,2)
 else:
  poly([(765,0),(1024,0),(1024,256),(712,256)],accent)
  for j in range(3):poly([(681+20*j,252),(692+20*j,252),(746+20*j,0),(735+20*j,0)],accent)
  text(a,41,46,637,157,fg,0,3)
  text(b,787,80,185,87,K if accent in (Y,T) else W)
 screws();finish(.14,style==1)
 begin('V'+str(i),(256*i,1024,256,1024),bg)
 if style==0:
  box(16,16,239,1007,None,4,fg,4)
  box(29,30,226,125,accent);text(b,44,54,167,48,bg)
  top=145
 elif style==1:
  box(17,17,238,1006,None,18,accent,6)
  for j in range(8):box(44+j*22,44,56+j*22,73,accent,3)
  top=91
 elif style==2:
  for q in (18,26):box(q,q,255-q,1023-q,None,7,accent,2)
  box(80,62,175,142,None,4,accent,4)
  text(b,90,78,75,45,accent,2)
  top=157
 else:
  for j in range(3):poly([(16+j*80,32),(78+j*80,32),(48+j*80,94),(j*80-14,94)],accent)
  top=119
 n=len(v);step=(977-top)//n
 for j,ch in enumerate(v):
  hh=min(step-14,223);ww=150 if style==2 else 167
  text(ch,128-ww//2,top+j*step+(step-hh)//2,ww,hh,fg,2 if style==2 else 0,1 if style in (1,2) else 2,K if style==0 else None,accent if style==1 else None)
 screws();finish(.15)
for i,p in enumerate(messages):head(i,*p)

# Square illustrated panels. All silhouettes are assembled from original geometry.
themes=[
 ('試聴できます','高音質・密閉型','1c2250','0a235d','21faeb','dbfeff'),
 ('超広角','交換レンズ','df4129','ff972d','ffe391','ffffff'),
 ('低音再生','二層構造','285653','0d1930','7dffe0','fffbdf'),
 ('真空管','整備・調整','281d29','66312e','ff943d','ffe8ad'),
 ('設計・試作','両面実装','054471','1c1749','5feaf7','def7ff'),
 ('入力機器','配列・打鍵感','b12d72','5f218d','ffd333','fafeff'),
 ('修理・調整','点検承ります','0b396f','2c57db','ff9388','fef0d0'),
 ('受信機','組立用部品','fdea9b','ffaf42','ee4a2a','232339')]
def poster(i,name,caption,bg,end,acc,fg):
 begin('P'+str(i),(i*512,2048,512,512),bg)
 ramp(0,0,511,511,bg,end)
 # Drafting-paper grid, concentric rings, halftone screen and running marks.
 for x in range(22,512,26):
  for y in range(22,512,26):box(x,y,x+2,y+2,mix(bg,fg,.3))
 for radius in [127,142,166,205]:
  ellipse(256-radius,262-radius,256+radius,262+radius,None,mix(bg,acc,.53),1)
 for j in range(15):
  line((37,140+j*18,46+int(j%5==0)*14,140+j*18),acc,2)
  line((465,140+j*18,476,140+j*18),acc,2)
 box(32,30,477,34,fg)
 text(name,38,49,min(435,94*len(name)),74,fg,2 if i in [3,7] else 0)
 box(23,425,488,486,acc,4)
 text(caption,50,439,280,31,K,0)
 for j in range(5):poly([(373+j*18,441),(383+j*18,441),(371+j*18,469),(361+j*18,469)],K)
 def cone(x,y,z):
  for ss,cc in [(1,'0f1527'),(.95,'bad1de'),(.92,'344557'),(.85,'080f21'),(.8,'273142'),(.75,'161d29'),(.62,'40495c'),(.55,'273448'),(.47,'1c2338'),(.35,'080c1b'),(.28,'a9c3c8'),(.26,'344961'),(.23,'19202b')]:
   b=ss*z;ellipse(x-b,y-b,x+b,y+b,cc)
  d.arc((x-z*.8,y-z*.8,x+z*.8,y+z*.8),203,309,color(acc),3)
  d.arc((x-z*.56,y-z*.56,x+z*.56,y+z*.56),31,127,'#8a9aaf',2)
 if i==0:
  for width,cc in [(37,'111b38'),(28,acc),(23,'204b6c'),(18,'0f1633')]:
   d.arc((115,146,397,424),170,370,color(cc),width)
  for q in [0,1]:
   x=134+244*q
   box(x-15,263,x+15,351,'87b8d3',6,K,4)
   box(x-11,273,x+11,340,'193552',7)
   box(x+27-116*q,260,x+88-116*q,399,'0a1126',21,'486072',3)
   box(x+37-116*q,266,x+83-116*q,390,'19263a',16)
   for n in range(24):line((x+45-116*q,280+4*n,x+73-116*q,276+4*n),'2b3e54',2)
   ellipse(x-20,275,x+57,380,'43657e',acc,3)
   ellipse(x-11,282,x+48,374,'0a183a','748f9e',2)
   for j in range(9):line((x+4,309+j*6,x+29,304+j*6),'284978',3)
 elif i==1:
  poly([(154,240),(197,176),(330,176),(363,219)],'1b2639')
  box(83,208,425,375,'1b2532',13,K,4);box(92,217,418,278,'d6d2d4',8)
  box(101,191,150,211,'2b3441',4);box(361,191,394,211,'dad8d6',4,'1a2233',4)
  for x in range(107,148,4):line((x,193,x,206),'b6b5bc',1)
  box(354,230,396,254,'09152e',5);ellipse(117,227,139,247,acc,'2c2732',3)
  cone(253,287,110)
  ellipse(219,253,287,321,'083355');ellipse(227,263,277,310,'102138','507c8d',2)
  ellipse(234,264,249,277,'9dfaee');ellipse(241,286,245,290,W)
 elif i==2:
  for x,y in ((129,167),(254,147)):
   poly([(x,y),(x+137,y),(x+167,y+22),(x+128,y+27)],'8892a2')
   poly([(x+137,y),(x+167,y+22),(x+167,y+221),(x+137,y+246)],'09131a')
   box(x,y,x+137,y+245,'23283a',8,'9aa59a',3);cone(x+68,y+51,36);cone(x+68,y+161,62)
 elif i==3:
  for x,y in [(115,200),(314,200),(215,148)]:
   for rad in (4,13,21):box(x-rad,y-rad,x+87+rad,353+rad,None,44,mix(end,acc,.57-rad*.018),3)
   box(x,y,x+86,386,'723b2f',43,'ffc975',3)
   box(x+8,y+12,x+78,359,'391c23',35)
   for j in [19,37,49,67]:line((x+j,y+80,x+j,355),'fff0ae',2)
   for j in [211,230,259,301,333]:
    if j>y+46:box(x+13,j,x+73,j+4,'eb8b2d',2,'491e19')
   for j in range(y+54,329,6):line((x+22,j,x+64,j+4),acc,2)
   line((x+11,y+37,x+11,296),'ffdbc5',3)
   box(x-2,348,x+88,394,'261f32',4,'ffc576',2)
   for j in range(5):box(x+12+j*15,395,x+16+j*15,416,'d6a76e')
 elif i==4:
  box(127,146,387,404,'104e52',11,acc,3)
  for j in range(15):
   x=143+16*j;y=160+j*16;l=r.randint(13,62)
   for edge in [0,1]:
    line((x,155+242*edge,x,155+242*edge+l*(1-2*edge),x+9,155+242*edge+(l+6)*(1-2*edge)),acc,2)
    line((134+242*edge,y,134+242*edge+l*(1-2*edge),y,134+242*edge+(l+6)*(1-2*edge),y+8),Y,2)
    for k in range(2):
     box(174+j*11,185+155*edge,178+j*11,212+155*edge,'99b6bc')
     box(167+155*edge,201+j*10,191+155*edge,205+j*10,'afc5c0')
  box(180,198,334,354,'202739',11,'7b9aaa',3)
  box(195,213,319,337,'171f31',4,'323f53')
  ellipse(203,220,219,236,'575d78')
  for j in range(7):box(209,277+5*j,220+r.randint(34,79),278+5*j,'4a5675')
 elif i==5:
  poly([(109,193),(442,158),(392,346),(57,380)],'292038')
  poly([(104,176),(438,143),(391,330),(57,363)],'c3b1d8')
  for j in range(5):
   for k in range(10):
    if j==4 and 2<k<7:continue
    x=114-j*9+k*31;y=188+j*33-k*3;w1=150 if j==4 and k==2 else 27
    for dx,cc in [(5,'483854'),(0,r.choice([W,W,W,W,'c3efdd',P]) if j!=4 else acc)]:
     poly([(x,y+dx),(x+w1,y+dx-w1*.1),(x+w1-6,y+24+dx-w1*.1),(x-6,y+24+dx)],cc)
    if w1==27:box(x+5,y+7,x+10,y+12,K)
 elif i==6:
  # Bench meter, needle, scale and banana jacks.
  box(105,156,408,397,'15365e',21,'0b1434',6)
  box(111,155,400,383,'ff7660',21,W,3);box(129,168,384,309,'141d36',12)
  box(137,177,376,300,'f7e6c4',6)
  for n in range(41):
   t=math.radians(n*2-130);s=131 if n%5==0 else 141
   line((257+149*math.cos(t),345+149*math.sin(t),257+s*math.cos(t),345+s*math.sin(t)),K if n<31 else R,2)
  line((256,296,302,196),R,4)
  for j in range(4):cone(156+j*65,347,22)
 else:
  line((314,239,441,148),'cfdbdf',5);line((314,241,441,150),K,2)
  box(77,203,439,372,'423b3a',12,'786665',5)
  box(84,210,432,360,'e7d7ae',11)
  box(101,225,413,259,'343445',4)
  for j in range(70):box(110+4*j,233,111+4*j,243+(j%5==0)*6,'dcb884')
  box(311,227,315,255,'ff7049')
  for x in range(113,302,7):
   for y in range(279,349,7):ellipse(x,y,x+4,y+4,'3a3941')
  cone(368,310,42)
 finish(.12)
for i,t in enumerate(themes):poster(i,*t)
def stock(i):
 # Eight display bays. Shelf edges, mounting pegs, numbered drawers, books, cable spools and price cards.
 begin('S'+str(i),(i*512,2560,512,512),'28374a')
 cols,rows=[(10,6),(3,3),(7,5),(4,4),(9,5),(5,4),(11,4),(6,4)][i]
 fill=['2d5062','29283e','96573f','293341','716149','3c663f','4e3446','314b5e'][i]
 metal=['adc4bf','a1a4ba','d8adb0','8c9aac','b9a07e','94bec2','c9897c','b6c9cd'][i]
 tones=['f2cc9b','b89473','c59854','c56144','215d79','94bcb2','bc7b7c','ffdb8d','eedccb','9daabd','9994c4','f57a5b']
 for j in range(rows):
  y=7+int(496*(j+1)/rows)-1;top=8+int(496*j/rows);height=y-top
  ramp(9,top,502,y-8,'101926',fill)
  for jj in range(0,490,12):line((10+jj,top+7,10+jj,y-9),mix('101926',fill,.5))
  for k in range(cols):
   x=13+int(k*486/cols);u=13+int((k+1)*486/cols)-2;ww=u-x;z=y-15
   cc=r.choice(tones);ink=K;mid=(x+u)//2;mate=mix(cc,'0e1c28',.55)
   if i==0:
    box(x,top+3,u,z,mate,3,'0e1720',2);box(x+4,top+7,u-4,z-6,cc,4)
    for n in range(3):line((x+6,top+8+n,u-6,top+8+n),mix(cc,W,n*.2))
    box(mid-14,top+17,mid+14,top+34,'eee8d7')
    text('%02d'%(1+k+10*j),mid-10,top+19,20,12,K)
    box(mid-12,z-17,mid+11,z-8,metal,4,K);line((mid-9,z-11,mid+9,z-11),W)
   elif i==1:
    bottom=top+16
    for n in range(2):
     a=x+2+n*(ww//2);b=a+ww//2-4
     body=r.choice(['483c3d','94735b','bd9780','222434'])
     box(a,bottom,b,z,body,3,K,2);box(a+4,bottom+4,b-4,z-5,'23242c',4)
     for yy,rr in [(bottom+28,20),(z-46,32)]:
      x0=(a+b)//2
      for size,col in [(rr,'181925'),(rr-2,'99a2a5'),(rr-4,'121323'),(rr-5,'555366'),(rr-8,'343346'),(rr//2,'171724'),(rr//3,cc)]:
       ellipse(x0-size,yy-size,x0+size,yy+size,col)
      d.arc((x0-rr,yy-rr,x0+rr,yy+rr),190,296,color('f3eaca'),2)
   elif i==2:
    box(mid-3,top+2,mid+3,top+15,'939c97');box(x+2,top+10,u-2,z,'718696',4,mate,1)
    box(x+2,top+10,u-2,top+28,cc,2);ellipse(mid-2,top+13,mid+2,top+17,'0b1b2a')
    text(['抵抗','接点','端子','金具','部品'][j],x+10,top+19,27,7,ink)
    for n in range(5):
     ax=x+11+n*10;line((ax,top+31,ax,z-3),'dce3d0',2)
     box(ax-3,top+38,ax+3,z-16,r.choice(tones),2)
     for b in range(4):line((ax-3,top+40+5*b,ax+3,top+40+5*b),r.choice([K,R,B,Y,'412526']),2)
    poly([(x+2,top+30),(x+8,top+30),(x+19,z-3),(x+13,z-3)],'aec0c4')
    line((x+6,z-4,u-5,z-4),'cadae0')
   elif i==3:
    yy=z-r.randint(61,83)
    box(x,yy,u,z,cc,5,K,1);box(x+5,yy+5,u-6,z-6,'2b2932',3)
    for q in [0,1]:
     x0=x+27+q*ww//2;yp=yy+20
     box(x0-18,yp-10,x0+18,yp+8,'f6dbab',3,'838784')
     line((x0,yp+7,x0+r.randint(-10,10),yp-8),K,2)
     for g in range(5):box(x0-11+5*g,yp-7,x0-10+5*g,yp-5,K)
    for n in range(7):ellipse(x+7+n*14,z-22,x+17+n*14,z-11,'bdc8c4','4f525b',2)
    for n in range(16):line((x+8+6*n,yy+33,x+8+6*n,z-27),'0f1621',3)
   elif i==4:
    # Single-colour spines, pull tabs and labels.
    a=x
    while a<u-10:
     b=min(u,a+r.randint(9,21));c=r.choice(tones)
     yy=top+r.randint(7,28);box(a,yy,b,z,c,1,K,1)
     for n in range(2):box(a+1,z-8-4*n,b-1,z-6-4*n,mate)
     if b-a>=11:
      box(a+3,yy+7,b-3,yy+30,'ebe1ca')
      for n in range(5):line((a+5,yy+10+4*n,b-4,yy+10+4*n),mate)
     a=b+1
   elif i==5:
    box(x+3,top+11,u-4,z,'218073',4,'c6b074',2)
    for n in range(12):
     xx=x+12+n*6;line((xx,z-3,xx,z-18-n*2,xx-8,z-28-n*2),'bcba67')
     box(xx,z-6,xx+3,z-2,Y)
    for n in range(3):
     yy=top+28+n*22
     box(x+16,yy,x+47,yy+13,'172328')
     for m in range(7):line((x+19+m*4,yy-3,x+19+m*4,yy),W)
     ellipse(x+54,yy,x+70,yy+14,'19202a','cecdac',3)
     box(x+74,yy,x+79,yy+10,'aa8673')
   elif i==6:
    box(x+2,top+10,u,z,cc,3,mate,2)
    box(x+4,top+14,u-2,top+34,K,2)
    for n in range(5):line((x+10,top+18+3*n,u-12,top+18+3*n),metal)
    for n in range(2):
     yy=top+50+n*31
     ellipse(mid-12,yy-12,mid+12,yy+12,K,'d6d4bc',3);ellipse(mid-6,yy-6,mid+6,yy+6,cc)
   else:
    y0=z-44
    for rad in range(38,13,-3):
     ellipse(mid-rad,y0-rad,mid+rad,y0+rad,None,mix(cc,K,.45 if rad%2==0 else .1),3)
    box(mid-7,y0-38,mid+7,y0-13,metal,2,'273643')
    line((mid+7,y0+12,u-14,z-9),cc,3);box(u-19,z-18,u-11,z-4,'b7bdab')
   if i in [0,2,5,6] and (k+1)%4:continue
   box(x+5,y-13,min(x+48,u),y-2,'eee3b4',0,'79534a')
  ramp(9,y-14,501,y-3,metal,mix(metal,K,.36))
  line((12,y-13,502,y-13),W)
  for k in range(cols):
   if i in [0,2,5,6] and (k+1)%2:continue
   x=17+int(k*486/cols);b=r.choice([W,Y,'ffbda4']);box(x,y-13,x+34,y-3,b)
   text(r.choice(['80','120','250','180','680','350','480']) if i not in (1,3) else r.choice(['3800','5200','6800']),x+2,y-12,22,8,K)
   text('円',x+26,y-11,7,7,K)
 box(9,9,14,503,metal);box(498,9,502,503,metal)
 # Warm under-shelf strips and edge occlusion.
 for j in range(rows):
  top=9+int(496*j/rows)
  line((23,top,487,top),r.choice([W,'fce3b5','cae9de']),2)
 finish(.15)
for i in range(8):stock(i)
def interior(i):
 # A deeper room with perspective soffits and lighting, venetian blinds or wire glass.
 lit=['f8d9a4','badfea','c0bcd3','239caa','977052','fe9562','425273','c9ac82'][i]
 cold=mix(lit,'152538',.68)
 begin('W'+str(i),(i*512,3072,512,512),cold)
 cx=r.randint(198,285)
 ramp(9,10,504,500,lit,cold)
 for k in range(10):
  x=(k-2)*96;end=cx+(x-cx)*.43
  line((x,8,end,145),cold,2)
 for k in [11,68,111,137]:line((9,k,503,k),cold,2)
 for k in range(4):
  x=k*164-58
  poly([(x,31),(x+129,31),(x+97,47),(x+6,47)],mix(lit,'ffffef',.75 if i<4 else .3))
  x=x*.6+106
  poly([(x,88),(x+73,88),(x+65,96),(x+7,96)],mix(lit,'ffffef',.6))
 line((8,151,504,151),cold,6)
 for x in (28,305,440):box(x,149,x+35,472,mix(cold,lit,.18))
 for k in range(4):
  x=36+115*k;y=216+r.randint(-24,69);md=mix(cold,K,.42)
  if i in [0,1,5,6]:
   box(x,y,x+89,457,md,2)
   for n in range(3):
    T1=y+12+n*46
    for j in range(7):
     c=mix(lit,r.choice(['1f3862','613438','292f42','134358']),r.uniform(.21,.92))
     box(x+7+j*11,T1+r.randint(2,13),x+15+j*11,T1+36,c)
    line((x,T1+39,x+87,T1+39),mix(md,W,.38),3)
  else:
   box(x,y,x+94,y+78,md,5)
   box(x+4,y+5,x+89,y+73,r.choice([K,cold,'607583','4b6977']))
   box(x+40,y+73,x+50,y+99,md)
   box(x-12,y+99,x+123,478,md)
 for n in range(4):
  x=r.randint(50,459);y=r.randint(360,450)
  box(x-35,y,x+37,520,mix(cold,K,.56),19)
 if i in [0,2,4,7]:
  for y in range(10,[186,0,351,0,460,0,0,232][i],13):
   ramp(11,y,502,y+8,mix(lit,cold,.61),mix(cold,K,.47))
   line((10,y,502,y),mix(lit,cold,.47))
  for x in (48,465):line((x,11,x,502),mix(cold,lit,.42),2)
 if i in (3,6):
  for x in range(-505,1024,46):
   line((x,10,x+499,510),mix(cold,K,.27));line((x,10,x-499,510),mix(cold,K,.27))
 if i in [1,3,5]:
  for j in range(3):
   x=j*163+83;y=142+(j%2)*40
   line((x,22,x,y),'383041',4);ellipse(x-18,y-4,x+18,y+38,'ffdc9c')
   poly([(x-37,y+25),(x-13,y-5),(x+13,y-5),(x+37,y+25)],'28303b')
 tile.paste(tile.filter(ImageFilter.GaussianBlur(2)))
 # Painted reflections behind the glazing, avoiding alpha overdraw.
 film=Image.new('RGB',tile.size,'#22406a');f=ImageDraw.Draw(film)
 for j in range(7):
  x=13+80*j;f.rectangle((x,90+j*6,x+42,346),fill='#304c74')
  for yy in range(98+j*6,337,31):
   f.rectangle((x+7,yy,x+36,yy+12),fill=r.choice(['#8a884c','#1a2040','#4291a9']))
 f.polygon([(352,0),(485,0),(252,512),(130,512)],fill='#6983a2')
 tile.paste(Image.blend(tile,film,.18))
 box(10,10,501,501,None,1,'142636',9);box(19,19,492,492,None,1,'63828c',2)
 if i%3:box(13,114,497,125,'202a3a');line((13,124,502,124),'698699',2)
 if i%2==0:box(248,12,264,502,'182336');line((248,14,248,502),'456171',3)
 finish(.20)
for i in range(8):interior(i)
# Vending cabinet proportions match the raised controls in the 3D model.
def dispenser(i):
 body=['c5513d','306b76','d6c2a6','394967'][i];glare=['fff3cb','e3faff','ffe4b2','ffc993'][i]
 begin('D'+str(i),(i*320,3584,320,512),body)
 ramp(7,0,311,512,mix(body,W,.24),mix(body,K,.29))
 box(16,20,303,281,'212b3a',8,'ffe3b3',1)
 box(22,23,297,268,'fffad5',4,'141a35')
 box(24,29,295,254,glare,3)
 box(32,27,287,35,'fffffa',4)
 for n in (0,1,2):
  y=75+n*74
  ramp(28,y-36,291,y+26,'fff8ce' if n>0 else 'e6fbff',glare)
  # Tins and small bottles use plain colour fields and the beverage category only.
  for j in range(8):
   x=round(8+304*(.15+.1*j));cc=r.choice(['e46233','ffda58','a64f40','2a7863','48b1d1','8bb561','d17985','cd994e'])
   small=r.random()>.6;b=y+16;u=b-(32 if small else 42)
   poly([(x-12,u+2),(x+12,u+2),(x+14,b+3),(x-11,b+3)],mix(glare,K,.25))
   box(x-11,u,x+11,b,cc,4,'8b6d62',1)
   if not small:
    box(x-7,u-5,x+7,u+3,cc,3);box(x-6,u-9,x+6,u-5,'dfd8bf',1,'695d57',1)
   else:box(x-10,u-2,x+10,u,'ffeec1',1,'8a7d71')
   ramp(x-10,u+3,x+9,b-3,mix(cc,W,.38),mix(cc,K,.28),False)
   box(x-7,u+4,x+7,b-6,'f9e1a2',1)
   a=r.choice(['お茶','紅茶','水','果汁','炭酸'] if n==0 else ['お茶','紅茶','珈琲','白湯'])
   for k,c in enumerate(a):text(c,x-5,u+5+k*10,10,9,K)
   line((x-8,u+2,x-8,b-5),'fff2d1')
   line((x-8,b-2,x+8,b-2),'f3eac2')
  box(27,y+17,292,y+39,'493845')
  box(29,y+18,290,y+26,'4997bb' if n==0 else 'd75139')
  for j in range(8):
   x=round(8+304*(.15+.1*j))
   text(r.choice(['120','130','150']),x-8,y+19,15,6,W)
   box(x-11,y+28,x+11,y+37,'2b2c3d',5,'a3a397',1)
   box(x-9,y+29,x+9,y+34,'b6ffff' if n==0 else 'ffe8a2',3)
 for x in [21,298]:line((x,31,x,258),'fffcee',3)
 line((13,284,306,284),mix(body,K,.47),2)
 box(30,299,164,375,'ffecbd',3,'702c28',2)
 text(['温かいお茶','あたたかい','冷・温','お茶と水'][i],40,308,114,28,'a92d2c')
 line((41,343,154,343),'963933',1)
 text('飲み物',48,350,96,16,'773038')
 box(181,296,285,387,'3a383a',8,'c8bc95',2)
 box(188,304,242,327,'172432',4,'736e65',1)
 text('販売中',195,310,41,11,'ffa453')
 ellipse(251,303,278,330,'b5ab94','151c30',2);line((264,309,264,324),'1c1423',4)
 box(192,338,267,357,'716864',3,'141723',3);line((198,345,259,345),'142331',4)
 box(196,359,238,367,'2f3045',4);box(201,361,236,365,'9ce1ad',2)
 text('返却',241,363,24,10,W)
 box(49,414,270,471,'323038',8,'d4c4ae',2)
 ramp(60,424,259,460,'151627','4a3e3b')
 line((61,426,258,426),'a39582')
 text('取出口',134,437,54,14,'f8d5a0')
 for x in range(58,265,6):line((x,478,x,493),mix(body,K,.52),3)
 screws();finish(.13)
for i in range(4):dispenser(i)
for i,(main,small) in enumerate([('電気街口','出入口'),('中央通り','大通り'),('高架下','歩道'),('路地案内','道順')]):
 bg=['173447','264d56','312f36','564c41'][i]
 acc=[T,'e1e2c3','e7c274','ffbd91'][i]
 begin('L'+str(i),(1280+i%2*1408,3584+i//2*256,1408,256),bg)
 box(19,19,1388,236,None,12,acc,3);box(46,48,285,207,acc,7)
 text(small,71,84,190,81,bg)
 text(main,356,50,747,151,W)
 for x in range(1160,1341,15):line((x,71,x,177 if x%3==0 else 157),acc,3)
 text('%02d'%(i+1),1180,183,125,33,W)
 screws();finish(.10)
# Reuse the entire unused H4 tile for the four new indoor signs.
del manifest['H4']
for i,(title,bg,fg) in enumerate([('のりば','202d3e','ffdb67'),('電気街口','173141','95efd4'),('秋葉原','243647','fcf7ee'),('構内売店','6f3829','ffe6b0')]):
 begin('R'+str(i),(512*(i%2),256+(i//2)*128,512,128),bg)
 box(12,12,499,115,None,3,fg,2)
 if i==0:
  box(22,22,116,105,fg,5);text('01',37,36,63,54,bg,0)
  text(title,146,30,250,66,W)
  line((419,39,453,64,419,91),fg,12)
 elif i==1:
  line((58,38,29,64,58,92),fg,11)
  text(title,93,30,339,65,W)
 elif i==2:
  text(title,110,23,292,65,W);line((29,99,481,99),fg,4)
  for u in (60,450):ellipse(u-8,91,u+8,107,fg)
 else:
  text(title,80,27,350,73,fg,2)
  for x in (41,468):line((x,27,x,101),fg,5)
 finish(.1)
import portrait_layout
portrait_layout.paste(img,manifest)
begin('A5',portrait_layout.REGIONS[5],'281c3c')
ramp(0,0,703,255,'682845','252449')
box(18,18,685,237,None,17,'fbb260',3)
for i in range(7):
 for x in [42,660]:ellipse(x-4,36+i*30,x+4,44+i*30,'ffd373')
text('冬の電気街',75,57,554,138,'fff1c5',2,shadow='742645',glow='fa6e37')
finish(.09)
assert len(manifest)==73
coverage=np.zeros((4096,4096),dtype='uint8')
for id,m in manifest.items():
 x,y,w,h=map(m.get,('x','y','w','h'));coverage[y:y+h,x:x+w]+=1
 for s in m['strings']:assert re.fullmatch('[0-9ぁ-んァ-ン一-龥・]+',s),s
assert coverage.min()==coverage.max()==1
OUT.parent.mkdir(exist_ok=True,parents=True)
img.save(OUT,compress_level=6)
report={'image':OUT.name,'size':[4096,4096],'mode':'sRGB opaque, no alpha','source':'Original Python procedures and typesetting, glyphs via installed OFL fonts','basis':'pixel x right, y down, inset 8 pixels from all sides','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'fonts':[{'font':f['name'].getDebugName(6),'version':f['name'].getDebugName(5).split(';')[0],'copyright':f['name'].getDebugName(0),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for f,p in zip(tables,faces)],'tiles':manifest}
(DOC/'PRINT-tiles.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
img.resize((2048,2048),Image.Resampling.LANCZOS).save(DOC/'PRINT-sheet.jpg',quality=94,subsampling=0)
print(len(manifest),'inked panels, atlas pixels covered exactly once, all codepoints present, output SHA-256',report['sha256'])

