"""Original parked street vehicles, in metres. No logos, text or mapped images.

Call vehicle(g, 0/1/2, paint=None) for the panel van, parcel truck and hatchback.
Origin is the ground beneath the centre. Nose faces -Y, driver sits at -X.
Geometry is visual only. Grouping and obstacle boxes belong to the placer.
"""
from math import cos,sin,pi,tau

INK='17202b'
GUM='1c2430'
SEAL='26323e'
STEEL='637285'
ALLOY='9daeb5'
SNOW='cad7de'

def _loft(g,levels,steps=3):
    """Sweep rounded horizontal rectangles through changing cross-sections."""
    old=None
    for z,x,a,b,r,col in levels:
        ring=[]
        for j,(xc,yc) in enumerate(((x-r,a+r),(x-r,b-r),(-x+r,b-r),(-x+r,a+r))):
            for k in range(steps+1):
                angle=(j-1+k/steps)*pi/2
                ring.append((xc+r*cos(angle),yc+r*sin(angle),z))
        if old:
            for i in range(len(ring)):
                g.face([old[i-1],old[i],ring[i],ring[i-1]],col)
        else:
            for i in range(len(ring)):
                g.face([(0,(a+b)/2,z),ring[i],ring[i-1]],col)
        old=ring
    for i in range(len(ring)):
        g.face([(0,(a+b)/2,z),ring[i-1],ring[i]],col)

def _tyre(g,y,w,r,s):
    """Rounded sidewall, inset rim and shadowed arch with a folded outer lip."""
    n=16
    def point(rad,i,d):
        a=i*tau/n
        return ((w+d)*s,y+rad*cos(a),r+rad*sin(a))
    def quad(points,c):
        g.face(points if s>0 else points[::-1],c)
    for i in range(n):
        for radius_a,xa,radius_b,xb,c in ((r,-.151,r,.020,GUM),(r,.020,r-.028,.045,'2a303b'),
                                         (r-.028,.045,r*.59,.047,GUM),(r*.59,.047,r*.53,.052,ALLOY),
                                         (r*.53,.052,r*.47,.048,STEEL),(r*.47,.048,0,.049,SEAL)):
            q=[point(radius_a,i,xa),point(radius_a,i+1,xa),point(radius_b,i+1,xb)]
            if radius_b:q.append(point(radius_b,i,xb))
            quad(q,c)
        quad([point(r,i+1,-.151),point(r,i,-.151),point(0,i,-.151)],GUM)
        if i%2==0:
            quad([point(.43*r,i+.02,.051),point(.43*r,i+.52,.051),
                  point(.13*r,i+.67,.054),point(.13*r,i-.03,.054)],ALLOY)
        quad([point(.15*r,i,.055),point(.15*r,i+1,.055),point(0,i,.055)],STEEL)
    for i in range(n//2):
        for ra,rb,d,c in ((r+.061,r+.022,.017,STEEL),(r+.022,r-.015,.015,INK)):
            quad([point(ra,i,d),point(ra,i+1,d),point(rb,i+1,d),point(rb,i,d)],c)

def _cabin(g,w,lo,hi,a,b,c,d,paint,bucket,divider=None):
    """Tapered transparent window belt, dashboard, headrests and an angled wheel."""
    box,rod=g.box,g.rod
    top=w-.114
    cab_h=hi-lo
    roof_h=.107
    # Front and back glazing and side windows. Body-colour pillars are structural.
    g.face([(-w,a,lo),(w,a,lo),(top,b,hi),(-top,b,hi)],'8aabba',0,'glass')
    g.face([(w,c,lo),(-w,c,lo),(-top,d,hi),(top,d,hi)],'697d90',0,'glass')
    for s in (-1,1):
        side=[(s*w,a,lo),(s*w,c,lo),(s*top,d,hi),(s*top,b,hi)]
        g.face(side if s>0 else side[::-1],'8499aa',0,'glass')
        for k,l in ((a,b),(c,d)):
            rod((s*w,k,lo),(s*top,l,hi),.048,paint,0,7)
        if divider is not None:
            rod((s*w,divider,lo),(s*top,divider+.056,hi),.055,SEAL,0,6)
        # Narrow door caps, interior seats and headrests.
        box(s*w,(a+c)/2,lo+.019,.045,c-a,.047,SEAL)
        box(s*.359,bucket,lo+.004,.483,.19,.387,'3a4657')
        box(s*.359,bucket+.009,lo+.224,.247,.149,.167,'465163')
        box(s*.359,bucket+.009,lo+.133,.13,.053,.142,STEEL)
        # Folded mirrors, outboard reflective surface facing the rear.
        y=a+.25
        rod((s*(w-.042),y,lo+.051),(s*.82,y-.006,lo+.123),.033,SEAL,0,6)
        box(s*.809,y,lo+.133,.169,.104,.109,paint)
        box(s*.809,y+.055,lo+.136,.142,.008,.073,'80929c')
        # Paired short wiper blades tucked into the lower windscreen.
        rod((.048*s,a-.009,lo+.018),(.519*s,a+.084*(b-a)-.013,lo+.084*cab_h),.011,GUM,0,5)
    if divider is not None:
        box(0,c-.34,lo+.042,1.141,.15,.351,'364355')
        for s in (-1,1):
            box(s*.379,c-.33,lo+.225,.232,.124,.124,'303b49')
    # Right seat when facing the direction of travel (-Y).
    box(0,a+.158,lo+.024,1.31,.285,.117,SEAL)
    box(0,a+.282,lo+.111,.201,.037,.118,INK)
    box(0,a+.303,lo+.112,.171,.010,.078,'7cb8cb',.31)
    cy=a+(.594 if divider is not None else .47);cz=lo+.154
    rod((-.355,a+.151,lo+.025),(-.355,cy,cz),.042,GUM,0,7)
    def rim(t):
        return (-.355+.164*cos(t),cy-.074*sin(t),cz+.145*sin(t))
    def ring(i,j):
        # Join tube cross-sections continuously around the angled steering wheel.
        t,p=tau*i/16,tau*j/6
        radial=.164+.017*cos(p)
        return (-.355+radial*cos(t),cy-.452*radial*sin(t)+.0152*sin(p),
                cz+.891*radial*sin(t)+.00768*sin(p))
    for i in range(16):
        for j in range(6):
            g.face([ring(i,j),ring(i,j+1),ring(i+1,j+1),ring(i+1,j)],'343941')
    for i in range(12):
        if not i%4:rod((-.355,cy,cz),rim(i*tau/12),.015,SEAL,0,4)
    box(-.355,cy,cz,.146,.077,.089,SEAL)
    box(-.355,a+.254,lo+.123,.341,.10,.094,'303a46')
    box(-.355,a+.306,lo+.127,.266,.009,.045,'efbe82',.15)
    box(0,(b+d)/2,hi-.032,.183,.103,.028,'fff0d2',.55)
    box(0,b+.076,hi-.096,.228,.04,.067,SEAL)
    _loft(g,[(hi-.027,top+.068,b-.068,d+.068,.071,SEAL),
             (hi+.038,top+.057,b-.048,d+.045,.109,paint),
             (hi+roof_h,top-.056,b+.046,d-.062,.154,paint),
             (hi+roof_h+.007,top-.057,b+.054,d-.076,.157,SNOW),
             (hi+roof_h+.018,top-.097,b+.093,d-.127,.191,SNOW)])

def _lamps(g,nose,tail,h,w,index):
    b=g.box
    truck=index==1
    # Dark recessed radiator cavity and two-tier warm headlamps.
    if index==2:
        # Shallow tapered openings below a chamfered hood.
        b(0,nose-.019,.336,1.192,.038,.087,INK)
        b(0,nose-.040,.363,1.156,.013,.017,STEEL)
        for j in range(11):
            b((j-5)*.084,nose-.039,.334,.013,.014,.052,SEAL)
    else:
        b(0,nose-.008,.466,.752,.033,.178,INK)
        for j in range(4):
            b(0,nose-.028,.395+.046*j,.67,.018,.014,'495666')
    if truck:
        b(0,nose-.029,.323,1.469,.076,.164,SEAL)
        b(0,nose-.032,.737,.562,.018,.139,INK)
        for i in range(3):
            b(0,nose-.045,.690+i*.046,.526,.012,.023,STEEL)
    if index==0:
        b(0,nose-.027,.306,1.381,.077,.094,SEAL)
        b(0,nose-.01,.856,1.021,.025,.013,'829598')
    for s in (-1,1):
        x=s*(w-.263)
        if truck:
            b(x,nose-.013,h-.016,.247,.068,.257,INK)
            b(x,nose-.051,h-.016,.203,.016,.218,ALLOY)
            b(x,nose-.064,h+.023,.175,.013,.109,'fff1cb',1.28)
            b(x,nose-.064,h-.086,.159,.013,.035,'ff9757',.58)
            b(x,nose-.038,.986,.113,.025,.023,'f79e64',.65)
        elif index==2:
            for dz,width,col,light in ((.068,.177,SEAL,0),(.047,.15,'c4d5d1',.21),
                                       (.027,.142,'ffe4b9',1.34)):
                y=nose-.041+.22*dz
                q=[(s*(.516+dx),y,h+z) for dx,z in ((-width,-dz),(.94*width,-dz+.025),
                                                       (width,dz),(-.82*width,dz-.023))]
                g.face(q if s>0 else q[::-1],col,light)
            b(x,nose+.003,h,.319,.048,.110,SEAL)
            b(.703*s,nose+.036,h+.013,.022,.083,.055,'ec9662',.45)
            b(.66*s,nose-.03,.354,.071,.048,.069,STEEL)
        else:
            b(x,nose-.016,h,.316,.081,.172,SEAL)
            b(x,nose-.061,h+.008,.276,.018,.116,'afc2c6')
            b(x-.016*s,nose-.074,h+.013,.206,.011,.065,'ffdca4',1.56)
            b(x+.116*s,nose-.076,h,.033,.012,.086,'fcb062',.76)
            b(x,nose-.025,.371,.162,.038,.034,STEEL)
        stop=.517 if truck else h+.061
        b(x,tail-.018,stop,.284,.107,.137,INK)
        b(x,tail+.041,stop+.018,.243,.016,.069,'c34339',.81)
        b(x,tail+.041,stop-.039,.192,.015,.031,'ced9ce',.072)
    # Blank mounting recesses. No registration marks or emblem.
    for y in (nose-.061,tail+.033):
        b(0,y,.556,.303,.011,.134,'879191')

def vehicle(g,index=0,paint=None):
    """0 delivery van, 1 small cargo box truck, 2 dark low commuter hatchback."""
    index=index%3
    paint=paint or ('364960','3e5856','643e4b')[index]
    b=g.box
    w,length,r=[(.768,2.122,.283),(.773,2.309,.307),(.791,2.037,.292)][index]
    a=-length;c=length
    cargo=index==1
    axles=[(-1.367,1.335),(-1.517,1.377),(-1.298,1.296)][index]
    if cargo:
        # Short forward box cab and a separate refrigerated body.
        b(0,.059,.434,1.314,4.316,.383,SEAL)
        _loft(g,[(.258,w-.043,a+.061,-.664,.094,INK),(.369,w,a,-.668,.09,SEAL),
                 (.873,w,a,-.641,.103,paint),(1.047,w-.022,a+.058,-.657,.073,paint)])
        _cabin(g,.714,1.048,1.776,a+.123,a+.368,-.747,-.770,paint,-1.235)
        # Insulated cargo box with lower frame, corrugated sides and hinges.
        b(0,.874,1.468,1.606,2.832,1.563,'859092')
        b(0,.876,.708,1.652,2.845,.117,STEEL)
        b(0,.876,2.244,1.648,2.855,.069,'b0bfc1')
        b(0,.876,2.29,1.584,2.766,.031,SNOW)
        b(0,.876,.498,1.479,2.87,.233,SEAL)
        for s in (-1,1):
            for y in (-.532,2.265):b(s*.806,y,1.478,.05,.077,1.449,ALLOY)
            for j in range(12):
                b(s*.811,.87,.111*j+.844,.016,2.645,.027,'758088')
            b(s*.393,2.294,1.475,.762,.028,1.417,'707e81')
            b(s*.202,2.329,1.46,.036,.04,1.386,ALLOY)
            b(s*.281,2.362,1.181,.183,.034,.039,STEEL)
            for z in (.852,1.502,2.067):b(s*.721,2.334,z,.123,.043,.061,ALLOY)
            b(s*.78,-.924,.943,.021,.142,.032,ALLOY)
            b(s*.773,-.782,.713,.011,.012,.558,SEAL)
            b(s*.66,-.228,.448,.262,.497,.256,STEEL)
            b(s*.658,.712,.373,.101,1.342,.083,STEEL)
        _lamps(g,a,c,.743,w,index)
    else:
        belt=1.006 if index==0 else .873
        _loft(g,[(.209,w-.049,a+.111,c-.074,.128,SEAL),(.282,w-.013,a+.019,c-.013,.11,SEAL),
                 (.370,w,a,c,.094,paint),(belt-.181,w,a,c,.111,paint),
                 (belt-.068,w-.011,a+.084,c-.053,.146,paint),
                 (belt,w-.039,a+(.213 if index==0 else .685),c-.091,.13,paint)])
        if index==0:
            _cabin(g,.721,belt,1.793,a+.243,a+.646,-.451,-.449,paint,-.826)
            _loft(g,[(belt,.733,-.451,c-.092,.108,paint),(1.738,.720,-.451,c-.139,.107,paint),
                     (1.827,.701,-.444,c-.176,.146,paint),(1.894,.63,-.4,c-.219,.145,paint),
                     (1.919,.546,-.346,c-.318,.165,SNOW)])
            # Recessed cargo panels, paired hatch leaves and runner track.
            b(0,c-.119,1.398,1.216,.152,.633,paint)
            for s in (-1,1):
                b(s*.304,c-.034,1.434,.515,.021,.458,'263844')
                b(s*.302,c-.018,1.567,.5,.014,.054,'536676')
                b(s*.647,c-.115,1.473,.045,.113,.391,'a6473b',.36)
                b(s*.732,.745,1.424,.021,2.122,.454,'28394d')
                b(s*.747,.745,1.422,.013,2.066,.403,paint)
                b(s*.77,.194,.772,.031,.042,.152,ALLOY)
                b(s*.766,.832,.843,.024,1.929,.028,SEAL)
                b(s*.775,-.431,.691,.015,.014,.447,SEAL)
            b(0,c-.016,1.392,.017,.018,.648,SEAL)
            b(.135,c-.014,1.135,.139,.047,.033,ALLOY)
            handle=-.714
        else:
            _cabin(g,.731,belt,1.389,a+.734,-.581,1.738,1.125,paint,-.218,.012)
            for s in (-1,1):
                b(s*(w+.003),.028,.595,.017,.018,.449,SEAL)
                b(s*w,1.031,.758,.022,.169,.036,ALLOY)
            handle=-.126
            # Fine seam along the hood, narrow lower hatch lip and rear wiper.
            b(0,1.773,belt+.014,1.366,.051,.039,SEAL)
            g.rod((.024,1.723,.91),(.505,1.625,.995),.012,GUM,sides=5)
            for s in (-1,1):
                g.rod((s*.533,a+.099,belt-.065),(s*.560,a+.681,belt+.002),.006,SEAL,sides=4)
            b(0,c-.007,.286,1.382,.061,.071,SEAL)
        _lamps(g,a,c,belt-.231,w,index)
        for s in (-1,1):
            b(s*w,handle,belt-.172,.035,.183,.038,ALLOY)
            b(s*(w+.002),0,.319,.026,1.719,.067,'353e4b')
    for pos in axles:
        for s in (-1,1):_tyre(g,pos,w,r,s)
