"""Original bundled-up street figures. Feet at z=0, front toward -Y; metres.
seed modulo 4 selects a tote, cup, pocket device or messenger bag respectively.
Each instance joins its parent geometry stream; no animator, scripts or texture.
"""
from random import Random
from math import sin,cos,tau,hypot

# Shell, scarf, trousers, cap, leather.
_PALETTES = (
 ('414d59','b76a4d','283142','c9b28e','5e4140'),
 ('94624f','d4bc8d','434653','4f393d','302e32'),
 ('344e48','a8b19d','343742','a16c52','462d2e'),
 ('8d8073','583445','323545','333446','755048'),
 ('424e70','bcc2c9','252f3c','657f87','302e36'),
 ('663943','9fa696','3d4350','c29777','553e38'),
 ('a19272','5e6363','314656','803f41','403332'),
 ('30404c','9d7176','454240','c2b8ae','524340'),
)

def _tint(c,k):
    return bytes(min(255,round(v*k)) for v in bytes.fromhex(c)).hex()

def _move(p,q):
    return tuple(a+b for a,b in zip(p,q))

def _lerp(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))

def walker(g,seed):
    """Place one quiet static winter pose, 1.60 to 1.82 metres tall."""
    rng=Random(seed)
    mode=seed%4
    shell,scarf,pants,cap,boot=rng.choice(_PALETTES)
    hair=rng.choice(('241d22','3d302c','59423a','242630'))
    skin=rng.choice(('c89677','d5a783','ad8069','b17d61','c79478'))
    glove=_tint(boot,.78)
    trim=_tint(shell,.67)
    side=rng.choice((-1,1))
    scale=rng.uniform(1.605,1.814)/1.738
    breadth=rng.uniform(.90,1.06)
    shift=side*rng.uniform(.008,.031)
    pitch=rng.uniform(.02,.055) if mode in (0,3) else rng.uniform(.05,.08)
    stride=rng.uniform(.117,.172) if mode in (0,3) else rng.uniform(.006,.064)
    swing=rng.uniform(-.16,.16)
    def P(p):
        return (scale*breadth*p[0],scale*p[1],scale*p[2])
    def face(q,c):
        g.face([P(v) for v in q],c)
    def loft(rings,c,n=10,yaw=0,top=True,bottom=True):
        # Ordered radial sections. Cross-sections may shift and taper independently.
        sections=[]
        for x,y,z,w,d in rings:
            points=[]
            for i in range(n):
                ang=(i+.5)*tau/n
                u,v=w*cos(ang),d*sin(ang)
                points.append((x+u*cos(yaw)-v*sin(yaw),y+u*sin(yaw)+v*cos(yaw),z))
            sections.append(points)
        for j,(lo,hi) in enumerate(zip(sections,sections[1:])):
            col=c[j] if isinstance(c,tuple) else c
            for i in range(n):face([lo[i-1],lo[i],hi[i],hi[i-1]],col)
        for ring,col,enabled in ((sections[0][::-1],c[0] if isinstance(c,tuple) else c,bottom),(sections[-1],c[-1] if isinstance(c,tuple) else c,top)):
            if enabled:
                for i in range(2,n):face((ring[0],ring[i-1],ring[i]),col)
    def box(x,y,z,w,d,h,c):
        g.box(*P((x,y,z)),scale*breadth*w,scale*d,scale*h,c)
    def tube(a,b,r,c,n=5):
        g.rod(P(a),P(b),r*scale,c,sides=n)
    def sleeve(a,b,profiles,col,n=8):
        # Cross-section normal follows the limb, also on folded arms.
        axis=tuple(v-u for u,v in zip(a,b))
        norm=hypot(*axis)
        ax,ay,az=(v/norm for v in axis)
        size=hypot(az,ay)
        h=(0,-az/size,ay/size) if size>.0001 else (0,1,0)
        v=(ay*h[2]-az*h[1],az*h[0],ax*h[1])
        last=None
        for t,r in profiles:
            centre=_lerp(a,b,t)
            ring=[tuple(centre[j]+r*(cos(i*tau/n)*h[j]+sin(i*tau/n)*v[j]) for j in range(3)) for i in range(n)]
            if last:
                for i in range(n):face((last[i-1],last[i],ring[i],ring[i-1]),col)
            else:
                for i in range(2,n):face((ring[0],ring[i],ring[i-1]),col)
            last=ring
        for i in range(2,n):face((last[0],last[i-1],last[i]),col)
    # Weight shifted over one leg. The hem hides the hip junction on either stride.
    for s in (-1,1):
        ankle=s*rng.uniform(.092,.123)
        fy=stride*side*s
        knee=.5*(ankle+.091*s+shift)
        ky=.47*fy-.043
        loft([(ankle,fy,.129,.039,.041),(ankle,fy,.191,.045,.048),
              (knee,.77*fy-.014,.318,.069,.076),(knee,ky,.442,.063,.073),
              (knee,ky-.009,.497,.072,.081),(.09*s+shift,.006,.78,.093,.10),
              (.089*s+shift,.002,.92,.090,.102)],pants,8,top=False,bottom=False)
        loft([(ankle,fy-.047,0,.062,.134),(ankle,fy-.047,.029,.067,.137),
              (ankle,fy-.047,.039,.066,.134),(ankle,fy-.043,.075,.066,.133),
              (ankle,fy-.004,.122,.059,.078),(ankle,fy,.171,.064,.072),
              (ankle,fy,.181,.066,.073)],('24232b','827365',boot,boot,boot,_tint(boot,1.24)),10,yaw=s*.086)
    hem=rng.choice((.622,.69,.80,.846))
    waist=rng.uniform(.173,.196)
    loft([(shift,.011,hem,.219,.159),(shift,.011,hem+.026,.22,.16),
          (shift,.006,.89,.206,.153),(shift,-.009,1.055,waist,.141),
          (shift,-pitch*.65,1.236,.201,.152),(shift,-pitch,1.356,.209,.137),
          (shift,-pitch,1.396,.177,.117),(shift,-pitch,1.43,.10,.087)],
         (trim,shell,shell,shell,shell,shell,shell),12)
    # Placket and inseam pocket flaps follow the changing slope of the coat.
    for ya,za,yb,zb in ((-.146,hem,-.146,.89),(-.146,.89,-.149,1.055),
                         (-.149,1.055,-pitch*.65-.151,1.236),(-pitch*.65-.151,1.236,-pitch-.135,1.356)):
        tube((shift,ya,za),(shift,yb,zb),.007,trim,4)
    for s in (-1,1):
        tube((shift+.141*s,-.107,.934),(shift+.099*s,-.132,.836),.012,trim,4)
    # Head rotates slightly away from the torso; scarf reaches the chin.
    hx=shift+.005;hy=-pitch-.034
    yaw=swing if mode!=2 else -.14*side
    nod=.24 if mode==2 else .065 if mode==1 else .0
    def H(x,y,z):
        y,z=y*cos(nod)-(z-1.529)*sin(nod),1.529+y*sin(nod)+(z-1.529)*cos(nod)
        return hx+x*cos(yaw)-y*sin(yaw),hy+x*sin(yaw)+y*cos(yaw),z
    def capsection(seq,c,n=12,**opts):
        loft([(*H(x,y,z),w,d) for x,y,z,w,d in seq],c,n,yaw=yaw,**opts)
    capsection([(0,0,1.39,.063,.06),(0,0,1.478,.064,.06)],skin,8,top=False,bottom=False)
    capsection([(0,-.032,1.448,.031,.047),(0,-.018,1.478,.063,.074),
                (0,-.006,1.524,.084,.095),(0,-.001,1.569,.085,.097),
                (0,0,1.607,.085,.094),(0,0,1.646,.068,.079)],skin,12,top=False)
    capsection([(0,.045,1.482,.065,.048),(0,.042,1.545,.087,.064),
                (0,.022,1.601,.091,.081),(0,.006,1.654,.074,.086)],hair,10)
    for s in (-1,1):
        capsection([(.077*s,.021,1.477,.011,.021),(.083*s,.011,1.546,.014,.03),(.075*s,.003,1.611,.015,.034)],hair,6,top=False)
        # Narrow brows and lash line, deliberately subtle at human viewing distance.
        for z,col in ((1.551,'58413c'),(1.567,hair)):
            tube(H(.015*s,-.096,z),H(.054*s,-.079,z+.001),.0028,col,4)
    tube(H(-.019,-.103,1.493),H(.019,-.103,1.493),.0017,_tint(skin,.74),4)
    nose=H(0,-.115,1.517)
    for s in (-1,1):
        face([H(0,-.094,1.557),H(.014*s,-.096,1.513),nose][::-s],_tint(skin,.94))
    capsection([(0,0,1.582,.103,.118),(0,.003,1.626,.106,.122),
                (0,.003,1.633,.098,.114),(.002,.012,1.678,.091,.097),
                (.008,.022,1.712,.063,.063),(.011,.025,1.738,.024,.025)],
               (_tint(cap,.88),_tint(cap,1.13),cap,cap,cap),12)
    loft([(shift,-pitch,1.34,.122,.132),(shift,-pitch-.019,1.379,.153,.155),
          (shift,-pitch-.025,1.410,.15,.167),(shift,-pitch-.03,1.424,.132,.152),
          (shift,-pitch-.037,1.446,.143,.156),(shift,-pitch-.038,1.485,.113,.125)],
         (_tint(scarf,.80),scarf,_tint(scarf,.79),scarf,_tint(scarf,.95)),12)
    if mode in (0,3):
        x=shift+.069*side
        loft([(x,-.177,1.132,.048,.017),(x,-.181,1.161,.045,.017),
              (x,-.182,1.178,.046,.016),(x,-pitch-.154,1.361,.046,.020),
              (x,-pitch-.144,1.421,.053,.023)],(scarf,cap,scarf,scarf),6)
    # Mitten and sleeves. Elbows on each side have independent flexion.
    for s in (-1,1):
        sh=(shift+s*.198,-pitch+.023*s*side,1.34)
        outer=s==side
        if mode==0 and outer:
            elbow=(shift+s*.248,-.006,.998);wrist=(shift+s*.267,-.069,.755)
        elif mode==1 or (mode==2 and outer):
            elbow=(shift+s*.247,-.082,1.051);wrist=(shift+s*.075,-.314,1.161 if mode==1 else 1.107)
        elif mode==3 and outer:
            elbow=(shift+s*.239,-.068,1.031);wrist=(shift+s*.138,-.195,1.211)
        else:
            elbow=(shift+s*.243,.016,1.067);wrist=(shift+s*.153,-.139,.93)
        sleeve(sh,elbow,[(-.15,.038),(-.103,.062),(-.02,.078),(.28,.081),(.79,.071),(1.09,.060)],shell)
        sleeve(elbow,wrist,[(-.10,.062),(.21,.073),(.81,.063),(1,.052)],shell)
        sleeve(elbow,wrist,[(.88,.065),(1.01,.054)],trim)
        if mode==0 and outer:
            hand=_move(wrist,(0,-.02,-.081))
        elif mode==1 or (mode==2 and outer):
            hand=_move(wrist,(-s*.057,-.029,.016))
        elif mode==3 and outer:
            hand=_move(wrist,(-s*.037,0,.069))
        else:
            hand=_move(wrist,(-s*.037,.005,-.043))
        sleeve(wrist,hand,[(-.17,.033),(.50,.046),(1.0,.031),(1.16,.016)],glove,7)
        if outer and mode==0:
            x,y,z=hand
            paper=rng.choice(('9a7755','a8a9a2','836154'))
            for off in (-.042,.042):
                for end in (-.083,.083):
                    tube((x+off,y+end,z-.129),(x,y,z+.019),.005,'56463b',4)
            box(x,y,z-.264,.13,.307,.285,paper)
            box(x,y,z-.123,.135,.31,.021,_tint(paper,1.20))
            box(x,y,z-.112,.096,.288,.006,'453834')
    if mode==1:
        loft([(shift,-.322,1.098,.035,.035),(shift,-.322,1.21,.046,.046),
              (shift,-.322,1.211,.052,.052),(shift,-.322,1.228,.05,.05)],('bf9667','353339','353339'),10)
    if mode==2:
        box(shift,-.336,1.174,.077,.019,.133,'242733')
    if mode==3:
        x=shift-side*.21
        for a,b in (((shift+side*.139,-pitch,1.402),(shift+side*.075,-.191,1.239)),
                    ((shift+side*.075,-.191,1.239),(x,-.125,.842)),
                    ((shift+side*.139,-pitch,1.402),(shift+side*.066,.137,1.185)),
                    ((shift+side*.066,.137,1.185),(x,.126,.831))):
            tube(a,b,.016,glove,5)
        box(x,-.027,.78,.118,.293,.249,boot)
        box(x,-.027,.873,.132,.304,.092,_tint(boot,1.13))
        box(x-.07*side,-.037,.819,.017,.062,.062,glove)
