"""Elevated boarding area for the winter terminal. All dimensions in metres.

The station owns the elevated slab, edge screens, stairs and accessibility
route. The surfaces below only dress the level slab. No transport operator
marks, route names, or external images. Times repeat the concourse display.
"""
from math import cos, sin, pi, tau
from mesh import D
import furniture

FLOOR=8.28
INK='192739'
METAL='738697'
RIM='abbaC2'
DEEP='405364'
FROST='d6eff5'
WHITE='fff2d9'
GOLD='ffc469'
WOOD='a88265'


def _canopy(a):
    # The main truss depth is kept above 3.10 m. Use a rolled sheet with a
    # sheltered valley drain to carry snowmelt down the back of the columns.
    x0,x1=111.15,155.75
    xc,w=(x0+x1)*.5,x1-x0
    y0,y1=-11.12,-4.06
    yc=-8.10
    D['roofs'].append([a.pt(x,y,0)[:2] for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))])
    def ceiling(y):return 3.53+abs(y-yc)*.108
    for s,y in ((-1,y0),(1,y1)):
        lo,hi=sorted((yc+s*.085,y))
        z0,z1=ceiling(lo),ceiling(hi)
        a.face([(x0,hi,z1),(x1,hi,z1),(x1,lo,z0),(x0,lo,z0)],'9aabb5',.115)
        a.face([(x0,lo,z0+.112),(x1,lo,z0+.112),(x1,hi,z1+.112),(x0,hi,z1+.112)],'ccd9e8',0,'snowbank')
        for x in (x0,x1):
            a.face([(x,lo,z0),(x,hi,z1),(x,hi,z1+.112),(x,lo,z0+.112)],METAL)
        for i in range(round((hi-lo)*6)):
            v=lo+.064+i*.167
            a.box(xc,v,ceiling(v)-.014,w-.04,.042,.032,'5d7081')
        for i in range(4):
            v=lo+(hi-lo)*(i+.5)/4
            a.box(xc,v,ceiling(v)-.086,w,.077,.155,DEEP)
            a.box(xc,v,ceiling(v)-.158,w,.139,.022,'adbbbe',.09)
        a.box(xc,y,ceiling(y)-.066,w,.11,.34,METAL)
        a.box(xc,y,ceiling(y)-.238,w,.141,.039,DEEP)
        a.box(xc,y,ceiling(y)+.122,w,.154,.05,'cfdae4',0,'snowbank')
        for i in range(17):
            a.box(x0+.19+2.76*i,y,ceiling(y)-.061,.034,.133,.30,'97a5b3')
    a.box(xc,yc,3.472,w,.31,.18,DEEP)
    for y in (yc-.131,yc+.131):a.box(xc,y,3.58,w,.036,.171,'92a5ae')
    # Substructure, pressed steel H columns, bolted gussets, foot collars.
    for i,x in enumerate((112.80,119.10,125.40,131.70,138.00,144.30,149.20)):
        back=i>=4
        y=-10.85 if back else yc
        f=a.at(x,y)
        f.box(0,0,.234,.405,.368,.468,'586873',collide=True)
        f.box(0,0,.044,.430,.389,.079,INK)
        f.box(0,0,.462,.421,.382,.038,RIM)
        f.box(0,0,1.829,.198,.099,2.734,'546573')
        for side in (-1,1):
            f.box(.112*side,0,1.81,.045,.226,2.695,'a1b1b9')
            f.box(.112*side,0,1.27,.049,.232,.118,'baa16c')
        f.collide(0,0,1.821,.287,.252,2.722)
        for h in (.54,2.77,3.045):
            f.box(0,0,h,.286,.248,.065,'667786')
            for dx in (-.10,.10):
                f.rod((dx,.114,h),(dx,.138,h),.017,'bac8cd',sides=6)
                f.panel(dx,-.126,h,.025,.025,RIM)
        f.box(0,0,3.084,.425,.467,.13,DEEP)
        f.box(0,0,3.151,.493,.628,.062,RIM)
        # Truss bottom flange, steep upper chord and alternating tubular webs.
        a.box(x,-7.59,3.214,.135,6.92,.12,DEEP)
        a.box(x,-7.59,3.161,.219,6.96,.029,'92a5ae')
        for k in range(10):
            v0=-11.01+k*.68
            v1=v0+.68
            za=3.22 if k%2==0 else ceiling(v0)-.074
            zb=3.22 if k%2 else ceiling(v1)-.074
            a.rod((x,v0,za),(x,v1,zb),.048,'72889b',sides=5)
            if k%2:
                a.box(x,v0,3.2,.15,.17,.145,'899dab')
        # Wrap-around downpipes directly against central supports. Their
        # extent is included in the column collider at player height.
        if not back:
            f.rod((0,-.083,.473),(0,-.083,3.50),.044,'8898a3',sides=9)
            for z in (.68,1.72,2.72):
                f.box(0,-.095,z,.106,.083,.034,INK)
        if i in (0,3,6):
            f.box(0,.130,1.128,.20,.086,.288,'963c36')
            f.panel(0,.175,1.133,.146,.213,'d4b09a')
            f.panel(0,.178,1.15,.076,.073,'fa6c49',1.37)
            f.panel(0,.178,1.058,.134,.023,INK)
            f.rod((0,.121,1.27),(0,.121,3.060),.017,'757c86',sides=6)
    # Continuous overhead raceways. Stagger fluorescent sections to avoid
    # timetable brackets. The boards have independent struts up to the roof.
    for j,y in enumerate((-5.20,-9.55)):
        a.box(xc,y,3.394,w-.12,.20,.179,'677883')
        a.box(xc,y,3.297,w-.08,.248,.034,INK)
        for d in (-.246,-.321):
            a.rod((x0,y+d,3.36),(x1,y+d,3.36),.025,'394b5b',sides=5)
        for i in range(14):
            x=x0+1.59+i*3.177
            e=1.64 if j else 2.03
            if i in (3,8) and j:e*=.55
            a.box(x,y,3.164,2.44,.219,.129,'9aadb5')
            a.box(x,y,3.104,2.33,.19,.025,DEEP)
            for s in (-1,1):
                a.box(x,y+.049*s,3.074,2.26,.058,.051,WHITE if j else FROST,e)
                a.box(x+1.163*s,y,3.10,.078,.214,.096,METAL)
            if i%2==j:
                a.light(x,y,2.93,'ffe3b6' if j else 'd6eaff',1.57,5.7)
    # Small downward public address speakers and perforated grilles.
    for x,y in ((115.05,-7.25),(126.65,-7.25),(141.48,-6.67),(147.52,-6.67)):
        a.box(x,y,3.30,.053,.075,.518,DEEP)
        a.box(x,y,3.002,.32,.47,.169,'acbabc')
        for j in range(9):
            a.box(x,y+(j-4)*.044,2.917,.261,.023,.008,'344251')


def _warning_strip(a):
    # The tactile stud tops are six-sided with bevel highlights, tessellated
    # directly into the surface. No tiny collider bumps on the walking plane.
    start=111.32
    n=128
    v=-4.595
    a.pad(start+.15*n,v,.009,.30*n,.358,'896e41')
    a.pad(start+.15*n,v-.207,.010,.30*n,.035,'e6bf70',.12)
    a.pad(start+.15*n,v+.296,.010,.30*n,.065,'c4d2cf',.11)
    for i in range(n):
        x=start+.15+.30*i
        a.pad(x,v,.011,.295,.313,('d3a341','d9a84b','d3a347')[i%3],.13)
        for j in range(4):
            for k in range(4):
                u=x+(k-1.5)*.071
                y=v+(j-1.5)*.071
                p=[(u+du,y+dy,.017) for du,dy in ((-.018,0),(-.011,-.017),(.011,-.017),(.018,0),(.011,.017),(-.011,.017))]
                a.face([p[0],p[1],p[2],p[3]],'e5ba59',.15)
                a.face([p[0],p[3],p[4],p[5]],'ffda77',.18)
        if i%4==0:
            a.pad(x,-4.222,.011,.177,.075,INK)
            for j in range(4):a.pad(x+(j-1.5)*.038,-4.222,.013,.013,.063,METAL)
    # The local rhythm matches the three pairs of doors per car. These are
    # guide marks only, on the safe side of a continuous non-opening screen.
    for door,x in enumerate((113.35,119.75,126.15,132.75,139.15,145.55)):
        color='e9ddbc' if door%3 else '82d6c6'
        for side in (-1,1):
            u=x+side*.786
            a.pad(u,-5.054,.011,.517,.062,color,.24)
            for k in range(3):
                a.pad(u+.228*side,-5.247-k*.348,.011,.052,.258,color,.23)
            for k in range(2):
                y=-5.32-.347*k
                for s in (-1,1):
                    a.face([(u,y-.065,.013),(u+.137*s,y-.165,.013),
                            (u+.137*s,y-.098,.013),(u,y+.005,.013)],color,.23)
        for j in range(3):
            a.pad(x+(j-1)*.18,-5.049,.011,.143,.04,'be9363',.13)


def _display(a):
    # Double-sided seven-segment arrivals and a two-sided mechanical dial.
    # Time and occupancies are fictional, independent of real-world services.
    mask=(0x3f,6,0x5b,0x4f,0x66,0x6d,0x7d,7,0x7f,0x6f)
    def digit(f,x,z,n,c):
        for bit,(u,v,w,h) in enumerate(((0,.078,.071,.015),(.045,.04,.014,.066),(.045,-.04,.014,.066),
             (0,-.078,.071,.015),(-.045,-.04,.014,.066),(-.045,.04,.014,.066),(0,0,.071,.015))):
            on=mask[n]&(1<<bit)
            f.panel(x+u,-.126,z+v,w,h,c if on else '2a3438',1.36 if on else .062)
    def clock(f):
        # Dial is an opaque enamel disk with a warm light behind the hands.
        for r,y,col,e in ((.334,-.104,INK,.0),(.32,-.107,RIM,.04),(.305,-.11,WHITE,.74)):
            for n in range(48):
                f.face([(0,y,0),(r*cos(tau*n/48),y,r*sin(tau*n/48)),
                        (r*cos(tau*(n+1)/48),y,r*sin(tau*(n+1)/48))],col,e)
        for n in range(60):
            q=tau*n/60
            u,v=sin(q),cos(q)
            w=.012 if n%5==0 else .004
            r=.222 if n%5==0 else .26
            f.face([(u*reach+d*v,-.114,v*reach-d*u) for reach,d in
                    ((r,-w),(r,w),(.285,w),(.285,-w))],INK)
        for j,(t,l,w,c) in enumerate(((9+8/60,.157,.018,INK),(8/5,.238,.012,INK),(5.15,.25,.005,'b55740'))):
            u,v=sin(t*tau/12),cos(t*tau/12)
            f.face([(u*r+d*v,-.118-.003*j,v*r-d*u) for r,d in
                    ((-.046,-w),(-.046,w),(l,w*.55),(l,-w*.55))],c)
        f.panel(0,-.13,0,.038,.038,INK)
    for x in (117.4,132.4):
        b=a.at(x,-5.85,2.731,pi/2)
        b.box(0,0,0,1.963,.207,.739,'334353')
        b.box(0,0,.354,2.008,.273,.056,'798994')
        b.box(0,0,-.357,1.993,.254,.053,METAL)
        b.box(0,0,-.388,1.722,.092,.016,WHITE,1.55)
        for u in (-.707,.707):
            b.box(u,0,.69,.056,.074,.727,DEEP)
            b.box(u,0,.39,.157,.15,.083,RIM)
        b.rod((-1.45,-.098,0),(-1.45,.098,0),.345,DEEP,sides=32)
        b.box(-1.45,0,.62,.068,.064,.619,METAL)
        b.box(-1.045,0,.05,.27,.106,.066,INK)
        for side in (0,pi):
            f=b.at(a=side)
            clock(b.at(-1.45,0,0,side))
            f.panel(0,-.107,0,1.895,.64,'0a131b')
            f.panel(0,-.111,0,1.81,.011,DEEP)
            for j,c in enumerate((GOLD,'a8eade')):
                z=.15-j*.30
                for i,num in enumerate((2,1,1+j,5+3*j)):
                    digit(f,-.813+.138*i+(.079 if i>1 else 0),z,num,c)
                for dz in (-.036,.036):f.panel(-.566,-.128,z+dz,.021,.026,c,1.29)
                # Car length diagram and small destination dots.
                for k in range(3):
                    u=-.115+.15*k
                    f.panel(u,-.117,z,.133,.092,c,1.17)
                    for d in (-1,1):f.panel(u+d*.031,-.12,z+.011,.043,.033,INK)
                    f.panel(u,-.12,z-.059,.080,.015,c,.75)
                f.panel(.543,-.115,z+.008,.445,.014,c,.89)
                for k in range(5):
                    u=.342+k*.10
                    f.panel(u,-.118,z+.008,.053,.057,c,1.17)
                    if k>j:f.panel(u,-.122,z+.008,.026,.029,INK)
                for s in (-1,1):f.rod((.842,-.118,z),(.78,-.118,z+s*.056),.014,c,1.21,5)


def _backdrop(a):
    # Freestanding wind baffles. Preserve views through the top lights,
    # especially along the stairs where the public side has no solid infill.
    for bay,x in enumerate((115.95,122.25,128.55)):
        f=a.at(x,-10.815,0,pi)
        f.box(0,0,1.141,5.97,.099,2.25,'495b69',collide=True)
        f.box(0,0,.147,5.97,.167,.265,'303c46')
        f.box(0,-.021,2.298,5.989,.181,.112,'acbabe')
        f.box(0,-.102,2.262,5.838,.09,.037,'ffe6b5',1.14)
        f.box(0,0,3.076,5.98,.123,.133,DEEP)
        for j in range(6):
            u=(j-2.5)*.982
            f.panel(u,-.052,1.234,.971,1.995,'967f6d' if bay==1 else '6a7f88')
            for h in (.389,.762):f.panel(u,-.055,h,.961,.016,DEEP)
            if j in (0,5):
                for k in range(10):f.panel(u,-.059,1.186+k*.067,.726,.034,'485b68')
                for h in (1.116,1.908):
                    f.box(u,-.072,h,.784,.04,.029,RIM)
        for u in (-2.933,-1.961,0,1.961,2.933):
            f.box(u,-.025,1.614,.063,.171,3.206,METAL)
            f.box(u,.0,3.210,.085,.134,.364,'617380')
        if bay!=1:
            for j,tex in enumerate((0,3,4) if bay==0 else (1,5,2)):
                u=(j-1)*1.193
                f.box(u,-.130,1.573,1.133,.089,1.136,RIM)
                f.panel(u,-.178,1.573,1.072,1.072,INK)
                f.sign(u,-.185,1.573,1.041,1.041,'P',tex,.69)
                for s in (-1,1):
                    f.panel(u+s*.551,-.180,1.054,.012,.016,DEEP)
            f.light(0,-.86,2.168,'ffd2a3',.91,3.97)
        for s in (-1,1):
            f.box(s*2.923,-.021,1.20,.082,.245,2.18,'a1b0bc')
        # Thin hems and rolled cover across the back of each baffle.
        for z in (.18,1.36,2.103):f.box(0,.067,z,5.92,.035,.052,'637584')
    # Discontinuous rear framing, no obstructions on the stair flight.
    for u,w in ((141.15,6.30),(146.75,4.90)):
        a.box(u,-10.88,2.557,w,.09,.063,'8e9dab')
        a.box(u,-10.88,2.923,w,.09,.236,'72838f')
        for i in range(6):
            a.box(u+(i-2.5)*w/6,-10.879,2.836,.047,.084,.539,METAL)
        for j in range(3):
            a.box(u,-10.823,2.853+j*.068,w-.267,.018,.024,DEEP)


def _waiting(a):
    # Moulded wave shells, individually framed. Keep the chair support
    # collider continuous so a capsule cannot catch on an armrest or leg.
    colors=(('3e707a','4e8790','477882','4d858f'),('92624f','b07656','915c4c','a57255'))
    # v is the depth from the seat centre, negative towards the back.
    profile=((.259,.391,.216),(.246,.432,.224),(.193,.449,.229),
             (.028,.431,.232),(-.125,.426,.222),(-.195,.457,.219),
             (-.228,.543,.220),(-.25,.657,.218),(-.293,.807,.208),
             (-.326,.867,.203),(-.369,.876,.190))
    for bank,x in enumerate((115.95,128.55)):
        f=a.at(x,-9.785)
        f.collide(0,-.05,.452,2.36,.723,.904)
        f.pad(0,-.08,.009,2.26,.524,'3c4855')
        f.box(0,-.006,.321,2.28,.118,.139,DEEP)
        for side in (-1,1):
            f.box(.801*side,0,.164,.104,.179,.305,METAL)
            f.box(.801*side,-.048,.041,.223,.508,.059,DEEP)
            for dy in (-.204,.136):
                f.box(.801*side,dy,.065,.048,.041,.038,RIM)
        for i in range(4):
            u=(i-1.5)*.565
            c=colors[bank][i]
            f.box(u,-.014,.39,.2,.247,.063,METAL)
            # Bent shells are open at neither end. Offset the underside
            # towards the back above the bend and down below the bend.
            def row(y,z,hw):
                k=max(0,min(1,(z-.431)/.094))
                return [(u-hw,y,z),(u+hw,y,z),(u+hw,y-.035*k,z-.036*(1-k)),
                        (u-hw,y-.035*k,z-.036*(1-k))]
            r=[row(*section) for section in profile]
            for j,(p,q) in enumerate(zip(r,r[1:])):
                for k in range(4):
                    f.face([p[k],q[k],q[(k+1)%4],p[(k+1)%4]],c if k!=2 else DEEP,.045)
            f.face(r[0],c);f.face(r[-1][::-1],c)
            for side in (-1,1):
                f.rod((u+.209*side,-.23,.406),(u+.195*side,-.316,.77),.015,METAL,sides=6)
            for k in range(4):
                d=u+.043*(k-1.5)
                f.rod((d,-.267,.713),(d,-.287,.783),.006,'374b55',sides=5)
        for j in range(5):
            u=(j-2)*.565
            f.rod((u,0,.321),(u,-.011,.587),.024,DEEP,sides=7)
            f.rod((u,-.011,.575),(u,-.099,.618),.021,METAL,sides=7)
            f.box(u,.016,.622,.062,.335,.043,'b79470')
            f.box(u,.015,.598,.042,.316,.018,INK)
    # One rolled-up, printed colour insert on the far seat.
    f=a.at(128.55+.282,-9.758,.454,.12)
    f.box(0,0,0,.209,.223,.016,'bec4bf')
    f.pad(0,0,.009,.202,.219,'e9e1cd')
    f.pad(-.053,.01,.012,.087,.161,'446b78')
    f.pad(0,.064,.013,.189,.024,'cc9b62')
    for j in range(7):f.pad(.054,.025-.014*j,.014,.072,.005,'69767c')


def _drinks(a):
    # These cabinets use the same four generic, already-audited sheets as
    # the district. They remain scenery and are excluded from street triggers.
    for x,k in ((121.71,0),(122.876,1)):
        f=a.at(x,-10.192,0,pi)
        furniture.vending(f,k)
        f.collide(0,0,.951,1.115,.819,1.902)
        f.pad(0,.008,.009,1.133,.866,'414957')
        f.light(0,-.728,1.231,'ffc376' if not k else 'a3e2f7',1.186,3.24)
        f.halo(0,-.452,1.149,1.72,2.18,'ffc36f' if not k else '87d3ff',.183)
        for s in (-1,1):
            for i in range(7):f.box(.55*s,0,.266+.033*i,.012,.457,.012,'617888')
    b=a.at(120.564,-10.162,0,pi)
    b.box(0,0,.502,.743,.583,.97,'7d9099',collide=True)
    b.box(0,0,.089,.768,.607,.139,'2f404b')
    b.box(0,0,1,.761,.596,.058,RIM)
    b.panel(0,-.295,.561,.688,.716,'677d88')
    for s in (-1,1):
        u=.17*s
        for k,c in enumerate((RIM,INK)):
            r=.112-.021*k
            for i in range(12):
                theta,phi=tau*i/12,tau*(i+1)/12
                b.face([(u,-.300-.003*k,.781),(u+r*cos(theta),-.300-.003*k,.781+r*sin(theta)),
                        (u+r*cos(phi),-.300-.003*k,.781+r*sin(phi))],c)
        b.panel(u,-.308,.58,.15,.031,'bed0ca' if s==1 else 'e4b66d')
    b.box(0,-.309,.49,.22,.027,.045,DEEP)
    # Small service cupboard, distribution box and cable leading to it.
    c=a.at(124.104,-10.436,0,pi)
    c.box(0,0,.597,.815,.405,1.169,'7d8f98',collide=True)
    c.box(0,-.206,.611,.759,.019,1.074,'9da9ac')
    c.panel(0,-.218,.94,.458,.148,'c3bfaf')
    c.box(-.291,-.229,.518,.038,.031,.104,DEEP)
    for i in range(6):c.panel(.082,-.221,.179+.042*i,.443,.017,DEEP)
    for x in (-.073,.087):
        c.rod((x,.118,1.17),(x,.118,3.103),.024,DEEP,sides=6)


def fit(g):
    import winter
    def part(name):return g.at(z=FLOOR,name='Platform'+name)
    _canopy(part('Canopy'))
    _warning_strip(part('Tactile'))
    _display(part('Clocks'))
    _backdrop(part('Shelter'))
    _waiting(part('Seats'))
    _drinks(part('Drinks'))
    # Stand well behind the tactile strip, apart from all access lanes.
    for x,y,ang,seed in ((130.41,-7.91,2.62,53),(114.17,-8.56,-2.78,62)):
        f=part('Waiting').at(x,y,0,ang)
        winter.walker(f,seed)
        f.collide(0,0,.875,.61,.614,1.75)
        f.pad(0,0,.009,.32,.232,'4b5460')
