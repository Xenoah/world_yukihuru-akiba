"""Small independent traders beside way 46982301. All merchandise is fictional.

Local metres. X across the stall, Y toward the facade, Z up. Neither an
existing business nor its real stock is identified. Names and signs come only
from the reviewed generic workshop atlas. Price tickets use geometric strokes.
"""
from math import sin, cos, atan2, pi, tau
import json
from mesh import ROOT, G, D
import workshop
import retail

# Side +1 east / -1 west, northing, perpendicular distance to lane axis,
# assortment, width, headline tile, end board, ticket. Gaps at crossings,
# the side alley, and breaks between buildings are intentionally left clear.
_SITES=(
    ( 1,174.5,3.48,'radio',1.49,2,2,980),
    (-1,177.7,3.34,'cables',1.92,14,14,80),
    ( 1,182.4,3.48,'bench',2.12,3,0,680),
    (-1,184.4,3.42,'drawers',1.41,0,12,50),
    ( 1,188.3,3.39,'tea',1.28,None,None,100),
    (-1,192.6,3.42,'audio',1.70,1,1,950),
    ( 1,194.2,3.49,'boards',1.81,6,6,300),
    (-1,205.7,3.50,'bench',1.93,9,3,500),
    ( 1,229.5,2.92,'drawers',1.27,12,0,120),
    (-1,231.9,3.50,'cables',1.78,14,12,200),
    ( 1,248.8,2.91,'drawers',1.38,0,14,80),
    (-1,249.0,3.50,'tea',1.25,None,None,100),
    ( 1,260.7,3.44,'radio',1.58,2,9,680),
    (-1,265.7,3.32,'boards',1.74,12,6,200),
    ( 1,276.7,3.48,'audio',1.63,1,2,980),
)
_INK='18212d'
_IRON='425163'
_METAL='a8b2b5'
_ICE='e5ecf1'
_AMBER='ffc177'
_CREAM='ffedbc'
_COPPER='b8643e'
_WIRE=['ea8043','8bd6cc','f3c252','627a9b','c94d52','316672']

def _ticket(g,x,y,z,price):
    # Clipped enamel price ticket. Purely numeric original seven-segment face
    # and square yen counter, readable from a metre in front of the display.
    chars=str(price)
    width=.095*len(chars)+.149
    ink='b22d20'
    g.box(x,y,z,width,.018,.171,'5e3541')
    g.panel(x,y-.010,z,width-.014,.153,'ffdb71',.69)
    for j,digit in enumerate(chars):
        u=x-width*.5+.061+j*.095
        pieces=('012345','12','01346','01236','1256',
                '02356','023456','012','0123456','012356')[int(digit)]
        for k in map(int,pieces):
            dx,dz,b,h=((0,.055,.061,.014),(.031,.0275,.014,.051),
                (.031,-.0275,.014,.051),(0,-.055,.061,.014),
                (-.031,-.0275,.014,.051),(-.031,.0275,.014,.051),
                (0,0,.061,.014))[k]
            g.panel(u+dx,y-.012,z+dz,b,h,ink,.12)
    u=x+width*.5-.069
    for dx,dz,b,h in ((-.037,-.009,.009,.084),(.037,-.009,.009,.084),
                      (0,.029,.077,.009),(0,-.008,.072,.009),
                      (0,.011,.009,.037),(.03,-.048,.016,.008)):
        g.panel(u+dx,y-.012,z+dz,b,h,_INK)
    g.box(x,y-.012,z+.087,.063,.034,.024,_IRON)
    g.box(x,y+.003,z+.072,.021,.046,.052,_IRON)

def _wheel(g,x,y):
    # Closed, two-tone polyurethane roller, with side plate and axle hub.
    g.rod((x,y-.028,.086),(x,y+.028,.086),.086,_INK,sides=8)
    for s in [-1,1]:
        f=g.at(x,y,.086,0 if s<0 else pi)
        workshop._circle(f,0,-.029,0,.086,'293342')
        workshop._circle(f,0,-.031,0,.047,_METAL)
    g.box(x,y,.151,.081,.049,.072,_IRON)

def _counter(g,w,c,tile,tea=False):
    for s in (-1,1):
        for t in (-1,1):_wheel(g,s*(w/2-.143),t*.265)
    g.box(0,0,.205,w-.037,.693,.07,_IRON)
    g.box(0,0,.513,w-.091,.625,.55,c)
    g.box(0,0,.794,w,.73,.083,_METAL)
    g.box(0,0,.841,w-.021,.673,.028,'263344')
    for s in (-1,1):
        x=s*(w/2-.078)
        g.box(x,-.328,.509,.04,.044,.53,_IRON)
        h=g.at(s*(w/2-.039),.006,.515,s*pi/2)
        if tea:
            h.panel(0,0,0,.507,.477,'804434')
            for k in range(6):h.panel((k-2.5)*.081,-.002,.005,.045,.439,'a86a4e')
            x=s*(w-.254)/4
            g.panel(x,-.318,.515,(w-.279)/2,.465,'683b34')
            for k in range(5):g.panel(x+(k-2)*.088,-.321,.514,.073,.422,'a2603c')
            g.panel(x,-.325,.641,.181,.037,_INK)
        else:
            h.sign(0,0,0,.443,.455,'S',(tile+2)%8,.47)
            g.sign(s*(w-.254)/4,-.318,.515,(w-.279)/2,.465,'S',(tile+(s+1)//2)%8,.6)
    g.box(0,-.346,.247,w-.17,.023,.034,_CREAM,.59)
    g.panel(0,-.367,.785,w-.025,.042,c)

def _awning(g,w,s,c,head,end,*,plain=False):
    # Steel uprights pass through the deck. End blade faces approaching
    # northbound pedestrians. Printed faces sit flush on separate metal boxes.
    for side in (-1,1):
        u=side*(w/2-.071)
        g.box(u,.284,1.493,.047,.052,1.347,_IRON)
        g.box(u,-.006,2.143,.047,.657,.048,_METAL)
        g.rod((u,.273,1.898),(u,.031,2.129),.016,_IRON,sides=4)
    g.box(0,.276,2.011,w-.101,.065,.07,c)
    g.box(0,-.011,2.18,w,.787,.072,c)
    # Snow on top and a narrow icy lip. No transparent sheet in the street.
    g.box(0,-.009,2.232,w-.011,.78,.048,'ccdeed',0,'snowbank')
    g.box(0,-.382,2.103,w-.01,.047,.105,c)
    for j in range(3):
        g.box((j-1)*w*.328,-.393,2.196,w*.318,.048,.05+(j%2)*.032,'c7d8e8',0,'snowbank')
    # Small projecting light box with brass corners and a warm lower diffuser.
    for t in [-1,1]:
        g.box(t*(w*.5-.046),-.414,1.993,.047,.014,.301,'b9a581')
    g.box(0,-.377,1.833,w-.084,.053,.018,_CREAM,.93)
    g.box(0,-.277,2.131,w-.121,.098,.037,'ffdcaa',1.62)
    g.box(0,-.376,1.993,w-.027,.065,.308,_INK)
    if plain:
        # Steam strokes in relief above the two heated drink dispensers.
        g.panel(0,-.412,1.993,w-.081,.27,c,.61)
        for x in (-.29,0,.29):
            for k in range(3):
                u=x+.049*(k-1)
                workshop._lead(g,[(u,-.42,1.892),(u+.018,-.42,1.955),
                    (u-.018,-.42,2.026),(u,-.42,2.091)],_CREAM,.009)
    else:
        g.sign(0,-.412,1.993,w-.08,.274,'H',head,.92)
        # Deep side bracket connects the vertical lightbox to the upright.
        f=g.at(s*(w*.5-.069),.121,1.487,s*pi/2)
        f.box(0,0,0,.31,.075,1.188,_INK)
        f.sign(0,-.041,0,.269,1.143,'V',end,.96)
        f.box(-s*.147,0,0,.02,.077,1.163,c,.53)
    g.light(0,-.69,1.73,'ffce8f' if plain else 'ffdfbc',1.18,3.94)

def _bins(g,x,y,z,w,t):
    # Divided metal trays full of small discrete components.
    g.box(x,y,z+.053,w,.35,.106,'556377')
    g.pad(x,y,z+.107,w-.029,.321,_INK)
    for j in range(4):
        dx=x+w*((j+.5)/4-.5)
        g.box(dx,y,z+.133,w*.218,.261,.05,_WIRE[(j+t)%6])
        for k in range(3):
            g.pad(dx,y+.071*(k-1),z+.159,w*.176,.045,'e6dabe' if k else _IRON)
        g.panel(dx,y-.177,z+.055,w*.206,.039,'f3dcaa',.35)

def _cables(g,w,k):
    # Rod and hook suspension, continuous jacket rings, bright end sleeves.
    g.box(0,.247,1.716,w-.086,.028,.046,_METAL)
    for j in range(4):
        x=(j-1.5)*.349;z=1.476-(j%2)*.056
        tone=_WIRE[(j+k)%6]
        g.box(x,.208,1.683,.034,.118,.064,_IRON)
        g.box(x,.167,(z+.132+1.708)*.5,.035,.03,1.708-z-.132,_METAL)
        # Low-poly jacket section. The front and outer arcs carry highlights.
        for n in range(12):
            a,b=tau*n/12,tau*(n+1)/12
            def p(t,r,y):return (x+r*cos(t),y,z+1.19*r*sin(t))
            g.face([p(a,.108,.151),p(a,.142,.151),p(b,.142,.151),p(b,.108,.151)],tone,.09)
            g.face([p(a,.142,.151),p(a,.142,.187),p(b,.142,.187),p(b,.142,.151)],tone)
            g.face([p(a,.108,.187),p(a,.108,.151),p(b,.108,.151),p(b,.108,.187)],_IRON)
        g.box(x,.145,z-.149,.065,.056,.041,_CREAM)
        g.rod((x+.085,.148,z-.114),(x+.108,.138,z-.229),.014,tone,sides=4)
        g.box(x+.108,.138,z-.238,.038,.037,.05,_IRON)
    for s in (-1,1):_bins(g,s*w*.216,-.085,.856,w*.408,k+s)

def _drawers(g,w,s,c,head,end):
    # Slim, braked pavement rack. Useful where the road bends close to a wall.
    for side in (-1,1):
        g.box(side*(w*.5-.081),0,.065,.124,.562,.130,_IRON)
    g.box(0,.08,.932,w-.066,.406,1.596,'263346')
    for side in (-1,1):
        g.box(side*(w*.5-.029),0,.933,.052,.551,1.656,c)
        f=g.at(side*w*.5,0,.989,side*pi/2)
        f.sign(0,-.002,0,.351,1.327,'V',end,.8)
    g.sign(0,-.126,.932,w-.106,1.484,'S',2 if head==0 else 4,.72)
    for j in range(4):
        z=.206+.375*j
        g.box(0,-.198,z,w-.062,.192,.035,_METAL)
        g.panel(0,-.297,z-.011,w-.079,.046,_CREAM,.37)
        for k in range(4):
            x=(k-1.5)*(w-.125)/4
            g.box(x,-.206,z+.076,(w-.16)/4-.006,.133,.116,_WIRE[(k+j)%6] if j%2 else c)
            g.panel(x,-.275,z+.101,.132,.029,_CREAM,.31)
            g.panel(x,-.275,z+.056,.054,.013,_INK)
    g.box(0,0,1.859,w,.582,.298,_IRON)
    g.sign(0,-.296,1.859,w-.042,.258,'H',head,1.12)
    g.box(0,-.215,1.686,w-.051,.077,.044,_CREAM,1.52)
    g.box(0,0,2.019,w-.008,.564,.035,_ICE,0,'snowbank')

def _tea(g,w):
    # Original insulated urns. Each faucet and cup rests on the supply shelf.
    g.box(0,.227,1.369,w-.212,.053,1.029,'793324')
    for j in [-1,1]:
        x=j*.238
        g.box(x,-.048,.881,.398,.459,.05,'684a3b')
        g.box(x,.126,1.177,.295,.126,.541,_IRON)
        g.box(x,-.021,1.386,.385,.376,.518,_METAL)
        g.panel(x,-.211,1.389,.352,.444,'ffc373' if j<0 else 'f88952',1.26)
        g.box(x,-.027,1.65,.404,.388,.05,_INK)
        g.box(x,-.027,1.694,.094,.094,.056,_IRON)
        g.box(x,-.21,1.173,.082,.105,.093,_INK)
        g.box(x,-.236,1.113,.036,.042,.049,_METAL)
        for k in range(2):
            u=x-.106*k
            g.rod((u,-.207,.905),(u,-.207,1.012),.044,_CREAM,sides=8)
            g.rod((u,-.207,.93),(u,-.207,.967),.047,'b35234',sides=8)
            rim=[(u+.044*cos(n*pi/4),-.207+.044*sin(n*pi/4),1.012) for n in range(8)]
            for m in range(1,7):g.face([rim[0],rim[m],rim[m+1]],'5f3b28')
        # Gauge strokes and warm pilot windows, no emblems or product names.
        for k in range(6):g.panel(x-.102,-.215,1.28+.045*k,.058 if k%2==0 else .031,.01,_INK)
        g.panel(x+.069,-.215,1.388,.043,.284,'723a32')
        g.panel(x+.069,-.217,1.357,.028,.203,_CREAM,.95)

def _demonstration(g,w,kind,k):
    # Working-height goods. An illustrated service panel sits on the rear rail.
    poster={'radio':7,'bench':6,'audio':0,'boards':4}[kind]
    g.box(0,.246,1.359,w-.133,.034,.871,'293641')
    g.box(0,.249,1.758,w-.073,.06,.054,_IRON)
    # Small 73cm counter cards at eye level echo the taller wall campaign.
    if k in (0,5,12,14):
        g.sign(.215,.225,1.384,.737,.729,'A',3 if kind=='audio' else 4,.74)
    else:g.sign(.215,.225,1.384,.737,.729,'P',poster,.71)
    g.sign(-.467,.225,1.42,.502,.584,'S',(poster+k)%8,.45)
    if kind=='radio':
        for side in [-1,1]:retail._radio(g.at(side*.311,-.052,.855),k+side)
    elif kind=='bench':
        workshop._scope(g.at(-.365,.014,.856),'7af2db',k,True)
        workshop._board(g.at(.336,-.171,.856),True)
        _bins(g,.396,.082,.856,.621,k)
    elif kind=='audio':
        workshop._audio(g.at(-.351,-.053,.855),'aff8ee')
        retail._turntable(g.at(.351,-.052,.855),k)
    else:
        _bins(g,-.357,-.067,.856,.624,k)
        for j in range(2):workshop._board(g.at(.313,-.172+.262*j,.856),j==0)
        # Inspection lamp bolted to the rear frame.
        workshop._lead(g,[(.562,.206,1.129),(.597,.143,1.479),(.293,-.03,1.422)],_METAL,.017)
        g.box(.273,-.033,1.393,.181,.106,.058,_INK)
        g.box(.273,-.033,1.359,.16,.084,.017,_CREAM,1.33)

def build():
    """Emit only the curbside displays. All stock is static, no extra triggers."""
    road=json.loads((ROOT/'geo/osm/extension.json').read_text())['junk']
    for k,(side,y,offset,kind,w,head,end,price) in enumerate(_SITES):
        (u,v),(U,V)=next((a,b) for a,b in zip(road,road[1:]) if a[1]<=y<b[1])
        yaw=-atan2(U-u,V-v)
        x=u+(U-u)*(y-v)/(V-v)+side*offset/cos(yaw)
        f=G('Salvage_%02d'%(int(y)//32),x,y,-.003,yaw-side*pi/2)
        tone=('b8613d','237c86','38649e','893e43','b24126','835f43','337662')[k%7]
        if kind=='drawers':
            _drawers(f,w,side,tone,head,end)
            _ticket(f,side*w*.187,-.303,1.33,price)
            f.collide(0,-.021,1.02,w+.01,.636,2.04)
        else:
            _counter(f,w,tone,(0,2,3,6,4,1,7)[k%7],kind=='tea')
            _awning(f,w,side,tone,head,end,plain=kind=='tea')
            if kind=='cables':_cables(f,w,k)
            elif kind=='tea':_tea(f,w)
            else:_demonstration(f,w,kind,k)
            _ticket(f,0 if kind=='tea' else side*w*.211,-.373,.791,price)
            f.collide(0,-.021,1.129,w+.013,.833,2.258)
