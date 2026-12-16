"""Small winter pedestrians for the outdoor lanes.

build(i) returns unindexed triangles. Each corner is (xyz, sRGB, pivot z,
swing multiplier). Local coordinates are metres, +Y forward, Z up. Positive
swing advances a foot. All joints within a triangle share their pivot and gain.
There are no per-person textures or objects in this generator.
"""
from math import cos, sin, sqrt
from random import Random


# Shell, scarf, headwear, trousers, bag. Muted clothes with a warm accent.
_CLOTH = (
    ('34506d', 'ebb351', 'a84935', '383c52', 'ba6742'),
    ('c4ac8d', '702f48', 'f4debf', '474051', '804836'),
    ('425854', 'cf8550', '293547', '413c45', 'e0c399'),
    ('863c37', 'f1deb2', '2a4253', '313448', 'cb9246'),
    ('343643', 'a3b8bd', 'b07c72', '47546c', '817976'),
    ('53475a', 'ea9073', 'e1b687', '373549', 'a55349'),
    ('63785d', 'edcb9a', '9c463f', '454049', 'dab169'),
    ('453937', 'c87940', '6b8385', '323546', '884532'),
    ('beb6ac', '397a7e', 'cb795e', '4f383e', 'aa7358'),
    ('a0653d', '373953', 'f3d49b', '373546', '35384c'),
    ('35475a', 'ce6250', 'd3b388', '66636c', '9e6442'),
    ('565965', 'a1a779', '86544f', '332f38', 'd0c2af'),
    ('6b394c', 'e4ada1', '553c4d', '403644', 'cca580'),
    ('407179', 'd6cdb8', 'ca8040', '373446', '92503a'),
)
_HAIR = ('26202b', '4e3431', '2c2525', '392e37', '83553f', '302427', '635b5d')
_SKIN = ('dda482', 'e8b191', 'cb906b', '91604c', 'f4be93', 'b27b59')
_SQUARE = ((1,1),(-1,1),(-1,-1),(1,-1))
_HEX = ((1,0),(.62,1),(-.62,1),(-1,0),(-.62,-1),(.62,-1))


def _shade(hexcode, amount):
    return bytes(min(255,round(c*amount)) for c in bytes.fromhex(hexcode)).hex()


def build(index):
    """Choose independent accessories for each person using a local seed."""
    r=Random(190106+index*937)
    coat,wrap,hat,pants,bag=_CLOTH[(index*5 + 3*(index//14))%len(_CLOTH)]
    hair,skin=r.choice(_HAIR),r.choice(_SKIN)
    fashion=r.randrange(5)
    cap=r.randrange(6)
    carry=r.choice(('paper','paper','pack','pack','sling','plain','plain'))
    side=r.choice((-1,1))
    # Common proportion values keep the hips directly over the curved soles.
    top=(1.813,1.785,1.748,1.73,1.765,1.747)[cap]
    height=r.uniform(1.525,1.895)
    scale=height/top
    wide=r.uniform(.92,1.064)
    pivot=.82
    shoulder=1.326
    hem=(.665,.778,.596,.804,.705)[fashion]
    edge=_shade(coat,.66)
    glove=r.choice(('443644','2b2a32','60433b',edge))
    mode=0.,0.
    corners=[]
    yaw=r.uniform(-.29,.29)
    cs,sn=cos(yaw),sin(yaw)

    def point(x,y,z):
        return x*wide,y*scale,z*scale

    def face(pts,c):
        rgb=tuple(v/255. for v in bytes.fromhex(c))
        p,g=mode
        for t in range(2,len(pts)):
            for v in (pts[0],pts[t-1],pts[t]):
                corners.append((point(*v),rgb,p*scale,g))

    def shell(levels,colors,poly=_HEX,bottom=False,lid=False,adjust=None):
        """An ordered stack of horizontal sections, counterclockwise from above."""
        last=None
        for j,(x,y,z,w,d) in enumerate(levels):
            ring=[(x+u*w,y+v*d,z) for u,v in poly]
            if adjust:
                ring=[adjust(*v) for v in ring]
            if j:
                shade=colors[j-1]
                for k in range(len(ring)):
                    face([last[k-1],last[k],ring[k],ring[k-1]],
                         shade[k] if type(shade)==tuple else shade)
            elif bottom:
                face(ring[::-1],colors[0] if type(colors[0])==str else colors[0][0])
            last=ring
        if lid:
            face(last,colors[-1] if type(colors[-1])==str else colors[-1][0])

    # Fitted wool, straight quilted cotton and short alpine coats.
    shoulder_color=_shade(coat,1.14) if fashion!=3 else hat
    middle=_shade(coat,.91) if fashion in (1,4) else coat
    base=.251 if fashion==2 else .222
    shell([(0,0,hem,base,.163),(0,.006,1.022,.189 if fashion!=2 else .173,.139),
           (0,.012,1.303,.223,.138),(0,.025,1.395,.168,.10)],
          [middle,coat,shoulder_color],bottom=True,lid=True)
    # Front closure is sewn to the coat, including the taper at the waist.
    for z1,y1,z2,y2 in [(hem,.166,1.022,.148),(1.022,.148,1.303,.153)]:
        face([(.007,y1,z1),(-.007,y1,z1),(-.007,y2,z2),(.007,y2,z2)],edge)
    # One broad wrapped scarf. The overhanging ends are edged in contrast yarn.
    shell([(0,.037,1.355,.148,.147),(0,.044,1.487,.133,.14)],[wrap],lid=True)
    if fashion!=3:
        l=.032*side-.048
        for a,b,c in ((1.053,1.085,hat),(1.085,1.356,wrap)):
            y1=.158+(a-1.053)*.107
            y2=.158+(b-1.053)*.107
            x1=l+(a-1.053)*.04
            x2=l+(b-1.053)*.04
            face([(x1+.09,y1,a),(x1,y1,a),(x2,y2,b),(x2+.09,y2,b)],c)

    def gaze(x,y,z):
        return cs*x-sn*y,.046+cs*y+sn*x,z

    # Hairline, jaw and side planes are a single profile. A tiny fringe and
    # two small marks for the eyes also turn with the head.
    hood=cap==4
    back=edge if hood else hair
    face_color=(back,skin,skin,skin,back,back)
    profile=[(0,.002,1.455,.068,.076),(0,.007,1.608,.095,.096)]
    if cap in (2,3,4):
        profile.append((0,-.004,1.663,.085,.085))
    shell(profile,[face_color,back],adjust=gaze)
    if cap in (0,1,5):
        shell([(0,-.06,1.47,.082,.037),(0,-.043,1.639,.102,.072)],
              [hair],bottom=True,adjust=gaze)
        # Rolled edge and shallow crown. Caps are plain, without insignia.
        shell([(0,0,1.596,.118,.113),(0,0,1.643,.12,.115),
               (0,-.019,1.727 if cap!=5 else top,.097,.09)],
              [_shade(hat,1.26),hat],bottom=True,lid=cap==5,adjust=gaze)
        if cap==5:
            brim=[gaze(.091,.081,1.624),gaze(-.091,.081,1.624),
                  gaze(-.068,.181,1.61),gaze(.068,.181,1.61)]
            face(brim,hat)
            face(brim[::-1],_shade(hat,.7))
        else:
            rim=[gaze(u*.097,-.019+v*.09,1.727) for u,v in _HEX]
            for k in range(6):
                face([rim[k-1],rim[k],gaze(0,-.037,top)],hat)
    else:
        shell([(0,-.068,1.328 if cap!=3 else 1.445,.128,.059),
               (0,-.031,1.628,.134 if hood else .107,.092),
               (0,-.007,1.68,.118 if hood else .103,.119),
               (0,-.018,top,.079,.064)],
              [back,back,coat if hood else _shade(hair,1.2)],bottom=True,lid=True,adjust=gaze)
        if cap==2:
            for s in (-1,1):
                shell([(.096*s,.001,1.506,.026,.042),(.101*s,.002,1.595,.025,.046)],
                      [hat],_SQUARE,lid=True,adjust=gaze)
    for s in (-1,1):
        u=s*.033
        face([gaze(u-.012,.101,1.56),gaze(u+.012,.101,1.56),
              gaze(u,.099,1.546)],'332530')
    face([gaze(.056,.106,1.611),gaze(-.034,.101,1.578),gaze(-.061,.106,1.611)],back)

    for s in (-1,1):
        mode=pivot,float(s)
        x=.082*s
        shell([(x,-.021,.092,.052,.052),(x,.021,.45,.063,.064),
               (x,0,.832,.075,.088)],[_shade(pants,.92),pants],_SQUARE)
        # A curved heel and toe sole rolls under each swinging leg. Stack the
        # foot in +Y, using X and -Z for its two section axes.
        boot='2a2831'
        shoe=_shade(bag,.54) if fashion!=1 else '534948'
        last=None
        for j,(y,h,w) in enumerate([(-.096,.138,.061),(0.,.139,.068),(.153,.074,.059)]):
            z=pivot-sqrt(pivot*pivot-y*y)
            ys=[(x+w,y,z),(x-w,y,z),(x-w,y,h),(x+w,y,h)]
            if j==0:
                face(ys[::-1],boot)
            else:
                for k,col in enumerate((shoe,boot,shoe,shoe if j==1 else boot)):
                    face([last[k-1],last[k],ys[k],ys[k-1]],col)
            last=ys
        face(last,_shade(shoe,1.39))
        with_bag=carry=='paper' and s==side
        mode=shoulder,-s*(.24 if with_bag else .65)
        hand=.281*s
        shell([(hand,.087,.737,.037,.042),(s*.268,.056,.852,.053,.063),
               (s*.247,-.036,1.046,.059,.067),(s*.213,.007,1.312,.066,.079),
               (s*.191,.018,1.376,.049,.047)],
              [glove,coat,coat,shoulder_color],_SQUARE,bottom=True,lid=True)
        if with_bag:
            u=.294*s
            paper=r.choice(('dfc798','eee2cd',bag))
            shell([(u,.086,.352,.065,.128),(u,.086,.636,.077,.151)],
                  [paper],_SQUARE,bottom=True,lid=True)
            # Handles attached on both sides of the paper bag.
            for direction in (-1,1):
                a=.086+.103*direction
                strap=[(u+.015,a,.638),(u-.015,a,.638),
                       (hand-.013,.084,.781),(hand+.013,.084,.781)]
                face(strap,glove)
                face(strap[::-1],glove)
            face([(u+.064,.229,.47),(u-.064,.229,.47),
                  (u-.064,.234,.543),(u+.064,.234,.543)],_shade(bag,.8))
            band=[(u+side*.073,-.048,.47),(u+side*.073,.22,.47),
                  (u+side*.076,.22,.54),(u+side*.076,-.048,.54)]
            face(band[::side],_shade(bag,.85))

    mode=0.,0.
    if carry=='pack':
        shell([(0,-.173,.91,.129,.069),(0,-.178,1.233,.137,.075),
               (0,-.145,1.33,.102,.047)], [bag,_shade(bag,1.21)],
              _SQUARE,bottom=True,lid=True)
        face([(-.112,-.248,1.031),(.112,-.248,1.031),
              (.112,-.251,1.085),(-.112,-.251,1.085)],_shade(bag,.58))
        for s in (-1,1):
            mid=s*.109
            face([(mid+.015,.144,1.032),(mid-.015,.144,1.032),
                  (mid-.015,.152,1.344),(mid+.015,.152,1.344)],_shade(bag,.68))
    elif carry=='sling':
        shell([(-.092,.143,.793,.094,.047),(-.092,.143,.974,.092,.051)],
              [bag],_SQUARE,bottom=True,lid=True)
        face([(-.027,.179,.973),(-.059,.179,.973),
              (.102,.154,1.354),(.135,.154,1.354)],_shade(bag,.56))
    return corners
