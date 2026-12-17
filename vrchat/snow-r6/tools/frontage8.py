"""Facade schedule in PLATEAU edge order. The retail mix is fictional, informed by the surveyed groups.

A lowercase letter denotes a service or a corner return of the same outlet (no extra tally).
'|' keeps the actual open doorway and inventory. '-' is an unprogrammed bay.
Slashes in the upper schedule separate represented storeys; '*' continues the anchor tenant.
"""
from math import sin,cos,pi,dist,ceil,atan2
from random import Random
from collections import defaultdict
import json
import shapely as sh
from mesh import ROOT,G,streams
import bays8 as bay
import corners8 as corner
from bays8 import COLOUR,BLACK,SILVER,STEEL,ICE,panel,letterbox

USE={'A':'game','H':'hobby','E':'electronics','P':'electronics','D':'discount','F':'food',
     'M':'maid','O':'other','V':'vacant'}
# Urban frontages grouped by approach. Observed examples inform the mix, not a business register.
PLAN={
 (104,2):('west','plinth','HO','*'),
 (113,2):('west','arcade','A','*/*/*/*/F'),
 (113,4):('west','return','a',''),
 (92,2): ('west','arcade','A','*'),
 (173,3):('west','slim','H','E'),
 (173,0):('west','corner','|',''),
 (183,2):('west','arcade','A','*/*/*'),
 (183,3):('west','junction','|','*/*/*/H'),
 (45,2): ('west','upper','H','*/F'),
 (214,3):('west','plinth','HF',''),
 (234,2):('west','rear','-','-/-/H/*/*/F'),
 (19,2): ('west','plinth','HF',''),
 (186,1):('west','arcade','A','*/*/*/*/*/*'),
 (186,0):('west','return','a',''),
 (43,0): ('west','passage','E|E','-/-/E'),
 (21,1): ('west','slim','O','*'),
 (120,1):('west','lobby','h',''),
 (240,3):('west','upper','H','*/*/*/*/*/F'),
 (26,3): ('west','lane','F',''),
 (136,4):('west','corner','H','*'),
 (136,0):('west','return','h',''),
 (208,3):('east','upper','E','F'),
 (191,4):('east','slim','|',''),
 (191,3):('east','return','m',''),
 (46,1): ('east','phone','P','M/M'),
 (46,2): ('east','return','p',''),
 (96,0): ('east','phone','P','*'),
 (222,1):('east','under','E',''),
 (65,3): ('east','under','E',''),
 (169,4):('east','return','a',''),
 (169,3):('east','arcade','A','*/*'),
 (169,5):('east','junction','aO',''),
 (99,5): ('east','slim','O','F'),
 (60,2): ('east','stairs','F','*'),
 (8,1):  ('east','upper','E',''),
 (229,1):('east','electrical','E','*/*'),
 (157,4):('east','upper','O','*/*'),
 (161,0):('east','under','E','*'),
 (184,3):('east','slim','E',''),
 (193,3):('east','slim','O','*'),
 (164,2):('east','depot','E','*/*/*/*/*/*'),
 (164,3):('east','showroom','e',''),
 (164,4):('east','showroom','e',''),
 (418,0):('west','atrium','-',''),
 (418,1):('west','atrium','-',''),
 (418,3):('west','atrium','-',''),
 (418,10):('west','atrium','-',''),
 (229,2):('east','return','e',''),
 (46,3): ('gate','canopy','H|E',''),
 (106,6):('gate','passage','-|F','O'),
 (158,1):('gate','upper','|','F'),
 (172,2):('gate','under','E',''),
 (114,2):('gate','rear','-','-/-/E'),

 (224,4):('gate','slim','|',''),
 (98,1): ('gate','market','EHHPE|H',''),
 (98,2): ('gate','return','h',''),
 (191,14):('gate','upper','A','*/*'),
 (191,12):('gate','slim','H',''),
 (191,10):('gate','stairs','F','O'),
 (56,2): ('gate','upper','E','F'),
 (93,7): ('hall','hall','HHOHOOH','HEHHH/H/H/HHHEHHH/H/HHHH/HH/HHH'),
 (93,8): ('hall','lobby','h',''),
 (160,2):('gate','slim','H',''),
 (200,3):('gate','gallery','-|H','-/-/-/-/M'),
 (162,1):('gate','upper','H','E/-/-/-/-/-/-/-/M'),
 (162,0):('gate','return','h',''),
 (156,3):('junk','return','h',''),
 (156,2):('junk','lane','H','H'),
 (49,0): ('junk','lane','F',''),
 (178,4):('junk','lane','EF',''),
 (248,3):('junk','lane','H',''),
 (383,2):('junk','lane','OE',''),
 (274,3):('junk','lane','H',''),
 (369,3):('junk','lane','HF','')
}
# Fronts with shallow plans or neighbouring active interiors need shorter cases.
DEPTH={104:.86,214:1.18,19:.84,173:1.17,183:1.61,46:2.17,98:2.09,191:1.77,
       169:1.96,222:1.15,93:2.31,162:1.75,156:1.27,200:1.77,113:1.92}


def venue_use(venue):
    return {'parts':'electronics','pc':'electronics'}.get(venue['genre'],venue['genre'])


def sign_for(g,use,code,k,x,y,z,w,h,lit=1):
    if code.upper()=='P' or (code=='E' and k==99):
        g.box(x,y+.096,z,w,.18,h,'d0d6d6')
        panel(g,'vacant','display',0 if code.upper()=='P' else 1,x,y-.005,z,w-.115,h-.104,lit)
    else:letterbox(g,use,k,x,y,z,w,h,lit)


def edge_light(g,x,z,h,band,tube):
    g.box(x,-.157,z,.19,.31,h,band,.18)
    g.panel(x,-.326,z,.068,h-.088,tube,1.31)


def blade(g,x,base,height,use,key,kind,side):
    w=min(1.42,max(.629,height*.237))
    y=-.41-w/2
    body,band,tube,lamp=COLOUR[use]
    for t in (.13,.86):
        g.box(x,y*.61,base+height*t,.09,-y*1.24,.106,STEEL)
    g.box(x,y,base+height*.5,.216,w+.087,height+.103,body)
    for s in (-1,1):
        wall=g.at(x+s*.115,y,0,s*pi/2)
        panel(wall,'vacant' if kind=='phone' else use,'blade',0 if kind=='phone' else key%3,0,0,
              base+height*.5,w,height,1.05)
    g.panel(x,y-w/2-.052,base+height*.5,.14,height,tube,1.28)
    g.pad(x,y,base+height*.5+height*.5+.061,.255,w+.15,ICE)


def clockwork(g,w,h,use,index):
    """Arcade cabinet fins and stepped chevrons around a broad entrance."""
    body,band,tube,lamp=COLOUR[use]
    for side in (-1,1):
        x=side*(w/2-.182)
        g.box(x,-.225,1.517,.284,.152,2.989,band,.2)
        for k in range(6):
            z=.525+k*.317
            a=x-.1;b=x+.1
            g.face([(a,-.309,z),(b,-.309,z+.157*side),(b,-.309,z+.096+.157*side),(a,-.309,z+.096)],lamp,1.23)
        for t in range(2):
            edge_light(g,x-side*t*.238,(h+3.36)/2,h-3.49,band,tube if not t else 'ffdb63')
    g.panel(0,-.305,2.879,w-.62,.163,band,.72)
    for j in range(round(w/.44)):
        x=w*((j+.5)/round(w/.44)-.5)
        g.panel(x,-.315,2.879,.178,.081,'ffed97',1.93)


def awning_return(g,w,kind,dept,k):
    body,band,tube,lamp=COLOUR[dept]
    g.panel(0,0,4.043,w,1.92,body,.16)
    if kind=='lobby':
        bay.stair(g,w-.174,2.77,'hobby',k)
        letterbox(g,'hobby',1,0,-.22,4.19,w-.11,.94)
    else:
        g.panel(0,0,1.53,w,3.12,body,.16)
        for j in range(5):
            g.panel((j-2)*w/5,-.027,2.3,.03,4.65,STEEL)
        side=min(2.24,w-.18)
        panel(g,dept,'hero',k,0,-.06,1.52,side,side,.67)
        sign_for(g,dept,'P' if dept=='electronics' and kind=='return' and k==462 else '-',k,0,-.28,4.14,w-.09,min(w/3.41,1.41))
    bay.folded(g,w-.034,.89,dept,k,3.13)


def display_floor(g,w,z,height,use,j,seed,style,continuation,capacity=None):
    """Windows behind a street-facing sill, with mullions, stock and lit soffits."""
    body,band,tube,lamp=COLOUR[use]
    depth=.58 if style not in ('hall','depot') else .85
    glassw=w-.14
    lo=z-height*.5
    top=z+height*.5
    g.panel(0,depth,z,w,height,body,.11)
    for s in (-1,1):
        g.at(s*w/2,depth/2,0,s*pi/2).panel(0,0,z,depth,height,'484754')
    g.pad(0,depth*.5,lo,w,depth,'475262')
    g.pad(0,depth*.5,top,w,depth,'c8bca7',.31)
    g.box(0,-.034,lo+.095,w,.337,.174,STEEL)
    g.panel(0,-.213,lo+.185,w,.028,tube,.82)
    n=max(1,round(w/2.23))
    for t in range(n):
        x=w*((t+.5)/n-.5)
        u=g.at(x)
        if t:u.panel(-w/(2*n),-.052,z,.056,height,'bcc1c2',.04)
        if (t+j)%4==0:
            for m in range(6):
                u.panel(0,.287,z+.14*height-m*.089,w/n-.083,.047,'786c67',.18)
        else:
            panel(u,use,'display',t+j,0,depth-.025,z-.077*height,w/n-.085,min(.69,height*.32),.455)
            u.box(0,.41,z-.221*height,w/n-.045,.255,.058,STEEL,.045)
        u.panel(0,depth-.032,top-.256,w/n*.813,.076,lamp,1.142)
        u.panel(0,.077,top-.325,w/n*.597,.044,lamp,.82)
    g.panel(0,-.008,z,glassw,height-.25,'7c9ecf',0,'glass')
    if not continuation or style in ('depot','arcade','hall'):
        width=min(w-.11,height*2.56)
        sign_for(g,use,'E' if style=='depot' else '',99 if style=='depot' else seed+j,
                 0,-.275,lo+height*.267,width,min(.96,width/3.87,height*.38),.894)


def office(f,w,z,H,seed,bright=False):
    """Quiet glass, blind strips and spandrels between occupied commercial levels."""
    r=Random(seed)
    n=max(1,round(w/2.72))
    f.panel(0,-.036,z,w-.067,H*.743,'173042',.165)
    for k in range(n):
        x=w*((k+.5)/n-.5)
        brightroom=(r.random()<(.73 if bright else .274))
        c=r.choice(('ffce9b','e2d4bc','b5cbe2')) if brightroom else r.choice(('284156','3a556b','1a2636'))
        f.panel(x,-.049,z,w/n-.11,H*.66,c,r.choice((.136,.29,.44)) if brightroom else .119)
        if H>2 and brightroom:
            f.panel(x,-.061,z+H*.232,w/n-.21,.043,'fff6d1',.82)
        if n<7:f.panel(x,-.07,z,.044,H*.702,STEEL)
    bay.rail(f,0,-.118,z-H*.349,w,.122)


def upper(f,e,style,default,codes,base,boards,seed,rows,district):
    h=e['height'];w=e['width']
    if h<=5:return
    program=codes.split('/') if codes else []
    n=max(1,round((h-5)/3.46),len(program))
    if style=='hall':n=10
    step=(h-5)/n
    body,band,tube,lamp=COLOUR[default]
    material={'arcade':band,'depot':'c2d0d7','market':'65728a','phone':'cdd5d2','hall':'2c3354',
              'under':'363b41','slim':'797374','lane':base}.get(style,base)
    zbase=5.
    for j in range(n):
        z=5+(j+.5)*step
        code=program[j] if j<len(program) else '-'
        # Occupied areas alternate with quieter floors. Window patterns have no shop labels.
        if code=='-' or step<2.09:
            f.panel(0,0,z,w,step,material,.037)
            if step>1.92:
                office(f,w-.35,z,step,seed*17+j,style in ('depot','market') and j<5)
            continue
        unit=w/len(code)
        for u,c in enumerate(code):
            x=unit*(u+.5)-w*.5
            use=default if c=='*' else USE[c]
            v=f.at(x)
            v.panel(0,0,z-step*.45,unit,.1*step,material,.07)
            v.panel(0,0,z+step*.47,unit,.06*step,material,.07)
            display_floor(v,unit,z+.02*step,step*.844,use,j,seed,style,c=='*')
            if c!='*':rows.append(dict(level='upper',floor=j+2,use=use,x=round(x,4),width=round(unit,5),status='display'))
            v.box(-unit*.5+.054,-.081,z,.102,.228,step,band if style in ('hall','arcade') else STEEL,.12)
    if style in ('arcade','hall','depot'):
        reach=min(24.57,h-.427)
        if style=='arcade':clockwork(f,w,reach,default,seed)
        for s in (-1,1):
            edge_light(f,s*(w*.5-.108),(reach+5.2)*.5,reach-5.24,band,tube)
        # Backlit cladding on storeys above the glazing and retained illustrated campaigns.
        if h>12:
            bottom=5.27 if style=='arcade' else 5.52
            high=min(23.76,h-.82)
            free=[(bottom,high)]
            for left,right,lo,hi in boards:
                nxt=[]
                for a,b in free:
                    if lo<b and hi>a:nxt.extend([(a,lo-.19),(hi+.19,b)])
                    else:nxt.append((a,b))
                free=[v for v in nxt if v[1]-v[0]>0]
            if free:
                a,b=max(free,key=lambda p:p[1]-p[0])
                size=min(b-a,w*.794,8.98)
                if size>3.36:
                    z=(a+b)*.5
                    f.box(0,-.276,z,size+.136,.32,size+.142,body)
                    panel(f,'vacant' if style=='depot' else default,'hero',1 if style=='depot' else seed,
                          0,-.449,z,size,size,.988)
        if h>11 and w>5:
            width=min(w-.75,13.52)
            sign_for(f,default,'E' if style=='depot' else '',99 if style=='depot' else seed,
                     0,-.324,h-1.51,width,min(2.31,width/3.9),1.03)
    elif style in ('phone','upper','slim','junction','gallery','plinth') and h>9:
        if not boards and w>4.15:
            a=min(h-5.63,6.73,w*.796)
            z=5.29+a/2
            if style in ('phone','plinth','upper'):
                f.box(0,-.197,z,a+.09,.27,a+.1,body)
                panel(f,'vacant' if style=='phone' else default,'hero',0 if style=='phone' else seed,
                      0,-.343,z,a,a,.907)
        if h>14 and w>4.25 and seed%3:
            s=1 if seed%2 else -1
            for k in range(4):
                f.box(s*(w/2-.14-.105*k),-.125,h*.56,.047,.193,min(h*.818,h-4.48),SILVER)
    if style in ('market','canopy'):
        for s in range(round(w/2.23)):
            f.box((s+.5)*w/round(w/2.23)-w/2,-.089,h*.5+2.56,.161,.199,h-5.21,STEEL)
    if h>9.15 and style not in ('under','return','lobby','rear') and (style!='lane' or seed%2==0):
        side=1 if seed%2 else -1
        x=side*(w/2-.42)
        tall=min(6.22 if district!='junk' else 3.85,h-5.45)
        if any(left-.29<x<right+.29 and lo<5.26+tall for left,right,lo,hi in boards):x=-x
        if not any(left-.29<x<right+.29 and lo<5.26+tall for left,right,lo,hi in boards):
            blade(f,x,5.236,tall,USE.get(codes[:1],default),seed,style,side)
    if style=='lane' and h>7.2:
        # Exposed conduits and steel boxes, restricted to the wall return.
        x=(1 if seed%2 else -1)*(w*.5-.126)
        f.box(x,-.102,h*.49,.096,.117,h*.95,'8f9292')
        for t in range(2,int(h),2):f.box(x,-.151,t,.184,.094,.054,STEEL)
        f.box(x-.193,-.142,2.271,.36,.197,.48,'b4b1a4')
    f.box(0,-.051,h-.056,w,.173,.095,SILVER)
    f.pad(0,-.049,h+.005,w-.026,.174,ICE,0,'snowbank')


def panels(e,ground,seed):
    """Lay out all new units around the untouched jambs of functioning interior shops."""
    w=e['width']
    door=e['door']
    assert ground.count('|')==int(bool(door)),(e['i'],e['k'],door)
    blocks=[(-w/2,w/2,ground)]
    if door:
        a,b=door
        left,right=ground.split('|')
        blocks=[(-w/2,a,left or '-'),(a,b,'|'),(b,w/2,right or '-')]
    rng=Random(seed)
    for lo,hi,letters in blocks:
        weights=[(1.3 if k in 'AE' else 1.)*rng.uniform(.91,1.09) for k in letters]
        x=lo
        for k,weight in zip(letters,weights):
            width=(hi-lo)*weight/sum(weights)
            yield x+width*.5,width,k
            x+=width


def case_fit(f,w,goal,mask,taken):
    """Keep real voids and corner bays clear. Some shallow side returns need solid piers."""
    def rect(a,b,depth):
        return sh.Polygon([f.pt(x,y,0)[:2] for x,y in ((a,.002),(b,.002),(b,depth),(a,depth))])
    best=None
    # Extra piers at corners where the party wall cuts through a rectangular display.
    for loss in (0,.35,.75,1.25,1.85,2.3,2.8,3.4):
        if w-loss<1.62:break
        for left,right in ((loss,0),(0,loss),(.5*loss,.5*loss)) if loss else [(0,0)]:
            for depth in sorted(set(min(goal,d) for d in (2.85,2.1,1.68,1.4,1.17,.94,.79,.62)),reverse=True):
                box=rect(-w/2+left+.009,w/2-right-.009,depth)
                if not mask.covers(box) or any(box.intersects(prev) for prev in taken):continue
                score=depth**.45*(w-loss)
                if best is None or score>best[0]:best=(score,left,right,depth,box)
                break
        if best and best[0]>=goal**.45*(w-loss-.35):break
    if not best:return None
    _,left,right,depth,box=best
    taken.append(box)
    return left,right,depth


def pier(f,w,base,default,seed):
    if w<.001:return
    f.box(0,.011,2.502,w,.127,5.07,base)
    f.panel(0,-.072,.287,w,.507,STEEL)
    for j in range(max(1,round(w/.337))):
        x=w*((j+.5)/max(1,round(w/.337))-.5)
        f.panel(x,-.087,2.64,.037,4.73,SILVER,.106)
    if w>.593:
        f.box(0,-.112,1.583,.539,.107,2.32,BLACK)
        panel(f,default,'floor',seed,0,-.172,1.583,.498,2.247,.731)


def rebuild(edges,data):
    parts=[]
    venues={d['id']:d for d in data['venues']}
    mask=sh.union_all([sh.Polygon(w).buffer(.002) for w in data['walls']])
    sh.prepare(mask)
    taken=defaultdict(list)
    for (i,k),(district,style,ground,codes) in PLAN.items():
        e=edges[i,k];old=e['f']
        w=e['width'];h=e['height'];seed=i*10+k
        group='Gate' if district=='hall' else district.capitalize()
        if group in ('West','East'):group+='Cross' if old.y>105 else 'N' if old.y>30 else 'S'
        if group=='Gate' and old.y>0:group+='N'
        f=G('Street8'+group,old.x,old.y,0,old.a)
        # Rejoin the original spatial batches at Unity export. The illustrated
        # atlas is shared across a handful of street sections.
        district_key=f.name
        f.name='Street8'+old.name
        ink_key=(f.name,'front')
        assert ink_key not in streams
        # In triangle-stream vertices, so the Blender edit layer can preserve each actual edge.
        cursor={key:len(v)//12 for key,v in streams.items()}
        base=e['colour']
        default=(venue_use(venues[i]) if e['door'] else USE.get(ground[0].upper(),'other'))
        dest=next((USE[l] for l in codes if l in USE),default)
        boards=[]
        for b in data['billboards']:
            if (b['building'],b['edge'])!=(i,k):continue
            X,Y,Z=b['center'];W,H=b['size']
            x=(X-f.x)*f.c+(Y-f.y)*f.s
            boards.append((x-W/2,x+W/2,Z-H/2,Z+H/2))
        rows=[]
        for j,(x,width,key) in enumerate(panels(e,ground,seed)):
            if width<.002:continue
            g=f.at(x)
            row=dict(level='ground',floor=1,x=round(x,5),width=round(width,5),status='service',use=None)
            rows.append(row)
            if style in ('showroom','atrium'):
                corner.plate(g,width,h,style,seed)
                if style=='showroom':
                    row.update(status='return',use='electronics')
                continue
            if key=='|':
                # The older Shop_* batch includes the complete doorway, sign, canopy and shelves.
                g.panel(0,0,4.108,width,1.816,base)
                row.update(status='preserved',use=default)
                continue
            if key.islower() and style!='lobby':
                awning_return(g,width,style,USE[key.upper()],seed+j)
                row.update(status='return',use=USE[key.upper()])
                continue
            if style=='rear' or width<1.62:
                pier(g,width,base,dest,seed+j)
                continue
            fit=case_fit(g,width,DEPTH.get(i,2.48),mask,taken[i])
            if not fit:
                if key=='-':pier(g,width,base,dest,seed+j)
                else:
                    print('Shallow front',i,k,j,round(width,3))
                    awning_return(g,width,'return',USE[key.upper()],seed+j)
                    row.update(status='display' if key.isupper() else 'return',use=USE[key.upper()],depth=0)
                continue
            l,r,d=fit
            inner=width-l-r
            for side,amount in ((-1,l),(1,r)):
                if amount:pier(g.at(side*(width-amount)*.5),amount,base,dest,seed+j)
            part=g.at((l-r)*.5)
            row.update(depth=d,piers=[l,r])
            if key=='-' or style=='lobby':
                if d>1.15 and (style=='lobby' or j==0):
                    bay.stair(part,inner-.04,d,dest,seed+j)
                    part.panel(0,d+.023,1.552,inner,3.14,BLACK)
                    part.panel(0,0,4.047,inner,1.931,base)
                    letterbox(part,dest,seed,0,-.236,3.761,inner-.107,min(.947,inner/3.65))
                    row.update(status='stairs',use=dest)
                else:
                    bay.shutter(part,inner,seed+j)
                    part.panel(0,0,4.001,inner,2.061,base)
                    row.update(status='shutter')
                continue
            use=USE[key]
            hall=bay.shop(part,inner,d,use,seed+j,'phone' if key=='P' else style,
                          dest if codes and style not in ('arcade','hall','depot') else None,district=='junk')
            row.update(status='display',use=use,stair=bool(hall),to=dest if hall else None)
        if style not in ('showroom','atrium'):
            upper(f,e,style,default,codes,base,boards,seed,rows,district)
        if style=='market':corner.station(f,w)
        if (i,k)==(191,4):
            corner.lightbox(f,-.137*w,9.367,4.53,7.24,'campaign',1)
            corner.lightbox(f,.289*w,9.53,2.267,7.01,'maid',0,'blade')
        if (i,k)==(229,1):
            corner.lightbox(f,4.813,13.32,8.471,8.471,'electronics',0)
            corner.lightbox(f,-4.691,17.61,8.66,2.31,'electronics',1,'sign')
        if (i,k)==(234,2):
            corner.lightbox(f,-.257*w,15.79,6.726,6.726,'hobby',2)
        if (i,k)==(99,5):
            corner.lightbox(f,.081*w,8.681,5.336,4.952,'other',1)
        if (i,k)==(46,1):
            letterbox(f,'maid',0,0,-.353,9.153,w-.68,1.354)
            letterbox(f,'maid',1,0,-.343,11.056,w-.68,1.369)
        if (i,k)==(191,3):
            corner.lightbox(f,0,9.447,3.163,6.697,'maid',1,'blade')
        if (i,k)==(183,3):
            letterbox(f,'electronics',0,0,-.36,h-1.83,w-.43,2.814,.911)
            size=min(w*.53,7.8,h-5.1)
            f.box(-.07*w,-.26,10.2,size+.12,.37,size+.1,'27374a')
            f.sign(-.07*w,-.457,10.2,size,size,'A',3,.89)
        if ink_key in streams:
            target=district_key,'front'
            stream=streams.pop(ink_key)
            if target in streams:streams[target].extend(stream)
            else:streams[target]=stream
        spans={'_'.join(key):[cursor.get(key,0),len(v)//12] for key,v in streams.items()
               if len(v)//12>cursor.get(key,0)}
        parts.append(dict(spans=spans,building=i,edge=k,district=district,style=style,group=group,
                          center=[f.x,f.y],angle=f.a,a=f.pt(-w/2,0,0)[:2],b=f.pt(w/2,0,0)[:2],
                          height=h,width=w,portal=e['door'],rows=rows))
    return parts
