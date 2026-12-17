"""Specific buildings at the station, crossing and high street. All dimensions in metres.

The large glass corners remain inside collision polygons. Cases, closed lifts
and escalators are scenic, not paths. Fixtures use the existing atlas and lit vertices.
"""
from math import ceil,pi
from random import Random
import bays8 as bay
from bays8 import COLOUR,BLACK,STEEL,ICE,SILVER,panel,letterbox

# The long station arcade is divided by illuminated circulation cores, with quieter
# clerestory bands and taller illustrated banners above the cross passages.
def lightbox(f,x,z,w,h,use,k=0,kind='hero',power=.922):
    f.box(x,-.284,z,w+.117,.38,h+.145,'272936')
    f.panel(x,-.481,z,w+.061,h+.061,'fcdaa4',.88)
    if use=='campaign':f.sign(x,-.487,z,w,h,'A',k,power)
    else:panel(f,use,kind,k,x,-.487,z,w,h,power)
    for side in (-1,1):
        f.panel(x+side*(w/2+.024),-.497,z,.034,h,'ffe4a6',1.22)
    f.pad(x,-.291,z+h/2+.08,w+.146,.409,ICE,0,'snowbank')


def station(f,w):
    # Tall individual tenants and banners are read from the station, the west
    # crossing and at the sharp angle of descent into the low shop fronts.
    lightbox(f,-18.47,10.19,5.83,9.29,'campaign',2)
    lightbox(f,18.79,9.75,6.64,6.64,'hobby',2)
    lightbox(f,-5.27,8.683,7.59,5.68,'electronics',1)
    lightbox(f,6.85,14.7,8.15,4.80,'campaign',0)
    for i,(x,kind) in enumerate(((-12.09,'electronics'),(.18,'hobby'),(12.68,'electronics'))):
        g=f.at(x)
        g.box(0,-.157,11.47,1.19,.445,12.89,'232e45')
        for t in (-.541,.541):
            g.panel(t,-.397,11.47,.047,12.75,'ffb272',1.63)
        for j in range(2):
            panel(g,kind,'blade',i+j,0,-.394,8.194+j*6.37,.944,5.44,.934)
        for j in range(4):
            g.box(1.612,-.142,5.717+1.185*j,1.933,.405,1.079,'332e36')
            panel(g,kind,'display',i+j,1.612,-.352,5.717+1.185*j,1.855,.951,.852)
    for h in (5.20,18.08):
        f.box(0,-.255,h,w,.482,.22,'576068')
        for i in range(11):
            f.panel(w*((i+.5)/11-.5),-.508,h,w/11-.076,.089,'ffd3a3',1.42)
    # Top edge posts. Evenly broken joints instead of a continuous self-lit stripe.
    for i in range(8):
        x=w*((i+.5)/8-.5)
        f.box(x,-.379,17.914,.148,.853,.14,STEEL)
        f.box(x,-.81,17.854,.567,.143,.14,'727379')
        f.pad(x,-.81,17.779,.507,.13,'fff1c6',1.69)


def lobby(g,w,d,h,seed):
    """Set back the window floor and create floor-to-ceiling double steel doors."""
    bay.cavity(g,w,d,h,.009,'283950','796c68')
    n=max(3,round(w/1.71))
    for j in range(n):
        x=w*((j+.5)/n-.5)
        f=g.at(x)
        a=w/n
        if j in (n//2,n//2-1):
            f.box(0,.186,1.508,a-.052,.126,3,'283340')
            f.panel(0,.108,1.469,a-.129,2.838,'637585',.156)
            for t in (.383,1.206,1.268,2.367):f.panel(0,.102,t,a-.12,.034,ICE,.19)
            s=1 if j==n//2-1 else -1
            f.box(s*(a*.5-.203),.078,1.32,.039,.042,.651,'d9d1ba')
            f.panel(0,.076,2.842,a-.12,.068,'ffead1',.783)
        elif j%3!=1:
            f.box(0,d*.59,.529,a*.851,d*.42,1.028,'211a2b')
            f.panel(0,d*.341,1.024,a*.84,.051,'e79554',1.21)
            f.box(0,d*.66,1.935,.092,.085,1.826,STEEL)
            f.sign(0,d*.553,1.918,a*.776,a*.776,'A',3+j%2,.552)
        f.panel(0,d-.022,h-.476,a*.87,.14,'ffce8b',1.42)
        f.panel(0,.704,h-.204,a-.102,.068,'fec180',.845)
        f.panel(0,-.018,h*.5,a-.032,h-.074,'7fa7bd',0,'glass')
        f.box(-a*.5+.015,-.031,h*.5,.077,.142,h,'4b5967')
    g.box(0,-.038,.093,w,.151,.149,STEEL)
    g.panel(0,-.045,h*.823,w,.057,STEEL)


def escalators(f,w,style):
    """Oblique stair stringers and warm nosings behind a cool glass rainscreen."""
    run=w-.85
    n=20
    for j in range(4):
        z=5.2+3.81*j
        side=1 if j%2==0 else -1
        f.panel(0,1.317,z+1.893,w,3.823,'2c4568',.223)
        for s in (-1,1):
            f.at(s*w*.5,.65,0,-s*pi/2).panel(0,0,z+1.895,1.32,3.815,STEEL)
        for k in range(n):
            x=side*run*((k+.5)/n-.5)
            step=z+3.81*(k+.5)/n
            f.panel(x,.758,step,run/n,.182,'abc1cd',.21)
            f.panel(x,.739,step+.084,run/n,.032,'fff2cf',1.45)
        for a,b,c,light in ((-.294,.26,'c7cecf',.28),(-.192,.041,'f2ab55',1.25),
                             (.739,.087,'1b283e',.14),(.817,.032,'ffe6ac',1.37)):
            x=side*run*.5
            f.face([(-x,.583,z+a), (x,.583,z+3.81+a),
                    (x,.583,z+3.81+a+b),(-x,.583,z+a+b)],c,light)
        f.box(0,-.025,z,w,.281,.19,'5d6a7b')
        f.panel(0,-.177,z,w-.031,.043,'91e5ff',.987)
        f.panel(0,-.051,z+1.923,w,3.71,'6193ba',0,'glass')
        f.pad(0,.677,z+3.803,w,1.34,'6e787f')
    for k in range(6):
        f.box(w*(k/5-.5),-.117,12.81,.073,.138,15.41,'8094a3')
    letterbox(f,'electronics',1,0,-.273,20.66,w-.38,1.33,.88)


def plate(f,w,h,style,seed):
    """Street-storey returns around the large corner building and office lobby."""
    is_depot=style=='showroom'
    depth=1.31 if is_depot else 1.62
    n=max(1,round(w/6.37))
    for i in range(n):
        x=w*((i+.5)/n-.5)
        if is_depot:
            bay.display(f.at(x),w/n-.017,depth,'electronics',seed+i)
        else:lobby(f.at(x),w/n-.013,depth,4.854,seed+i)
    # Behind the narrow joints, seal the interior on both sides of each mullion.
    f.panel(0,depth+.029,1.52 if is_depot else 2.434,w,3.09 if is_depot else 4.89,'1d2632')
    for j in range(1,n):
        f.box(w*(j/n-.5),-.067,1.542 if is_depot else 2.424,.039,.121,3.113 if is_depot else 4.89,SILVER)
    if is_depot:
        f.box(0,-.115,4.026,w,.353,2.033,'243244')
        f.box(0,-.815,3.199,w,1.63,.155,'464b59')
        for z,tint in ((3.075,'ffe4b9'),(3.271,'61dfff')):
            f.panel(0,-1.667,z,w-.076,.058,tint,1.83)
        for i in range(max(1,n//2)):
            x=w*((i+.5)/max(1,n//2)-.5)
            panel(f,'vacant','display',1,x,-.329,4.174,min(w-.34,8.772),1.453,.956)
        if w<12:
            escalators(f,w,style)
        else:
            for k in range(4):
                z=5.097+k*3.71+1.856
                f.panel(0,.806,z,w,3.79,'1b2c42',.117)
                for m in range(10):
                    x=(m-4.5)*w/10
                    panel(f,'electronics','display',k+m,x,.52,z-.455,w/10-.11,.723,.769)
                    f.panel(x,.321,z+1.148,w/10-.14,.054,'ffedbb',1.37)
                    f.panel(x-w/20,.026,z,.123,3.74,STEEL)
                f.panel(0,-.005,z,w,3.58,'629bbc',0,'glass')
                f.box(0,-.051,z-1.739,w,.221,.3,SILVER)
            lightbox(f,-w*.29,11.66,7.87,9.74,'vacant',1)
            lightbox(f,w*.132,11.776,8.59,8.59,'campaign',4)
        start=20.14
    else:
        f.box(0,-.166,4.92,w,.449,.231,'34435a')
        start=5.024
        for t in (4.819,4.964):f.panel(0,-.402,t,w-.024,.05,'ffd59a',1.57)
    levels=round((h-start)/3.902)
    span=(h-start)/levels
    r=Random(seed)
    f.panel(0,0,(h+start)*.5,w,h-start,'2d3845',.115)
    for k in range(levels):
        z=start+span*(k+.5)
        f.panel(0,-.021,z,w-.085,span*.898,'192c44',.15)
        m=max(1,round(w/3.59))
        for j in range(m):
            x=w*((j+.5)/m-.5)
            c=r.choice(('ffe5b1','b2d6e9','dee9ec')) if r.random()>.795 else '264159'
            f.panel(x,-.049,z,w/m-.118,span*.733,c,.161 if c=='264159' else .33)
            if c!='264159':f.panel(x,-.057,z+span*.221,w/m-.186,.044,'f5e8c8',.861)
    for j in range(1,max(2,round(w/1.8))):
        x=w*(j/max(2,round(w/1.8))-.5)
        f.panel(x,-.076,(h+start)*.5,.071,h-start,'607483')
    if not is_depot and w>6:
        reach=min(16,h-5)
        f.box(0,-.71,4.715,w,1.44,.146,STEEL)
        f.pad(0,-.72,4.636,w-.106,.162,'ffdfb4',1.13)
        for j in range(max(1,round(w/9))):
            x=w*((j+.5)/max(1,round(w/9))-.5)
            f.rod((x,-.18,4.86),(x,-.172,reach+4.8),.081,STEEL,sides=4)
            f.rod((x,-.16,6.107),(x,-1.246,4.827),.041,SILVER,sides=4)
            f.panel(x,-.27,10.35,.041,10.274,'ffc989',.83)
        if seed%3!=0 or w>19:
            lightbox(f,min(3.077,w*.283),10.815,4.63,7.408,'campaign',1 if w>17 else 2,.841)
    f.box(0,-.071,h-.061,w,.166,.127,STEEL)
