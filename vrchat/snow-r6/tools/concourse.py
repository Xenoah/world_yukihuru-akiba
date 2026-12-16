"""Original unbranded winter concourse, with a clear central entry to the paid hall.
The numbers are decorative clock segments, unrelated to real service times.
Use only once with the WestExit frame established in district.station()."""
def fit(g):
    from math import pi,atan2,hypot
    from random import Random
    rng=Random(99187261)
    # In this frame x increases toward the south. Front faces look west.
    f=g.at(0,-7.44,0,pi,name='WestExitHall')
    dark='192233';ink='111823';steel='526475';silver='8697a6';pale='b8c3cd'
    ice='d6f0ff';paper='fff3da';amber='ffbf5c';tactile='d1a359';rose='ff996d'
    def tile(x,y,w,d,c,z=.017,e=0):f.pad(x,y,z,w,d,c,e)
    # Terrazzo slab, inlaid muted contrasting bands and expansion joints. Clear
    # of the southern drains; taper terminates inside the existing roofline.
    tile(-1.08,-7.805,37.52,15.62,'414b57',.002)
    floor=('75818e','747e8a','768391','768492','7b8793','7e8995')
    for j in range(46):
        x=-19.84+(j+.5)*.815
        for i in range(19):
            y=-(i+.5)*.82
            c=rng.choice(floor) if i not in (3,11,16) and j not in (8,16,20,26,32,40) else '566579'
            tile(x,y,.803,.808,c,.006)
    for y in (-.65,-2.46,-13.44,-15.43):
        tile(-1.08,y,37.37,.044,'b8c6ca',.011)
    # Tactile line coincides with the existing walk from the station past the map.
    def trail(p,q):
        a,b=p;x,y=q;length=hypot(x-a,y-b)
        h=f.at((a+x)*.5,(b+y)*.5,.013,atan2(y-b,x-a))
        n=max(2,round(length/.344))
        for k in range(n):
            t=(k+.5)*length/n-length/2
            h.pad(t,0,0,length/n-.008,.302,'b8873c')
            for r in (-1,0,1):h.pad(t,r*.086,.005,length/n-.046,.041,tactile)
    def studs(x,y):
        tile(x,y,.57,.57,'b98842',.021)
        for i in range(-3,4):
            for j in range(-3,4):tile(x+i*.078,y+j*.078,.036,.036,'ffcd67',.026)
    trail((.94,-.41),(-.13,-10.46));trail((-.13,-10.46),(17.43,-11.26))
    tile(.575,.415,3.72,.831,'697786',.006)
    trail((.94,-.41),(.94,.83))
    trail((.34,-5.97),(9.76,-5.97));trail((9.76,-5.97),(9.76,-1.66))
    for x,y in ((-.13,-10.46),(.34,-5.97),(9.76,-5.97),(9.76,-1.66),(.79,-2.39)):studs(x,y)
    # Service conduits, fluted acoustic cladding and light troughs hung clear
    # of the existing longitudinal ribs and their luminaires at z=5.1 metres.
    for i,y in enumerate((-2.37,-7.75,-13.19)):
        f.box(-1,y,4.889,37.25,.254,.235,steel)
        f.box(-1,y,4.771,37.28,.293,.026,pale)
        for j in range(9):
            x=4.15*(j-4)-.39
            f.box(x,y,5.18,.068,.11,.455,ink)
            f.box(x,y-.22,4.867,2.98,.18,.163,dark)
            f.box(x,y-.218,4.781,2.83,.122,.021,ice if i!=1 else paper,2.2)
            f.box(x,y-.321,4.882,2.91,.032,.034,silver)
    for y in (-.51,-.75,-1,-14.91,-15.18):
        f.rod((-19.84,y,4.894),(17.64,y,4.894),.056,steel,sides=7)
    for j in range(9):
        x=(j-4)*4.15-.8
        f.box(x,-.445,4.609,3.984,.825,.295,'707e88')
        for k in range(5):f.panel(x,-.861,4.524+k*.043,3.79,.024,dark)
        f.box(x,-.85,4.456,3.71,.152,.044,paper,1.40)
    # Deep glazing frames tie into the pre-existing upper panels.
    f.box(-.98,-.133,4.002,37.31,.242,.694,'516173')
    for z in (3.596,4.414):f.box(-.98,-.143,z,37.31,.254,.081,ink)
    for j in range(-4,5):
        if j==0:continue
        if j==1:
            # The south jamb occupies the small remainder of the old bay.
            f.box(4.389,-.104,.354,3.47,.18,.690,'596776')
            f.box(4.389,-.211,.08,3.47,.087,.129,ink)
            f.box(5.972,-.11,2.133,.097,.21,2.91,'879caa')
            f.box(4.34,-.19,2.944,3.32,.115,.085,'8297a7')
            f.box(4.34,-.19,.674,3.32,.128,.072,'97acb8')
            f.box(4.1,-.172,1.598,.072,.163,1.824,steel)
            continue
        x=j*4.1
        f.box(x,-.104,.354,4.05,.18,.690,'596776')
        f.box(x,-.211,.08,4.04,.087,.129,ink)
        for s in (-1,1):f.box(x+s*1.872,-.11,2.133,.097,.21,2.91,'879caa')
        f.box(x,-.19,2.944,3.68,.115,.085,'8297a7')
        f.box(x,-.19,.674,3.68,.128,.072,'97acb8')
        f.box(x,-.172,1.598,.072,.163,1.824,steel)
        f.box(x,-.136,3.94,.05,.27,.646,ink)
    for a,b in ((-19.65,-1.28),(2.45,17.69)):
        f.collide((a+b)/2,-.122,2.143,b-a,.249,4.286)
    for x in (-1.424,2.603):
        f.box(x,-.062,1.812,.28,.344,3.624,steel)
        f.box(x,-.239,1.937,.104,.026,3.118,pale)
        f.box(x,-.252,2.768,.098,.022,.71,ice,1.27)
        f.box(x,-.079,.226,.295,.341,.452,dark)
    f.box(-1.805,-.074,1.8,.514,.137,3.6,'38485b')
    f.box(.585,-.114,3.326,3.766,.244,.486,steel)
    f.box(.585,-.017,3.05,3.76,.323,.072,paper,2.2)
    # Ticket machines: recessed touch panel, input slot, keypad, receipt tray,
    # contrasting base rails. No operator colours or identifying pictographs.
    t=f.at(9.71,0,name='WestExitTickets')
    t.box(0,-.151,1.632,5.77,.253,3.229,'414a5b')
    t.box(0,-.457,.791,5.68,.534,1.581,dark)
    t.box(0,-.513,3.093,5.87,.972,.312,'625551')
    t.box(0,-.951,2.917,5.68,.091,.055,paper,2.7)
    t.collide(0,-.614,1.16,5.81,.726,2.32)
    for x in (-2.805,2.805):
        t.box(x,-.527,1.507,.164,.866,3.008,'a09483')
        t.box(x,-.963,.186,.169,.029,.372,'514d52')
    # Fictitious transfer diagram consisting only of line segments and nodes.
    t.panel(0,-.306,2.419,5.424,.883,'f3e8ca',.68)
    for j,col in enumerate(('3e4f69','a25550','715b7e')):
        z=2.197+.196*j
        for k in range(3):
            x=-2.49+k*1.65;z2=z+.099*(-1)**(k+j)
            t.rod((x,-.321,z),(x+1.13,-.321,z),.014,col,sides=4)
            t.rod((x+1.13,-.321,z),(x+1.295,-.321,z2),.014,col,sides=4)
            t.rod((x+1.295,-.321,z2),(x+1.65,-.321,z2),.014,col,sides=4)
            for r in range(5):
                t.panel(x+.221*r,-.34,z,.065,.068,col)
                t.panel(x+.221*r,-.342,z,.036,.034,'efdabb',.5)
            z=z2
    for j in range(5):
        a=t.at((j-2)*1.055,-.474)
        a.box(0,-.049,.939,1.008,.509,1.825,'808a96')
        a.box(0,-.291,.436,.971,.086,.709,'596574')
        a.box(0,-.327,.123,.977,.075,.118,'313943')
        a.box(0,-.309,1.327,.939,.051,.774,'313948')
        a.box(-.141,-.349,1.331,.56,.076,.516,'0c1827')
        a.panel(-.141,-.389,1.338,.511,.462,'78969a',.70)
        a.panel(-.141,-.392,1.514,.495,.081,'c6f3ec',1.23)
        for row in range(3):
            for k in range(3):
                a.panel(-.29+.149*k,-.393,1.177+.107*row,.136,.085,('e6b77c','c1d6e8','ded7c9')[(row+j)%3],.84)
        a.box(.309,-.37,1.33,.211,.096,.414,'88929c')
        a.panel(.309,-.423,1.451,.164,.051,ink)
        for k in range(3):
            for row in range(3):a.panel(.25+k*.057,-.424,1.209+.053*row,.043,.038,'2c3544')
        a.box(.213,-.405,.973,.371,.148,.093,ink)
        a.panel(.212,-.481,.975,.316,.024,'ffe4a2',1.3)
        a.box(-.152,-.368,.827,.48,.127,.206,'323646')
        a.panel(-.152,-.435,.841,.408,.107,'0e1424')
        a.box(-.15,-.47,.776,.471,.131,.032,pale)
        a.box(0,-.142,1.842,1.01,.465,.081,steel)
        a.box(0,-.393,1.839,.527,.04,.046,amber if j==3 else ice,1.61)
        for z in (.348,.39,.432):a.panel(.224,-.378,z,.264,.012,ink)
    # Low glassless entry lanes with a wider accessible passage at the route.
    gates=f.at(0,-1.323,name='WestExitGates')
    for j,x in enumerate((-6.24,-5.05,-3.86,-2.67,-1.48,2.66,3.85,5.04,6.23)):
        a=gates.at(x)
        a.box(0,0,.119,.319,1.424,.232,'333a48')
        a.box(0,0,.512,.272,1.363,.777,'818e99')
        a.box(0,0,.895,.343,1.483,.16,'c3cbd3')
        a.box(0,0,.981,.332,1.468,.052,'323845')
        a.box(0,-.602,1.032,.31,.246,.085,'484d58')
        a.pad(0,-.598,1.077,.173,.148,'7ea09d',.93)
        a.panel(0,-.745,.897,.284,.106,'20202a')
        a.panel(0,-.748,.897,.18,.039,amber if j%3 else ice,1.84)
        a.box(0,-.681,.663,.255,.032,.119,'333745')
        a.panel(0,-.699,.689,.208,.024,paper,.74)
        a.box(0,.642,1.014,.322,.136,.102,'495561')
        a.collide(0,0,.531,.345,1.488,1.06)
        for u in (-1,1):
            a.box(.141*u,.04,.519,.015,1.05,.42,'687886')
            a.box(.154*u,-.18,.543,.023,.186,.343,'303943')
    # LED segments use nothing beyond primitives. The two banks are identical
    # housings with independent fictional times, no real operator or destinations.
    masks=(0x3f,6,0x5b,0x4f,0x66,0x6d,0x7d,7,0x7f,0x6f)
    def digit(a,x,y,z,num,col):
        for k,(u,v,w,h) in enumerate(((0,.101,.093,.019),(.057,.05,.018,.087),(.057,-.05,.018,.087),(0,-.101,.093,.019),(-.057,-.05,.018,.087),(-.057,.05,.018,.087),(0,0,.093,.018))):
            a.panel(x+u,y,z+v,w,h,col if masks[num]&(1<<k) else '282b32',1.75 if masks[num]&(1<<k) else .06)
    for bank,off in enumerate((-2.49,2.49)):
        a=gates.at(off,-1.29)
        a.box(0,0,3.526,4.87,.321,1.395,'354353')
        a.box(0,-.166,3.522,4.759,.021,1.294,'0b1424')
        a.box(0,-.09,2.842,4.816,.233,.063,silver)
        a.box(0,-.11,2.799,4.502,.066,.026,paper,1.64)
        for x in (-1.883,1.883):
            a.box(x,0,4.56,.078,.102,.87,steel)
            a.box(x,0,4.26,.22,.211,.096,dark)
        for j in range(3):
            z=3.971-j*.435;c=ice if j==0 else amber if j==1 else rose
            a.panel(0,-.18,z-.197,4.515,.012,'45424b')
            for k,num in enumerate((2,1,bank*2+j,2+j*3-bank)):
                digit(a,-2.049+.19*k+(.099 if k>1 else 0),-.185,z,num,c)
            for y in (-.042,.042):a.panel(-1.718,-.185,z+y,.026,.027,c,1.42)
            a.panel(-.832,-.186,z,.424,.181,'37516a' if j%2 else '884f39',.95)
            a.panel(-.832,-.189,z,.298,.038,paper,1.2)
            for k in range(12):
                a.panel(-.361+.169*k,-.185,z,.125,.079,c,.56 if k<4+j else .14)
            digit(a,2.033,-.185,z,bank*3+j+1,paper)
    # Separate warm book kiosk near the southern exit, no brand signage.
    b=f.at(15.074,0,name='WestExitBooks')
    b.box(0,-.186,1.57,4.62,.241,3.14,'544744')
    b.box(0,-.536,2.907,4.77,1.00,.563,'524443')
    b.sign(0,-1.047,2.924,2.355,.534,'H',13,1.19)
    b.box(0,-.954,2.607,4.61,.081,.053,'ffdda5',2.9)
    b.box(0,-.575,.547,4.63,.994,1.087,'72594d')
    b.box(0,-.602,1.092,4.688,1.023,.083,'bfa986')
    b.collide(0,-.77,1.24,4.72,.743,2.48)
    for i in range(4):
        x=(i-1.5)*1.111
        b.sign(x,-.322,1.853,1.105,1.41,'S',4,.71)
        b.box(x,-.384,1.847,1.099,.17,.045,'755f53')
        b.box(x,-1.097,.116,1.09,.078,.174,'392f36')
        b.box(x-.54,-1.094,.605,.043,.064,.768,'987460')
    for i in range(27):
        x=-2.06+.096*i
        h=rng.uniform(.13,.31)
        b.box(x,-.82,1.135+.5*h,.088,.29,h,rng.choice(('b28e63','676d85','aa6553','525c72','cac8aa','728486')))
        b.panel(x,-.969,1.186,.069,.024,'cfbe99')
    for x in (-2.289,2.285):
        b.box(x,-.772,1.797,.11,.48,1.956,'7c6857')
    b.box(1.665,-.783,1.251,.567,.486,.23,dark)
    b.box(1.665,-.703,1.484,.426,.181,.268,steel)
    b.panel(1.665,-.797,1.484,.368,.181,'8ba9b2',.84)
    # Repeated luggage cabinet doors beyond the gate. Ferrous faces, coin slots,
    # one inset reader column and dark end stops. No printed labels.
    l=f.at(-11.887,0,name='WestExitStorage')
    l.box(0,-.524,1.172,8.61,.486,2.343,ink)
    l.box(0,-.567,2.356,8.686,.685,.125,silver)
    l.collide(0,-.536,1.167,8.64,.55,2.334)
    for j in range(16):
        x=(j-7.5)*.53
        for i in range(4):
            z=.361+i*.548
            if j==7 and i in (1,2):continue
            l.panel(x,-.775,z,.508,.529,'718391' if j%4 else '8f939a')
            l.panel(x+.174,-.781,z+.09,.073,.178,'313f4c')
            l.box(x+.175,-.795,z+.087,.057,.031,.031,'9ba8ae')
            l.panel(x+.175,-.784,z+.149,.031,.013,amber,.86)
            l.panel(x-.156,-.785,z+.175,.106,.052,'aab1b6')
    l.panel(-.27,-.78,1.164,.435,.936,'414d5c')
    l.panel(-.27,-.79,1.295,.365,.308,'a2bdc4',.72)
    l.panel(-.27,-.795,.94,.246,.031,'f9c479',1.15)
    # Tile collars on the existing six structural piers; deliberately leave
    # the central map, the accessible path and all four spawn points open.
    for j in (-4,-3,-2,2,3,4):
        h=g.at(j*4.15,6.32)
        h.box(0,0,.195,.779,.779,.387,'4c5867')
        h.box(0,0,.405,.785,.785,.046,'9ba6af')
        h.box(0,0,2.711,.773,.773,.275,'657080')
        h.box(0,0,2.836,.785,.785,.044,paper,1.18)
        h.box(0,0,4.558,.865,.865,.179,'627185')
        h.box(0,0,4.753,1.062,1.062,.226,steel)
        h.box(0,0,4.938,1.21,1.21,.14,'65737e')
