"""A purpose-designed 58 m, three-unit electric train with unmarked satin panels.

All geometry is local. X runs along the track, Y across it and Z up from the
rail heads. The caller handles world placement and motion. No image or text.
"""
from math import sin,cos,tau

def cap(g,x,y,z,r,side,n,col):
    # Outer wheel and hub discs. End faces are not emitted by a tube.
    for i in range(n):
        a,b=side*tau*i/n,side*tau*(i+1)/n
        g.face([(x,y,z),(x+r*cos(b),y,z+r*sin(b)),(x+r*cos(a),y,z+r*sin(a))],col)

def passenger(g,c,x,z,side,variant):
    # Angular profiles at platform viewing distance. These are opaque flat
    # silhouettes inset in each pane, not characters with identifying features.
    mirror=1 if variant%3==0 else -1
    base_y=1.342*side
    coat=('#524548','#48494c','#595258','#514446')[(variant>>1)%4]
    shade=('#403638','#353540','#453433')[variant%3]
    def strip(q,col,depth):
        for (za,la,ra),(zb,lb,rb) in zip(q,q[1:]):
            points=[(c+x+mirror*dx,base_y+side*depth,z+dz)
                    for dx,dz in [(la,za),(ra,za),(rb,zb),(lb,zb)]]
            if side*mirror>0:points.reverse()
            g.face(points,col,.02)
    strip([(1.896-z,-.23,.19),(-.216,-.209,.176),(-.16,-.176,.136),
           (-.119,-.089,.067),(-.076,-.079,.051)],coat,.001)
    strip([(-.153,-.077,.044),(-.122,-.082,.092),(-.067,-.084,.111),
           (-.049,-.094,.145),(-.024,-.097,.108),(.063,-.083,.095)],'#72564c',.006)
    end=-.21 if variant%4==0 else -.110
    strip([(end,-.129,-.043),(-.072,-.13,.003),(.023,-.133,.009),
           (.043,-.127,.112),(.102,-.075,.086),(.128,-.013,.041)],shade,.009)
    if variant%4==3:
        strip([(.025,-.147,.128),(.058,-.145,.121),(.139,-.065,.064)],'#564747',.012)
    if variant%3==1:
        strip([(-.213,-.169,.158),(-.176,-.191,.131),(-.123,-.106,.111)],'#69594d',.014)

def build(g):
    b=g.box
    rod=g.rod
    shell='#8a999e'
    sill='#536168'
    roof='#b3bcc1'
    trim='#d6d7ce'
    under='#303b47'
    steel='#68737b'
    rubber='#1b2531'
    shadow='#243342'
    pool=('#ffc984','#ffdfab','#ffd597','#ffdbab','#ffd69a','#fff0c9')
    for car,c in enumerate((-19.40,0,19.40)):
        # Graduated solid sections for the shallow barrel roof and underframe.
        b(c,0,2.20,19.06,2.63,2.36,shell)
        b(c,0,1.018,19.08,2.6,.154,sill)
        b(c,0,3.409,19.03,2.53,.128,roof)
        b(c,0,3.501,18.98,2.32,.065,roof)
        b(c,0,3.558,18.91,1.88,.058,'#bbc3c4')
        b(c,0,1.055,19.04,2.668,.055,trim)
        b(c,0,3.294,19.066,2.664,.070,'#73838b')
        # Roof modules, intakes and longitudinal cable runs.
        for sign in (-1,1):
            b(c,.62*sign,3.605,13.8,.047,.055,steel)
            u=c+sign*4.60
            b(u,0,3.662,3.92,1.44,.175,steel)
            b(u,0,3.759,3.841,1.367,.09,roof)
            for dx in (-.76,.76):
                b(u+dx,0,3.817,1.247,1.105,.039,under)
                for j in range(6):
                    b(u+dx+(j-2.5)*.197,0,3.858,.079,1.09,.050,shell)
        b(c,0,3.626,2.44,1.28,.09,sill)
        for dx in (-.96,-.48,0,.48,.96):
            b(c+dx,0,3.706,.18,1.26,.084,steel)
        # Two bogies and low, vented cabinets. Flange hubs are flush on the axle.
        for sign in (-1,1):
            bx=c+sign*6.52
            b(bx,0,.657,3.50,2.098,.442,under)
            b(bx,0,.91,2.54,2.236,.145,rubber)
            for d in (-1,1):
                axle=bx+1.15*d
                rod((axle,-1.017,.389),(axle,1.017,.389),.389,rubber,0,12)
                b(bx,d*1.094,.654,3.16,.109,.201,sill)
                for side in (-1,1):
                    cap(g,axle,side*1.017,.389,.389,side,12,rubber)
                    rod((axle,side*1.021,.389),(axle,side*1.114,.389),.227,steel,0,8)
                    cap(g,axle,side*1.114,.389,.227,side,8,steel)
                    b(axle,side*1.127,.393,.20,.047,.20,under)
            b(c+sign*2.56,0,.676,3.39,1.943,.506,sill)
            b(c+sign*2.56,0,.475,3.399,1.989,.064,under)
        b(c,0,.708,1.42,1.78,.389,steel)
        # Sliding doors and composite windows. Shallow recesses use area lights
        # painted into the opaque glazing so distant panes avoid alpha sorting.
        for side in (-1,1):
            def panel(x,z,w,h,material,layer=0,light=0):
                b(c+x,side*(1.319+.008*layer),z,w,.008,h,material,light)
            for dx in (-6.4,0,6.4):
                panel(dx,2.119,1.649,2.014,under)
                panel(dx,1.146,1.685,.039,trim,1)
                panel(dx,3.148,1.775,.054,sill,1)
                for k in (-1,1):
                    u=dx+k*.402
                    panel(u,2.12,.789,1.987,'#9eabad',1)
                    panel(u,2.46,.603,1.038,shadow,2)
                    panel(u,2.46,.542,.966,pool[(int(dx*10)+car*k)%6],3,.75)
                    panel(u,2.84,.538,.051,'#fff5d5',4,1.07)
                    panel(u,1.918,.575,.041,sill,2)
                panel(dx,2.992,.174,.038,'#d7edc9',3,.6)
            bays=[(-8.345,1.54),(-4.327,2.152),(-2.073,2.152),(2.073,2.152),(4.327,2.152),(8.345,1.54)]
            for i,(x,w) in enumerate(bays):
                if (car==0 and i==0) or (car==2 and i==5):
                    # End cab at each outer tip.
                    panel(x,2.293,1.53,1.587,sill)
                    panel(x,2.53,1.418,1.045,'#304052',1)
                    panel(x,2.868,1.406,.11,'#516977',2)
                    panel(x,1.897,1.36,.068,trim,1)
                    continue
                slot=(i*5+car+side*2)%6
                panel(x,2.404,w,1.169,shadow)
                panel(x,2.404,w-.105,1.062,pool[slot],1,.80)
                panel(x,2.867,w-.11,.075,'#fff6d9',2,1.46)
                panel(x,1.923,w-.12,.088,'#b5805c',2,.21)
                panel(x,2.737,w-.112,.035,'#927352',2,.28)
                panel(x+.37*w,2.40,.039,1.05,sill,3)
                panel(x,1.788,w+.055,.039,trim,1)
                # Mix seated and standing small silhouettes; vary density, shade
                # and head position. Keep the windows nearest the cab quiet.
                if (car+side+i)%3!=0:
                    variant=3*car+11*i+4*side+12
                    u=x+(.12 if (i+car)%2 else -.18)*w
                    z=2.266+(.298 if (car-i+side)%4==1 else 0)+.019*(variant%5)
                    passenger(g,c,u,z,side,variant)
                    if variant%3!=2 and w>2:
                        passenger(g,c,x+(.156 if u<x else -.18)*w,2.632-.058*(variant%5),side,variant+3)
                if i in (1,3,4):
                    panel(x-.27*w,2.68,.025,.138,'#866f53',3,.19)
                    panel(x-.27*w,2.610,.13,.034,'#856b56',3,.12)
                for z in (1.305,1.389):
                    panel(x,z,w-.035,.019,'#67767e',0)
            for sign in (-1,1):
                b(c+sign*2.56,side*.994,.69,2.94,.055,.23,under)
                for k in range(3):
                    b(c+sign*2.56,side*1.031,.61+k*.080,2.74,.023,.023,steel)
        # Flush inter-car ends. End faces have paired glass and recessed marker
        # lamps. No destination lettering, roundels, or branded liveries.
        if car in (0,2):
            fwd=1 if car==2 else -1
            fx=c+9.532*fwd
            def face(y,z,w,h,color,layer=0,light=0):
                b(fx+(.005+layer*.013)*fwd,y,z,.012,w,h,color,light)
            face(0,2.438,2.507,1.389,shadow)
            face(0,1.325,2.481,.248,sill)
            face(0,1.522,2.41,.156,'#46525d')
            face(0,2.901,1.79,.266,'#1f2c38',2)
            b(fx-fwd*.021,0,.93,.168,2.338,.231,under)
            for side in (-1,1):
                face(side*.614,2.366,1.149,.941,'#394856',1)
                face(side*.614,2.748,1.141,.106,'#576975',2)
                rod((fx+.038*fwd,side*1.019,1.887),(fx+.038*fwd,side*.438,2.356),.019,under,0,6)
                rod((fx+.045*fwd,side*.263,2.242),(fx+.045*fwd,side*.654,2.551),.022,rubber,0,6)
                face(side*.932,1.543,.376,.281,'#19252e',1)
                face(side*.938,1.543,.262,.112,'#fff0c4' if fwd>0 else '#fa6245',2,2.58 if fwd>0 else 1.24)
                face(side*1.022,3.016,.189,.043,'#eeeecc' if fwd>0 else '#ff856d',2,.9)
            b(fx-fwd*.181,0,.729,.346,.585,.18,rubber)
    # Flexible gangways suspended between the solid units.
    for x in (-9.70,9.70):
        b(x,0,2.097,.428,2.10,2.321,rubber)
        for j in (-1,0,1):
            b(x+j*.11,0,2.127,.053,2.23,2.356,under)
