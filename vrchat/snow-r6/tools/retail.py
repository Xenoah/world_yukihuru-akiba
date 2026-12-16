"""Fictional, walkable ground-floor interiors.

The outside footprint comes from blocks.buildings. Interior dimensions and
departments are art direction, not data about any tenant. Local +Y points into
the shop. Wall racks and island faces point toward -Y before rotation.
"""
from math import pi, cos, sin
from random import Random
from shapely.geometry import Polygon
from mesh import D, rect
import workshop,shopfront
from pathlib import Path
import json

# Hand fitted to clear the actual shell, the street and the station. Shop 12
# follows the return of the left party wall. Nothing passes through a facade.
# id -> depth, department, entrance board, rear boards, demonstration posters
PLAN = {
    12: (10.4,'parts',0,(14,0,6),(4,6,7)),
    43: (12.7,'books',13,(13,7,12),(5,3,4)),
    46: (9.3,'cameras',5,(5,9,8),(1,6,1)),
    57: (11.7,'audio',1,(1,2,9),(0,2,3)),
    98: (7.75,'parts',0,(6,9,3),(4,6,7)),
    106:(13.,'radio',2,(2,14,9),(7,3,6)),
    128:(4.,'radio',2,(0,2,6),(3,7,4)),
    155:(10.6,'audio',1,(1,2,14),(2,0,3)),
    158:(12.,'cameras',5,(5,8,9),(1,6,1)),
    173:(5.8,'books',13,(13,7,3),(3,4,7)),
    183:(12.5,'computers',12,(8,12,6),(5,4,6)),
    191:(11.7,'audio',1,(1,14,9),(2,0,3)),
    200:(11.7,'books',13,(13,2,7),(7,5,3)),
    204:(7.4,'parts',3,(14,0,9),(4,6,7)),
    224:(8.15,'computers',8,(12,8,9),(5,4,6)),
    247:(12.4,'computers',12,(12,8,14),(5,6,4)),
}
# wall finish, shelf fascia, lamp strip, lining, spotlight, shelf artwork
STYLES = {
    'parts':('515960','8da4ab','8bf6dd','2b4554','fff0cc',(0,2,4,6)),
    'books':('865b40','dcb581','ffbd6c','51372e','ffdaa0',(5,6,1,4)),
    'cameras':('363643','928f99','cae9ff','202031','deedff',(1,3,7,0)),
    'audio':('744335','c78953','ffd188','412f34','ffe3af',(3,1,5,7)),
    'radio':('355754','94ac8b','bbf8a1','20383b','ffecb6',(2,6,1,4)),
    'computers':('324067','889ec9','7cdfff','1c2943','d8eaff',(1,3,6,7)),
}
for _id in shopfront.THEMES:
    _kind=shopfront.PROGRAM[_id][0]
    PLAN[_id]=(PLAN[_id][0],_kind,1000+_id,(),())
    STYLES[_kind]=shopfront.THEMES[_id]
RIM='8f959e'
IVORY='efe8cd'
BLACK='141d29'
DARK='344253'

def step(i,w):
    return (4.10, w*.5-3.7) if i==12 else (PLAN[i][0],0.)

def footprint(g,w,i):
    depth=PLAN[i][0]
    split,inset=step(i,w)
    outline=[(-w/2,-.24),(w/2,-.24),(w/2,depth),(-w/2+inset,depth)]
    if inset:outline.extend([(-w/2+inset,split),(-w/2,split)])
    return Polygon([g.pt(x,y,0)[:2] for x,y in outline])

def shell(g,w,i):
    depth,kind,_,_,_=PLAN[i]
    wall,trim,accent,lining,light,_=shopfront.THEMES.get(i,STYLES[kind])
    split,inset=step(i,w)
    # Cut from two separate slabs where the footprint steps in.
    zones=[(0,split,0)]
    if inset:zones.append((split,depth,inset))
    for lo,hi,dx in zones:
        y=(lo+hi)*.5
        g.box(dx*.5,y,.06,w-dx,hi-lo,.12,'938c86',collide=True)
        g.box(dx*.5,y,3.16,w-dx,hi-lo,.17,'757782')
        g.box(-w*.5+dx+.04,y,1.55,.08,hi-lo,3.04,wall,collide=True)
    if inset:g.box((-w+inset)*.5,split-.04,1.55,inset,.08,3.04,wall,collide=True)
    g.box(w*.5-.04,depth*.5,1.55,.08,depth,3.04,wall,collide=True)
    g.box(inset*.5,depth-.04,1.55,w-inset,.08,3.04,lining,collide=True)
    # Retain the warm entry light, long rear area lit separately.
    front=4. if i in (12,128) else 5.8
    g.light(0,front*.45,2.72,light,2.5,7.3)
    if depth>7:g.light(.2,depth-2.48,2.68,light,1.8,5.8)
    if kind=="maid":return depth
    for side in (-1,1):
        n=max(1,round(depth/3.25))
        for j in range(n):
            y=.46+(j+.5)*(depth-.92)/n
            g.box(side*w*.24,y,3.044,.185,(depth-.92)/n-.08,.062,BLACK)
            g.box(side*w*.24,y,2.986,.115,(depth-.92)/n-.145,.056,light,2.38)
    return depth

def _dial(g,x,y,z,r,c,e=0,sides=10):
    workshop._circle(g,x,y,z,r,c,e,sides)

def _camera(g,kind):
    # Generic unbranded body, offset prism, raised shutter and three-part lens.
    metal=('b6baba','494852','95725b')[kind%3]
    g.box(0,0,.068,.222,.102,.134,BLACK)
    g.box(0,0,.125,.223,.104,.031,metal)
    g.box(.018,0,.151,.07,.085,.027,metal)
    g.box(-.092,-.015,.075,.046,.113,.123,'333746')
    g.box(-.074,-.02,.15,.021,.021,.019,IVORY)
    g.panel(.018,-.044,.151,.038,.014,BLACK)
    for y,depth,r,c in [(-.052,.041,.062,metal),(-.093,.049,.057,BLACK),(-.142,.018,.058,'364653')]:
        g.rod((.019,y-depth,.071),(.019,y,.071),r,c,sides=12)
    for n,(r,c) in enumerate([(.058,BLACK),(.047,'747976'),(.042,'16263b'),(.03,'2d5260'),(.021,'151e27')]):
        _dial(g,.019,-.161-n*.001,.071,r,c,.08,12)
    _dial(g,.034,-.168,.086,.008,'83decf',.45,7)

def _books(g,w,seed):
    # Individually bound volumes, printed blocks and occasional face-out covers.
    r=Random(seed)
    palette=['ac5542','88b7ad','cf8d42','40576e','96867e','ecdfc3','397484','c18777','56404c']
    n=max(5,round(w/.056))
    for j in range(n):
        x=w*((j+.5)/n-.5);b=w/n*.939;h=r.uniform(.216,.317);d=r.uniform(.138,.185)
        tone=r.choice(palette)
        g.box(x,-d*.5,h*.5,b,d,h,tone)
        g.pad(x,-d*.52,h+.001,b*.78,d*.85,'e5d3b0')
        g.panel(x,-d-.002,h*.735,b*.72,h*.288,BLACK if tone=='ecdfc3' else IVORY)
        g.panel(x,-d-.002,h*.133,b*.88,.018,'e5af53')

def _radio(g,t):
    # Dial scale, tuning wheels and grille. No station markings or badges.
    trim=('ae7550','8a6958','3d5552')[t%3]
    g.box(0,0,.145,.478,.21,.289,trim)
    g.panel(0,-.106,.15,.44,.24,BLACK)
    for k in range(12):
        g.panel(-.105,-.11,.055+.017*k,.178,.008,'bf9671')
    g.panel(.104,-.108,.205,.183,.065,'e9c776',.68)
    for j in range(14):
        g.panel(.02+.013*j,-.112,.221,.004,.032 if j%4==0 else .016,'6f472b')
    g.panel(.062+.031*(t%4),-.115,.199,.007,.06,'a22715')
    for x in [.053,.153]:
        for k,c in enumerate(['807b6b',BLACK,'ceaf85']):
            _dial(g,x,-.11-.002*k,.096,.039-.008*k,c)
    g.box(0,.036,.303,.186,.062,.033,BLACK)
    g.rod((-.184,.034,.293),(-.224,.076,.574),.006,'bfc1b5',sides=5)

def _screen(g,t):
    # Original test pattern with no copied computer UI.
    c=('77fad6','6ec4ff','fd9a73')[t%3]
    g.box(0,.046,.032,.24,.15,.055,'263a51')
    g.box(0,.079,.14,.055,.045,.196,RIM)
    g.box(0,.024,.267,.504,.052,.316,BLACK)
    g.panel(0,-.004,.268,.479,.277,'1c3847',.25)
    for j in range(18):
        h=.028+.19*abs(sin(j*.55+t)*cos(.27*j))
        g.panel((j-8.5)*.024,-.007,.141+h*.5,.017,h,c,.56)
        g.panel((j-8.5)*.024,-.008,.153+h,.017,.006,IVORY,1.)
    g.box(0,-.15,.015,.415,.142,.028,'9ea7b1')
    for j in range(4):
        for k in range(10):
            g.pad((k-4.5)*.04,-.15+(j-1.5)*.033,.031,.036,.026,BLACK if j+k else c)

def _turntable(g,t):
    # Record platter, spindle and pivot. All blanks are unlabelled.
    g.box(0,0,.052,.515,.407,.103,'735642')
    g.pad(0,0,.105,.49,.39,'bab5a5')
    for j,(radius,col) in enumerate([(.18,DARK),(.167,BLACK),(.149,'283139'),(.134,BLACK),(.057,'db875d'),(.009,RIM)]):
        z=.107+.0015*j
        rim=[(-.051+radius*cos(a*pi/10),radius*sin(a*pi/10),z) for a in range(20)]
        for k in range(1,19):g.face([rim[0],rim[k],rim[k+1]],col)
    g.box(.186,.128,.126,.061,.072,.043,DARK)
    g.rod((.182,.123,.15),(.088,-.084,.145),.007,RIM,sides=6)
    g.box(.084,-.087,.143,.029,.044,.029,'444553')
    g.panel(0,-.205,.052,.462,.048,BLACK)
    for j in range(4):g.panel(.101+j*.034,-.208,.05,.024,.019,'edd691',.68)

def _rack(g,w,kind,n,r,back):
    # Deep texture-backed modules. The solid shelf nose is inside the box
    # collider, so no stock extends into the measured circulation path.
    wall,trim,accent,lining,light,tiles=STYLES[kind]
    g.box(0,.081,1.153,w,.319,2.304,lining)
    g.collide(0,-.068,1.161,w,.618,2.322)
    g.sign(0,-.082,1.188,w-.086,2.084,'S',tiles[n%len(tiles)],.49)
    for t in (-1,1):g.box(t*(w/2-.021),-.192,1.153,.042,.228,2.275,wall)
    g.box(0,-.215,2.29,w,.321,.065,trim)
    g.box(0,-.302,2.241,w-.079,.062,.033,light,1.47)
    g.box(0,-.234,.092,w,.283,.177,lining)
    g.panel(0,-.377,.08,w-.112,.033,light,.68)
    if back and n==10:
        exhibit(g,w,kind,accent)
        g.box(0,-.227,.617,w-.055,.286,.044,trim)
        return
    # Partial runs of foreground objects leave the deep product recess visible.
    for j,h in enumerate((.218,.629,1.029,1.429,1.842)):
        g.box(0,-.221,h,w-.052,.281,.028,trim)
        g.panel(0,-.365,h-.011,w-.086,.024,accent,.24)
        if n%3==0 and j in (1,3):continue
        a=w*(.24 if (n+j)%2 else -.24)
        if kind=='books' and j in (2,3):
            if back or n%3==1:
                b=.307
                g.box(a,-.146,h+.188,b+.011,.07,.346,wall)
                g.sign(a,-.184,h+.189,b,.323,'P',(n+j)%8,.51)
                if back and j==2:_books(g.at(-a,-.129,h+.014),.505,n+71)
            continue
        if back and j==2 and n%3==0:
            if kind=='cameras':_camera(g.at(a,-.153,h+.014),n)
            elif kind=='audio':g.sign(a,-.093,h+.207,.355,.341,'P',2,.65)
            else:g.sign(a,-.093,h+.207,.355,.341,'P',{'parts':4,'computers':5,'radio':7}[kind],.65)
            continue
        count=3 if j%2 else 2
        step=min(.24,w*.4/count)
        tone=r.choice([wall,trim,'996241','3a7b8d','a8a397','76818d'])
        for k in range(count):
            x=a+(k-(count-1)/2)*step
            ht=r.uniform(.143,.238)
            g.box(x,-.217,h+.014+ht*.5,step-.017,.189,ht,tone if k!=1 else trim)
            g.panel(x,-.314,h+.012+ht*.67,step*.65,.038,'f4e0b6',.1)
            g.panel(x,-.368,h+.01,step*.44,.032,IVORY,.24)

def stock(g,kind,t,c):
    """A compact product demonstration on a minimum 0.68 x 0.55 metre worktop."""
    if kind=='cameras':
        _camera(g.at(-.135,0),t)
        _camera(g.at(.119,.057,0,-.24),t+1)
        for j in range(2):
            x=.049+.119*j
            g.rod((x,-.145,0),(x,-.145,.114),.048,BLACK,sides=10)
            g.rod((x,-.145,.088),(x,-.145,.102),.049,RIM,sides=10)
            for r,z,col in [(.048,.114,DARK),(.036,.115,'294550')]:
                points=[(x+r*cos(a*pi/5),-.145+r*sin(a*pi/5),z) for a in range(10)]
                for k in range(1,9):g.face([points[0],points[k],points[k+1]],col)
    elif kind=='books':
        # Standing bindings with two offset magazines, cover and page block.
        _books(g.at(0,.145,0),.545,t*19)
        for j in [-1,1]:
            for k in range(2):
                f=g.at(j*.13,-.127,k*.041,.074*j*k)
                f.box(0,0,.02,.205,.15,.04,'ded3b0')
                f.box(0,0,.039,.215,.155,.005,'9c483a' if j==1 else DARK)
                f.pad(0,0,.043,.186,.134,'ffffff',.53,'print',rect('P',(t+j)%8))
    elif kind=='radio':_radio(g,t)
    elif kind=='computers':_screen(g,t)
    elif kind=='audio':
        if t%2:_turntable(g,t)
        else:workshop._audio(g,c)
    elif t%3==0:workshop._board(g,True)
    elif t%3==1:workshop._parts(g,c,2)
    else:workshop._scope(g.at(0,.107),c,t,True)

def _display(g,w,d,kind,seed,posters):
    # Open-sided cases. Local X is the long axis, facing the central aisle.
    wall,trim,accent,lining,light,tiles=STYLES[kind]
    g.box(0,0,.196,w-.095,d-.093,.142,BLACK)
    g.box(0,0,.506,w-.043,d-.042,.494,wall)
    g.box(0,0,.769,w,d,.048,trim)
    g.pad(0,0,.795,w-.027,d-.025,lining)
    g.collide(0,0,.86,w,d,1.48)
    for side in [-1,1]:
        f=g.at(a=pi if side==1 else 0)
        f.panel(0,-d/2+.017,.324,w-.082,.021,accent,.72)
        for j in range(max(1,round(w/.619))):
            m=max(1,round(w/.619))
            x=w*((j+.5)/m-.5)
            f.panel(x,-d*.5+.014,.536,w/m-.068,.364,lining)
            f.sign(x,-d*.5+.011,.536,min(.42,w/m-.088),.339,'S',tiles[(j+seed+side)%len(tiles)],.53)
        t=g.at(a=pi*.5*side)
        t.panel(0,-w*.5+.018,.513,d-.1,.425,lining)
        t.sign(0,-w*.5+.014,.513,min(.466,d-.135),.4,'P',posters[(seed+side)%len(posters)],.65)
    # A recessed central strip and separate enamel price plinths.
    count=min(4,max(1,int(w/.708)))
    pitch=w/count
    for j in range(count):
        x=w*((j+.5)/count-.5)
        f=g.at(x,0,.797)
        base=min(.97,pitch-.056)
        f.box(0,0,.023,base,d-.074,.046,'47525b')
        # Alternate a focused demonstration with a labelled spare parts bin.
        if j==0 or j==count-1 or kind in ('books','computers','radio'):
            stock(f.at(z=.046),kind,seed+j,accent)
        else:
            f.box(0,.063,.265,base-.065,.069,.432,lining)
            f.sign(0,.024,.265,.41,.395,'P',posters[(seed+j)%len(posters)],.65)
            f.at(a=pi).sign(0,-.101,.265,.41,.395,'P',posters[(seed+j+1)%len(posters)],.48)
            for t in range(4):
                xx=(t-1.5)*.12
                f.box(xx,-.104,.099,.103,.15,.103,trim)
                f.pad(xx,-.104,.151,.072,.127,accent if t%2 else IVORY,.34)
        f.panel(0,-d*.5+.034,.022,.142,.032,IVORY,.44)
        f.panel(-.034,-d*.5+.031,.022,.035,.022,'b84331')
    # A thin amber and an ice blue perimeter strip recessed under the deck.
    for y in (-d*.5+.013,d*.5-.013):g.box(0,y,.729,w-.031,.016,.018,light,1.0)
    # No uprights in the walkway. The tracks stop above the display case,
    # clear of the existing shop ceiling, cross-trunk and pendant lights.
    if w>1.42:
        for i in [-1,1]:g.box(w*.43*i,-d*.36,2.852,.018,.018,.438,lining)
        g.box(0,-d*.36,2.621,w-.042,.052,.044,lining)
        for j in range(count):
            x=w*((j+.5)/count-.5)
            g.box(x,-d*.36,2.578,.14,.112,.068,trim)
            g.box(x,-d*.36,2.537,.124,.099,.014,light,1.64)

def furnish(g,w,i,front):
    depth,kind,title,boards,posters=PLAN[i]
    if 'venues' not in D:
        D['venues']=json.loads(Path(__file__).with_name('venues.json').read_text(encoding='utf8'))
    new=i in shopfront.THEMES
    split,inset=step(i,w)
    wall,trim,accent,lining,light,tiles=STYLES[kind]
    rng=Random(8430+i)
    wings=[(1,0,.67,depth-.80)]
    if inset:
        wings.extend([(-1,0,.67,split-.098),(-1,inset,split+.035,depth-.80)])
    else:wings.append((-1,0,.67,depth-.80))
    n=0
    for s,offset,lo,hi in wings:
        modules=max(1,round((hi-lo)/2.17))
        unit=(hi-lo)/modules
        for j in range(modules):
            f=g.at(s*(w/2-.38-offset),lo+unit*(j+.5),.12,-s*pi/2)
            if new:shopfront.case(f,unit-.029,n,i,False);n+=1;continue
            _rack(f,unit-.029,kind,n,rng,False)
            if j%2==0 and depth>6:
                f.box(0,-.095,2.556,unit-.055,.12,.407,lining)
                f.sign(0,-.159,2.556,min(unit-.115,1.689),.363,'H',boards[(j+s)%3],.86)
            n+=1
    # Clear the two corner racks instead of burying products inside one another.
    bay=(w-inset-1.61)/3
    for j in range(3):
        x=inset/2+bay*(j-1)
        f=g.at(x,depth-.38,.12)
        if new:shopfront.case(f,bay-.024,9+j,i,True);continue
        _rack(f,bay-.024,kind,9+j,rng,True)
        f.box(0,-.189,2.6,bay-.023,.213,.511,lining)
        f.sign(0,-.303,2.6,bay-.091,.451,'H',boards[j],.96)
    aisles=[]
    start=(0,1.85)
    path=[start]
    # The front benches have their own positions relative to the old entrance.
    # The loop passes along the outer face, across the back and returns centrally.
    # The final point is the in-store destination in the rear department.
    for side in (-1,1):
        primary=side==(-1 if i%2==0 else 1)
        bench=(.51 if front<=4 else (.428 if primary else .58))*front
        near=bench+.4
        leading=max(near+1.17,4.26 if i!=12 else 4.41)
        trailing=depth-1.977
        edge=w*.5-.757-(inset if side==-1 else 0)
        inside=1.324
        outside=min(2.307,edge-1.012)
        if trailing-leading<.719 or outside-inside<.59:continue
        if kind=='cameras' and outside-inside<.694:continue
        # Keep displays human-sized. Wide cross-aisles separate the workstations
        # from the merchandise. Slightly staggered runs avoid a repeated grid.
        length=min(4.812,trailing-leading)
        if length>=2.82 and side<0:length-=.492
        leading=trailing-length
        f=g.at(side*(inside+outside)*.5,(leading+trailing)*.5,0,-side*pi/2)
        if new:shopfront.table(f,length,outside-inside,i,2)
        else:_display(f,length,outside-inside,kind,i+side,posters)
        outer=side*(edge+outside)*.5
        approach=(near+leading)*.5
        rear=(trailing+depth-.757)*.5
        aisles.append((approach,outer,rear))
    if aisles:
        # Visit each freestanding case, turning outside its corners.
        for k,(approach,outer,rear) in enumerate(aisles):
            path.extend([(0,approach),(outer,approach),(outer,rear),(0,rear)])
    else:
        # Compact shops retain a clear cross aisle in front of the back racks.
        if depth<=4.:
            # The shallowest building has no extra bay. Inspect the receiver
            # display from the central aisle instead of squeezing behind a desk.
            y=depth-1.34
            x=.737
        else:
            y=(.58*front+.4+depth-.757)*.5
            x=1.96
        path.extend([(0,y),(-x,y),(x,y),(0,y)])
    D.setdefault('retail_walks',[]).append([list(g.pt(x,y,0)[:2]) for x,y in path])
    D.setdefault('retail',[]).append(dict(id=i,category=kind,width=w,depth=depth,front_depth=front,
        floor_m2=round(w*depth-inset*(depth-split),4),wall_bays=n+3,display_islands=len(aisles),
        front_board=title,poster_tiles=list(posters),inset_left=inset,inset_at=split if inset else None))

def counter(g,w,primary,c,i):
    """Department-specific demonstrations at the original front bench positions."""
    _,kind,title,boards,posters=PLAN[i]
    if kind=='parts':return False
    wall,trim,accent,lining,light,tiles=STYLES[kind]
    count=2 if w>=1.5 else 1
    for j in range(count):
        t=i+j+(0 if primary else 3)
        x=(j-(count-1)*.5)*.721
        f=g.at(x,-.024,.004)
        if kind=='cameras' and j==0 and primary:
            # Three-legged display stand with a gear plate and optical body.
            for k in range(3):
                a=k*pi*2/3+.59
                f.rod((.238*cos(a),.238*sin(a),0),(0,0,.37),.013,BLACK,sides=5)
            f.box(0,0,.379,.154,.123,.037,trim)
            _camera(f.at(0,0,.398,-.227),t)
        elif kind=='audio' and not primary and j==0:
            # Unbranded pair of listening cups on a steel support.
            f.box(0,0,.023,.33,.27,.046,BLACK)
            f.box(0,.025,.217,.042,.048,.38,RIM)
            f.box(0,.025,.422,.167,.11,.042,'84654d')
            last=None
            for k in range(13):
                a=pi*k/12
                pt=(.149*cos(a),0,.236+.217*sin(a))
                if last:f.rod(last,pt,.018,BLACK,sides=5)
                last=pt
            for s in [-1,1]:
                for j0,col in enumerate([BLACK,trim,lining]):
                    b=.091+.037*j0
                    f.rod((s*b,0,.208),(s*(b+.037),0,.208),.099-.014*j0,col,sides=10)
                f.box(s*.202,0,.208,.009,.109,.121,BLACK)
            workshop._lead(f,[(-.151,0,.115),(-.22,-.038,.021),(-.257,-.164,.012),(-.031,-.196,.013)],BLACK)
        else:stock(f,kind,t,c)
        f.box(0,-.277,.023,.175,.074,.046,'d0c8ab')
        f.panel(-.041,-.316,.021,.072,.026,'913837')
        f.panel(.036,-.316,.022,.067,.015,BLACK)
    if not primary:
        # Technical boards on the back side of the counter. Lit binding strips
        # and uprights are all retained inside the counter collision volume.
        for side in (-1,1):g.box(side*(w*.5-.082),.336,.571,.034,.041,1.14,BLACK)
        g.box(0,.323,1.086,w-.092,.097,.503,lining)
        g.box(0,.318,.824,w-.083,.116,.031,accent,.9)
        g.sign(0,.267,1.086,w-.145,.410,'H',boards[1],.78)
        g.at(a=pi).sign(0,-.376,1.086,w-.145,.412,'H',boards[2],.75)
    return True

def exhibit(g,w,kind,accent):
    """A different end-wall exhibit framed by the two smaller stock bays."""
    wall,trim,_,lining,light,tiles=STYLES[kind]
    g.box(0,-.134,1.365,w-.16,.086,1.464,wall)
    g.panel(0,-.182,1.365,w-.22,1.396,lining)
    g.panel(0,-.187,2.009,w-.27,.024,accent,.62)
    g.panel(0,-.187,.718,w-.27,.024,accent,.62)
    if kind=='parts':
        # Enlarged educational controller board, with gold contacts and separate
        # copper tracks. None of the traces form a logo, glyph or word mark.
        g.box(0,-.205,1.36,1.477,.037,1.16,'0f6154')
        for j in range(16):
            x=(j-7.5)*.085
            g.panel(x,-.225,.846,.062,.081,'eaaf4a',.71)
            top=.99+.036*(j%6)
            g.panel(x,-.225,(top+.882)*.5,.013,top-.882,'a1ca85',.41)
            g.panel(x*.8,-.226,top,abs(x*.4)+.011,.014,'a1ca85',.41)
            g.panel(x*.6,-.227,(top+1.31)/2,.013,1.31-top,'a1ca85',.41)
        g.box(-.1,-.279,1.425,.52,.098,.426,BLACK)
        for j in range(10):
            x=(j-4.5)*.049-.1
            for side in [-1,1]:g.panel(x,-.285,1.425+side*.246,.021,.079,'bcc4b5')
        for x in [-.567,.533]:
            for k in range(4):
                z=1.193+k*.195
                g.box(x,-.252,z,.158,.048,.109,DARK)
                g.panel(x,-.28,z,.086,.061,accent,.84 if k%2 else .34)
        for j in range(3):g.box((j-1)*.226,-.259,1.821,.186,.073,.097,trim)
        _dial(g,-.268,-.331,1.551,.026,IVORY)
    elif kind=='audio':
        for s in [-1,1]:
            x=s*w*.215
            g.box(x,-.233,1.365,w*.389,.094,1.187,wall)
            g.panel(x,-.284,1.365,w*.363,1.132,BLACK)
            for z,r in [(1.144,min(.296,w*.159)),(1.692,.141)]:
                for k,(pct,c) in enumerate([(1,RIM),(.95,BLACK),(.84,'464757'),(.709,'2a3342'),(.461,'384350'),(.368,trim)]):
                    _dial(g,x,-.287-k*.005,z,r*pct,c,.05,16)
    elif kind=='books':
        for j in range(2):
            z=1.012+.644*j
            g.box(0,-.236,z-.249,w-.207,.208,.036,trim)
            for k in range(3):
                x=w*.271*(k-1)
                size=min(w*.25,.461)
                g.box(x,-.213,z,size+.022,.046,.446,IVORY)
                g.sign(x,-.242,z,size,.432,'P',(j*3+k+1)%8,.72)
    elif kind=='cameras':
        for j,c in enumerate([RIM,BLACK,trim,'161f2c','1c3242','2c5263','174159','182238']):
            _dial(g,0,-.191-.003*j,1.363,.578-.058*j,c,.13,24)
        for k in range(48):
            a=pi*k/24
            r=.553 if k%4 else .53
            g.rod((r*cos(a),-.221,1.363+r*sin(a)),(.572*cos(a),-.221,1.363+.572*sin(a)),.008,IVORY,sides=4)
        _dial(g,.124,-.224,1.466,.059,accent,.72,12)
        _dial(g,-.128,-.225,1.307,.032,IVORY,.92)
    elif kind=='radio':
        g.sign(0,-.211,1.363,1.165,1.163,'P',3,.76)
        for s in [-1,1]:
            for k in range(12):g.panel(s*w*.355,-.213,.948+.077*k,.273,.031,trim)
    else:
        g.box(0,-.235,1.362,w-.26,.094,1.113,BLACK)
        g.panel(0,-.289,1.362,w-.364,.974,'0f2e42',.29)
        for j in range(28):
            x=(j-13.5)*(w-.487)/28
            ht=.098+.699*abs(cos(j*.229)*sin(.454*j))
            g.panel(x,-.293,.932+ht*.5,(w-.487)/34,ht,accent,.6)
            g.panel(x,-.294,.966+ht,(w-.487)/34,.031,IVORY,.86)
