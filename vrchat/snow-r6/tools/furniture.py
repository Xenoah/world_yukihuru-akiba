"""Bespoke street furniture, right-handed x east, y depth, z height, unit m.
Each local origin lies on the ground at the centre. Attach dynamic triggers,
point lights and colliders at the placement level, independent of this geometry.
"""
from math import cos, sin, tau

def vending(g,index=0):
    """1.1m vending cabinet, door and projecting purchase buttons. Printed front D."""
    i=index%4
    shell=('d9d4c6','cedadc','d3d5d6','e2dbca')[i]
    edge=('bb482e','2e7784','484e62','be6138')[i]
    light=('ffbd6a','9cebef','efd6bd','ffd991')[i]
    B=g.box
    B(0,.015,.96,1.10,.75,1.82,shell)
    B(0,.017,.064,1.01,.70,.12,'222734')
    B(0,-.367,.945,1.085,.03,1.80,'293442')
    g.sign(0,-.384,.95,1.04,1.76,'D',i,1.5)
    B(0,.014,1.879,1.10,.752,.042,'e0e9ed')
    for side in (-1,1):
        B(.534*side,-.377,.95,.028,.035,1.77,edge)
        B(.472*side,-.386,1.346,.012,.006,.831,light,1.75)
        B(.536*side,.007,.089,.019,.65,.135,'485461')
    # Aligned with shelf rows on the inset 304 × 496 px texture.
    for row in range(3):
        for j in range(8):
            B((j-3.5)*.104,-.391,.07+(.492+.15*row)*1.76,.061,.012,.014,light,.72)
    B(0,-.39,.07+.18*1.76,.749,.02,.022,'48525d')
    B(.229,-.391,.07+.33*1.76,.023,.014,.062,'c8ced0')
    B(0,-.389,.07+.956*1.76,.875,.009,.013,light,1.8)


def condenser(g):
    """0.84 × 0.35 × 0.65m compact heat exchanger with fan guard and pipe ports."""
    B=g.box
    B(0,.012,.343,.84,.32,.604,'c0c8c7')
    for x in (-.26,.26):B(x,0,.028,.089,.325,.056,'70818b')
    B(0,.005,.638,.84,.34,.024,'e6ecf1')
    B(-.107,-.15,.343,.558,.009,.536,'3c4651')
    cx=-.107;cz=.343
    # Faceted grille with shadowed blades and radial spokes.
    def disk(r,y,col):
        for j in range(16):
            a=tau*j/16;b=tau*(j+1)/16
            g.face([(cx,y,cz),(cx+r*cos(a),y,cz+r*sin(a)),(cx+r*cos(b),y,cz+r*sin(b))],col)
    disk(.252,-.156,'1e2730')
    for j in range(5):
        a=tau*j/5
        g.face([(cx+r*cos(a+t),-.157,cz+r*sin(a+t)) for r,t in ((.034,-.15),(.223,.15),(.201,.80),(.04,.87))],'495564')
    for j in range(16):
        a=tau*j/16;b=tau*(j+1)/16
        g.face([(cx+r*cos(t),-.161,cz+r*sin(t)) for t,r in ((a,.237),(a,.255),(b,.255),(b,.237))],'88989f')
    for j in range(-7,8):
        z=j*.031
        B(cx,-.165,cz+z,2*(.237**2-z*z)**.5,.006,.006,'a7b2b7')
    disk(.043,-.171,'81909a')
    B(.203,-.155,.34,.008,.012,.535,'505861')
    for j in range(6):B(.30,-.154,.18+j*.04,.136,.012,.011,'344451')
    B(.286,-.153,.531,.106,.01,.054,'91a2ac')
    for z in (.19,.27):B(.408,.074,z,.022,.08,.046,'767f83')


def traffic(g):
    """Shielded two-lens pedestrian signal; passive illuminated walking symbol."""
    B=g.box
    g.rod((0,.09,0),(0,.09,4.18),.064,'65717d',sides=10)
    g.rod((0,.09,.01),(0,.09,.57),.093,'424e5a',sides=10)
    B(0,.09,4.185,.133,.133,.035,'b2b8bd')
    for z in (3.14,3.88):B(0,.01,z,.148,.228,.071,'adb5bd')
    B(0,-.08,3.50,.478,.20,.882,'7b8c91')
    B(0,-.185,3.50,.444,.028,.842,'1b232a')
    for z in (3.298,3.702):
        B(0,-.201,z,.356,.012,.356,'0d191e')
        B(0,-.273,z+.181,.407,.171,.022,'495761')
        for x in (-.194,.194):B(x,-.26,z+.113,.018,.148,.116,'333f4a')
    # Abstract stick figures drawn from geometric strokes, no proprietary icon.
    for z,walking in ((3.298,True),(3.702,False)):
        col,em=('56f8cd',2.65) if walking else ('693838',.05)
        B(-.014 if walking else 0,-.211,z+.112,.052,.01,.052,col,em)
        if walking:
            strokes=[((-.007,.072),(.008,-.022)),((0,.055),(-.085,-.003)),((.006,.055),(.077,.014)),((.008,-.022),(-.067,-.13)),((.008,-.022),(.075,-.13))]
        else:
            strokes=[((0,.072),(0,-.032)),((-.019,.061),(-.055,-.036)),((.019,.061),(.055,-.036)),((-.015,-.026),(-.022,-.13)),((.015,-.026),(.022,-.13))]
        for (a,b),(c,d) in strokes:
            g.rod((a,-.217,z+b),(c,-.217,z+d),.021 if a==0 or a==-.007 else .016,col,em,sides=4)
    B(0,-.006,1.064,.146,.121,.218,'d6a84b')
    B(0,-.071,1.074,.081,.019,.082,'353d44')


def pole(g):
    """10m concrete service pole with two crossarms, isolators and transformers."""
    B=g.box
    def post(x,y,z0,z1,r,col,n=8):
        g.rod((x,y,z0),(x,y,z1),r,col,sides=n)
    post(0,0,0,5,.205,'787e85',12)
    post(0,0,4.97,9.95,.168,'8d969e',12)
    post(0,0,0,.26,.231,'49515a',12)
    post(0,0,.25,1.25,.216,'232c32',12)
    for z in (.332,.62,.908,1.196):post(0,0,z,z+.098,.218,'dfae50',12)
    B(0,-.204,1.985,.16,.03,.25,'61768b')
    for z in (2.5,4.85,6.04,7.25,7.89,9.37):post(0,0,z,z+.07,.209 if z<5 else .18,'424b58',10)
    for x in (-.315,.315):
        B(x,-.24,6.048,.53,.129,.064,'384450')
        post(x,-.294,6.08,7.03,.198,'5c6e80',10)
        for z in (6.105,6.965):post(x,-.294,z,z+.07,.225,'89939c',10)
        B(x,-.294,7.037,.338,.335,.019,'69717a')
        for off in (-.089,.089):post(x+off,-.28,7.04,7.227,.043,'b5b4a9',6)
        g.rod((x,-.294,6.04),(0,0,5.46),.024,'4b5a66',sides=5)
        g.rod((x,-.28,7.22),(x*1.96,-.2,7.88),.014,'252d36',sides=5)
    for z,reach,depth in ((9.65,.95,-.25),(8.10,.59,-.20)):
        B(0,depth,z-.223,2*reach+.27,.105,.103,'536273')
        for x in (-reach,0,reach):
            if not x and reach<.9:continue
            post(x,depth,z-.185,z+.013,.045,'c0d1d6',6)
            for dz in (-.122,-.055):post(x,depth,z+dz,z+dz+.023,.078,'c1d4d9',6)
        for x in (-.78*reach,.78*reach):
            g.rod((x,depth,z-.26),(0,0,z-.91),.022,'526572',sides=5)
    for i in range(7):
        side=1 if i%2 else -1
        g.rod((.17*side,0,2.75+.36*i),(.36*side,0,2.75+.36*i),.014,'596768',sides=5)


def bike(g):
    """Side-on step-through city cycle with metal basket, amber reflectors and stand."""
    B=g.box
    def tube(a,b,r=.018,col='6c848a',n=5):
        g.rod(a,b,r,col,sides=n)
    rim='a4b3bc';tyre='212932';frame='467674'
    for cx in (-.534,.534):
        def point(angle,r=.325,y=0):
            return (cx+r*cos(angle),y,.343+r*sin(angle))
        for k in range(20):
            a,b=tau*k/20,tau*(k+1)/20
            tube(point(a),point(b),.019,tyre,5)
            # Narrow inner rim visible from both sides.
            for side in (-1,1):
                corners=[point(t,r,.009*side) for t,r in ((a,.292),(a,.311),(b,.311),(b,.292))]
                g.face(corners if side<0 else corners[::-1],rim)
        for k in range(5):tube(point(tau*k/10,.3),point(tau*k/10+tau/2,.3),.0028,rim,3)
        tube((cx,-.06,.343),(cx,.06,.343),.028,'59656a',6)
        B(cx+.185,0,.368,.049,.018,.018,'dda23f')
    # Truss and front fork, drive guard, crank and pedal.
    for y in (-.045,.045):
        tube((-.534,y,.343),(-.391,0,.774),.016,frame)
        tube((.534,y,.343),(.166,0,.652),.013,frame)
        tube((.534,y,.343),(.042,y,.298),.013,frame)
    tube((.042,0,.298),(.193,0,.773),.026,frame,6)
    tube((.174,0,.7),(.227,0,.886),.017,rim)
    tube((.123,0,.515),(-.079,0,.466),.019,frame)
    tube((-.079,0,.466),(-.386,0,.82),.019,frame)
    tube((.042,0,.298),(-.393,0,.707),.024,frame)
    tube((-.395,0,.745),(-.34,0,1.029),.023,rim)
    tube((-.34,-.221,1.029),(-.34,.221,1.029),.014,rim)
    for y in (-.221,.221):tube((-.34,y,1.029),(-.215,y,1.01),.021,tyre)
    B(.201,0,.892,.218,.134,.053,'5e433c')
    B(.308,-.061,.337,.518,.028,.08,'90a1a3')
    tube((.042,-.077,.305),(.127,-.087,.191),.013,'545e66')
    B(.127,-.09,.19,.061,.109,.024,tyre)
    tube((.425,-.032,.313),(.526,-.188,.008),.011,'617277')
    B(.524,0,.725,.42,.138,.035,'707f84')
    B(.738,0,.719,.025,.07,.037,'d54732')
    tube((.534,-.044,.36),(.658,-.044,.721),.012,'59696f')
    B(-.583,0,.747,.289,.261,.021,'6e777b')
    # Mesh basket, open above.
    for z in (.837,.963):
        for y in (-.138,.138):B(-.583,y,z,.302,.009,.011,rim)
        for x in (-.733,-.433):B(x,0,z,.009,.286,.011,rim)
    for x in (-.724,-.628,-.534,-.442):
        for side in (-1,1):tube((x,.124*side,.747),(x,.138*side,.963),.005,'74868c',4)
