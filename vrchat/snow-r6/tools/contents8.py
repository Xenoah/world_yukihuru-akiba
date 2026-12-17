"""Street-facing shop-window interiors. Metres, East/North/Up conventions of mesh.G.

Each scene is a small, closed display behind the facade's glass. Cases have
side returns, visible caps and rebate highlights. Hidden backs deliberately
omitted. No added lights, transparent materials, objects or collision shapes.
"""
from math import cos, sin, pi
from signage8 import uv

INK='171b32'
PAPER='fff6e3'
STEEL='abbad1'
GOLD='ffca62'
ICE='8af9f6'
CORAL='ff5562'
PALETTE={
    'game':('21144d','513196','f63659','47f3ff'),
    'hobby':('16294c','393f95','27c9c8','ffcf55'),
    'electronics':('102542','185389','27ceff','b9f9ff'),
    'food':('381c28','854137','db392b','ffd284'),
    'maid':('452049','994477','ff87ac','fff1be'),
    'discount':('351c38','b82036','ffcd36','fff4cd'),
    'other':('182b35','117779','ff855d','fff0c3')
}


class _Case:
    # Positive y enters the store. Stage depths t=0..1 run from the near
    # reveal to the rear wall. Thin windows compress the depth, not the width
    # or the lettering. Large rooms keep round objects round.
    def __init__(self,g,w,depth,use,index):
        self.g=g
        self.w=w-.074
        self.span=depth-.15
        self.use=use
        self.i=index
        self.bg,self.mid,self.key,self.rim=PALETTE[use]
        self.side=1 if index%2==0 else -1
        self.scale=min(1.,self.span/1.86)

    def y(self,t):
        return .099+t*self.span

    def panel(self,x,t,z,w,h,c,e=.47):
        self.g.panel(x,self.y(t),z,w,h,c,e)

    def block(self,x,t,z,w,d,h,c,e=.36,cap='t'):
        """Open rear; t marks front face. t, d are fractions of usable depth."""
        a,b=x-w*.5,x+w*.5
        u,v=self.y(t),self.y(t+d)
        l,r=z-h*.5,z+h*.5
        self.g.panel(x,u,z,w,h,c,e)
        self.g.face([(a,v,l),(a,u,l),(a,u,r),(a,v,r)],c,e*.65)
        self.g.face([(b,u,l),(b,v,l),(b,v,r),(b,u,r)],c,e*.78)
        if 't' in cap:self.g.pad(x,(u+v)*.5,r,w,v-u,c,e*1.12)
        if 'b' in cap:self.g.face([(a,u,l),(a,v,l),(b,v,l),(b,u,l)],c,e*.51)

    def tile(self,x,t,z,w,h,kind,n,e=.91):
        self.g.panel(x,self.y(t),z,w,h,'ffffff',e,'front',uv(self.use,kind,n))

    def slope(self,x,t,z,w,dt,dz,col,e=.65,tile=None):
        # Inclined glass reading surface, e.g. a monitor or a tray of cards.
        l,r=x-w/2,x+w/2
        p,q=self.y(t),self.y(t+dt)
        pts=[(l,p,z),(r,p,z),(r,q,z+dz),(l,q,z+dz)]
        if tile:self.g.face(pts,col,e,'front',uv(self.use,*tile))
        else:self.g.face(pts,col,e)

    def stripe(self,x,z,x2,z2,t,width,c,e=.7):
        # Slanted ribbon of constant width in the XZ plane.
        dx,dz=x2-x,z2-z
        f=width*.5/(dx*dx+dz*dz)**.5
        u,v,y=-dz*f,dx*f,self.y(t)
        self.g.face([(x-u,y,z-v),(x2-u,y,z2-v),(x2+u,y,z2+v),(x+u,y,z+v)],c,e)

    def disc(self,x,t,z,rx,rz,col,e=.77,n=8,depth=0):
        p=[(x+rx*cos(2*pi*k/n),self.y(t+depth),z+rz*sin(2*pi*k/n)) for k in range(n)]
        if depth:
            for k in range(n):
                self.g.face([(x,self.y(t),z),p[k-1],p[k]],col,e*(.89+.145*sin(2*pi*k/n)))
        else:
            for k in range(1,n-1):self.g.face([p[0],p[k],p[k+1]],col,e)

    def spindle(self,x,t,base,profile,n=7,top=None):
        # Each entry gives radius, relative elevation, finish on the section
        # from the last ring. Flat end faces are useful on stools and cups.
        ring=None
        for r,dz,c,e in profile:
            p=[(x+r*cos(2*pi*k/n),self.y(t)+r*self.scale*sin(2*pi*k/n),base+dz)
               for k in range(n)]
            if ring:
                for k in range(n):
                    self.g.face([ring[k-1],ring[k],p[k],p[k-1]],c,e*(1 if k<=n//2 else .88))
            ring=p
        if top:
            c,e=top
            for k in range(1,n-1):self.g.face([p[0],p[k],p[k+1]],c,e)

    def band(self,x,t,z,w,h=0.044,col=PAPER,e=1.45):
        self.panel(x,t,z,w,h,col,e)

    def rack(self,x,w,lo,hi,rows,variant=0):
        # Print strips depict many small packages. Projecting shelf noses and
        # rails are real silhouettes, especially when seen down the street.
        step=(hi-lo)/rows
        self.panel(x,.978,(hi+lo)/2,w,hi-lo,self.bg,.24)
        self.block(x,.744,lo,w,.225,.065,self.mid)
        for dx in (-1,1):
            self.block(x+dx*(w/2-.026),.733,(lo+hi)/2,.05,.245,hi-lo,STEEL,.37,'tb')
        n=max(1,round((w-.1)/(4.23*step)))
        pitch=(w-.11)/n
        for j in range(rows):
            a=lo+step*j
            for k in range(n):
                xx=x+(k-(n-1)*.5)*pitch
                self.tile(xx,.81,a+step*.505,pitch-.009,step-.039,'display',(j+k+variant)%2,.83)
            self.g.pad(x,self.y(.855),a+.012,w-.102,.201*self.span,self.mid,.42)
            self.band(x,.741,a+.022,w-.078,.046,self.key,1.)
            self.band(x,.737,a+.034,w-.095,.009,self.rim,1.47)
            for k in range(min(3,n+1)):
                xx=x+((k+.37+((j+self.i)%3)*.12)/min(3,n+1)-.5)*(w-.18)
                self.panel(xx,.729,a+.009,min(.103,pitch*.28),.043,PAPER,.87)
        self.block(x,.744,hi,w,.224,.071,self.mid,.34,'b')
        self.band(x,.74,hi-.024,w-.04,.021,self.rim,1.6)

    def stage(self):
        # Display riser and overhead spill. Both stop short of the surround.
        self.block(0,.005,.123,self.w,.989,.09,self.bg,.27)
        self.band(0,.002,.141,self.w-.072,.012,self.key,.96)
        self.panel(0,.997,1.351,self.w,2.364,self.bg,.29)
        self.block(0,.396,2.492,self.w*.95,.507,.088,self.mid,.29,'b')
        self.band(0,.393,2.482,self.w*.943,.031,self.rim,1.48)


def _plush(s,x,t,z,size,col):
    # Stuffed bear heads, stitched eyes, protruding ears. No face photographs.
    r=size
    for side in (-1,1):
        s.disc(x+side*r*.72,t+.007,z+r*.62,r*.38,r*.41,col,.92,7,.028)
    s.disc(x,t,z,r,r*.86,col,.84,10,.048)
    s.disc(x,t-.006,z-r*.25,r*.47,r*.33,'ffe7be',1.,7)
    for side in (-1,1):
        s.disc(x+side*r*.4,t-.012,z+r*.11,r*.106,r*.155,INK,.1,5)
    s.disc(x,t-.014,z-r*.17,r*.14,r*.103,'7a3249',.31,5)


def _prize(s,x,w,j):
    # A deep crane enclosure with a lit head rail, return flap and a dangling
    # two-prong hook. Silhouettes are layered in front of a printed prize bin.
    shell=s.key if j%2==0 else '7255ed'
    trim=PAPER if j%2 else ICE
    s.block(x,.144,.487,w,.53,.638,shell,.56,'')
    s.panel(x,.134,.473,w*.67,.327,'2a153e',.3)
    s.band(x,.129,.594,w*.6,.035,trim,1.35)
    s.block(x,.114,.798,w+.012,.533,.105,'eeddec',.77,'tb')
    s.block(x,.221,2.147,w,.454,.258,shell,.57,'b')
    s.tile(x,.215,2.143,w*.94,.209,'sign',1,1.06)
    s.tile(x,.653,1.43,w-.074,1.18,'hero',2,.69)
    for a in (-1,1):
        dx=a*(w*.5-.023)
        s.block(x+dx,.229,1.428,.05,.399,1.177,'f9effa',.71)
        s.band(x+dx,.224,1.433,.023,1.14,trim,1.83)
    s.band(x,.222,1.98,w-.023,.035,trim,1.81)
    p=x+.19*w*s.side
    s.band(p,.4,1.886,.029,.288,INK,.45)
    s.band(p,.394,1.886,.009,.267,STEEL,1.26)
    s.block(p,.362,1.746,.145,.077,.096,'ded8ff',.61,'b')
    for a in (-1,1):
        # Two bent steel jaws, warm undersides facing the prizes.
        s.stripe(p+a*.039,1.69,p+a*.129,1.579,.354,.026,STEEL,1.1)
        s.stripe(p+a*.131,1.581,p+a*.067,1.525,.349,.022,PAPER,1.61)
    r=min(w*.253,.224)
    # Low riser, then two plush figures sitting in the prize compartment.
    s.block(x,.252,.886,w-.108,.298,.067,'f485b8',.66)
    s.disc(x-.172*w,.381,1.005,r*.735,.115,'fff2d4',.93,7)
    _plush(s,x-.17*w,.35,1.147,r,('f8b3cf','9eebea','ffcccc')[j%3])
    _plush(s,x+.222*w,.279,.915+r*.638,r*.77,('ffe19a','bcaeff','6fd3ed')[j%3])
    s.band(x,.11,.78,w-.033,.026,trim,1.28)
    s.block(x-.18*w,.147,.877,.08,.058,.055,GOLD,1.25)
    s.block(x+.18*w,.147,.877,.088,.058,.055,CORAL,1.44)


def _arcade(s,x,w,j):
    tone=('613fc5','1e5add','123375')[j%3]
    # Plinth, chassis, angled monitor, visor and the projecting control deck.
    s.block(x,.244,.562,w*.94,.41,.788,tone,.53)
    for a in (-1,1):
        s.stripe(x+a*w*.327,.728,x+a*w*.177,.387,.228,.032,s.key,1.44)
        s.stripe(x+a*w*.177,.387,x+a*w*.064,.387,.227,.032,s.rim,1.39)
    s.panel(x,.24,.554,w*.74,.58,'12132e',.41)
    s.panel(x,.233,.679,w*.164,.217,STEEL,.57)
    s.panel(x,.225,.715,w*.095,.029,INK,.2)
    s.block(x,.325,1.426,w*.977,.324,1.053,INK,.51,'b')
    s.slope(x,.24,.997,w*.9,.079,.893,'13101e',.3)
    s.slope(x,.238,1.045,w*.799,.069,.747,'ffffff',1.06,('hero',j%2))
    for a in (-1,1):
        s.slope(x+a*w*.472,.242,1.,.041,.078,.89,s.rim,1.64)
    s.block(x,.103,.946,w,.252,.12,tone,.63,'tb')
    s.band(x,.10,.961,w*.94,.023,CORAL,1.77)
    s.block(x,.208,1.994,w+.017,.438,.207,s.mid,.61,'b')
    s.tile(x,.203,2.0,w*.94,.166,'sign',0,1.02)
    s.band(x,.204,1.907,w-.056,.02,ICE,1.6)
    s.block(x-w*.177,.175,1.079,.025,.029,.146,STEEL,.75)
    s.disc(x-w*.177,.164,1.166,.061,.061,CORAL,1.,8)
    for k in range(3):
        s.block(x+w*(.059+.119*k),.138+.013*k,1.027,w*.082,.037,.043,(GOLD,ICE,CORAL)[k],1.31)


def _game(s):
    n=max(1,min(4,round(s.w/1.086)))
    # Vary the left and right display widths in long frontages.
    if n==4 and s.i%3==0:n=3
    pitch=min(1.12,(s.w-.052)/n)
    margin=(s.w-pitch*n)*.5
    for a in (-1,1):
        if margin>.165:
            x=a*(s.w-margin)*.5
            if margin<.84:
                s.tile(x,.742,1.37,margin-.072,1.918,'blade',(s.i+a+1)%3,.95)
            else:
                s.tile(x,.744,1.667,margin-.056,1.253,'hero',(s.i+a)%3,.94)
                s.tile(x,.745,.659,margin-.056,.721,'display',(s.i+a)%2,.79)
    for k in range(n):
        x=(k-(n-1)*.5)*pitch
        fn=_prize if (k+s.i)%2==0 else _arcade
        fn(s,x,pitch-.039,k//2+s.i)
    s.band(0,.79,2.382,s.w-.062,.046,s.key,1.35)


def _robot(s,x,w,k):
    # Tiny jointed demonstrator on a raised plinth. Large shoulder blocks and a
    # single horizontal visor keep the silhouette readable from across the lane.
    accent=('18cdf5','ffc239','ff795d')[k%3]
    s.block(x,.167,.416,w,.311,.496,s.mid,.47)
    s.tile(x,.16,.41,w*.93,.343,'display',1,.76)
    s.band(x,.161,.636,w,.028,accent,1.5)
    u=min(.99,w*.95)
    for a in (-1,1):
        s.block(x+a*.133*u,.24,.877,.19*u,.128,.426,'dfebff',.65)
        s.block(x+a*.149*u,.188,.723,.213*u,.181,.118,INK,.34)
        s.block(x+a*.338*u,.268,1.192,.157*u,.116,.355,accent,.73)
        s.block(x+a*.315*u,.233,1.431,.276*u,.17,.227,PAPER,.76,'tb')
        s.band(x+a*.318*u,.227,1.431,.209*u,.045,accent,.93)
    s.block(x,.202,1.302,.406*u,.214,.443,'35498d',.67,'tb')
    s.block(x,.165,1.388,.431*u,.14,.168,accent,.82,'tb')
    s.band(x,.162,1.394,.164*u,.054,PAPER,1.27)
    s.block(x,.217,1.653,.323*u,.176,.261,PAPER,.89,'tb')
    s.panel(x,.21,1.643,.294*u,.116,INK,.28)
    s.band(x,.202,1.656,.246*u,.04,ICE,2.03)
    for a in (-1,1):
        s.stripe(x+a*.142*u,1.103,x+a*.142*u,1.012,.228,.103*u,accent,.79)
        s.stripe(x+a*.038*u,1.739,x+a*.148*u,1.861,.206,.024,accent,1.14)
        s.block(x+a*.347*u,.247,1.012,.131*u,.097,.125,'263558',.71)
    s.tile(x,.715,2.023,w-.038,.795,'hero',1,.87)


def _capsules(s,x,w):
    # Twin return slots beneath a hopper full of coloured halves.
    s.block(x,.198,.551,w,.345,.767,'ede5dd',.64)
    s.panel(x,.192,.508,w-.052,.608,s.mid,.72)
    s.block(x,.219,1.32,w-.041,.315,.787,s.bg,.53)
    s.tile(x,.206,1.35,w-.076,.682,'hero',2,.81)
    s.block(x,.188,1.754,w,.397,.126,s.key,.86,'tb')
    for i in range(4):
        dx=(i-1.5)*w*.211
        s.disc(x+dx,.184,1.013+.042*(i%2),.105*w,.114,(CORAL,ICE,GOLD,'cba2fc')[i],.88,7)
        s.band(x+dx,.179,1.01+.042*(i%2),.19*w,.024,PAPER,.98)
    for a in (-1,1):
        p=x+a*w*.223
        s.disc(p,.178,.655,.149*w,.123,'fff1dc',.93,8)
        s.band(p,.175,.659,.199*w,.053,'6a5054',.64)
        s.panel(p,.17,.359,.286*w,.163,INK,.19)
        s.band(p,.165,.399,.271*w,.016,STEEL,.76)
    s.band(x,.18,1.777,w-.055,.027,PAPER,1.56)
    s.tile(x,.563,2.119,w-.031,.471,'display',1,.94)


def _hobby(s):
    # An elevated bank of boxed stock; lit transparent-edged glass display
    # counter with a second sloping row of premium singles in front.
    single=s.w<1.96
    pw=0 if single else min(1.03,.373*s.w)
    w=s.w-pw
    x=-pw*s.side/2
    s.rack(x,w-.018,.565,2.402,4,s.i)
    if pw:
        edge=s.side*w*.5
        if s.i%3==1:_capsules(s,edge,pw-.046)
        else:_robot(s,edge,pw-.046,s.i)
    s.block(x,.099,.365,w-.041,.412,.394,s.mid,.4)
    s.band(x,.089,.514,w-.082,.021,s.rim,1.27)
    s.block(x,.090,.589,w-.022,.449,.061,STEEL,.63,'tb')
    s.block(x,.110,1.183,w-.024,.394,.041,'afdfe9',.61,'tb')
    s.band(x,.092,1.182,w-.057,.023,'efffff',1.46)
    bays=max(1,min(4,round(w/1.39)))
    d=(w-.093)/bays
    for k in range(bays+1):
        s.block(x+(k-bays*.5)*d,.109,.887,.026,.043,.548,'acdfeb',.76)
    for k in range(bays):
        p=x+(k-(bays-1)*.5)*d
        s.slope(p,.15,.622,d-.044,.105,.171,'ffffff',.93,('display',0))
        s.slope(p,.251,.785,d-.044,.139,.265,'ffffff',.86,('display',1))
        s.band(p,.148,.641,d-.039,.019,s.rim,.83)
        s.panel(p+.229*d,.139,.624,.127,.058,'fff2ce',.9)
        s.tile(p,.089,.354,d-.064,.242,'display',(k+s.i)%2,.66)
    # A small, tiered deck of fan-colour cards, foiled at the edges.
    s.block(x,.159,.718,.516,.14,.196,s.bg,.52)
    s.band(x,.13,.82,.532,.027,STEEL,1.)
    for k in range(4):
        q=x+(k-1.5)*.121
        s.slope(q,.135,.823,.114,.051,.164,('ff4e7f',GOLD,ICE,'df99ff')[k],1.)
        s.slope(q,.128,.831,.098,.049,.14,'ffffff',.88,('hero',(k+s.i)%3))
        s.panel(q,.121,.827,.099,.028,PAPER,.98)
    if single:
        s.tile(x,.67,1.882,w*.67,.875,'hero',(s.i+1)%3,.96)


def _computer(s,x,w,k):
    # Used PC tower, vents, status lamp and a hinged notebook on the test desk.
    u=min(w,1.06)
    p=x+.34*u
    s.block(p,.25,1.246,.245*u,.247,.532,'1b243d',.55)
    s.panel(p,.244,1.207,.187*u,.379,'3b4a62',.54)
    s.band(p,.239,1.463,.177*u,.016,ICE,1.72)
    for j in range(4):s.band(p,.235,1.099+j*.047,.152*u,.019,INK,.33)
    m=x-.148*u
    s.block(m,.12,1.008,.587*u,.289,.058,'a9b7d1',.72)
    s.slope(m,.197,1.04,.51*u,.136,0,INK,.4)
    s.slope(m,.133,1.04,.146*u,.054,0,'65789c',.65)
    for j in range(3):s.slope(m,.201+j*.042,1.044,.49*u,.012,0,'859cbe',.52)
    s.slope(m,.373,1.027,.584*u,.072,.412,'242e48',.56)
    s.slope(m,.369,1.055,.533*u,.064,.355,('3b5ce5','0cbbda','6353da')[k%3],.92)
    s.slope(m-.035*u,.362,1.142,.316*u,.039,.208,'acdcff',.98)
    s.slope(m-.032*u,.356,1.241,.261*u,.012,.061,'2478be',.88)
    s.band(p,.233,1.043,.066*u,.028,GOLD,1.52)


def _handsets(s,x,w):
    count=min(7,max(2,int(w/.278)))
    step=min(.442,(w-.042)/count)
    for k in range(count):
        p=x+step*(k-(count-1)*.5)
        color=('ffa441','f15692','44feee','876bff','4cccff')[(k+s.i)%5]
        a=1.037+(k%2)*.044
        s.block(p,.193,a-.015,.154,.101,2*(a-.994),'dbeaff',.58)
        s.slope(p,.17,a,.143,.057,.252,INK,.44)
        s.slope(p,.165,a+.012,.124,.051,.224,color,.94)
        s.slope(p,.159,a+.203,.068,.004,.012,INK,.45)
        s.slope(p,.162,a+.042,.111,.006,.022,PAPER,1.1)
        # Three segments of the white security tether return to the counter.
        s.band(p+.014,.162,a,.015,.047,'fff9df',1.04)
        s.band(p+.047,.156,a-.027,.08,.012,'fff9df',1.04)
        s.band(p+.084,.16,(a+.956)*.5,.014,a-.992,'fff9df',1.04)


def _electronics(s):
    # Slotted blue wall, rear cartons, cool white calibration monitors.
    w=s.w
    s.rack(0,w-.014,.495,2.381,4,s.i)
    top=min(4,max(1,int(w/1.58)))
    pitch=w/top
    for k in range(top):
        p=(k-(top-1)*.5)*pitch
        a=min(.894,pitch*.661)
        s.block(p,.651,1.965,a,.059,.756,INK,.52,'tb')
        s.tile(p,.645,1.972,a-.044,.693,'hero',(s.i+k)%3,.93)
        s.band(p,.641,1.606,a-.031,.015,s.rim,1.63)
    s.block(0,.064,.539,w-.059,.523,.742,'273955',.61)
    s.block(0,.039,.938,w-.019,.598,.084,'ceddeb',.78,'tb')
    s.band(0,.032,.913,w-.069,.028,'4ff5ff',1.97)
    n=min(4,max(1,round(w/1.82)))
    for i in range(n):
        x=(i-(n-1)*.5)*w/n
        s.tile(x,.057,.558,w/n-.117,.469,'display',i%2,.74)
    if w<1.91:
        if s.i%2==0:_computer(s,0,w,s.i)
        else:_handsets(s,0,w)
        return
    a=min(w*.538,1.299)
    _computer(s,-(w-a)*.5*s.side,a,s.i)
    b=0
    if w>4.53:
        b=1.316
        _computer(s,(w-b)*.5*s.side,b,s.i+1)
    _handsets(s,(a-b)*.5*s.side,w-a-b)
    if w>6.41:
        for side in (-1,1):
            x=side*(w/2-1.588)
            s.block(x,.164,1.157,.407,.224,.354,INK,.49)
            s.tile(x,.159,1.159,.364,.308,'hero',1,.98)
            s.band(x,.152,1.01,.374,.018,ICE,1.47)


def _lantern(s,x,t,z,k):
    c=('ff4933','ffa655','ff6539')[k%3]
    s.band(x,t,(2.47+z)/2,.015,2.47-z,INK,.4)
    s.spindle(x,t,z,[(.085,0,None,0),(.174,.088,c,1.26),(.17,.424,c,1.53),
                        (.091,.517,c,1.05)],6)
    for dz in (.01,.503):
        s.band(x,t-.064,z+dz,.198,.052,INK,.39)
    for dz in (.13,.22,.31,.40):
        s.band(x,t-.098,z+dz,.251,.012,'d0432a',.71)
    s.band(x-.047,t-.099,z+.284,.021,.174,'fff5c0',1.86)


def _seat(s,x,col):
    # Counter stool with a bright circumferential piping edge.
    s.block(x,.087,.484,.061,.047,.632,STEEL,.61)
    s.block(x,.041,.207,.237,.146,.061,INK,.51)
    s.spindle(x,.12,.763,[(.167,0,None,0),(.183,.079,col,.71)],6,(col,.93))
    s.band(x,.023,.802,.273,.017,PAPER,.91)


def _food(s):
    w=s.w
    s.panel(0,.935,1.403,w-.046,.808,'542e2d',.36)
    n=max(1,round(w/2.27))
    for i in range(n):
        x=(i-(n-1)*.5)*w/n
        s.tile(x,.697,2.069,w/n-.012,.548,'display',(s.i+i)%2,.97)
    s.block(0,.686,1.768,w,.248,.079,'a85b37',.56,'b')
    s.band(0,.684,1.735,w-.058,.03,'ffdc96',1.43)
    # The recessed kitchen pass and a stack of stock pots.
    for ix in range(2):
        x=(ix-.5)*w*.42
        s.block(x,.75,1.248,min(.457,w*.331),.148,.338,STEEL,.48)
        s.band(x,.747,1.39,min(.44,w*.32),.056,'534246',.53)
        s.band(x,.743,1.27,.194,.074,GOLD,.71)
        s.block(x,.79,1.443,.112,.071,.058,'533632',.41)
    s.block(0,.251,.59,w-.075,.494,.844,'7c3e33',.39)
    num=max(4,min(16,int(w/.23)))
    for j in range(num):
        x=(j-(num-1)*.5)*(w-.101)/num
        s.panel(x,.24,.598,(w-.132)/num*.796,.775,('c76a36','a64a28','b45c34')[j%3],.58)
    s.block(0,.225,1.047,w-.008,.605,.092,'f3a455',.81,'tb')
    s.band(0,.218,1.033,w-.017,.024,'ffe496',1.21)
    places=max(2,min(4,round(w/1.416)))
    pitch=w/places
    for k in range(places):
        x=pitch*(k-(places-1)*.5)
        _seat(s,x,'e33c2d' if s.i%2 else '853345')
        s.g.pad(x,s.y(.416),1.097,min(.55,pitch-.043),.28*s.span,'431f24',.59)
        s.spindle(x,.411,1.099,[(.074,0,None,0),(.153,.128,PAPER,.91)],7,('f08a34',1.))
        s.band(x,.332,1.199,.243,.021,CORAL,.81)
        for dx in (.077,.105):
            s.slope(x+dx,.374,1.214,.013,.094,.19,'ffdc92',.85)
    for a in (-1,1):
        shift=.991 if a==-s.side and s.i%3 and w>2.226 else .279
        _lantern(s,a*(w*.5-min(shift,w*.314)),.24,1.599+.033*a,(s.i+a+1)%3)
    if w>2.22:
        # Standing menu placard on the counter.
        x=(pitch*.5 if places%2 else 0)*s.side
        s.block(x,.322,1.378,.389,.046,.57,'e9b97d',.59,'tb')
        s.tile(x,.311,1.386,.324,.476,'hero',s.i%3,1.)


def _heart(s,x,t,z,r,c):
    p=[(0,-.94),(.95,.13),(.93,.65),(.54,.937),(.23,.9),(0,.647),
       (-.23,.9),(-.54,.937),(-.93,.65),(-.95,.13)]
    for i in range(len(p)):
        a,b=p[i-1],p[i]
        s.g.face([(x,s.y(t),z),(x+a[0]*r,s.y(t),z+a[1]*r),(x+b[0]*r,s.y(t),z+b[1]*r)],c,1.01)


def _parfait(s,x):
    # Glass stem, berry syrup, cream and a fan of wafers.
    s.block(x,.276,1.105,.035,.033,.141,'ffe0e7',.77)
    s.spindle(x,.3,1.17,[(.043,0,None,0),(.111,.156,'ff7391',1.12),
                         (.119,.199,PAPER,1.25)],6,(PAPER,.93))
    s.disc(x-.064,.267,1.395,.075,.08,'fff3cd',1.09,7)
    s.disc(x+.051,.257,1.388,.063,.063,'ffb1b4',1.05,7)
    s.disc(x+.007,.24,1.461,.037,.041,'f32a4c',1.27,6)
    s.slope(x+.078,.319,1.327,.018,.066,.261,'f8be68',.97)
    s.band(x,.247,1.051,.13,.024,PAPER,.97)


def _maid(s):
    w=s.w
    u=min(.88,.275*w)
    mid=w-2*u
    # Velvet bunched drapes. These are cut panels with real side folds.
    for a in (-1,1):
        x=a*(w-u)*.5
        s.block(x,.394,1.461,u-.013,.167,1.95,s.mid,.44,'tb')
        for j in range(3):
            d=a*(u*.305*j-u*.286)
            s.block(x+d,.354+.004*j,1.436,u*.163,.064,1.943,
                    ('f889ad','e0639d','d54d8c')[j],.64,'tb')
        s.band(x,.338,1.53,u-.025,.109,'ffe7a9',1.03)
        _heart(s,x,.306,1.533,min(.167,u*.4),'f42b69')
    count=max(1,round(mid/1.42))
    for j in range(count):
        x=(j-(count-1)*.5)*mid/count
        s.tile(x,.856,1.677,mid/count-.024,1.209,'hero',(s.i+j)%3,.91)
    s.block(0,.333,2.361,w,.118,.162,s.key,.73,'b')
    n=max(3,min(10,round(w/.449)))
    for i in range(n):
        x=(i-(n-1)*.5)*w/n
        t=.321-.002*(i%2)
        s.disc(x,t,2.295,w*.489/n,.156,('fbc6af','fff5e1')[i%2],1.,8)
    # Pale wood cake cabinet with a striped apron and a stepped cake shelf.
    s.block(0,.101,.459,w-.031,.535,.582,'ed829d',.8)
    s.block(0,.083,.781,w-.018,.584,.071,'fff2cf',.81,'tb')
    s.band(0,.078,.786,w-.041,.022,'ffd782',1.28)
    t=max(1,round(w/1.76))
    for j in range(t):
        x=(j-(t-1)*.5)*w/t
        s.tile(x,.095,.471,w/t-.072,.434,'display',0,.89)
    s.block(0,.162,.927,w-.076,.417,.219,'faedd5',.78)
    s.band(0,.154,.943,w-.094,.129,'d9748e',.85)
    num=3 if w>4.85 else 2 if w>1.84 else 1
    for j in range(num):_parfait(s,(j-(num-1)*.5)*w*(.293 if num==3 else .446))
    # Small slice stands on the ends. Berry details face the street.
    for a in (-1,1):
        x=a*(w*.5-min(.423,w*.139))
        d=min(.329,w*.193)
        s.block(x,.23,1.143,d,.155,.21,'fff3da',.95)
        s.band(x,.218,1.151,d,.061,'fda8a8',.88)
        s.disc(x,.252,1.293,.062,.065,'f33254',1.24,7)


def _discount(s):
    # Four bays of packaged essentials, a mobile wire bin with caster wheels,
    # and a tier of jumbo detergent refills under an angled offer card.
    w=s.w
    s.rack(0,w-.02,.376,2.407,4,s.i)
    v=min(2.19,w*.933)
    a=min(w*.225,.86) if w>2.03 else 0
    p=-s.side*min((w-v)*.445,.878)
    for j in (-1,1):
        s.disc(p+j*(v*.429),.184,.26,.09,.088,INK,.29,8)
        s.disc(p+j*(v*.429),.176,.26,.051,.049,STEEL,.71,6)
    s.block(p,.102,.371,v,.392,.088,'dc2927',.6,'tb')
    s.block(p,.081,.955,v+.028,.454,.057,s.key,1.04,'tb')
    s.band(p,.076,.931,v,.012,PAPER,1.31)
    for k in range(8):
        s.band(p+(k-3.5)*(v-.043)/7,.109,.681,.018,.554,STEEL,.74)
    for k in range(3):
        s.band(p,.106,.5+k*.169,v,.024,'d1dbe5',.68)
    s.tile(p,.243,.645,v-.075,.46,'display',s.i%2,.78)
    s.block(p,.227,.79,v-.055,.275,.071,'e9a55f',.69)
    for k in range(5):
        q=p+(k-2)*(v-.041)/5
        col=('e7f8ef','18bdce','e97696','f7c340','e2ffdd')[(k+s.i)%5]
        h=.322+.076*((k+s.i)%3)
        b=v*.172
        s.block(q,.21,.823+h*.5,b,.207,h,col,.81)
        s.block(q,.244,.858+h,b*.68,.163,.064,'2884a3',.77)
        s.panel(q,.2,.818+h*.51,b*.839,h*.415,'fff7e7',1.)
        s.band(q,.196,.91+h*.416,b*.54,.04,CORAL,1.)
    # Scale of each sale card follows the front length, not the depth.
    s.slope(p-s.side*v*.207,.027,.476,min(.663,v*.448),.047,.641,'ffffff',.97,('hero',s.i%3))
    if a:
        x=s.side*(w-a)*.498
        s.block(x,.546,1.693,a-.018,.095,1.125,CORAL,.61,'tb')
        s.tile(x,.539,1.677,a-.049,1.034,'hero',(s.i+1)%3,1.09)
    if w>3.72:
        x=s.side*(w-.945)*.5
        s.block(x,.164,.548,.779,.282,.76,'c4824a',.67)
        s.tile(x,.158,.517,.69,.391,'display',1,.79)
        s.block(x,.197,1.151,.648,.22,.462,'e9ab60',.7)
        s.panel(x,.191,1.161,.401,.129,'fff5d7',1.)
        s.band(x,.192,1.317,.644,.034,CORAL,.87)


def _other(s):
    w=s.w
    # Alternate a used record corner with a bookshop; the former gives a
    # strong circular silhouette, the latter has staggered coloured spines.
    records=s.i%2
    s.rack(0,w-.027,.448,2.397,4,records)
    s.block(0,.129,.566,w-.07,.361,.795,'744235',.68)
    s.block(0,.095,.939,w-.028,.51,.103,'cc9764',.79,'tb')
    n=min(4,max(1,round(w/1.53)))
    pitch=w/n
    for k in range(n):
        x=(k-(n-1)*.5)*pitch
        s.tile(x,.117,.586,pitch-.094,.469,'display',records,.76)
        s.band(x,.085,.944,pitch-.038,.031,GOLD,.98)
    count=max(2,min(5,int(w/.623)))
    pitch=(w-.038)/count
    for j in range(count):
        x=(j-(count-1)*.5)*pitch
        key=('f7634d','164589','5ee0c9','edb944')[(s.i+j)%4]
        if records:
            d=min(.533,pitch*.823)
            s.block(x,.313,1.203,d,.196,.427,key,.8)
            s.panel(x,.308,1.228,d-.068,.339,INK,.39)
            s.disc(x,.297,1.361,.197,.197,'171628',.47,12)
            s.disc(x,.293,1.361,.075,.075,key,1.,8)
            s.disc(x,.287,1.361,.016,.016,PAPER,.91,5)
            s.stripe(x-.147,1.287,x-.098,1.24,.294,.017,STEEL,.72)
            s.stripe(x+.064,1.5,x+.123,1.454,.294,.018,STEEL,.72)
            s.band(x,.275,1.096,d-.054,.072,'ffe6c8',.96)
        else:
            a=min(.438,pitch*.732)
            for k in range(3):
                p=x+(.014 if k%2 else -.013)
                c=(key,GOLD,s.mid)[k]
                s.block(p,.234-.013*k,1.031+k*.086,a,.186,.083,c,.58)
                s.band(p,.2-.012*k,1.031+k*.086,a-.073,.034,PAPER,.87)
            s.tile(x,.454,1.541,.459,.546,'hero',(j+s.i)%3,.94)
    x=s.side*(w-.739)*.5
    s.block(x,.609,2.007,.711,.109,.761,s.rim,.76,'tb')
    s.tile(x,.603,2.013,.667,.709,'hero',1 if records else 0,.96)


_INTERIORS={'game':_game,'hobby':_hobby,'electronics':_electronics,'food':_food,
            'maid':_maid,'discount':_discount,'other':_other}


def stock(g,w,depth,use,index):
    """Fill a framed display with deterministic meshes in g's original batch.

    Width 1.40–7.80 m, depth 0.62–2.85 m. Origin at glass centre on display
    floor; x spans the shopfront and positive y recedes from the pavement.
    """
    if use in ('vacant','unknown'):
        return
    s=_Case(g,w,depth,use,index)
    s.stage()
    _INTERIORS[use](s)
