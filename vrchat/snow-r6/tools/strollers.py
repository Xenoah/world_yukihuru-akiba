"""Original non-interactive winter commuters. Local +X is forward, +Y left.
All five solid streams share a rest frame at the first waypoint. The animation
contract lives in mobility.walk. Units are metres, seconds and radians.
"""
from math import atan2,cos,dist,sin,sqrt,tau
from mesh import D,G

# Pairs are manually positioned against the authored floor in the ENU frame.
# Tail fields are foot height, speed, end pause (including turn), time offset.
LINES=(
 ((108,-7.73),(68,-7.13),.098,1.25,1.8,44.6),          # Station arcade
 ((37,-18.78),(77,-19.38),.098,1.19,2.2,8.4),         # South sidewalk
 ((-61.63,34),(-59.52,55),.001,1.23,2.6,8.1),         # West alley
 ((-51.63,19.90),(-14,16),.001,1.29,1.9,21.4),        # Repair shops
 ((-69.3,228),(-73.31,180.3),.003,1.25,2.3,14.4),     # Junk street
 ((-29.28,254),(-32,219),.004,1.18,2.9,6.6),          # Parallel return
 ((-65,284.82),(-28,282),.004,1.29,2.1,28.7),         # North link
 ((17.55,-7),(19.15,12),.099,1.20,1.8,10.5),          # Chuo east
 ((134,10.37),(146,10.37),.008,1.16,3.4,12.8),        # Paid concourse
 ((117,-4.2),(117,10.8),.007,1.25,2.3,2.7),           # West entrance
 ((118,5.46),(135,3.709),8.282,1.18,4.1,4.7),         # Upper platform, inside the tactile strip
)
# Cloth, scarf, cap, trousers, bag, hair, complexion.
PALETTES=(
 ('774437','e0bf83','415460','373343','442a24','241e23','dbad8b'),
 ('45495e','ca7c6a','aba07f','443b42','684541','463026','c49070'),
 ('ad9b83','743c56','293e57','3a3545','805840','262334','dfa982'),
 ('345053','dfac63','854439','323d4e','392e30','5e463b','ac7c61'),
 ('41617c','e4d5c4','b1493b','383542','573831','2a2730','d6a681'),
 ('574438','63816f','ead8a9','463840','262834','382a28','b1836f'),
 ('695565','dab065','56464a','363d4c','34343a','473733','916853'),
 ('455568','bfc7c3','3b4c5e','312b3c','784d31','302330','bc876e'),
 ('664355','d58e79','c3baad','312e3b','55423d','392d2f','deb58b'),
 ('5c6958','dda466','433e4b','2b2938','43322c','483833','bd907e'),
 ('323f50','ac5861','b29973','484455','2b2d31','292122','c99979')
)

def tint(c,s):
    return bytes(min(255,round(i*s)) for i in bytes.fromhex(c)).hex()

def shell(g,rings,paint,n=8,cap=True,sole=False):
    """Faceted garment made from measured elliptical cross-sections."""
    old=None
    for k,(x,y,z,rx,ry) in enumerate(rings):
        rim=[]
        for j in range(n):
            a=(j+.5)*tau/n
            u=x+rx*cos(a)
            # Rounded outsole rolls about the fixed hip pivot during the stride.
            h=.80-sqrt(.80**2-u*u) if sole and not k else z
            rim.append((u,y+ry*sin(a),h))
        if old:
            shade=paint if isinstance(paint,str) else paint[k-1]
            for j in range(n):
                g.face([old[j-1],old[j],rim[j],rim[j-1]],shade)
        elif cap:
            for j in range(2,n):
                g.face([rim[0],rim[j],rim[j-1]],paint if isinstance(paint,str) else paint[0])
        old=rim
    if cap:
        for j in range(2,n):
            g.face([old[0],old[j-1],old[j]],shade)

def figure(spec,i):
    def part(label):
        return G(spec['name']+'_'+label,*spec['start'],spec['heading'])
    coat,scarf,hat,pants,bag,hair,skin=PALETTES[i]
    edge=tint(coat,.67);leather=tint(bag,.69)
    size=(1.02,.99,1.05,.98,.95,1.04,1.0,1.06,.97,.99,1.05)[i]
    width=(.98,1.11,1.03,.98,.94,.97,1.10,.95,1.04,1.09,.97)[i]
    body=part('body')
    hem=(.74,.69,.78,.80,.71,.76,.79,.81,.69,.76,.74)[i]
    slim=.167*width
    shell(body,[(0,0,hem,.155,.207*width),(.003,0,hem+.033,.159,.209*width),
        (.007,0,.931,.148,.195*width),(.009,0,1.042,.141,slim),
        (.023,0,1.211,.156,.191*width),(.027,0,1.35,.127,.216*width),
        (.029,0,1.401,.108,.197*width),(.034,0,1.435,.093,.104)],
        [edge]+[coat]*6,10)
    # Zipper and sloping inset pockets.
    for x,z,u,t in ((.162,hem,.156,1.04),(.156,1.04,.182,1.203),(.182,1.203,.154,1.355)):
        body.rod((x,0,z),(u,0,t),.007,edge,sides=4)
    for s in (-1,1):
        body.rod((.137,s*.089,.835),(.102,s*.139,.949),.011,edge,sides=4)
    if i in (0,3,5,7,10):
        # A zippered commuter backpack and piping on both shoulder straps.
        shell(body,[(-.166,0,.889,.067,.133),(-.178,0,.949,.082,.153),
              (-.169,0,1.266,.082,.148),(-.145,0,1.343,.065,.126)],
              [leather,bag,bag])
        body.box(-.254,0,1.046,.051,.219,.179,tint(bag,1.18))
        body.box(-.281,0,1.099,.009,.217,.012,leather)
        body.box(-.285,-.058,1.084,.009,.014,.031,'a59585')
        for s in (-1,1):
            strap=[(-.134,s*.104,1.27),(.022,s*.144,1.407),(.125,s*.133,1.277),
                   (.102,s*.159,1.106),(-.153,s*.138,.956)]
            for a,b in zip(strap,strap[1:]):body.rod(a,b,.017,bag,sides=4)
    # Wrapped wool scarf, contrasting selvage and one hanging end.
    shell(body,[(.028,0,1.353,.125,.119),(.045,0,1.391,.151,.142),
        (.041,0,1.43,.156,.149),(.044,0,1.449,.148,.142),
        (.046,0,1.477,.123,.123)],[tint(scarf,.74),scarf,tint(scarf,.82),scarf],10)
    if i%3!=1:
        side=.071 if i%2==0 else -.071
        shell(body,[(.169,side,1.103,.013,.045),(.173,side,1.13,.013,.046),
             (.177,side,1.147,.013,.046),(.185,side,1.21,.016,.046),
             (.164,side,1.362,.019,.045),(.177,side,1.413,.016,.055)],
             [scarf,hat,scarf,scarf,scarf],6)
    # Keep the shoulder pivot identical for every coat. Crown height and
    # hat shapes vary; smaller faces tuck further into their scarf.
    h=1.554+(size-1)*.70
    f=body.at(.063,0,h,(-.165,.12,.05,.24,-.08)[i%5])
    shell(f,[(.026,0,-.119,.056,.046),(.014,0,-.078,.083,.075),
             (.002,0,-.021,.096,.084),(0,0,.052,.097,.086),(0,0,.101,.072,.064)],skin,10)
    shell(f,[(-.054,0,-.106,.037,.062),(-.045,0,-.056,.061,.085),
             (-.031,0,.017,.079,.093),(-.003,0,.068,.106,.097),
             (.003,0,.116,.073,.067)],hair,10)
    for s in (-1,1):
        f.rod((.095,s*.018,.002),(.083,s*.047,.003),.0033,'3c3231',sides=4)
        f.rod((.096,s*.014,.019),(.083,s*.053,.021),.003,hair,sides=4)
        f.face([(.096,0,.008),(.095,s*.015,-.038),(.112,0,-.032)][::s],tint(skin,.91))
        if i%3==2:
            shell(f,[(-.052,.089*s,-.172,.037,.026),(-.029,.082*s,-.066,.062,.025),
                     (.005,.072*s,.062,.056,.025)],hair,6)
    f.rod((.092,.017,-.066),(.092,-.017,-.066),.002,tint(skin,.64),sides=4)
    if i%3==2:
        for s in (-1,1):
            shell(f,[(-.002,.094*s,-.047,.029,.017),(-.002,.098*s,-.004,.043,.026),
                (-.002,.094*s,.038,.029,.019)],hat,6)
            f.rod((-.002,.095*s,.018),(-.024,.052*s,.109),.009,hat,sides=5)
        f.rod((-.024,-.053,.109),(-.024,.053,.109),.009,hat,sides=5)
    else:
        shell(f,[(0,0,.031,.11,.097),(0,0,.063,.115,.103),
           (0,0,.078,.105,.094),(-.006,0,.122,.096,.085),
           (-.014,0,.164,.066,.059),(-.025,0,.18,.031,.026)],
           [tint(hat,.83),tint(hat,1.16),hat,hat,hat],10)
        if i in (0,4,9):
            shell(f,[(-.032,0,.163,.029,.028),(-.032,0,.195,.043,.041),
                 (-.032,0,.228,.023,.022)],scarf,7)
    for s,label in ((1,'L'),(-1,'R')):
        leg=part('leg'+label)
        y=.087*s
        shell(leg,[(-.025,y,.136,.052,.048),(-.023,y,.231,.061,.058),
                   (.001,y,.353,.074,.065),(.029,y,.456,.072,.067),
                   (.017,y,.555,.085,.074),(0,y,.774,.098,.085),
                   (0,y,.848,.089,.083)],pants,7,cap=False)
        shell(leg,[(.005,y,0,.115,.064),(.012,y,.026,.133,.066),(.012,y,.041,.132,.065),
                   (.012,y,.072,.127,.064),(-.026,y,.118,.078,.06),
                   (-.025,y,.162,.074,.064),(-.025,y,.174,.076,.065)],
                   ['252331','927d66',leather,leather,leather,bag],8,sole=True)
        arm=part('arm'+label)
        y=(.196*width+.047)*s
        shell(arm,[(.059,y,.81,.054,.054),(.054,y,.87,.066,.063),
                  (-.033,y,1.025,.072,.068),(-.04,y,1.067,.069,.068),
                  (.005,y*.945,1.273,.08,.079),(.018,y*.867,1.354,.086,.075),
                  (.022,y*.829,1.396,.058,.053)],[edge,coat,coat,coat,coat,coat],7)
        shell(arm,[(.112,y,.702,.025,.018),(.098,y,.749,.05,.037),
                   (.063,y,.807,.043,.038),(.06,y,.824,.039,.038)],leather,6)
        arm.rod((.08,y*.935,.792),(.133,y*.903,.766),.016,leather,sides=5)

def build():
    assert 'walkers' not in D
    D['walkers']=[]
    for i,(p,q,z,speed,pause,phase) in enumerate(LINES):
        name='Stroll%02d'%i
        length=dist(p,q)
        spec=dict(name=name,start=[*p,z],end=[*q,z],heading=atan2(q[1]-p[1],q[0]-p[0]),
                  travel=length/speed,pause=pause,phase=phase,steps=round(length/1.28))
        D['walkers'].append(spec)
        figure(spec,i)
