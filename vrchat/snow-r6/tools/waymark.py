"""Finished word artwork, not a font. Regenerate with the same OFL font as the atlas."""
from mesh import *
SOURCE=ROOT/'docs'/'Wayfinding.json'
NAMES=['ジャンク通り','中央通り','電気街口']
# sign base, local south-facing label, turn from approaching pedestrian's view
STOPS=[(-60,87,-.085,0,0),(-54.66,145.31,-.09,0,-1),
       (-59.4,169.25,-.09,0,-1),(-77.03,171.22,-.065,0,0),
       (-69.88,282.45,-.063,1,1),(-24.41,285.61,-pi/2-.08,1,1),
       (-30.98,217.36,pi-.07,1,-1),(4.67,210.33,-pi/2-.097,2,1),
       (-6.16,96.5,pi-.083,2,1)]
def make():
 import os,hashlib
 from fontTools.ttLib import TTFont
 from fontTools.pens.basePen import BasePen
 import shapely as sh
 path=Path(os.environ.get('CITY_FONTS','/usr/share/fonts/opentype/noto'))/'NotoSansCJK-Bold.ttc'
 font=TTFont(str(path),fontNumber=0);chars=font.getBestCmap();glyphs=font.getGlyphSet();em=font['head'].unitsPerEm
 original=json.loads((ROOT/'docs/PRINT-tiles.json').read_text())['fonts'][0]
 assert hashlib.sha256(path.read_bytes()).hexdigest()==original['sha256']
 class Outline(BasePen):
  def _moveTo(self,p):self.line=[p]
  def _lineTo(self,p):self.line.append(p)
  def _curveToOne(self,p,q,t):
   a=self.line[-1]
   for f in [.25,.5,.75,1.]:
    self.line.append(tuple(a[i]*(1-f)**3+3*p[i]*f*(1-f)**2+3*q[i]*f*f*(1-f)+t[i]*f**3 for i in range(2)))
  def _closePath(self):
   if len(self.line)>=3:rings.append(sh.LineString(self.line+[self.line[0]]))
 labels={}
 for label in NAMES:
  tris=[]
  for j,ch in enumerate(label):
   rings=[];pen=Outline(glyphs);glyphs[chars[ord(ch)]].draw(pen)
   g=sh.build_area(sh.union_all(rings)).simplify(4.4,preserve_topology=True)
   for t in sh.constrained_delaunay_triangles(g).geoms:
    if t.area<.45:continue
    points=list(sh.orient_polygons(t).exterior.coords)[:3]
    tris.append([[round((j+x/em-len(label)/2)*.183,6),round((y/em-.38)*.183,6)] for x,y in points])
  labels[label]=tris
 SOURCE.write_text(json.dumps({'typeface':'Noto Sans CJK JP Bold','sourceSHA256':original['sha256'],'plates':labels},ensure_ascii=False,separators=(',',':'))+'\n')
def build():
 plates=json.loads(SOURCE.read_text())['plates'];assert list(plates)==NAMES
 D['waymarks']=[]
 for i,(x,y,a,k,direction) in enumerate(STOPS):
  w=.183*len(NAMES[k])+.46
  f=G('WalkSigns%02d'%(i//3),x,y,0,a)
  f.rod((0,0,-.01),(0,0,2.88),.044,'617282',sides=7)
  f.box(0,0,.132,.22,.22,.264,'434a57')
  f.collide(0,0,1.38,.224,.224,2.76)
  f.box(0,0,2.58,w,.116,.41,'203646')
  f.box(0,0,2.818,w+.039,.17,.075,'ebf5fc',0,'snowbank')
  f.panel(0,-.061,2.58,w-.025,.38,'9be6d7',.58)
  f.panel(0,-.064,2.58,w-.05,.353,'0e343b',.15)
  f.panel(-w*.5+.197,-.066,2.58,.247,.247,'bdfbe1',.94)
  f.box(0,-.048,2.782,w+.06,.079,.027,'d7e9e1')
  for t in plates[NAMES[k]]:f.face([(u+.147,-.067,2.58+v) for u,v in t],'ebfff4',1.16)
  for shape in [[(-.02,-.083),(.02,-.083),(.02,.012),(-.02,.012)],[(-.078,.008),(.078,.008),(0,.092)]]:
   def turn(u,v):
    if direction:return direction*v,-direction*u
    return u,v
   pts=[turn(*p) for p in shape]
   f.face([(u-w*.5+.197,-.069,2.58+v) for u,v in pts],'0f343a')
  D['waymarks'].append(dict(position=[x,y],label=NAMES[k],turn=direction))
if __name__=='__main__':make()
