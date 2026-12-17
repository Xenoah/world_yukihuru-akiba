"""Glazed retail bays and stair lobbies, in local metres. +Y is behind the glass."""
from math import pi,sin,cos,ceil,floor,atan2
from random import Random
import signage8 as ink

# Base cladding / enamel / luminous tube / warm or cool white
COLOUR={
 'game':        ('351838','c32736','ff5145','fff3d3'),
 'hobby':       ('203565','145dbc','64e8ff','fff6ef'),
 'electronics': ('193552','216890','55eafa','d8f3ff'),
 'food':        ('462127','9c2b1e','ff803b','ffe0a5'),
 'maid':        ('4f3446','b04d78','ff92c8','ffe5ce'),
 'discount':    ('55303b','d33c27','ffd332','fff3d3'),
 'other':       ('453c41','8a6856','ffc575','fff3db'),
 'vacant':      ('303a49','59616d','8693a4','adbfde')}
SILVER='a2aeb5'
BLACK='101725'
STEEL='3d4753'
ICE='d8e5ee'


def panel(f,use,kind,variant,x,y,z,w,h,power):
    f.panel(x,y,z,w,h,'ffffff',power,'front',ink.uv(use,kind,variant%ink.COUNTS[kind]))


def rail(f,x,y,z,w,h,colour=STEEL):
    f.panel(x,y,z,w,h,colour)
    f.panel(x,y-.007,z+.40*h,w,h*.09,SILVER,.08)


def letterbox(f,use,k,x,y,z,w,h,lit=1.01):
    """The light source sits in a deep returned case, with an enamel rim."""
    body,band,tube,lamp=COLOUR[use]
    f.box(x,y+.127,z,w,.237,h,body)
    f.panel(x,y,z,w-.037,h-.034,band,.16)
    f.panel(x,y-.006,z-h*.5+.046,w-.082,.045,tube,1.2)
    panel(f,use,'sign',k,x,y-.012,z+.022,min(w-.088,h*4.92),h-.115,lit)
    if w>h*5.10:
        extra=(w-h*4.92)*.46
        for sign in (-1,1):
            a=x+sign*(w*.5-extra*.5-.047)
            for off,brightness in ((-.23,.72),(-.14,1.51),(.19,.63)):
                f.panel(a,y-.012,z+h*off,extra*.87,h*.048,tube,brightness)


def folded(f,w,reach,use,j,z):
    """Under-lit arcade roof, translucent fabric valance or folded steel brow."""
    body,band,tube,lamp=COLOUR[use]
    if use in ('food','maid') or j%7==1:
        n=2*max(3,round(w*.93))
        for i in range(n):
            x=-w/2+i*w/n;X=x+w/n
            c=(band if i%2 or use=='food' else 'eddcbe')
            f.face([(x,.014,z+.23),(x,-reach,z-.066),(X,-reach,z-.066),(X,.014,z+.23)],c,.15)
            f.panel((x+X)/2,-reach,z-.15,X-x,.176,c,.22)
            if i%2==0:f.panel((x+X)/2,-reach-.008,z-.208,X-x,.022,lamp,.57)
        f.pad(0,-reach+.062,z-.057,w-.035,.09,ICE,.018)
    else:
        f.box(0,-reach*.5,z,w,reach,.136,body)
        f.pad(0,-reach*.51,z+.076,w-.024,reach*.95,ICE)
        f.panel(0,-reach-.01,z,w,.082,band,.37)
        f.panel(0,-reach-.015,z+.035,w,.027,tube,1.53)
        if j%2:
            f.panel(0,-reach-.014,z-.052,w,.014,lamp,1.1)
        if w>2.6:
            for m in range(1,ceil(w/1.34)):
                f.box(w*(m/ceil(w/1.34)-.5),-reach*.49,z-.094,.046,reach*.97,.053,STEEL)
    for s in (-1,1):
        if w>1.8:f.rod((s*w*.412,-.09,z-.37),(s*w*.412,-reach*.91,z-.087),.019,SILVER,sides=4)
    if j%3:
        f.box(0,-reach*.76,z-.127,w*.88,.112,.044,lamp,1.87)
    else:
        n=max(1,round(w/1.27))
        for l in range(n):
            x=w*((l+.5)/n-.5)
            f.box(x,-reach*.69,z-.089,.26,.25,.057,'818178')
            f.pad(x,-reach*.69,z-.122,.19,.18,lamp,2.43)


def cavity(f,w,depth,h,base,tint,shade='6c6260'):
    # A full floor, back, ceiling and reveals. No flat window pasted over a wall.
    f.pad(0,depth/2,base,w,depth,shade,.09)
    f.pad(0,depth/2,base+h,w,depth,'aeb3ad',.19)
    f.panel(0,depth,base+h/2,w,h,tint,.22)
    for s in (-1,1):
        f.at(s*w/2,depth/2,0,-s*pi/2).panel(0,0,base+h*.5,depth,h,'85786f',.13)


def stair(f,w,d,use,k):
    """A visible flight behind a closed glazed door. It does not open into a collision wall."""
    body,band,tube,lamp=COLOUR[use]
    cavity(f,w,d,3.1,.024,body)
    n=max(3,min(11,int((d-.19)/.227)))
    stride=(d-.19)/n
    for j in range(n):
        y=.151+stride*j;z=.065+.173*j
        f.panel(0,y,z+.086,w-.08,.173,'5b5353')
        f.pad(0,y+stride*.5,z+.173,w-.08,stride,'a69b8d',.23)
        f.panel(0,y-.008,z+.159,w-.08,.022,'f7d08b',.24)
    for s in (-1,1):
        x=s*(w/2-.094)
        f.rod((x,.124,.95),(x,d-.08,.94+n*.173),.033,SILVER,sides=5)
    f.panel(0,d-.016,2.411,w-.12,.12,lamp,1.71)
    f.box(0,d*.51,2.94,.093,d*.91,.042,lamp,2.1)
    for s in (-1,1):f.box((w-.064)*s*.5,-.035,1.47,.071,.081,2.94,STEEL)
    f.panel(0,-.042,1.4,w-.11,2.767,'698aaf',0,'glass')
    f.box(.057,-.078,1.39,.059,.056,2.75,STEEL)
    for z in (.46,1.14,1.205,2.76):
        f.panel(0,-.091,z,w-.073,.025 if z<2 else .094,lamp,.16)
    f.box(-.115,-.091,1.09,.025,.037,.452,SILVER)
    # Dark aluminium jamb with floor numbers and a tenant directory.
    x=.5*w-.29
    f.box(x,-.087,1.59,.536,.072,2.314,BLACK)
    panel(f,use,'floor',0,x,-.133,1.59,.496,2.202,.95)
    f.panel(0,-.08,2.935,w-.054,.21,band,.24)
    f.panel(0,-.089,2.916,w*.86,.038,lamp,1.2)


def shutter(f,w,k):
    f.box(0,.025,1.51,w,.082,3.02,'444a55')
    for i in range(26):
        z=.093+i*.106
        f.panel(0,-.023,z,w-.086,.095,'89919b',.035)
        f.panel(0,-.027,z+.037,w-.086,.013,'bfd3df',.097)
    f.box(0,-.053,.125,w,.077,.125,STEEL)
    for s in (-1,1):f.box(s*(w-.069)*.5,-.04,1.472,.072,.103,2.93,SILVER)
    f.box(0,-.065,.384,.247,.051,.106,BLACK)
    if k%2:panel(f,'vacant','sign',k,-w*.188,-.054,1.611,.731,.191,.17)


def display(f,w,d,use,k):
    from contents8 import stock
    body,band,tube,lamp=COLOUR[use]
    cavity(f,w,d,2.952,.057,body,'836b54' if use in ('food','maid') else '63677a')
    # Narrow rear light above the stock volumes.
    f.box(0,d*.64,2.788,w*.894,.098,.056,lamp,1.83)
    f.panel(0,d-.018,2.611,w*.937,.038,tube,1.39)
    stock(f.at(0,0,.057),w,d,use,k)
    n=max(1,round(w/(1.92 if use=='game' else 1.54)))
    frame='724830' if use=='food' else 'afb8c1' if use=='electronics' else STEEL
    for j in range(n):
        x=w*((j+.5)/n-.5)
        f.panel(x,-.029,1.494,w/n-.023,2.77,'809abc',0,'glass')
        if j:f.box(x-w/(2*n),-.047,1.466,.046,.076,2.849,frame)
    for s in (-1,1):
        f.box(s*(w-.063)*.5,-.061,1.494,.077,.095,2.997,frame)
    f.box(0,-.046,.123,w,.118,.202,body)
    rail(f,0,-.12,.222,w,.052)
    f.panel(0,-.097,2.846,w,.073,lamp,1.38)
    if use=='food':
        # Cloth panels and a warm timber threshold.
        f.box(0,-.09,2.603,w-.082,.062,.057,'74512e')
        m=max(3,round(w/.58))
        for j in range(m):
            x=w*((j+.5)/m-.5)
            f.panel(x,-.127,2.376,w/m-.022,.42-(j%3)*.051,band,.35)
            f.panel(x,-.136,2.246,w/m-.024,.026,'ffcc86',.44)
        for z in (.28,.362,.444):f.panel(0,-.092,z,w,.069,'a36539',.2)
    if use=='game':
        for s in (-1,1):
            f.panel(s*(w/2-.078),-.118,1.53,.045,2.59,tube,1.25)
        f.panel(0,-.074,2.53,w-.08,.083,'ffe052',.85)
    if w>2.3 and k%3:
        side=1 if k%2 else -1
        x=side*(w/2-.57)
        f.box(x,-.082,1.887,.698,.056,.764,BLACK)
        panel(f,use,'hero',k,x,-.117,1.89,.662,.668,.81)
    if k%3==2:
        for z in (1.06,1.109):f.panel(0,-.106,z,w-.065,.014,lamp,.37)


def shop(f,w,depth,use,k,style,upper=None,junk=False):
    body,band,tube,lamp=COLOUR[use]
    if use=='vacant':
        shutter(f,w,k)
        f.box(0,.02,3.91,w,.17,1.93,'777f89')
        f.panel(0,-.07,3.94,w-.16,1.12,'3a4243')
        return
    # Some side passages have a full-height stair bay. Never cut an existing open shop.
    stairway=upper and w>=4.97 and depth>1.24 and (style in ('slim','junction','upper','stairs') or k%4==1)
    hall=min(2.17,max(1.72,w*.225)) if stairway else 0.
    side=1 if k%2 else -1
    inner=w-hall-.13
    center=-side*hall*.5
    f.box(0,.096,4.025,w,.29,2.167,body)
    if hall:
        stair(f.at(side*(w-hall)*.5),hall-.027,min(2.82,depth),upper,k)
        letterbox(f,upper,k,side*(w-hall)*.5,-.171,3.45,hall-.03,.69,.86)
    n=max(1,ceil(inner/7.6))
    for j in range(n):
        display(f.at(center+inner*((j+.5)/n-.5)),inner/n-.026,depth,use,k+j)
    for j in range(1,n):
        f.box(center+inner*(j/n-.5),-.035,1.505,.037,.103,3.01,STEEL)
    if hall:
        f.box(side*(w*.5-hall-.03),-.067,1.53,.093,.112,3.061,STEEL)
    f.panel(0,depth+.013,1.51,w,3.053,'232936')
    for s in (-1,1):f.box(s*(w-.082)/2,-.015,1.505,.094,.222,3.01,body)
    f.panel(center,-.085,3.07,inner,.16,band,.45)
    z=(2.996 if junk else 3.173)+(k%3)*.072
    reach=(.70 if junk else 1.053)+(k%4)*.071
    folded(f,w-.054,reach,use,k,z)
    height=min(1.477,max(.67,(inner+.05)/4.17))
    signz=3.967 if junk else 4.15
    if style in ('arcade','hall','depot'):
        signz=4.17;height=1.455
    y=-.404 if k%3 else -.343
    if style in ('depot','phone'):
        f.box(center,y+.12,signz,inner+.05,.22,height,body)
        panel(f,'vacant','display',int(style=='depot'),center,y-.015,signz,
              min(inner-.037,height*4.58),height-.07,.98)
        for s in (-1,1):
            f.panel(center,y-.025,signz+s*(height/2-.013),inner,.026,tube,1.32)
    else:
        letterbox(f,use,k,center,y,signz,inner+.045,height,1.02 if not junk else .872)
    if height<1.01:
        for v in range(3):
            f.panel(center,-.143,4.754+v*.069,inner,.044,STEEL)
    if hall:
        x=side*(w-hall)*.5
        panel(f,upper,'sign',k+1,x,-.149,4.408,hall-.061,.484,.88)
        f.panel(x,-.141,4.808,hall-.091,.035,lamp,1.22)
    if not junk and k%3!=1:f.halo(center,-.502,signz,inner*1.16,2.74,tube,.103)
    return bool(hall)
