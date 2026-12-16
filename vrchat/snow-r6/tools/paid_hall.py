"""East-side concourse details in the station's ENU frame, dimensions in metres.

The passage, clock, grocery shapes and staff area are fictional. No store,
railway or food brand is depicted. The grocery coolers reuse only beverage
rows from the project's own print sheet. The shell and stairs are in district.
"""
from math import pi, hypot, atan2, cos, sin
from random import Random
from mesh import G, D

INK = '182230'
TRIM = '405162'
STEEL = '7c8e98'
ALLOY = 'afb8b5'
PLASTER = 'afb5b6'
WARM = 'ffe7ba'
ICE = 'e5f6ff'
DARK_WOOD = '62483d'
WOOD = '9d7254'
OAK = 'c49263'
UMBER = '784731'
TERRA = 'af5b45'
TEAL = '37666b'


def _floor():
    g = G('WestExitPaidTiles')
    rng = Random(10907)
    # No floor beyond the foot of the stair. Its authors own that threshold.
    for x0,x1,y0,y1,n,m in ((130.27,145.4,5,21.5,18,20),(130.27,135,-3.78,5,6,11)):
        w = (x1-x0)/n
        d = (y1-y0)/m
        g.pad((x0+x1)/2,(y0+y1)/2,.002,x1-x0,y1-y0,'444e5b',.035)
        for i in range(n):
            for j in range(m):
                c=rng.choice(('959b9d','93999e','90979c','949b9f','88969e'))
                if i in (0,n-1) or n>6 and j in (0,4,10,18):
                    c='6d7987'
                g.pad(x0+(i+.5)*w,y0+(j+.5)*d,.006,w-.009,d-.009,c,.065)
    # Paired metal joints and narrow border on the entry apron.
    for x in (136.58,144.62):
        for dx in (-.063,.063):
            g.pad(x+dx,13.25,.009,.024,16.49,'505e69')
    def run(x,y,X,Y):
        d=hypot(X-x,Y-y)
        n=round(d/.322)
        s=d/n
        a=g.at((x+X)/2,(y+Y)/2,.013,atan2(Y-y,X-x))
        for i in range(n):
            p=(i+.5)*s-d/2
            a.pad(p,0,0,s-.008,.302,'b8873c',.09)
            for j in (-1,0,1):
                a.pad(p,j*.086,.005,s-.046,.041,'e3b165',.19)
    run(130.27,11.06,133.3,11.06)
    run(133.3,11.06,133.3,1.845)
    # At the turn towards the platform the continuation belongs to district.
    g.pad(133.3,11.06,.021,.57,.57,'b98842',.07)
    for i in range(-3,4):
        for j in range(-3,4):
            g.pad(133.3+i*.078,11.06+j*.078,.026,.036,.036,'ffcd67',.21)


def _hall():
    g=G('WestExitPaidLamps')
    # Ceiling slots, inset diffusers and acoustic fins. No low hanging parts
    # in the egress lane or above the continuation of the tactile strip.
    for x,y0,y1 in ((131.65,-3.54,15.63),(134.45,-3.54,15.63),
                    (137.8,5.33,15.63),(141.12,5.33,21.12),(143.82,5.33,21.12)):
        L=y1-y0
        g.box(x,(y0+y1)/2,5.085,.58,L,.225,TRIM)
        for dx in (-.307,.307):
            g.box(x+dx,(y0+y1)/2,4.995,.038,L,.095,ALLOY)
        n=round(L/3.16)
        for j in range(n):
            cy=y0+(j+.5)*L/n
            g.box(x,cy,4.946,.504,L/n-.134,.071,'5f6a71')
            for dx in (-.103,.103):
                g.box(x+dx,cy,4.893,.133,L/n-.273,.042,ICE if j%3 else WARM,2.6)
    for y in (5.81,14.22,19.8):
        g.box(141.805,y,4.688,6.97,.337,.298,'556775')
        for dy in (-.11,0,.11):
            g.box(141.805,y+dy,4.519,6.97,.061,.066,ALLOY)
    for x,y in ((132.7,2.72),(132.91,11.28),(139.24,8.45),(140.74,15.3)):
        g.light(x,y,3.71,'fff0d9',2.2,6.5)
    # The back side of the ticket wall. Keep the portal and its whole width.
    for start,end in ((-3.64,9.44),(13.36,21.32)):
        a=g.at(130.29,(start+end)/2,0,pi/2)
        L=end-start
        n=round(L/1.08)
        a.box(0,-.012,2.11,L,.022,4.21,TRIM)
        for i in range(n):
            x=(i+.5)*L/n-L/2
            a.panel(x,-.032,2.086,L/n-.015,3.916,'93a0a7',.065)
            a.panel(x,-.037,1.063,L/n-.013,.164,'496475',.08)
        a.box(0,-.05,.112,L,.067,.211,TRIM)
        a.box(0,-.042,3.788,L,.064,.093,ALLOY)
        a.box(0,-.061,3.713,L-.17,.084,.047,WARM,1.1)
    # Return jambs. The suspended exit and platform signs belong to district.
    a=g.at(130.34,11.4,0,pi/2)
    for i in (-1,1):
        a.box(i*1.955,-.068,1.495,.155,.115,2.99,STEEL)
        a.box(i*1.955,-.136,1.495,.051,.038,2.91,TRIM)
    # Waiting banks have armrests, raised supports and different shadows per slat.
    for x,y,angle in ((139.91,5.89,pi),(142.024,20.65,0)):
        a=g.at(x,y,0,angle,name='WestExitWaiting')
        a.collide(0,0,.51,4.81,.828,1.02)
        a.box(0,.045,.333,4.704,.22,.158,TRIM)
        for j in (-1,0,1):
            a.box(1.96*j,0,.192,.117,.428,.379,STEEL)
            a.box(1.96*j,0,.045,.277,.68,.078,INK)
        for j in range(7):
            s=a.at((j-3)*.667)
            s.box(0,-.04,.423,.626,.587,.084,DARK_WOOD)
            s.box(0,.252,.693,.64,.105,.50,TRIM)
            for i in range(4):
                s.box(0,-.243+.14*i,.481,.615,.129,.047,OAK)
                s.box(0,.178+.011*i,.568+.103*i,.609,.063,.095,WOOD)
            if j%2==0:
                s.box(-.31,-.02,.548,.037,.053,.27,STEEL)
                s.box(-.31,-.024,.68,.055,.31,.052,TRIM)
    # High wall slats behind the south bench and the far end of the waiting bay.
    for x,y,a in ((140,5.172,pi),(142,21.326,0)):
        p=g.at(x,y,0,a,name='WestExitWaiting')
        p.box(0,0,1.935,5.936,.117,3.87,TRIM)
        p.collide(0,0,1.935,5.936,.177,3.87)
        for j in range(32):
            p.panel((j-15.5)*.182,-.063,1.95,.133,3.546,'947455' if j%3 else 'ad8965',.087)
        p.box(0,-.112,3.676,5.879,.155,.071,WARM,1.61)
        p.box(0,-.093,.158,5.936,.11,.305,INK)


def _office():
    # A real recessed room. No opaque illustration behind the service window.
    g=G('WestExitOffice',134.81,16.542)
    g.collide(0,2.332,1.94,7.67,4.786,3.88)
    g.box(0,2.398,3.988,7.69,4.894,.211,TRIM)
    g.box(0,4.718,1.968,7.667,.105,3.936,'9faba9',.09)
    for side in (-1,1):
        g.box(side*3.783,2.379,1.924,.098,4.78,3.84,'8c9491',.04)
        g.box(side*3.789,2.375,.147,.115,4.785,.283,TRIM)
    g.box(0,0,3.387,7.68,.242,1.032,'60798a',.08)
    g.box(0,-.109,2.852,7.684,.322,.135,ALLOY)
    g.box(0,-.233,2.759,7.34,.073,.042,ICE,1.9)
    for h in range(3):
        g.panel(.706,-.128,3.145+h*.082,5.24,.041,'384853')
    # Overhead room and desk lights.
    for x in (-2.19,0,2.19):
        g.box(x,2.15,3.772,.377,3.567,.173,STEEL)
        g.box(x,2.15,3.676,.302,3.322,.044,'ffeac8',2.25)
    g.light(0,1.49,3.21,'fff6dc',2.17,5.44)
    # Side access with privacy pane. Two sliding service openings.
    g.box(-2.88,.042,1.39,1.802,.162,2.78,'525e69')
    g.panel(-2.88,-.047,1.254,1.432,2.424,'a7b0b3',.052)
    g.box(-2.88,-.112,1.691,.923,.115,1.124,TRIM)
    g.sign(-2.88,-.176,1.687,.824,1.011,'W',3,.24)
    g.box(-2.35,-.123,1.068,.05,.147,.298,ALLOY)
    g.box(-2.35,-.213,1.068,.047,.036,.28,TRIM)
    g.box(.9,.16,.525,5.77,.449,1.047,'547083')
    g.box(.9,-.105,.127,5.77,.082,.252,'374b5c')
    g.box(.9,.092,1.069,5.821,.901,.102,'c4bdac',.063)
    g.collide(.9,-.219,.595,5.807,.305,1.19)
    for x in (-1.952,-.528,.9,2.328,3.75):
        g.box(x,.011,1.902,.061,.093,1.779,ALLOY)
    for j in range(4):
        x=-1.236+1.426*j
        g.panel(x,.026,2.012,1.374,1.531,'bad4ea',0,'glass')
        g.box(x,.035,1.226,1.388,.074,.046,TRIM)
        g.box(x,.007,2.631,1.368,.12,.257,TRIM)
        for k in range(5):
            g.panel(x,-.063,2.549+k*.038,1.269,.024,'8a9aa6')
        if j%2:
            g.box(x,.034,1.419,.253,.127,.589,STEEL)
            for k in range(6):
                g.panel(x,-.039,1.457+k*.032,.177,.016,INK)
            g.box(x,-.176,1.142,.316,.293,.048,'657d87')
    # Intercom, forms and two stacked paper trays beside the openings.
    for i,x in enumerate((-1.176,1.532)):
        a=g.at(x,-.146)
        a.box(0,0,1.142,.382,.276,.038,TRIM)
        a.pad(0,0,1.163,.327,.226,'e7dfca',.171)
        for k in range(5):
            a.pad(0,.071-.032*k,1.166,.238,.009,'808d97')
        a.rod((.178,-.073,1.171),(.178,.074,1.171),.012,'4f6057',sides=6)
    a=g.at(3.394,.125)
    a.box(0,.018,1.212,.343,.269,.206,ALLOY)
    for k in range(3):
        a.box(0,-.148,1.151+k*.059,.307,.073,.041,INK)
        a.panel(0,-.189,1.143+k*.059,.268,.019,'f3e5c5',.091)
    a.box(-.594,1.561,1.261,.345,.228,.499,TRIM)
    for j in range(5):
        a.panel(-.594,1.438,1.134+j*.066,.297,.023,'a5b4bb',.21)
    # A staffed-room atmosphere with binders, steel pigeonholes, task lights,
    # rolling stool, monitors, green status bars and a clock at 21:02.
    rng=Random(846)
    g.box(-1.525,4.159,1.545,4.105,.707,3.046,TRIM)
    for i in range(3):
        x=-2.886+i*1.358
        g.sign(x,3.798,1.894,1.322,1.917,'S',0 if i==0 else 4,.36)
        g.box(x,3.812,.519,1.32,.16,.801,'828e94')
        for k in (-1,1):g.panel(x+k*.115,3.718,.639,.143,.068,TRIM)
    g.box(2.18,4.393,1.858,2.721,.342,1.6,'565c65')
    g.panel(2.18,4.211,1.858,2.577,1.497,'b7b5a3',.088)
    for j in range(8):
        x=1.146+(j%4)*.614
        z=1.528+j//4*.661
        g.panel(x,4.2,z,.47,.53,rng.choice(('fff2d0','e1e4dc','b4cfda')),.053)
        for row in range(6):
            g.panel(x,4.197,z+.16-.056*row,rng.uniform(.205,.385),.017,'708592')
    g.box(.81,1.467,.906,5.24,.912,.148,WOOD)
    for x in (-1.158,1.603,2.86):
        g.box(x,1.625,.431,.428,.673,.855,'91989a')
        g.box(x,1.427,1.12,.086,.217,.32,TRIM)
        g.box(x,1.393,1.403,.845,.171,.515,INK)
        g.panel(x,1.304,1.409,.769,.435,'6b8d9a',.86)
        for j in range(3):
            g.panel(x,1.301,1.296+j*.097,.635,.037,'9ed5c3',.88)
    s=g.at(.244,2.394,0,.24)
    s.box(0,0,.56,.578,.586,.146,TEAL)
    s.box(0,.289,.908,.57,.114,.563,TEAL)
    s.rod((0,0,.106),(0,0,.502),.068,STEEL)
    for a in range(5):
        u=.372*cos(a*2*pi/5);v=.372*sin(a*2*pi/5)
        s.rod((0,0,.124),(u,v,.113),.038,TRIM,sides=5)
        s.box(u,v,.064,.104,.071,.104,INK)
    c=g.at(-2.884,-.157,3.381)
    c.rod((0,-.021,0),(0,.05,0),.397,INK,sides=24)
    for j in range(24):
        t=j*pi/12;T=t+pi/12
        c.face([(0,-.024,0),(.381*cos(t),-.024,.381*sin(t)),(.381*cos(T),-.024,.381*sin(T))],'fff6d3',.58)
        if j%2==0:
            c.rod((.308*cos(t),-.037,.308*sin(t)),(.36*cos(t),-.037,.36*sin(t)),.014,INK,sides=4)
    c.rod((0,-.063,0),(-.208,-.063,.007),.021,INK,sides=5)
    c.rod((0,-.071,0),(.061,-.071,.291),.013,INK,sides=5)


def _shop_shell(s):
    # Local x points south, y heads east from the west entrance.
    # The broad north aperture connects the cashier side aisle to the cafe.
    r=Random(2005)
    s.pad(.17,7.266,.003,12.04,14.532,'73716a',.076)
    w=12.04/15
    d=14.532/18
    for i in range(15):
        x=-5.85+(i+.5)*w
        for j in range(18):
            c=r.choice(('d0c8b2','cfbea2','c5bcae','d3c9b0','d0c2aa'))
            if i in (0,14) or j in (1,17):
                c='a88669'
            s.pad(x,(j+.5)*d,.008,w-.008,d-.008,c,.104)
    s.pad(0,.655,.013,3.96,1.266,TRIM)
    for k in range(10):
        s.pad(0,.127+.117*k,.016,3.813,.046,'68747b')
    s.box(6.098,7.252,1.835,.17,13.9,3.664,'baae94',.08,collide=True)
    s.box(.059,14.287,1.835,11.957,.143,3.664,'978269',.07,collide=True)
    for a,b in ((.284,4.715),(9.154,14.2)):
        y=(a+b)/2
        s.collide(-5.767,y,1.796,.205,b-a,3.59)
        for z,h in ((.398,.791),(2.987,1.145)):
            s.box(-5.766,y,z,.17,b-a,h,DARK_WOOD)
        for i in range(4):
            s.box(-5.762,a+(i+.5)*(b-a)/4,1.605,.135,.073,1.65,OAK)
        for k in (-1,1):
            s.at(-5.769+k*.012,y,0,k*pi/2).panel(0,0,1.604,b-a,1.616,'96bab9',0,'glass')
        s.box(-5.767,y,.801,.22,b-a,.067,OAK)
        s.box(-5.767,y,2.401,.218,b-a,.069,OAK)
    for y in (4.79,9.07):
        s.box(-5.76,y,1.811,.253,.141,3.619,DARK_WOOD,collide=True)
        s.box(-5.884,y,1.613,.042,.135,3.126,OAK)
    s.box(-5.76,6.93,3.088,.279,4.159,.953,WOOD)
    s.box(-5.762,6.93,2.587,.215,4.137,.051,WARM,1.82)
    # Open front, dark wood fascia, asymmetric illuminated endcaps.
    s.box(.149,.145,3.505,12.046,.843,1.652,DARK_WOOD)
    s.box(.149,.233,4.419,12.042,.612,.198,'564539')
    s.box(.149,-.293,3.518,11.833,.129,1.203,'854932')
    s.box(.149,-.369,3.515,5.319,.046,1.289,'5c3429')
    s.sign(.149,-.419,3.515,5.201,1.176,'R',3,1.11)
    s.box(.149,-.314,2.774,11.996,.149,.064,'ffe0a3',2.81)
    s.box(.149,-.314,4.249,11.996,.149,.056,OAK,.46)
    for side in (-1,1):
        a=side*2.084
        b=-5.799 if side<0 else 6.082
        L=abs(a-b)
        x=.5*(a+b)
        for i in range(14):
            s.box(side*(2.987+i*.201),-.391,3.513,.091,.098,.845,'ad7759')
        s.collide(x,.098,1.364,L,.359,2.722)
        s.box(x,.098,.262,L,.346,.515,'5b4b47')
        s.box(x,.036,.565,L,.262,.077,OAK)
        for k in (0,.5,1):
            s.box(a+k*(b-a),.042,1.343,.119,.29,2.676,TRIM)
            s.box(a+k*(b-a),-.123,1.497,.071,.044,2.251,OAK)
        s.panel(x,.064,1.633,L-.065,2.052,'b9dad9',0,'glass')
        s.at(x,.08,0,pi).panel(0,0,1.633,L-.065,2.052,'b9dad9',0,'glass')
        s.box(a,-.123,2.56,.106,.071,.179,WARM,1.39)
        s.box(a,.15,1.362,.078,.166,2.697,'afa79c')
    # A dropped ceiling with individual diffuser runs and return air panels.
    s.box(.142,7.202,3.702,12.041,14.451,.222,'b2b4ad',.104)
    for i in range(6):
        x=-4.686+1.927*i
        s.box(x,7.183,3.52,.254,13.077,.126,'746f69')
        for j in range(5):
            s.box(x,1.943+2.61*j,3.431,.227,2.494,.056,
                  'fff0cf' if i in (0,5) else 'fff7df',2.21)
        if i==5:continue
        for j in range(3):
            y=3.832+j*3.81
            s.box(x+.952,y,3.566,.555,1.037,.081,'8c908d')
            for k in range(6):
                s.box(x+.956,y+.126*k-.32,3.52,.403,.059,.019,'4e5556')
    for x,y in ((-2.85,2.6),(2.725,3.47),(-2.87,9.79),(3.05,9.55),(.11,6.98)):
        s.light(x,y,2.988,'fff1da',2.64,6.54)
    s.light(0,-1.18,3.032,'ffdaa9',1.74,5.244)


def _chillers(s):
    # Cut out only the generic beverages. Avoid vending controls, logos,
    # machine housings, top lines or other recognisable package silhouettes.
    g=s.at(0,13.724,name='ShopChilledDrinks')
    g.box(0,.146,1.267,10.667,.588,2.498,INK)
    g.collide(0,.030,1.32,10.749,.918,2.637)
    g.box(0,-.104,.169,10.722,.444,.299,TRIM)
    g.box(0,-.104,2.431,10.745,.489,.294,'687980')
    # Literal product heading cropped from our own drink panel.
    title_uv=(43/4096,1-(3584+371)/4096,149/4096,1-(3584+346)/4096)
    g.box(0,-.104,2.994,10.689,.423,.641,'856751')
    g.panel(0,-.326,2.969,2.027,.464,'ffffff',.82,'print',title_uv)
    for side in (-1,1):
        for j in range(3):
            g.panel(side*3.117,-.322,2.866+j*.09,3.871,.051,'d4ac82',.37)
    g.box(0,-.278,2.652,10.653,.123,.043,WARM,1.74)
    for i in range(7):
        a=g.at((i-3)*1.514)
        for j in range(2):
            # Two half-width banks of eight drinks in each of six rows.
            x=(-.37,.37)[j]
            for k in range(6):
                u=320*((i+k+j)%4)
                ty=3584+75+(k%3)*74
                uv=((u+33)/4096,1-(ty+26)/4096,(u+287)/4096,1-(ty-38)/4096)
                a.panel(x,-.159,.486+.324*k,.733,.314,'ffffff',.562,'print',uv)
            a.box(x,-.311,.223,.663,.068,.066,'98a4a5')
        a.panel(0,-.319,1.311,1.437,1.936,'b3cad9',0,'glass')
        for k in range(7):
            a.box(0,-.233,.32+.324*k,1.47,.164,.029,ALLOY)
        for x in (-.738,.738):
            a.box(x,-.247,1.305,.041,.211,1.994,TRIM)
            a.box(x,-.359,1.305,.019,.025,1.96,ICE,1.51)
        a.box(0,-.334,1.295,.064,.077,1.966,STEEL)
        a.box(-.063,-.383,1.211,.036,.064,.51,INK)
        for z in (1.009,1.417):
            a.box(-.059,-.342,z,.059,.106,.051,ALLOY)
        a.box(0,-.357,2.431,1.423,.046,.19,ICE,1.025)
        for d in range(4):
            a.panel(0,-.336,.102+d*.029,1.327,.013,'131e2a')


def _snack(g,x,z,kind,c,k):
    """Six stock silhouettes in dissimilar package sizes without label text."""
    if kind==0:
        # Wrapped rice triangle. Front, back, folded sides and a seaweed band.
        a,b,h=.075,.066,.147
        q=((x-a,-b,z),(x+a,-b,z),(x,-b,z+h),(x-a,b,z),(x+a,b,z),(x,b,z+h))
        for f in ((0,1,2),(5,4,3),(1,4,5,2),(3,0,2,5)):
            g.face([q[i] for i in f],'e2dbbd',.095)
        g.panel(x,-.068,z+.03,.079,.062,'23332b',.048)
        g.panel(x,-.071,z+.075,.049,.062,c,.074)
        g.panel(x,-.073,z+.077,.029,.031,'f3e8cf',.12)
    elif kind==1:
        # Small covered lunch trays with contrasting insert and paper sash.
        g.box(x,0,z+.034,.206,.213,.062,'333137')
        g.box(x,0,z+.072,.211,.214,.029,'d5c6a2')
        g.pad(x,0,z+.088,.162,.187,c,.11)
        g.pad(x+.036,0,z+.09,.057,.211,'f0d8a1',.08)
        g.panel(x+.036,-.109,z+.045,.057,.085,'f0d8a1',.08)
    elif kind==2:
        # Folded, gusseted snack wrappers taper above the centre.
        w=.089
        a,b,z0=x-w,x+w,z+.011
        p=[(a,-.064,z0),(b,-.064,z0),(b,-.016,z+.211),(a,-.016,z+.211),
           (a,.072,z0),(b,.072,z0),(b,.023,z+.211),(a,.023,z+.211)]
        for f in ((0,1,2,3),(1,5,6,2),(4,0,3,7),(5,4,7,6),(3,2,6,7)):
            g.face([p[i] for i in f],c,.09)
        g.panel(x,-.057,z+.093,.136,.04,'f1d8a3',.13)
        g.panel(x,-.022,z+.203,.176,.018,'d3c5ac',.052)
    elif kind==3:
        # Cartons with raised ridge.
        w=.066
        g.box(x,0,z+.083,.132,.133,.166,c,.083)
        g.face([(x-w,-.067,z+.166),(x+w,-.067,z+.166),
                (x+w,0,z+.212),(x-w,0,z+.212)],'ead9b5',.08)
        g.face([(x+w,.067,z+.166),(x-w,.067,z+.166),
                (x-w,0,z+.212),(x+w,0,z+.212)],'ddd5b4',.08)
        for sign in (-1,1):
            X=x+sign*w
            g.face([(X,-.067*sign,z+.166),(X,.067*sign,z+.166),(X,0,z+.212)],c)
        g.panel(x,-.069,z+.122,.107,.052,'fcdfa5',.067)
    else:
        h=.214-.036*(k%3) if kind==4 else .126
        g.box(x,0,z+h*.5,.176,.182,h,c,.102)
        g.panel(x,-.093,z+h*.703,.132,.039,'eddab0',.143)
        if k%2:g.panel(x,-.093,z+.039,.113,.017,'543f3a',.073)


def _groceries(s):
    products=G('ShopPackagedFoods',s.x,s.y,s.z,s.a)
    r=Random(3596)
    colors=('c48045','ce9c53','678166','ab5144','688c95','d3ba90','935255','8e735a','deb778')
    # Back-to-back low islands with full-width cross aisles at each end.
    for bank,x in enumerate((-1.942,1.942)):
        a=products.at(x,8.016)
        a.box(0,0,.124,.87,4.302,.226,TRIM)
        a.box(0,0,.874,.081,4.306,1.425,'756351')
        a.collide(0,0,.83,.987,4.356,1.66)
        a.box(0,0,1.59,.475,4.3,.068,WOOD)
        for side in (-1,1):
            u=a.at(side*.322,0,0,side*pi/2)
            for j in range(4):
                z=.254+j*.327
                u.box(0,.047,z,4.282,.411,.036,'b5a58e')
                u.box(0,-.158,z+.023,4.267,.026,.061,'765a4b')
                for k in range(10):
                    # Reuse a small generic price card from the book bins.
                    sx=4*512+17+int((k%9)*486/9)
                    sy=2560+7+int(496*((j+k)%5+1)/5)-1
                    uv=(sx/4096,1-(sy-1)/4096,(sx+34)/4096,1-(sy-13)/4096)
                    u.panel(-1.921+k*.427,-.177,z+.023,.141,.049,'ffffff',.56,'print',uv)
                q=((2,4,3,5),(1,2,0,3),(4,3,2,0),(5,1,4,0))[bank*2+(side>0)][j]
                n=(23,18,20,25,19,19)[q]
                for k in range(n):
                    if k==7+2*j or (k==14 and j==3):continue
                    x0=(k+.5)*4.198/n-2.099
                    col=colors[(bank+j+k//4+(side>0)*4)%len(colors)]
                    _snack(u,x0,z+.026,q,col,k)
            u.box(0,.121,1.532,4.253,.085,.065,'ffe6b7',1.26)
        for j in (-1,1):
            p=a.at(0,j*2.148,0,pi if j>0 else 0)
            p.box(0,0,.885,.937,.054,1.423,DARK_WOOD)
            p.panel(0,-.033,.897,.87,1.324,'ac815b',.113)
            for k in range(3):
                z=.391+.363*k
                p.box(0,-.049,z,.747,.059,.052,'ede1c1')
                for h in range(4):
                    p.panel(-.291+.194*h,-.042,z+.17,.162,.26,r.choice(colors),.21)
                    p.panel(-.291+.194*h,-.047,z+.208,.141,.062,'e9cd92',.28)
    # Printed book stock is confined to the magazine counter and end wall.
    b=s.at(5.664,7.918,0,-pi/2,name='ShopStationery')
    b.box(0,.058,1.232,10.137,.448,2.421,'514540')
    b.collide(0,.001,1.236,10.167,.666,2.46)
    for i in range(5):
        p=b.at((i-2)*2.014)
        p.sign(0,-.174,1.29,1.992,1.922,'S',4,.52)
        p.box(0,-.23,2.311,1.993,.176,.082,WARM,1.62)
        for k in range(5):
            z=.321+k*.384
            p.box(0,-.24,z,1.98,.177,.052,OAK)
            for j in range(3):
                p.panel((j-1)*.667,-.336,z,.143,.039,'ebdca9',.35)
    a=s.at(4.027,.694,0,pi,name='ShopStationery')
    a.box(0,.002,.516,3.469,.603,1.027,WOOD)
    a.collide(0,0,.784,3.511,.689,1.559)
    a.box(0,0,1.059,3.504,.632,.075,OAK)
    for j in range(3):
        z=.484+.31*j
        a.box(0,-.348,z,3.432,.127,.067,DARK_WOOD)
        for k in range(10):
            a.panel((k-4.5)*.335,-.326,z+.136,.299,.276,r.choice(colors),.18)
    for i in range(28):
        x=(i-13.5)*.114
        h=r.uniform(.213,.363)
        a.box(x,.067,1.1+h*.5,.093,.331,h,r.choice(colors),.125)
        a.panel(x,-.102,1.17,.069,.034,'eddfbd',.143)


def _lathe(g,x,y,rings,n=10):
    # Bottom-up profile; a zero radius closes the shade, pot, or paper cup.
    circles=[[(x+r*cos(j*2*pi/n),y+r*sin(j*2*pi/n),z) for j in range(n)]
             for z,r,c,e in rings]
    for j,(lo,hi) in enumerate(zip(circles,circles[1:])):
        z,r,col,e=rings[j]
        for i in range(n):
            if r==0:
                f=(lo[i],hi[i],hi[i-1])
            elif rings[j+1][1]==0:
                f=(lo[i-1],lo[i],hi[i])
            else:
                f=(lo[i-1],lo[i],hi[i],hi[i-1])
            g.face(f,col,e)


def _cup(a,x,y,z,paper):
    _lathe(a,x,y,[(z,.037,paper,.13),(z+.115,.049,'ede0ca',.08),
                  (z+.119,.054,'ede0ca',.09),(z+.127,.052,'46342f',.01),
                  (z+.127,0,None,0)],9)


def _checkout(s):
    # Display counter, foreground snack case, receipt printer and two terminals.
    g=s.at(-3.933,2.104,0,pi,name='ShopCheckout')
    g.box(0,0,.498,3.296,.861,.972,'7d5641')
    g.box(0,-.379,.166,3.298,.143,.298,DARK_WOOD)
    g.box(0,0,1.004,3.374,.929,.073,'d8c4a4')
    g.collide(0,0,.852,3.386,.942,1.704)
    for i in range(24):
        g.panel((i-11.5)*.134,-.438,.62,.082,.638,'bd8f67',.145)
    g.box(0,-.449,.947,3.269,.052,.028,WARM,1.54)
    for x in (-.188,.918):
        p=g.at(x)
        p.box(0,.097,1.102,.524,.448,.113,TRIM)
        p.box(0,.041,1.215,.102,.098,.208,STEEL)
        p.box(0,.074,1.376,.442,.117,.299,INK)
        p.panel(0,.011,1.379,.389,.248,'74939f',.741)
        p.panel(0,-.002,1.462,.373,.058,'f9cf76',.964)
        for j in range(3):
            p.panel(-.016,-.002,1.303+j*.045,.27,.019,'d8e5cc',.67)
        p.box(.398,.018,1.121,.214,.346,.148,'d0d3d0')
        p.pad(.398,.027,1.198,.147,.076,INK)
        p.box(.398,.08,1.239,.145,.013,.112,'e8e3d7')
        p.box(-.169,-.333,1.079,.293,.201,.068,INK)
        p.pad(-.179,-.328,1.116,.17,.101,'7ec6bb',.73)
    a=g.at(-1.039,.046)
    a.box(0,0,1.083,1.087,.557,.084,STEEL)
    a.box(0,0,1.79,1.086,.569,.083,'845849')
    a.box(0,-.239,1.736,.932,.059,.043,WARM,1.66)
    a.panel(0,-.273,1.434,1.045,.607,'efd7b5',0,'glass')
    for side in (-1,1):
        for edge in (-1,1):
            a.box(side*.516,edge*.258,1.431,.035,.033,.622,STEEL)
    for j in range(3):
        z=1.135+.195*j
        a.box(0,0,z,1.045,.533,.021,'bd9d71')
        for i in range(6):
            x=(i-2.5)*.159
            _lathe(a,x,-.048,[(z+.013,.066,'bc7136',.128),(z+.059,.072,'e8ab5e',.218),
                             (z+.083,.057,'f1bf78',.165),(z+.106,0,None,0)],7)
            a.panel(x,-.275,z+.043,.112,.046,'f3d493',.58)
    # Espresso brewer on the rear counter, with two nozzles and a drain grille.
    g=s.at(-5.231,11.471,0,pi/2,name='ShopCoffeeBrewer')
    g.box(0,0,.533,3.363,.751,1.043,'70503e')
    g.box(0,0,1.043,3.412,.813,.092,OAK)
    g.collide(0,0,.948,3.435,.834,1.892)
    for i in (-1,1):
        a=g.at(i*.746)
        a.box(0,.099,1.482,1.036,.388,.795,INK)
        a.box(0,-.064,1.729,1.072,.516,.285,'58646a')
        a.box(0,-.108,1.159,1.043,.429,.109,STEEL)
        a.panel(0,-.327,1.712,.874,.167,'312f34',.052)
        for j in range(4):
            a.panel((j-1.5)*.192,-.336,1.723,.149,.071,'f2c687',.874)
        for q in range(9):
            a.pad((q-4)*.091,-.218,1.216,.046,.129,INK)
        for x in (-.217,.217):
            a.box(x,-.195,1.542,.084,.074,.156,'99988b')
            a.box(x,-.19,1.477,.038,.039,.122,INK)
            if x*i>0:_cup(a,x,-.19,1.22,'d6b792')
    for i in range(4):
        _cup(g,1.445+(i%2)*.125,-.09+(i//2)*.148,1.09,'cbb79b')
    # Small bagging shelf across the entrance. Each fixture remains reachable.
    a=s.at(5.607,1.895,0,-pi/2,name='ShopBaskets')
    a.box(0,0,.46,1.54,.671,.892,'815338')
    a.box(0,0,.946,1.597,.708,.086,OAK)
    a.collide(0,0,.70,1.623,.771,1.40)
    for side in (-1,1):
        q=a.at(side*.373,-.036)
        q.box(0,0,1.164,.557,.372,.311,'4f7878')
        q.pad(0,0,1.324,.482,.308,'274849')
        for k in range(4):
            q.box(0,0,1.161+.038*k,.573,.391,.015,'85a09a')
        for k in range(9):
            q.panel((k-4)*.052,-.193,1.093,.028,.054,'253e45')


def _cafe():
    # Open north aisle returning to the main hall. Table and chair collisions
    # leave a full-width bypass and both entrances open at all times.
    c=G('ShopCafe',145.4,17.3)
    c.pad(7.236,2.072,.004,14.472,4.144,'724b35',.082)
    rng=Random(8812)
    for j in range(17):
        for i in range(6):
            c.pad((i+.5)*2.412,(j+.5)*.243,.008,2.404,.235,
                  rng.choice(('9b7558','a47c5c','a88160','956648','ae815f')),.123)
    c.box(7.238,2.087,3.714,14.465,4.173,.238,'654b3e',.104)
    for i in range(26):
        c.box(.21+i*.555,2.104,3.525,.079,4.109,.147,'97694b',.09)
    c.box(7.272,3.927,1.845,14.341,.18,3.652,DARK_WOOD)
    c.collide(7.279,3.939,1.845,14.349,.245,3.662)
    c.box(14.269,1.944,1.833,.212,3.712,3.664,'6e4a38',collide=True)
    c.box(7.201,3.771,2.993,14.213,.118,.108,'ffc58a',1.945)
    # Elongated lacquered double-sided cafe blade, printed with generic text.
    a=c.at(-.309,.04,0,-pi/2)
    a.box(0,0,1.839,.769,.353,3.624,'473033')
    a.collide(0,0,1.839,.784,.377,3.678)
    a.sign(0,-.183,1.878,.684,2.756,'V',4,.981)
    a.at(0,0,0,pi).sign(0,-.184,1.878,.684,2.756,'V',4,.752)
    a.box(0,0,3.422,.874,.433,.062,'ffcd85',1.65)
    # Walnut banquette and six intimately lit tables.
    a=c.at(7.154,3.398)
    a.collide(0,0,.693,13.699,.791,1.369)
    a.box(0,0,.234,13.676,.726,.457,'49352d')
    a.box(0,.277,.885,13.714,.19,.943,UMBER)
    a.box(0,.136,1.362,13.718,.291,.066,WOOD)
    for j in range(24):
        x=(j-11.5)*.562
        a.box(x,-.073,.482,.555,.549,.119,'ae6852',.09)
        a.box(x,.132,.938,.551,.166,.757,TERRA,.075)
    for j in range(6):
        t=c.at(1.521+j*2.208,2.63)
        t.collide(0,-.038,.507,1.231,.801,1.016)
        t.box(0,0,.733,1.225,.696,.069,'b58760',.133)
        t.box(0,0,.695,1.184,.648,.055,DARK_WOOD)
        t.rod((0,0,.067),(0,0,.693),.069,TRIM,sides=8)
        t.box(0,0,.044,.535,.503,.066,TRIM)
        # Side stool, not in the longitudinal path between the two exits.
        s=t.at((-.861,.861)[j%2],-.115)
        s.box(0,0,.465,.399,.447,.079,'895447')
        s.collide(0,0,.256,.42,.472,.512)
        for k in (-1,1):
            s.box(k*.151,0,.229,.052,.36,.433,WOOD)
        t.box(.467,.224,.837,.182,.124,.133,UMBER)
        t.box(.478,.227,.924,.138,.021,.064,'f1ddbf')
        if j not in (1,4):
            t.box(-.19,.033,.789,.434,.289,.035,'583c31')
            _cup(t,-.276,.047,.812,'d5b693')
            t.pad(-.081,.033,.811,.15,.193,'f2e3ce',.137)
        # Light shade profile with bronze neck, rolled hem and warm diffuser.
        t.rod((0,0,2.588),(0,0,3.582),.018,'382f2e',sides=5)
        _lathe(t,0,0,[(2.166,0,'ffe0ac',2.85),(2.166,.272,DARK_WOOD,.13),
                      (2.213,.281,UMBER,.126),(2.475,.129,'ab7954',.16),
                      (2.518,.087,TRIM,.068),(2.631,.057,TRIM,.063),
                      (2.631,0,None,0)],12)
        t.box(0,1.173,2.102,1.677,.076,1.167,'563927')
        t.panel(0,1.129,2.102,1.581,1.074,'d9bb88',.188)
        t.panel(0,1.117,2.102,1.457,.943,'5a423f',.115)
        # A simple printed-free landscape of overlapping ridgelines framed in oak.
        for row in range(3):
            vals=[min(.45,.261-.212*row+rng.uniform(-.18,.14)) for _ in range(11)]
            for k in range(10):
                x=-.709+.1418*k
                z=1.647
                t.face([(x,1.11-.01*row,z),(x+.1418,1.11-.01*row,z),
                        (x+.1418,1.11-.01*row,2.105+vals[k+1]),(x,1.11-.01*row,2.105+vals[k])],
                       ('e3ac78','aa6950','6f4640')[row],.177)
        if j%2==0:
            t.light(.292,0,1.921,'ffcc8d',1.321,3.936)
    # Recessed oak crockery dresser. Glazed ceramic and two rows of
    # wrapped beans catch light behind the far end of the long counter.
    h=c.at(13.914,1.785,0,-pi/2)
    h.collide(0,0,1.61,2.052,.438,3.224)
    h.box(0,.128,1.558,2.046,.129,3.086,'463026')
    h.box(0,-.015,.533,2.041,.39,1.051,'935e40',.092)
    for side in (-1,1):
        h.box(side*.986,-.022,1.588,.068,.387,3.114,'936e4b')
        h.panel(side*.47,-.216,.574,.856,.701,DARK_WOOD,.117)
        h.box(side*.104,-.225,.782,.032,.053,.118,OAK,.13)
    for level in range(5):
        z=1.034+.477*level
        h.box(0,-.005,z,1.946,.412,.077,'b7895e')
        if level:
            h.box(0,-.104,z-.054,1.707,.07,.034,'ffd491',1.912)
        if level==4:continue
        if level%2:
            for i in range(7):
                x=(i-3)*.232
                _snack(h.at(0,-.087),x,z+.037,2,('c8a073','986345','835c40')[i%3],i)
        else:
            for i in range(9):
                x=(i-4)*.199
                r=.057+(i%3)*.007
                col=('efe0c9','e5c094','a8bfc1')[i%3]
                _lathe(h,x,-.096,[(z+.04,.05,col,.166),(z+.183,r,col,.228),
                                 (z+.192,r-.014,'916e54',.116),(z+.192,0,None,0)],7)
    # Small recessed service shelf along the north side of the shop windows.
    for x in (2.403,11.486):
        t=c.at(x,.347,0,pi)
        t.box(0,0,.536,3.446,.431,1.058,DARK_WOOD)
        t.box(0,0,1.083,3.559,.529,.072,OAK)
        t.collide(0,0,.59,3.578,.571,1.18)
        for j in range(7):
            t.panel((j-3)*.477,-.221,.529,.423,.85,'875739',.072)
        for j in range(3):
            _cup(t,.852+j*.116,.084,1.12,'c09c6c')


def _planters():
    # Small winter greenery on the outer edges of the waiting bays.
    a=G('WestExitPlants')
    rng=Random(117)
    for x,y in ((144.21,6.212),(139.131,20.625)):
        g=a.at(x,y)
        g.collide(0,0,.637,.734,.734,1.274)
        _lathe(g,0,0,[(.009,.209,'383e43',.03),(.122,.223,'bca98c',.124),
                      (.574,.287,'ddc7a4',.133),(.647,.306,'79634f',.052),
                      (.647,.282,'4a372c',.038),(.586,0,None,0)],12)
        for k in range(23):
            t=2*pi*(k*.38197)
            dz=.849-.017*k+rng.uniform(-.115,.112)
            w=rng.uniform(.057,.087)
            l=.123+.014*k
            s=g.at(a=t)
            col=rng.choice(('3b644c','50755a','698260','658368','426555'))
            root=(.025,0,.603)
            base=(l*.403,0,.624+.684*dz)
            tip=(l,0,.599+dz-.007*k)
            ridge=(l*.72,0,.669+.903*dz)
            s.rod(root,base,.008,'45634b',sides=4)
            for side in (-1,1):
                mid=(l*.669,w*side,.635+.902*dz)
                for f in ((base,ridge,mid),(ridge,tip,mid)):
                    s.face(f,col,.184)
                    s.face(f[::-1],col,.11)


def fit():
    """Populate the floor after district.station builds the envelope."""
    _floor()
    _hall()
    _office()
    _planters()
    market=G('ShopMarket',145.4,11.45,0,-pi/2)
    _shop_shell(market)
    _chillers(market)
    _groceries(market)
    _checkout(market)
    _cafe()
    D['shops'].append(market.pt(0,2.2,0)[:2])
