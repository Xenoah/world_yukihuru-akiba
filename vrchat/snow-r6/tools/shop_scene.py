"""Winter street dressing, in district metres. Append to the existing city once.

Anchors follow district.station/props, finish.guard, and the r6.1 sign and
shelf planes. Everything below the eaves stays in existing collision boxes.
Only the reviewed print atlas and opaque, steady vertex emission are used.
"""
from math import cos, pi, radians, sin, tau
from mesh import G

STEEL = '425164'
GOLD = 'ffb351'
PEARL = 'ffe8b1'
ICE = 'c1e7f1'


def _bead(g, p, r, color, length=1.4):
    x, y, z = p
    ring = [(x+r,y,z), (x,y+r,z), (x-r,y,z), (x,y-r,z)]
    for j, v in enumerate(ring):
        u = ring[j-1]
        g.face([u, v, (x,y,z+length*r)], color, 2.13)
        g.face([v, u, (x,y,z-length*r)], color, 1.52)


def _festoon(g, span, sag, count, size):
    def point(t):
        return ((t-.5)*span, 0, -sag*4*t*(1-t))
    for j in range(4):
        g.rod(point(j/4), point((j+1)/4), .014, 'cd9753', .4, 3)
    for j in range(count):
        t = (j+.5)/count
        a, b = point(int(t*4)/4), point(int(t*4)/4+.25)
        p = tuple(x + (t*4 % 1)*(y-x) for x,y in zip(a,b))
        _bead(g, p, size*(1 if j%2 else .77), PEARL if j%3 else GOLD, 1.8)


def _station():
    g = G('Market7Gate',121.22,-5.84)
    # Two snow crystals sit entirely outside the station lettering.
    for side in (-1,1):
        f = g.at(side*6.32,-.591,5.23)
        for j in range(6):
            a = j*pi/3 + pi/6
            c, s = cos(a), sin(a)
            def stroke(x, w, L, turn=0):
                dx, dz = cos(a+turn), sin(a+turn)
                y = -.009 if turn else 0
                f.face([(x*c+u*dx-v*dz,y,x*s+u*dz+v*dx) for u,v in
                        ((0,-w),(L,-w*.61),(L,w*.61),(0,w))], PEARL if turn else ICE, 1.67)
            stroke(.122,.036,.79)
            for sign in (-1,1):
                stroke(.51,.028,.341,.86*sign)
            _bead(f, (.91*c,0,.91*s), .056, PEARL)
        _bead(f, (0,0,0), .153, GOLD)
    for i in range(6):
        x = (i-2.5)*2.99
        g.box(x,-.653,4.091,.059,.197,.19,STEEL)
    for i in range(-2,3):
        _festoon(g.at(i*2.99,-.753,4.02), 2.99, .41 if i%2 else .26, 11, .073)


def _rail(g, half):
    # Double-sided seasonal inserts between the existing metal tubes.
    g.box(half,0,.52,1.24,.043,.389,STEEL)
    for side in (-1,1):
        f = g.at(half,side*.026,.52,0 if side<0 else pi)
        f.sign(0,0,0,1.183,.36,'A',5,.83)
    for dx in (-.7,.7):
        g.box(half+dx,0,.52,.046,.046,.403,GOLD,1.16)


def _branches(g, seed):
    """Pruned twig light sculptures clamped above the pavement on lamp columns."""
    g.box(0,0,2.77,.275,.275,.124,STEEL)
    g.box(0,0,3.24,.263,.263,.054,PEARL,1.32)
    for i in range(3):
        a = seed + tau*i/3
        def p(s, h, angle=0):
            return (s*cos(a+angle)-.11*h, s*sin(a+angle), 2.77+h)
        k = (.4*(seed+i)) % .57
        joints = [p(0,0),p(.34,.49),p(.72,.86+k,.23),p(1.04,1.93+k,.06)]
        for j in range(3):
            g.rod(joints[j],joints[j+1],.047-.011*j,'81756e',.09,4)
        for u,v in ((1,p(.98,.98+k,-.36)),(2,p(1.41,1.4+k,.41)),(3,p(1.34,2.31+k,.04))):
            g.rod(joints[u],v,.015,'bc9770',.24,3)
            _bead(g,v,.047,PEARL if u!=1 else GOLD)
        _bead(g,joints[2],.037,GOLD)


def _pennant(g, k):
    # Two faces, print reads in both directions. Arms point toward sidewalk.
    for z in (3.36,5.13):
        g.box(-.673,0,z,1.371,.067,.064,STEEL)
    f = g.at(-.753,0,4.245)
    f.box(0,0,0,1.033,.027,1.751,'b6414b' if k==1 else '307289',.49)
    for a in (0,pi):
        f.at(a=a).sign(0,-.019,0,.994,1.68,'A',k,.86)
    f.box(-.54,0,0,.036,.046,1.724,PEARL,1.39)


def _blade(g, k, square, z):
    """Shallow, side-lit blade mounted at the outside edge of the eave."""
    d, h = (.729,.735) if square else (.441,1.782)
    g.box(0,-.683,z,.073,1.45,.075,STEEL)
    g.box(0,-1.279-d/2,z,.124,d,h,STEEL)
    for side in (-1,1):
        f = g.at(.066*side,-1.279-d/2,z,side*pi/2)
        f.sign(0,0,0,d-.041,h-.055,'P' if square else 'V',k,.984)
    g.box(0,-1.29-d,z,.133,.045,h-.016,PEARL if k%3 else ICE,1.38)
    g.box(0,-1.283-d/2,z-h/2,.139,d+.074,.044,GOLD,1.19)


def _boulevard():
    g = G('Market7Arcade',65,-13,.115,-.015)
    for i,x in enumerate((7,20,33,51)):
        _rail(g.at(x,3.9), .9125*(-1)**i)
        if i%2:
            _rail(g.at(x,-3.9),-.9125)
    # White, gold and occasional cool beads under selected eaves only.
    for j,(x,y,k) in enumerate(((66.17,-3.32,0),(73.9,-3.48,1),(81.64,-3.64,10),
                               (89.37,-3.8,5),(98.14,-3.98,0),(108.02,-4.18,6))):
        f = G(g.name,x,y,0,radians(-1.18)).at(0,.441)
        _blade(f.at(2.52,0),k,j%2,3.14 if j%2 else 3.63)
        if j in (1,2,4,5):
            _festoon(f.at(-.76,-1.063,3.28),5.14,.346,15,.054)


# (fascia centre, yaw, generic print tile, off-centre bracket position)
_CHUO = ((-11.49,-4.93,85.55,14,-2.61),(-10.88,2.87,85.55,3,1.84),
         (-12.68,10.55,83.74,0,-1.73),(23.32,3.77,-90.48,15,2.09),
         (23.69,11.33,-95.51,0,-1.1),(25.16,30.45,-95.53,6,.98),
         (26.75,54.26,-94.23,12,-.95),(-6.82,63.17,87,9,2.29),
         (26.77,61.75,-94.26,8,1.72),(-6.39,71.35,87,14,2.49))
_JUNK = ((-69.75,174.21,-93.7,3,-1.83),(-77.8,177.72,86.6,4,.89),
         (-69.31,181.01,-93.7,13,-1.02),(-77.53,184.17,86.64,13,2.75),
         (-69.1,188.49,-94.56,14,-1.03),(-76.98,193.02,86.79,10,2.69),
         (-68.27,194.95,-93.12,2,-1.91),(-76.27,204.37,87.34,5,-1.37),
         (-75.95,211.38,87.34,10,.94),(-66.36,229.98,-93.94,4,-1.3),
         (-74.31,231.82,86.83,8,2.61),(-65.87,237.02,-93.94,0,-1.23),
         (-73.84,242.4,88.58,12,1.31),(-65.49,247.26,-93.27,6,.46),
         (-72.13,263.86,86.27,13,-1.63),(-71.73,269.94,86.27,3,1.2),
         (-71.34,276.03,86.27,9,1.49))

# S-plane stock centres, away from doorways and the fifteen sidewalk carts.
_SHELVES = ((-69.53,172.84,-93.7),(-69.27,176.88,-93.7),(-69.09,179.64,-93.7),
            (-77.93,182.61,86.64),(-77.75,185.76,86.64),(-68.63,190.53,-94.56),
            (-77.18,195.06,86.79),(-67.83,197.36,-93.12),(-76.32,210.01,87.34),
            (-74.74,229.53,86.83),(-65.56,237,-93.94),(-74.18,241.03,88.58),
            (-65.23,246.52,-93.27),(-72.58,261.62,86.27))


def _stock(g, j):
    # A folded tray, three slightly splayed cartons, clipped stock labels,
    # translucent-looking front product sleeves with no lettering or brands.
    colors = ('e6b15b','53878e','c8563e','8fa0be','478574','c98577')
    g.box(0,-.068,1.25,1.1,.166,.034,STEEL)
    g.box(0,-.139,1.299,1.098,.021,.076,'a5794c')
    for i in range(-1,2):
        f = g.at(.345*i,-.073,1.267,radians(-i*6))
        h = .24 + ((i+j)%3)*.037
        f.box(0,0,h*.5,.294,.091,h,colors[(j+i)%6],.23)
        f.panel(0,-.047,h-.036,.26,.039,PEARL,.44)
        f.panel(.052,-.049,h-.084,.116,.035,STEEL)
    g.panel(.28,-.154,1.296,.251,.079,'ffe2a7',.61)
    g.panel(.28,-.157,1.304,.162,.012,'a44945')
    g.box(0,-.037,2.163,1.108,.106,.034,PEARL,1.08)
    for i in range(4):
        f = g.at((i-1.5)*.27,-.038,1.947)
        f.box(0,0,.164,.026,.038,.094,STEEL)
        f.panel(0,-.012,0,.212,.312,colors[(j+i+1)%6],.36)
        f.sign(0,-.016,-.019,.191,.191,'P',(j+i)%8,.74)
        f.panel(0,-.017,.103,.172,.027,PEARL,.68)


def _zone(y, junk):
    if junk:
        return 'Market7Junk' + ('South' if y < 220 else 'North')
    return 'Market7Chuo' + ('South' if y < 40 else 'North')


def build():
    _station()
    _boulevard()
    for side in (-1,1):
        for i,y in enumerate((-24,-3,57,78)):
            f = G(_zone(y,False),4.5+.085*y+side*11.75,y,0,0 if side<0 else pi)
            if (i+side//2)%2:
                _branches(f,i+side*.71)
            else:
                _pennant(f,1+(i//2)%2)
    for junk, signs in ((False,_CHUO),(True,_JUNK)):
        for i,(x,y,a,k,dx) in enumerate(signs):
            f = G(_zone(y,junk),x,y,0,radians(a)).at(dx,.378 if junk else .441)
            square = k<8 and i%3!=0
            _blade(f,k,square,3.056 if square else 3.51+.061*(i%4))
            if junk and i%2==0:
                f.box(-.61*dx,-.953,2.811,2.403,.057,.051,'ffbb71',1.31)
                for u in (-.99,.99):
                    f.rod((-.61*dx+u,-.953,2.811),(-.61*dx+u,-.672,3.11),.015,STEEL,sides=6)
    for j,(x,y,a) in enumerate(_SHELVES):
        _stock(G(_zone(y,True),x,y,0,radians(a)),j)
