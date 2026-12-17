"""Render the fictional r8 facade index from the built geometry descriptors.

    python tools/map8.py --out /path/to/Akihabara-r8-Map.png

Requires Python 3.10+, Shapely 2.1+, Inkscape and Noto CJK (JP).
All shapes are constructed from the local data. No web tiles or label downloads.
Base layers: geo/osm (ODbL 1.0), geo/plateau (CC BY 4.0).
"""
from argparse import ArgumentParser
from collections import Counter
from html import escape
from math import dist
from pathlib import Path
import ast
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

import shapely as sh

ROOT=Path(__file__).resolve().parents[1]
WIDTH,HEIGHT=3200,2260
FONT='Noto Sans CJK JP'
SERIF='Noto Serif CJK JP'
MONO='Noto Sans Mono CJK JP'
BG='#0b1824'
INK='#f3f7f5'
TEXT='#c3d4e1'
DIM='#93acbf'
MUTE='#648298'
LINE='#2d4559'
TEAL='#91ebe3'
GOLD='#ffda8a'
ROAD='#102433'
CAT={
    'hobby':       ('ホビー',    '趣','#ffc45c'),
    'electronics': ('電気・部品','電','#57d7fb'),
    'game':        ('ゲーム',    '遊','#ff7971'),
    'food':        ('飲食',      '食','#74dfad'),
    'maid':        ('メイド喫茶','喫','#e6a6fa'),
    'discount':    ('日用品',    '日','#c2e378'),
    'other':       ('その他',    '他','#d6dceb'),
    'vacant':      ('空き区画',  '空','#9da5bd'),
}
COUNTED={'display','preserved'}
AREAS={
    'W':('中央通り　西側','南 → 北'),
    'E':('中央通り　東側','南 → 北'),
    'N':('電気街口　北側','西 → 東'),
    'S':('電気街口　南側','西 → 東'),
    'B':('高架の北側','西 → 東'),
    'J':('ジャンク通り南口','南 → 北・両側'),
}
# Only the labels are displaced. Leaders terminate on the exact street edges.
PINS={
    # 中央通り　西側
    (104,2):(-31,-34),(113,2):(-31,-21),(113,4):(-31,-14),(92,2):(-27,-1),
    (173,3):(-27,8),(173,0):(-32,16),(183,2):(-32,36),(43,0):(-48,44),
    (183,3):(-27,46),(45,2):(-27,55),(214,3):(2,64),(234,2):(-25,72),
    (19,2):(-24,83),(186,0):(-28,94),(186,1):(-22,101),(21,1):(-22,108),
    (120,1):(-22,114.5),(240,3):(-22,121),(26,3):(-22,127),(136,4):(-22,133),
    (136,0):(-22,140),(418,0):(-21,177),(418,10):(-36,183),(418,1):(-21,187),
    (418,3):(-21,198),
    # 中央通り　東側
    (208,3):(9,-41),(191,4):(9,-30),(191,3):(10,-22),(46,2):(12,-4),
    (46,1):(12,3),(96,0):(12,10),(222,1):(12,17),(65,3):(42,30),
    (169,5):(47,41),(169,4):(45,49),(169,3):(45,56),(99,5):(45,63),
    (60,2):(45,70),(8,1):(45,77),(229,2):(50,84),(229,1):(46,93),
    (157,4):(48,112),(161,0):(48,120),(184,3):(48,127),(193,3):(48,134),
    (164,3):(51,165),(164,2):(53,177),(164,4):(67,166),
    # 電気街口　北側
    (46,3):(37,9),(224,4):(54,9),(98,1):(87,7),(98,2):(111,9),
    # 電気街口　南側
    (191,14):(26,-36),(191,12):(36,-41),(191,10):(46,-36),(56,2):(56,-41),
    (93,8):(66,-36),(93,7):(76,-41),(160,2):(86,-36),(200,3):(97,-41),
    (162,1):(108,-36),(162,0):(119,-41),
    # 高架の北側
    (106,6):(63,55),(172,2):(82,31),(114,2):(86,56),(158,1):(104,53),
    # ジャンク通り南口
    (156,3):(-54,165.3),(156,2):(-53,178),(49,0):(-93,177),(178,4):(-93,184),
    (248,3):(-53,188),(383,2):(-93,193),(274,3):(-53,196),(369,3):(-93,208),
}

def read(path):
    return json.loads(path.read_bytes())

def num(x):
    return str(round(float(x),3))

def attrs(**kwargs):
    return ' '.join(k.replace('_','-')+'="'+escape(str(v),quote=True)+'"'
                    for k,v in kwargs.items() if v is not None)

def lerp(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))

class Graphic:
    def __init__(self):
        self.lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
                    '<title>雪降る秋葉原　電気街の間口図</title>',
                    '<desc>r8 架空の店先と階別の構成。地図はOSMとPLATEAUを加工。</desc>',
                    '''<defs>
  <pattern id="neutral" patternUnits="userSpaceOnUse" width="9" height="9">
    <rect width="9" height="9" fill="#253b4c"/>
    <path d="M-2 2 L2 -2 M0 9 L9 0 M7 11 L11 7" stroke="#57758b" stroke-width="1.4"/>
  </pattern>
  <pattern id="continuation" patternUnits="userSpaceOnUse" width="9" height="9">
    <rect width="9" height="9" fill="#233949"/>
    <circle cx="4.5" cy="4.5" r="1.7" fill="#718c9d"/>
  </pattern>
  <linearGradient id="city" x2="0" y2="1">
    <stop stop-color="#182e41"/><stop offset="1" stop-color="#132635"/>
  </linearGradient>
</defs>''']
    def add(self,s):
        self.lines.append(s)
    def rect(self,x,y,w,h,fill,r=0,stroke=None,sw=1,opacity=None):
        if min(w,h)<=0:return
        self.add('<rect '+attrs(x=num(x),y=num(y),width=num(w),height=num(h),fill=fill,rx=r,
               stroke=stroke,stroke_width=sw if stroke else None,opacity=opacity)+'/>' )
    def circle(self,x,y,r,fill,stroke=None,sw=1):
        self.add('<circle '+attrs(cx=num(x),cy=num(y),r=num(r),fill=fill,stroke=stroke,
                     stroke_width=sw if stroke else None)+'/>' )
    def line(self,pts,colour,w=1,dash=None,opacity=None,cap='butt'):
        self.add('<polyline '+attrs(points=' '.join(num(x)+','+num(y) for x,y in pts),
                stroke=colour,stroke_width=num(w),stroke_linejoin='round',stroke_linecap=cap,
                fill='none',stroke_dasharray=dash,opacity=opacity)+'/>' )
    def poly(self,pts,colour,stroke=None,sw=1,opacity=None):
        self.add('<polygon '+attrs(points=' '.join(num(x)+','+num(y) for x,y in pts),
                stroke=stroke,stroke_width=sw if stroke else None,stroke_linejoin='round',
                fill=colour,opacity=opacity)+'/>' )
    def text(self,x,y,s,size=20,fill=INK,weight=400,font=FONT,align='start',tracking=None,
             stroke=None,sw=0,angle=0,opacity=None):
        self.add('<text '+attrs(x=num(x),y=num(y),font_size=num(size),font_family=font,
                  fill=fill,font_weight=weight,text_anchor=align,letter_spacing=tracking,
                  stroke=stroke,stroke_width=sw if stroke else None,paint_order='stroke fill' if stroke else None,
                  stroke_linejoin='round' if stroke else None,opacity=opacity,
                  transform=f'rotate({angle} {num(x)} {num(y)})' if angle else None)+'>'+escape(str(s))+'</text>')
    def xml(self):
        return '\n'.join(self.lines+['</svg>'])

def read_schedule(art,geo):
    front=read(art/'front8.json')
    with (art/'front8.bin').open('rb') as f:
        assert hashlib.sha256(f.read()).hexdigest()==front['sha'],'front8.bin does not match published geometry'
    tree=ast.parse((ROOT/'tools/frontage8.py').read_text(encoding='utf-8'))
    plan=ast.literal_eval(next(stmt.value for stmt in tree.body if isinstance(stmt,ast.Assign)
                          and isinstance(stmt.targets[0],ast.Name) and stmt.targets[0].id=='PLAN'))
    groups={k:[] for k in AREAS}
    assert len(front['streets'])==len(plan)
    assert {(e['building'],e['edge']) for e in front['streets']}==set(plan)
    source={b['id']:sh.Polygon(b['ring']) for b in read(geo/'plateau/buildings.json')}
    for e in front['streets']:
        a,b=e['a'],e['b']
        w=e['width']
        assert abs(dist(a,b)-w)<.0002 and dist(lerp(a,b,.5),e['center'])<.0002
        bid=e['building']
        p=source[bid]
        if bid==98:p=p.intersection(sh.box(0,-40,113,70))
        assert p.boundary.buffer(.0005).covers(sh.LineString([a,b]))
        district,style,ground,upper=plan[bid,e['edge']]
        assert (e['district'],e['style'])==(district,style)
        e['program']=upper.split('/') if upper else []
        y=e['center'][1]
        lane={'west':'W','east':'E','junk':'J'}.get(district,'B' if y>25 else 'N' if y>-12 else 'S')
        for r in e['rows']:
            assert abs(r['x'])+r['width']/2<=w/2+.0001
            assert (r['level']=='ground')==(r['floor']==1)
            if r['status'] in COUNTED:assert r['use'] in CAT
        assert abs(sum(r['width'] for r in e['rows'] if r['floor']==1)-w)<.001
        groups[lane].append(e)
    for k,g in groups.items():
        axis=0 if k in 'NSB' else 1
        g.sort(key=lambda e:e['center'][axis])
        for n,e in enumerate(g):
            e['code']=k+f'{n+1:02d}'
            e['pin']=PINS[e['building'],e['edge']]
            e['reverse']=e['b'][axis]<e['a'][axis]
    return groups,source

def tally(items):
    return Counter(r['level'] for e in items for r in e['rows'] if r['status'] in COUNTED)

def header(g,edges):
    g.rect(0,0,WIDTH,HEIGHT,BG)
    g.rect(77,66,7,116,TEAL)
    g.text(112,87,'YUKIFURU AKIHABARA   /   AI WORLD ATLAS     08',23,TEAL,700,MONO,tracking=3.4)
    g.text(107,176,'雪降る秋葉原',79,INK,700,SERIF)
    g.text(646,174,'電気街の間口図',50,TEXT,700,tracking=3)
    g.text(1074,171,'r8',36,DIM,700,MONO)
    t=tally(edges)
    metrics=[('外壁面',str(len(edges)),'面'),('間口の合計',f"{sum(e['width'] for e in edges):.1f}",'m'),
             ('１階',str(t['ground']),'区画'),('上階',str(t['upper']),'区画')]
    for i,(title,value,unit) in enumerate(metrics):
        x=1675+380*i
        g.line([(x-35,72),(x-35,184)],LINE,1.8)
        g.text(x,94,title,24,TEXT,700)
        g.text(x,175,value,65,INK,700,MONO)
        g.text(x+len(value)*32.5+14,173,unit,24,TEAL,700)
    g.line([(76,222),(3124,222)],LINE,2)

class Map:
    x0,y0,w,h=76,260,1510,1752
    scale=5.78
    def __init__(self,g,geo,groups,buildings):
        self.g=g
        self.groups=groups
        self.edges=[e for group in groups.values() for e in group]
        self.buildings=buildings
        self.roads=read(geo/'osm/roads.json')
        self.axes=read(geo/'osm/routes.json')
        self.flags=read(geo/'osm/road_flags.json')
        self.xoff=self.x0+self.w/2-18*self.scale
        self.yoff=self.y0+self.h/2+84*self.scale
    def pt(self,p):
        return self.xoff+p[0]*self.scale,self.yoff-p[1]*self.scale
    def path(self,q,dx=0,dy=0):
        return [(x+dx,y+dy) for x,y in map(self.pt,q)]
    def lots(self):
        g=self.g
        visible=[]
        active={f['building'] for f in self.edges}
        frame=sh.box(-116,-72,152,240)
        for i,p in self.buildings.items():
            if i in (27,71,228,233) or not frame.intersects(p):continue
            if i==98:p=p.intersection(sh.box(0,-40,113,70))
            visible.append((i,p))
        for i,p in visible:g.poly(self.path(p.exterior.coords,3.4,4.7),'#0c1e2e')
        for i,p in visible:
            shade=i in active
            g.poly(self.path(p.exterior.coords),'#405d72' if shade else '#283f52',
                   '#597b90' if shade else '#365168',1.25)
    def streets(self):
        g=self.g
        ordinary={'unclassified','tertiary','residential','secondary','trunk','service'}
        div={wid for k in ('avenue_east_side','avenue_west_side') for wid in self.axes[k]['way_ids']}
        crossing=set(self.flags['crossing'])
        for r in self.roads:
            if r['kind'] in ordinary:
                g.line(self.path(r['line']),ROAD,r['width']*self.scale,cap='round')
        for r in self.roads:
            if r['kind'] in ordinary:
                g.line(self.path(r['line']),'#3d596c' if r['id'] in div else '#314b5e',1.55,
                       '11 9' if r['id'] in div else None)
            if r['kind']=='footway' and r['id'] in crossing:
                g.line(self.path(r['line']),'#4f6e7f',min(16,r['width']*3),'2.9 3.8',opacity=.7)
        # Two high-level railway axes span the street network. Ignore unrelated tracks.
        for k in ('rail_north_track','rail_south_track'):
            pts=self.path(self.axes[k]['line'])
            g.line(pts,'#14293b',24,opacity=.94)
            g.line(pts,'#527587',17,'3.1 6')
            g.line(pts,'#7291a2',11)
            g.line(pts,'#20394b',7)
    def face(self,e):
        g=self.g
        a,b=self.pt(e['a']),self.pt(e['b'])
        g.line([a,b],'#061522',9 if e['style']=='rear' else 18)
        for r in e['rows']:
            if r['floor']!=1:continue
            s=.5+(r['x']-r['width']/2)/e['width']
            t=.5+(r['x']+r['width']/2)/e['width']
            inset=min(.95/dist(a,b),.17*(t-s))
            p0,p1=lerp(a,b,s+inset),lerp(a,b,t-inset)
            if r['status'] in COUNTED:
                color=CAT[r['use']][2]
                g.line([p0,p1],color,12)
                if r['status']=='preserved':
                    x,y=lerp(p0,p1,.5)
                    g.circle(x,y,5.8,BG,INK,2.1)
            elif r['status']=='return':
                g.line([p0,p1],CAT[r['use']][2],8,'5 3')
            else:
                g.line([p0,p1],'#84a2b4',7,'4 3')
    def pins(self):
        g=self.g
        for e in self.edges:
            p,q=self.pt(e['pin']),self.pt(e['center'])
            # End leaders at the outside of the colour ribbon.
            tip=lerp(q,p,min(8/dist(p,q),.12))
            g.line([tip,p],'#152434',4.5)
            g.line([tip,p],'#c3d7df',1.6)
        placed=[]
        for e in self.edges:
            x,y=self.pt(e['pin'])
            box=sh.box(x-24,y-14,x+24,y+14)
            assert not any(p.intersects(box) for p in placed),e['code']
            placed.append(box)
            g.rect(x-23,y-13,46,26,'#0b2032',5,'#8fabbc',1.1)
            g.text(x,y+6.6,e['code'],18,INK,700,MONO,'middle',.6)
    def label(self,p,s,size=24,tilt=0,shade=INK):
        x,y=self.pt(p)
        self.g.text(x,y+size*.35,s,size,shade,700,FONT,'middle',1.7,BG,6,tilt)
    def landmarks(self):
        g=self.g
        self.label((-28,155.8),'神田明神通り',24,5)
        self.label((-65,31.6),'高 架',22,6,TEXT)
        self.label((68,-12.6),'電気街口への道',23,1,TEXT)
        x,y=self.pt((10.1,63))
        for j,c in enumerate('中央通り'):
            g.text(x-(j-1.5)*2.45,y+10+(j-1.5)*31,c,28,INK,700,FONT,'middle',0,BG,6)
        # Place the gate at the actual west entrance in the selected OSM slice.
        gate=next(b['point'] for b in self.flags['station_entrances'] if b['id']==9956308555)
        a,b=self.pt(gate)
        x,y=self.pt((109,32))
        g.line([(a,b),(a,y),(x+71,y)],GOLD,2.2)
        g.circle(a,b,12,BG,GOLD,3)
        g.circle(a,b,4.7,GOLD)
        g.rect(x-75,y-24,150,48,GOLD,4)
        g.text(x,y+9.8,'電気街口',27,BG,700,FONT,'middle',1.5)
        # Custom labels, without commercial place names or transit operators.
        for p,title in [((-40,219),'ジャンク通り南口'),((-64,65),'裏通り')]:
            self.label(p,title,24,0,TEXT)
    def compass(self):
        g=self.g
        x,y=self.x0+self.w-87,self.y0+111
        g.circle(x,y,55,'#102130','#668396',1.6)
        g.text(x,y-23,'N',23,INK,700,MONO,'middle')
        g.poly([(x,y-13),(x-16,y+31),(x,y+19)],INK)
        g.poly([(x,y-13),(x+16,y+31),(x,y+19)],TEAL)
        x,y=self.x0+55,self.y0+self.h-62
        g.rect(x-24,y-55,65+50*self.scale,84,'#0b1b2a',7,opacity=.94)
        length=50*self.scale
        for i in range(4):
            g.rect(x+length*i/4,y,length/4,9,INK if i%2==0 else '#263e50',0,INK,1.1)
        for i,t in enumerate(['0','25','50 m']):
            g.text(x+length*i/2,y-13,t,20,INK,700,MONO,'middle')
    def draw(self):
        g=self.g
        g.add(f'<defs><clipPath id="map"><rect x="{self.x0}" y="{self.y0}" width="{self.w}" height="{self.h}" rx="5"/></clipPath></defs>')
        g.add('<g clip-path="url(#map)">')
        g.rect(self.x0,self.y0,self.w,self.h,'url(#city)')
        self.lots()
        self.streets()
        for n in range(-150,251,50):
            for axis in [[(n,-100),(n,250)],[(-150,n),(175,n)]]:
                g.line(self.path(axis),'#99acca',1,'2 6',opacity=.25)
        for e in sorted(self.edges,key=lambda e:e['style']!='rear'):self.face(e)
        self.pins()
        self.landmarks()
        self.compass()
        g.add('</g>')
        g.rect(self.x0,self.y0,self.w,self.h,'none',5,'#597587',1.5)


def legend(g,edges):
    x=1650
    assigned={r['use'] for e in edges for r in e['rows'] if r['status'] in COUNTED}
    cats=[CAT[c] for c in CAT if c in assigned]
    gap=(1474-sum(52+24*len(name) for name,_,_ in cats))/(len(cats)-1)
    for name,glyph,col in cats:
        g.rect(x,262,34,34,col,4)
        g.text(x+17,286.5,glyph,21,BG,700,FONT,'middle')
        g.text(x+47,288,name,24,INK,700)
        x+=52+24*len(name)+gap
    y=343
    g.circle(1665,y-7,8.8,BG,INK,2.4)
    g.text(1696,y,'入れる店舗',21,TEXT)
    g.rect(1858,y-24,34,29,'url(#neutral)',3)
    g.line([(1858,y-9),(1892,y-9)],CAT['electronics'][2],5,'5 3')
    g.text(1907,y,'同じ店の側面',21,TEXT)
    g.rect(2095,y-24,34,29,'url(#neutral)',3)
    g.text(2144,y,'階段・業務棟など',21,TEXT)
    g.rect(2373,y-24,34,29,'url(#continuation)',3)
    g.text(2421,y,'同じ店の上階',21,TEXT)
    g.text(3124,y,'塗りつぶした区画を集計・外観のみの表現を含む',21,TEAL,700,FONT,'end')
    g.text(1650,388,'地図は１階の配置。右図では各面を並べ、横幅で間口、縦の段で階を表しています。',22,TEXT)
    g.text(3124,388,'間口の単位  m',21,DIM,700,FONT,'end')
    g.line([(1650,416),(3124,416)],LINE,1.7)

def strip(g,items,k,y,step,nfloor):
    title,order=AREAS[k]
    base=y+54+nfloor*step
    start,end=1711,3124
    total=sum(e['width'] for e in items)
    gap=9 if k in 'WE' else 12
    scale=(end-start-gap*(len(items)-1))/total
    stats=tally(items)
    g.rect(1650,y+2,38,38,TEAL,4)
    g.text(1669,y+30,k,26,BG,700,MONO,'middle')
    g.text(1706,y+31,title,28,INK,700)
    g.text(2003,y+29,order,20,DIM,700)
    g.text(2518,y+30,f"{len(items)} 面",22,TEXT,700,FONT,'end')
    g.text(2698,y+30,f"{total:.1f} m",22,TEXT,700,MONO,'end')
    g.text(2911,y+30,f"１階    {stats['ground']:2d} 区画",22,TEXT,700,FONT,'end')
    g.text(end,y+30,f"上階    {stats['upper']:2d} 区画",22,TEXT,700,FONT,'end')
    for n in range(1,nfloor+1):
        line=base-(n-.5)*step
        g.text(1694,line+6.4,f'{n}F',18,TEAL if n==1 else DIM,700,MONO,'end')
        g.line([(start,line+step*.5),(end,line+step*.5)],LINE,1.1)
    g.line([(start,base-nfloor*step),(end,base-nfloor*step)],LINE,1.1)
    x=start
    track={}
    labels=[]
    for e in items:
        w=scale*e['width']
        name=e['code']
        track[name]=(x,w)
        # The schedule only counts independent units. Dots show coded '*'
        # continuation storeys. Unspecified office windows receive no colour.
        for floor,s in enumerate(e['program'],start=2):
            if '*' in s:
                assert s=='*'
                g.rect(x,base-floor*step+1,w,step-2,'url(#continuation)',2)
        for r in e['rows']:
            yslot=base-r['floor']*step
            u=x+w/2+scale*(-r['x'] if e['reverse'] else r['x'])
            span=scale*r['width']
            colour='url(#neutral)'
            glyph=''
            if r['status'] in COUNTED:
                _,glyph,colour=CAT[r['use']]
            inset=min(.85,span*.12)
            g.rect(u-span/2+inset,yslot+1.35,span-2*inset,step-2.7,colour,1.8)
            if r['status']=='return':
                g.line([(u-span/2+inset,yslot+step*.5),(u+span/2-inset,yslot+step*.5)],CAT[r['use']][2],5,'5 3')
            tx=u
            available=span-3
            if r['status']=='preserved':
                radius=min(5.3,span*.103)
                g.circle(u-span/2+4+radius,yslot+step*.5,radius,BG,INK,1.65)
                available-=2*radius+7
                if span<55:tx+=radius+2.5
            if glyph and span>12:
                size=min(19,step*.69,span*.76,available)
                assert size>9,(name,span)
                g.text(tx,yslot+step*.5+size*.365,glyph,size,BG,700,FONT,'middle')
        labels.append([x+w/2,name,f"{e['width']:.1f}"])
        x+=w+gap
    assert abs(x-gap-end)<.001
    # A short corner return may be less than three printed digits wide.
    # Displace labels locally by a few px, keeping the actual bar lengths.
    for _ in range(10):
        for a,b in zip(labels,labels[1:]):
            space=max(33,(len(a[2])+len(b[2]))*4.2+5)
            correction=max(0,space-(b[0]-a[0]))*.5
            a[0]-=correction
            b[0]+=correction
    for u,name,label in labels:
        g.text(u,base+23,name,17.5,INK,700,MONO,'middle')
        g.text(u,base+46,label,16.5,DIM,400,MONO,'middle')
    if k=='W':
        office=[e for e in items if e['style']=='atrium']
        if office:
            a=track[office[0]['code']][0]
            x=a+(end-a)*.5
            b=base-3.5*step
            g.text(x,b-6,office[0]['code']+' – '+office[-1]['code']+'   業務棟の外装',20,TEXT,700,FONT,'middle')
            g.line([(a,b+15),(a,b+7),(end,b+7),(end,b+15)],MUTE,1.5)
    if k=='S':
        featured=next(e for e in items if e['style']=='hall')
        x,w=track[featured['code']]
        a=x-28
        b=base-6.5*step
        groups=tally([featured])
        g.line([(a-386,b+19),(a-4,b+19),(x-5,b+7)],MUTE,1.4)
        g.text(a-384,b+3,featured['code']+'   大型館の区画構成',23,GOLD,700)
        g.text(a-384,b+55,f"１階  {groups['ground']} 区画    ／    上階  {groups['upper']} 区画",21,TEXT)
    target=next((e for e in items if e['style']=='depot' and e['program']==['*']*6),None)
    if k=='E' and target:
        label=target['code']
        x,w=track[label]
        b=base-5.3*step
        g.text(x-56,b-7,label+'   電気店の表示が７階まで続く',20,TEXT,700,FONT,'end')
        g.line([(x-382,b+10),(x-34,b+10),(x-7,b-2)],MUTE,1.4)
    return base+55

def charts(g,groups,edges):
    legend(g,edges)
    counts=[max(max(1+len(e['program']),max(r['floor'] for r in e['rows'])) for e in v)
            for v in groups.values()]
    y=439
    gap=22
    floor_height=(2015-y-109*len(counts)-gap*(len(counts)-1))/sum(counts)
    for i,(k,items) in enumerate(groups.items()):
        y=strip(g,items,k,y,floor_height,counts[i])
        if i<len(counts)-1:g.line([(1650,y+7),(3124,y+7)],LINE,1.6)
        y+=gap

def footer(g):
    g.line([(76,2050),(3124,2050)],LINE,2)
    g.text(76,2103,'AIでつくった雪降る電気街',25,TEAL,700)
    g.text(76,2151,'店種・区画・外観は創作です。現地の営業状況や正確な位置は示していません。',22,TEXT)
    g.text(76,2193,'地図の道幅は推定を含みます。右図の横縮尺は区間ごとに異なり、建物間の空きは省略しています。',22,TEXT)
    g.text(76,2233,'入店口の印は掲載した外壁面の範囲に限ります。上階は用途の表示がある階までを示します。',20,DIM)
    g.text(1650,2103,'地理データと加工',24,TEAL,700)
    g.text(1650,2151,'道路・線路・出入口　© OpenStreetMap contributors　https://openstreetmap.org/copyright　ODbL 1.0',22,TEXT)
    g.text(1650,2193,'建物　東京都・国土交通省都市局「3D都市モデル（Project PLATEAU）千代田区（2025年度）」を加工　CC BY 4.0',21,TEXT)

    g.text(1650,2233,'https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025     •     https://creativecommons.org/licenses/by/4.0/',19,DIM,400,MONO)

def render(art,geo,out,width,svg=None):
    groups,source=read_schedule(art,geo)
    edges=[e for group in groups.values() for e in group]
    g=Graphic()
    header(g,edges)
    Map(g,geo,groups,source).draw()
    charts(g,groups,edges)
    footer(g)
    xml=g.xml()
    if svg:svg.write_text(xml,encoding='utf-8')
    out=out.resolve()
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='winter-map-') as directory:
        folder=Path(directory)
        path=folder/'layout.svg'
        path.write_text(xml,encoding='utf-8')
        env=dict(os.environ,XDG_CACHE_HOME=str(folder/'cache'),INKSCAPE_PROFILE_DIR=str(folder/'profile'))
        subprocess.run(['inkscape',str(path),'--export-type=png','--export-area-page',
            '--export-width='+str(width),'--export-filename='+str(folder/'map.png')],env=env,check=True)
        shutil.copyfile(folder/'map.png',out)
    print(out,len(edges),'facades',round(sum(e['width'] for e in edges),3),'m',dict(tally(edges)))

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--art',type=Path,default=ROOT/'art')
    parser.add_argument('--geo',type=Path,default=ROOT/'geo')
    parser.add_argument('--out',type=Path,default=Path('Akihabara-r8-Map.png'))
    parser.add_argument('--width',type=int,default=4800)
    parser.add_argument('--svg',type=Path,help='Optional editable SVG')
    args=parser.parse_args()
    render(args.art,args.geo,args.out,args.width,args.svg)
