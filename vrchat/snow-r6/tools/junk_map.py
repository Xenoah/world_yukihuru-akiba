"""Draw the r6 walking map from scene geometry and independently stored source layers.

Run python tools/junk_map.py after the city and walking checks have been regenerated.
Set CITY_FONTS to a directory with the Noto CJK collections if necessary. No tiles,
web calls, transport graphics or name tags are used. Output is a rendered work.
"""
from pathlib import Path
from functools import lru_cache
from math import cos,sin,radians,dist,hypot
from hashlib import sha256
import argparse,os,json
from PIL import Image,ImageDraw,ImageFont,PngImagePlugin
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
FONTROOT=Path(os.environ.get('CITY_FONTS','/usr/share/fonts/opentype/noto'))
STEM='Akihabara-r6-Map'
W,H,S=2050,2320,2
INK='#071522'
DARK='#0c1d2d'
MUTED='#afc3d3'
WHITE='#f4f6ea'
SUBTLE='#8bafc8'
RULE='#304d62'
GOLD='#ffc562'
MINT='#5af0d0'
LILAC='#f19cc9'
SKY='#90cdff'
ICE='#bdeaff'
ROSE='#ff9377'
BLDG='#335268'
PLATEAU='#87aabd'
BOUNDARY=[(-95.,-51.),(160.5,-51.),(160.5,108.),(52.,108.),(52.,300.),(-95.,300.)]
INPUTS=('art/city.json','art/city.bin','geo/osm/extension.json','geo/osm/roads.json',
        'geo/osm/routes.json','geo/plateau/buildings.json','checks/walk.json','checks/station.json')


def read(name):return json.loads((ROOT/name).read_bytes())
def digest(path):
    result=sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):result.update(chunk)
    return result.hexdigest()
def length(path):return sum(dist(p[:2],q[:2]) for p,q in zip(path,path[1:]))
def coords(*v):return tuple(round(s*S) for s in v)
def deck(w,h,col):return Image.new('RGB',(w*S,h*S),col)

@lru_cache(None)
def font(n,style='bold'):
    stem={'bold':'NotoSansCJK-Bold','regular':'NotoSansCJK-Regular','serif':'NotoSerifCJK-Bold'}[style]
    return ImageFont.truetype(str(FONTROOT/(stem+'.ttc')),n*S,index=0)

def txt(d,x,y,text,n=27,col=WHITE,anchor='lm',style='bold',halo=0,maxwidth=None):
    f=font(n,style)
    if maxwidth is not None:
        while f.getlength(text)>maxwidth*S:
            n-=1
            if n<16:raise ValueError(text)
            f=font(n,style)
    d.text(coords(x,y),text,font=f,anchor=anchor,fill=col,
           stroke_width=round(halo*S),stroke_fill=INK)

def stroke(d,p,c,w):
    d.line([coords(*q) for q in p],fill=c,width=max(1,round(w*S)),joint='curve')

def rect(d,x,y,u,v,c=None,edge=None,r=0,w=1):
    d.rounded_rectangle(coords(x,y,u,v),round(r*S),fill=c,outline=edge,width=max(1,round(w*S)))

def dot(d,p,r,c,edge=INK,w=2):
    x,y=p
    d.ellipse(coords(x-r,y-r,x+r,y+r),fill=c,outline=edge,width=max(1,round(w*S)))

def polygon(d,points,c,edge=None,width=1):
    d.polygon([coords(*q) for q in points],fill=c,outline=edge,width=max(1,round(S*width)))

def dashed(d,p,c,w,dash=10,space=6):
    phase=0.
    for (x,y),(u,v) in zip(p,p[1:]):
        L=hypot(u-x,v-y)
        if L<1e-6:continue
        t=0.
        while t<L-1e-6:
            painted=phase<dash
            step=min(L-t,(dash if painted else dash+space)-phase)
            if painted:
                stroke(d,[(x+(u-x)*j/L,y+(v-y)*j/L) for j in (t,t+step)],c,w)
            t+=step
            phase+=step
            if phase>=dash+space-1e-6:phase=0.
            elif abs(phase-dash)<1e-6:phase=float(dash)

def square(b):
    x,y,_=b['center'];w,l,_=b['size'];a=radians(b.get('angle',0))
    return [(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
            for u,v in [(-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2)]]

def chain(legs):
    path=[]
    for leg in legs:
        assert leg['passed'] and len(leg['path'])>=2,leg['leg']
        pts=[p[:2] for p in leg['path']]
        if path and dist(path[-1],pts[0])>=.002:raise ValueError('Discontinuous route: '+leg['leg'])
        path+=pts[1:] if path else pts
    return path

class Sources:
    """Keep the ODbL lines, CC BY footprints and rendered scene distinct."""
    def __init__(self):
        self.inputs={name:digest(ROOT/name) for name in INPUTS}
        self.c=read('art/city.json')
        self.ext=read('geo/osm/extension.json')
        self.roads=read('geo/osm/roads.json')
        self.ways={r['id']:r['line'] for r in self.roads}
        self.refs=read('geo/osm/routes.json')
        self.survey=read('geo/plateau/buildings.json')
        self.walk=read('checks/walk.json')
        self.station=read('checks/station.json')
        self.paths={key:chain(self.walk['paths'][key]) for key in ('route','junk','cut')}
        self.paths['station']=[p[:2] for p in self.c['station_walk']]
        self.steps=sum(b[2]-a[2]>.1 for a,b in zip(self.c['station_walk'],self.c['station_walk'][1:]))
        self.validate()
        self.viaduct,self.tracks=self.project_rail()

    def validate(self):
        c=self.c
        assert self.walk['passed'] and self.station['summary']['passed']
        assert self.walk['city_sha256']==self.station['city_sha256']==self.inputs['art/city.json']
        assert self.walk['visual_geometry']['city_bin_sha256']==self.station['city_bin_sha256']==self.inputs['art/city.bin']
        assert c['walk_bounds']==[-95,-51,160.5,300]
        shape=[tuple(p[:2]) for p in c['walk_ring']]
        if shape[0]==shape[-1]:shape.pop()
        assert len(shape)==len(BOUNDARY) and set(shape)==set(BOUNDARY)
        self.boundary=shape+[shape[0]]
        p=self.paths
        assert self.refs['walk']['line']==[v[:2] for v in c['route']]
        assert self.ext['cut']==[v[:2] for v in c['cut']]
        assert self.ext['loop'][7]==self.ways[23260460][5]==self.ways[376220313][1]
        assert self.ext['loop'][11:19]==self.ext['junk'][1:]
        assert self.ext['cut']==[self.ext['loop'][i] for i in (16,23)]
        assert self.steps>0
        assert dist(p['route'][-1],self.ext['loop'][0])<.002
        assert dist(p['junk'][0],p['junk'][-1])<.002 and dist(p['junk'][0],p['route'][-1])<.002
        assert all(min(dist(x,q) for q in p['cut'])<.002 for x in self.ext['cut'])
        assert self.ext['loop']==[v[:2] for v in c['junk']]
        assert length(self.ext['cut'])>38 and length(self.ext['junk'])>126

    def project_rail(self):
        # Read actual exported girder vertices. Their XY extent is independent
        # of train animation. Clip later at the map edge.
        raw=np.memmap(ROOT/'art/city.bin',dtype='<f4',mode='r').reshape(-1,12)
        sections=[]
        self.ribbons=[];self.crossings=[]
        for m in self.c['meshes']:
            i=m['offset']//48
            a=raw[i:i+m['count'],:3]
            if m['name'].startswith('Beam'):sections.append(a[a[:,2]>6,:2])
            if m['name'].startswith('Road') and m['material']=='asphalt':
                self.ribbons.extend(a[:,:2].reshape(-1,3,2).tolist())
            if m['name'].startswith('Pavement_Crossings'):
                t=a.reshape(-1,3,3)
                self.crossings.extend(t[(np.abs(t[:,:,2]-.031)<1.e-5).all(axis=1),:,:2].tolist())
        assert self.ribbons and self.crossings and sections
        rail=np.vstack(sections)
        u=np.array(self.c['train']['vector'][:2],float)
        u=u/np.linalg.norm(u);v=np.array([-u[1],u[0]])
        X,Y=rail@u,rail@v
        def point(x,y):return tuple(u*x+v*y)
        lo,hi=X.min(),X.max()
        y0,y1=Y.min(),Y.max()
        body=[point(x,y) for x,y in [(lo,y0),(hi,y0),(hi,y1),(lo,y1)]]
        axes=[[point(x,(y0+y1)*.5+d) for x in (lo,hi)] for d in (-2.06,2.06)]
        return body,axes


class Plan:
    def __init__(self,src,w,h,center,scale,detail=False):
        self.w,self.h,self.scale,self.detail=w,h,scale,detail
        self.image=deck(w,h,DARK)
        self.d=ImageDraw.Draw(self.image)
        self.data=src
        self.P=lambda p:(w/2+(p[0]-center[0])*scale,h/2-(p[1]-center[1])*scale)
        self.bounds=(center[0]-w/2/scale,center[1]-h/2/scale,
                     center[0]+w/2/scale,center[1]+h/2/scale)
        self.base()

    def visible(self,path):
        x0,y0,x1,y1=self.bounds
        return (min(p[0] for p in path)<=x1+4 and max(p[0] for p in path)>=x0-4 and
                min(p[1] for p in path)<=y1+4 and max(p[1] for p in path)>=y0-4)

    def line(self,path,c,w,*dash):
        pts=[self.P(p) for p in path]
        if dash:dashed(self.d,pts,c,w,*dash)
        else:stroke(self.d,pts,c,w)

    def shape(self,path,c,edge=None,w=1):
        polygon(self.d,[self.P(p) for p in path],c,edge,w)

    def base(self):
        src=self.data;c=src.c;d=self.d;detail=self.detail
        self.shape([(-95,-51),(160.5,-51),(160.5,108),(-95,108)],'#122a3d')
        self.shape([(-95,108),(52,108),(52,300),(-95,300)],'#102d3a')
        # Thin context lines are extracted ways. Estimated carriageway widths
        # from the source renderer are deliberately not used to draw boundaries.
        for ring in src.ribbons:
            if self.visible(ring):self.shape(ring,'#42687a' if detail else '#284959')
        for b in c['boxes']:
            x,y,z=b['center'];w,l,h=b['size']
            if not .08<z+h/2<.112 or max(w,l)<2:continue
            pts=square(b)
            if self.visible(pts):self.shape(pts,'#324f5f')
        for ring in src.crossings:
            if self.visible(ring):self.shape(ring,'#98b3c5')
        for r in src.roads:
            line=r['line']
            if not self.visible(line) or r['kind']=='rail':continue
            minor=r['kind'] in ('steps','path','footway')
            self.line(line,'#2c4657' if minor else '#3b5869',1.2 if minor else 2.2)
        # Model ground silhouettes include the shop cut-ins formed in the walls.
        # Roof projections are retained as context beneath those silhouettes.
        for ring in c['roofs']:
            if self.visible(ring):self.shape(ring,'#233c50','#29485c',1)
        for ring in c['walls']:
            if self.visible(ring):self.shape(ring,BLDG,'#50738a',1.4)
        if not detail:
            self.shape(src.viaduct,'#294257','#7a94ad',1.5)
            for track in src.tracks:self.line(track,'#97adbb',1.6)
            for b in c['boxes']:
                if abs(b['center'][2]+b['size'][2]/2-8.28)<.00001:self.shape(square(b),'#4b617f','#87a9c4',1)
        else:
            # Small ground features in the zooms are fixtures from the scene,
            # filtered to avoid showing overhangs as barriers.
            for b in c['boxes']:
                x,y,z=b['center'];w,l,h=b['size']
                if z+h/2<.24 or z-h/2>1.75 or max(w,l)>9:continue
                footprint=square(b)
                if self.visible(footprint):self.shape(footprint,'#44647a','#5d8091',.9)
        # Difference between original building shell and edited floors remains
        # visible. Keep original outlines physically aligned at all magnifications.
        for b in src.survey:
            ring=b['ring']
            if self.visible(ring):
                self.line(ring+[ring[0]],PLATEAU if detail else '#7091a5',1.4 if detail else 1.05)
        pitch=10 if detail else 50
        for a in range(-200,400,pitch):
            self.line([(a,-115),(a,350)],'#2c4b5e',.85,3,5)
            self.line([(-200,a),(250,a)],'#2c4b5e',.85,3,5)
        if not detail:
            self.line(src.boundary,INK,7)
            self.line(src.boundary,'#e0e8e9',2.5)
            for a,b in [((-95,108),(52,108)),((52,108),(160.5,108))]:
                self.line([a,b],INK,7)
                self.line([a,b],SKY,3.2,14,7)
            self.line([(-95,108),(-95,300),(52,300),(52,108)],GOLD,3.1)
            for a,b in zip(src.boundary,src.boundary[1:]):
                p,q=self.P(a),self.P(b);L=dist(p,q)
                for h,k in ((p,q),(q,p)):
                    stroke(d,[h,tuple(h[j]+(k[j]-h[j])*20/L for j in (0,1))],GOLD if h[1]<self.P((0,108))[1] else WHITE,6)
        if not detail:
            for p in c['shops']:dot(d,self.P(p),6.8,'#ffad87',INK,2)
            for key,col,w in [('route',MINT,8),('station',LILAC,6)]:
                self.line(src.paths[key],INK,w+5)
                self.line(src.paths[key],col,w)
            for p in (src.paths['station'][-1],src.paths['route'][0]):
                dot(d,self.P(p),8.4,WHITE,INK,2)
        # A detailed cyan centre line lies over the wider tested route. If
        # the collider-aware route deviates from the data, both remain visible.
        for key,col in [('junk',GOLD),('cut',ROSE)]:
            path=src.paths[key];lw=(14 if detail else 8.5) if key=='junk' else (12 if detail else 7.5)
            self.line(path,INK,lw+5)
            self.line(path,col,lw)
        source_lines=[src.ext['junk'],src.ext['cut']]
        if detail:
            source_lines.extend(src.ways[k] for k in (23260460,376220313,41519045,46982270,41260712,228766720,437407922,550637362))
        else:
            source_lines.extend((src.refs['walk']['line'],src.ext['loop'][:12],src.ext['loop'][18:-1]))
        for path in source_lines:
            if self.visible(path):
                self.line(path,INK,5 if detail else 3.2,9 if detail else 6,7 if detail else 7)
                self.line(path,ICE,2.5 if detail else 1.5,9 if detail else 6,7 if detail else 7)
        for point in (src.ext['junk'][0],src.ext['junk'][-1],*src.ext['cut'],
                    src.ways[41519045][2],src.ways[41260712][7],src.ways[41260712][9],
                    src.ways[376220313][1],src.ways[321403305][2]):
            if self.visible([point]):
                dot(d,self.P(point),8.5 if detail else 6.6,INK,ICE,2.3)
                dot(d,self.P(point),3.6 if detail else 2.7,WHITE,None)
        rect(d,0,0,self.w-.5,self.h-.5,None,RULE,0,2)

    def arrow(self,a,b,color,t=.5,size=10):
        p,q=self.P(a),self.P(b);u,v=((q[i]-p[i])/dist(p,q) for i in (0,1))
        x,y=(p[i]+(q[i]-p[i])*t for i in (0,1))
        def points(s):
            return [(x+(du*u-dv*v)*s,y+(du*v+dv*u)*s) for du,dv in ((1.3,0),(-.87,.91),(-.46,0),(-.87,-.91))]
        polygon(self.d,points(size+3),INK);polygon(self.d,points(size),color)

    def label(self,p,s,col=WHITE,n=26):
        txt(self.d,*self.P(p),s,n,col,'mm',halo=4)

    def call(self,target,pos,label,col=WHITE,n=26):
        d=self.d;x,y=self.P(pos);a,b=self.P(target)
        w=font(n).getlength(label)/S+29
        seg=min(max(a,x-w/2+7),x+w/2-7),min(max(b,y-n*.76+6),y+n*.76-6)
        stroke(d,[(a,b),seg],INK,6);stroke(d,[(a,b),seg],col,2)
        dot(d,(a,b),5,col,INK,1.5)
        rect(d,x-w/2,y-n*.77,x+w/2,y+n*.77,INK,col,6,1.4)
        txt(d,x,y-1,label,n,col,'mm')

    def bar(self,x,y,m):
        w=m*self.scale
        rect(self.d,x-12,y-40,x+w+12,y+12,INK,None,4)
        for i in range(4):
            rect(self.d,x+w*i/4,y-7,x+w*(i+1)/4,y,WHITE if i%2==0 else '#57768c',WHITE)
        txt(self.d,x,y-25,'0',19);txt(self.d,x+w,y-25,str(m)+' m',20,WHITE,'rm')

def key(d,x,y,src):
    # Occupy the part east of the added walking zone, leaving all of its
    # western, eastern and northern edges visible at their true coordinates.
    rect(d,x,y,x+474,y+812,INK,RULE,12,2)
    txt(d,x+29,y+48,'歩行検査の経路',31)
    for j,(k,col,name,number) in enumerate((
            ('route',MINT,'駅前から裏路地',True),('junk',GOLD,'北部周回',True),
            ('cut',ROSE,'東西の抜け道',True),('station',LILAC,'改札からホーム',False))):
        Y=y+119+58*j
        stroke(d,[(x+29,Y),(x+75,Y)],col,7)
        dot(d,(x+52,Y),7.5,col,INK,1)
        txt(d,x+92,Y,name,25)
        value=f'{length(src.paths[k]):.1f} m' if number else f'{src.steps} 段'
        txt(d,x+446,Y,value,25,col,'rm')
    stroke(d,[(x+28,y+329),(x+446,y+329)],RULE,2)
    txt(d,x+29,y+375,'地図とモデル',30)
    for i,label in enumerate(['OSM の道路・歩道','地図上の主な交点','PLATEAU の建物外形','モデルの建物・設備','北側の路面モデル','売場の位置']):
        Y=y+437+i*50
        if i==0:dashed(d,[(x+29,Y),(x+75,Y)],ICE,3,8,6)
        if i==1:
            dot(d,(x+52,Y),10,INK,ICE);dot(d,(x+52,Y),3.5,WHITE,None)
        if i==2:rect(d,x+31,Y-10,x+73,Y+10,None,PLATEAU,0,2)
        if i==3:rect(d,x+31,Y-10,x+73,Y+10,BLDG,'#52768d',0,1)
        if i==4:rect(d,x+31,Y-10,x+73,Y+10,'#42687a')
        if i==5:dot(d,(x+52,Y),8,'#ffad87',INK,1)
        txt(d,x+92,Y,label,25,MUTED,style='regular')
    stroke(d,[(x+28,y+725),(x+446,y+725)],RULE,2)
    txt(d,x+27,y+767,'道路の幅には推定値を含みます。',23,ICE,style='regular',maxwidth=422)


def overall(src):
    p=Plan(src,1250,1740,(32.75,124.5),4.54)
    d=p.d
    path=src.ext['loop']
    for i in (1,3,12,17,19,22,25,28,34,37):
        if dist(path[i],path[i+1])>12:p.arrow(path[i],path[i+1],GOLD,size=8.1)
    route=src.c['route']
    for i in (7,10,11,18,21):
        if dist(route[i],route[i+1])>18:p.arrow(route[i],route[i+1],MINT,size=8.2)
    for x,y,t in [(-85.1,235,'ジャンク通り'),(34,223,'中央通り')]:
        for i,ch in enumerate(t):
            p.label((x,y-i*7.3),ch,GOLD if x<0 else WHITE,28)
    # Main labels anchor to the actual points in the source layers.
    p.label((-45.5,278.8),'北の角',WHITE,23)
    p.label((-50,249.5),'抜け道',ROSE,24)
    a,b=src.ways[23260460][6:8]
    p.call(tuple((i+j)*.5 for i,j in zip(a,b)),(-25,140),'神田明神通り',WHITE,24)
    p.call(path[0],(-25.45,77.2),'旧終点',GOLD,26)
    p.call(route[20],(-77.8,60.0),'裏路地',MINT,26)
    p.call(route[15],(13.8,61.4),'高架下',MINT,26)
    p.call(src.paths['route'][0],(114.3,62),'電気街口',MINT,28)
    p.call((70.0,19.34),(67.2,46.5),'鉄道高架',SKY,25)
    p.call(src.paths['station'][-1],(136.9,-25.6),'ホーム',LILAC,26)
    p.call(route[9],(74.7,-28.4),'駅前',MINT,26)
    p.label((105.5,99.7),'旧街区の北端　原点から北へ 108 m',SKY,23)
    # A high-contrast crosshair and name mark the model origin precisely.
    u,v=p.P((0,0))
    for dx,dy in ((1,0),(0,1)):
        stroke(d,[(u-dx*12,v-dy*12),(u+dx*12,v+dy*12)],INK,6)
        stroke(d,[(u-dx*12,v-dy*12),(u+dx*12,v+dy*12)],WHITE,2.2)
    p.label((-12,-4.5),'原点',WHITE,22)
    p.bar(62,1687,50)
    # Matching A and B tags point from the overview to the two close-ups.
    for x,y,k in ((-10.2,266,'A'),(-84.3,154,'B')):
        q=p.P((x,y))
        dot(d,q,22,GOLD,INK,3);txt(d,q[0],q[1]-2,k,25,INK,'mm')
    key(d,748,75,src)
    for x,y,msg,col in [(47,33,'北側の延長　147 × 192 m',GOLD),(1185,1682,'旧街区　255.5 × 159 m',WHITE)]:
        txt(d,x,y,msg,23,col,'lm' if x==47 else 'rm',halo=4)
    return p.image


def close_north(src):
    p=Plan(src,630,710,(-48,250.8),7.82,True)
    ref=src.ext['loop']
    for i in (17,19,21,24,25):
        p.arrow(ref[i],ref[i+1],GOLD,.5,9.5)
    p.call(ref[18],(-78.2,277.4),'北の角',GOLD,23)
    p.call(ref[20],(-16.8,273.1),'折返し',GOLD,23)
    p.call(ref[16],(-49.7,252.1),'東西の抜け道',ROSE,25)
    p.label((-49.6,234.4),f'{length(src.paths["cut"]):.1f} m',ROSE,25)
    p.label((-47.2,289.7),'東へ',ICE,22)
    p.label((-45.4,221.7),'中央通りへ',WHITE,22)
    p.bar(30,684,20)
    return p.image


def close_crossing(src):
    p=Plan(src,630,422,(-49.1,156.7),8.33,True)
    path=src.ext['loop']
    p.arrow(path[11],path[12],GOLD,.63,8.4)
    p.arrow(path[2],path[3],GOLD,.77,8.4)
    p.call(path[7],(-33.8,168),'横断歩道',GOLD,24)
    p.label((-32.3,150.3),'神田明神通り',ICE,22)
    p.label((-62.2,176.15),'ジャンク通りへ',WHITE,23)
    p.bar(30,395,10)
    return p.image


def heading(d,y,code,s):
    dot(d,(1395,y),25,GOLD,None)
    txt(d,1395,y-2,code,29,INK,'mm')
    txt(d,1442,y-2,s,35,WHITE)


def compose(src):
    page=deck(W,H,INK);d=ImageDraw.Draw(page)
    x=1360
    txt(d,61,52,'雪降る秋葉原　／　AIとつくった冬の街',27,MINT)
    txt(d,61,136,'電気街口からジャンク通りへ',68,WHITE,style='serif')
    txt(d,1267,51,'電気街口から旧終点まで ＋ 北部周回',25,MUTED)
    total=length(src.paths['route'])+length(src.paths['junk'])
    txt(d,1264,132,f'{total:.1f} m',66,GOLD)
    txt(d,1649,148,'抜け道は別計測',22,MUTED,style='regular')
    polygon(d,[(1947,35),(1921,114),(1947,98),(1973,114)],WHITE)
    polygon(d,[(1947,35),(1947,98),(1973,114)],'#6b9cb5')
    txt(d,1947,148,'北',29,WHITE,'mm')
    stroke(d,[(60,201),(1990,201)],RULE,2)
    page.paste(overall(src),coords(60,235))
    heading(d,265,'A','北の曲がり角と抜け道')
    page.paste(close_north(src),coords(x,322))
    txt(d,x,1073,'ジャンク通りの対象区間',28)
    txt(d,1990,1073,f'{length(src.ext["junk"]):.1f} m',30,GOLD,'rm')
    txt(d,x,1121,'周回はこの区間のうち %.1f m を通ります。'%length(src.ext['junk'][1:]),25,MUTED,style='regular')
    txt(d,x,1168,'OSM Way ID　通り 46982301　／　抜け道 46982708',23,SUBTLE,maxwidth=630)
    stroke(d,[(x,1207),(1990,1207)],RULE,2)
    heading(d,1262,'B','神田明神通りの横断部')
    page.paste(close_crossing(src),coords(x,1318))
    east,north=src.ways[376220313][1]
    txt(d,x,1785,f'交点　原点から西 {abs(east):.2f} m ・ 北 {north:.2f} m',27)
    txt(d,x,1837,'横断歩道を北へ渡り、西に曲がります。',25,MUTED,style='regular')
    txt(d,x,1883,'白い縞は街のモデルの路面標示です。',25,MUTED,style='regular')
    txt(d,x,1931,'OSM Way ID　通り 23260460　／　横断 376220313',23,SUBTLE,maxwidth=630)
    stroke(d,[(60,2015),(1990,2015)],RULE,2)
    txt(d,60,2063,'原点　東経 139.7712°　北緯 35.6983°',29,ICE)
    txt(d,1988,2063,'右が東、上が北　／　局所平面近似　／　2026.12.16 取得',25,MUTED,'rm')
    txt(d,60,2118,'外枠は歩行エリアの境界です。建物など進入できない場所があります。距離はモデル上の水平距離で、現地の案内には使えません。',26,WHITE,style='regular',maxwidth=1930)
    txt(d,60,2177,'道路・線路を抽出、加工　© OpenStreetMap contributors　 https://www.openstreetmap.org/copyright　 ODbL 1.0',24,MUTED,style='regular')
    txt(d,60,2225,'建物外形を抽出、加工　3D都市モデル（Project PLATEAU）千代田区（2025年度）　東京都・国土交通省都市局',24,MUTED,style='regular')
    txt(d,60,2271,'建物データ　CC BY 4.0　 https://creativecommons.org/licenses/by/4.0/',23,MUTED,style='regular')
    txt(d,1990,2271,'秋葉原駅西側　／　散策図　r6',23,MUTED,'rm')
    return page.resize((W,H),Image.Resampling.LANCZOS)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'checks',help='Output directory for the PNG and smaller preview')
    out=p.parse_args().out
    src=Sources()
    result=compose(src)
    out.mkdir(exist_ok=True,parents=True)
    path=out/(STEM+'.png')
    tmp=path.with_suffix(f'.{os.getpid()}.part')
    metadata=PngImagePlugin.PngInfo()
    metadata.add_itxt('Title','雪降る秋葉原　電気街口からジャンク通りへ')
    metadata.add_itxt('Source','© OpenStreetMap contributors https://www.openstreetmap.org/copyright (ODbL 1.0) / 3D都市モデル（Project PLATEAU）千代田区（2025年度） 東京都・国土交通省都市局 形状を抽出、加工 (CC BY 4.0)')
    for name,checksum in src.inputs.items():metadata.add_text('SHA256 '+name,checksum)
    result.save(tmp,format='PNG',optimize=True,pnginfo=metadata)
    if tmp.stat().st_size>5*1024**2:raise ValueError('PNG exceeds 5 MiB')
    assert all(digest(ROOT/name)==checksum for name,checksum in src.inputs.items()),'Map inputs changed during render'
    with Image.open(tmp) as check:
        assert check.size==(W,H)
        assert check.text['SHA256 art/city.bin']==src.inputs['art/city.bin']
        check.load()
    tmp.replace(path)
    result.resize((W//2,H//2),Image.Resampling.LANCZOS).save(out/(STEM+'-preview.jpg'),quality=92,subsampling=0,optimize=True)
    print(path.name,path.stat().st_size,digest(path))
    print('modelled street triangles',len(src.ribbons),'crossing triangles',len(src.crossings))
    print('walk lengths (m)',{k:round(length(v),2) for k,v in src.paths.items()})

if __name__=='__main__':main()
