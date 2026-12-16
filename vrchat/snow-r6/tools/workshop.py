"""Small original electronics demonstrations. Shop-local X across, Y into the bay.
All tabletop equipment lives inside its desk footprint. Printed panels only use
the existing generic nouns and technical diagrams in the reviewed atlas.
"""
from math import sin, cos, pi
from random import Random

INK='182532'
DARK='29394a'
METAL='85929a'
WHITE='ede6cf'
GLASS='111c2b'
GOLD='ffc274'
TEAL='57e9cb'

def _circle(f,x,y,z,r,c,e=0,n=8):
    rim=[(x+r*cos(i*2*pi/n),y,z+r*sin(i*2*pi/n)) for i in range(n)]
    for i in range(1,n-1):
        f.face([rim[0],rim[i],rim[i+1]],c,e)

def _lead(f,nodes,c,r=.008):
    for a,b in zip(nodes,nodes[1:]):
        f.rod(a,b,r,c,sides=4)

def _board(f,hero):
    # Low-profile controller laid out on a ruled rubber bench mat.
    f=f.at(0,0,-.011)
    f.box(0,0,.022,.33,.19,.022,'116b5c')
    for i in range(7):
        x=(i-3)*.042
        f.pad(x,-.082,.034,.026,.014,'d5b361',.18)
        f.pad(x,-.047,.034,.005,.058,'b2c17b')
    f.box(-.019,.019,.052,.117,.084,.036,'1d2b33')
    f.box(.107,.015,.055,.062,.094,.042,'c1c8c2')
    for n in range(4):
        f.pad(.095+n*.009,-.039,.036,.003,.016,'dfdbaf')
    if hero:
        for n in range(2):
            f.box(-.128,-.034+.078*n,.065,.041,.048,.063,'263f61')
            f.pad(-.128,-.034+.078*n,.097,.034,.033,'b6c1c2')
        for n in range(8):
            x=-.066+n*.014
            for y in (-.033,.071):
                f.pad(x,y,.038,.008,.02,'b6c1cd')
        f.pad(-.043,.037,.071,.018,.011,'b7b9ac')

def _bench(f,w,tone,trim,primary):
    # Table origin is at the top of the work surface, 1.02 m above local zero.
    f.box(0,0,-.038,w,.792,.076,trim)
    f.box(0,0,-.493,w-.086,.715,.813,'344255')
    f.panel(0,-.399,-.037,w-.025,.039,'c3d5d9')
    f.box(0,-.361,-.735,w-.14,.022,.043,tone,1.08)
    # Cabinet face and recessed handles.
    for j in (-1,1):
        f.panel(j*w*.24,-.363,-.413,w*.448,.55,'25303b')
        for i in range(3):
            z=-.222-.18*i
            f.panel(j*w*.24,-.367,z,w*.435,.166,trim if i==0 else METAL)
            f.panel(j*w*.24,-.371,z+.028,.21,.029,INK)
            f.panel(j*w*.24-.164,-.372,z-.047,.058,.019,tone,.45)
    f.pad(0,-.008,.003,w-.052,.72,'233846')
    # Foot-level light reflected on a thin strip of lino.
    for j,c in enumerate(('696460','78756b','99907b','bdad83')):
        f.pad(0,-.54+.047*j,-.891,w-.09-j*.026,.045,c,.08+j*.047)
    # Player barrier for the complete island, including the equipment.
    top=.879 if primary else 1.353
    f.collide(0,0,(top-.899)*.5,w,.797,top+.899)

def _scope(f,acc,mode,hero):
    # Recessed test screen, signal graticule, waveform, rotary controls, signal lead.
    body=['a6a7a7','7a8d8f','beaa8c'][mode%3]
    f.box(0,0,.222,.598,.30,.404,body)
    f.box(0,0,.013,.54,.271,.026,INK)
    f.panel(0,-.152,.218,.567,.353,'445060')
    f.panel(-.079,-.155,.224,.362,.29,'101b26')
    f.panel(-.079,-.158,.224,.331,.261,'19454d',.22)
    for i in range(7):
        f.panel(-.079+(i-3)*.046,-.16,.224,.002,.255,'417a80',.28)
    for i in range(5):
        f.panel(-.079,-.161,.224+(i-2)*.05,.33,.002,'487e7f',.3)
    last=None
    for i in range(25):
        x=-.24+.32*i/24
        z=.223+.083*sin(i*pi/6+mode)*(.74+.25*cos(i*pi/5))
        if mode%3==2: z=.216+(.065 if i%12<6 else -.065)
        if last:
            a,b=last
            f.face([(a,-.163,b-.004),(x,-.163,z-.004),(x,-.163,z+.004),(a,-.163,b+.004)],TEAL,1.75)
        last=x,z
    for k in range(3):
        for j in range(2):
            x=.151+j*.083;z=.127+k*.09
            _circle(f,x,-.159,z,.033,'142837')
            _circle(f,x,-.161,z,.022,'d3d5bd' if j or k else acc,.21)
            f.panel(x+.004,-.164,z+.013,.005,.018,INK)
    for j in range(3):
        f.panel(.145+j*.049,-.16,.362,.031,.013,acc if j==0 else '99b8bd',.56)
    _lead(f,[(.15,-.167,.129),(.116,-.2,.047),(-.10,-.211,.018),(-.21,-.273,.016),(-.267,-.327,.014)],'fc8753')
    if hero:
        for j in range(6):
            f.pad(-.135+j*.054,.029,.425,.019,.16,'31444a')
        f.panel(-.066,-.159,.058,.28,.011,'141c21')
        for x in [-.238,.058]:
            f.panel(x,-.16,.061,.016,.016,'f8cf49',1.2)

def _solder(f,hero):
    # Ceramic iron rest, temperature control, grounded cable and a blank custom board.
    f.box(-.159,.041,.106,.212,.232,.202,'324d62')
    f.panel(-.159,-.078,.106,.178,.153,INK)
    f.panel(-.159,-.081,.152,.12,.034,'d75b36',1.3)
    _circle(f,-.159,-.083,.083,.043,'8ba4ac')
    f.box(.121,.035,.027,.199,.202,.047,'cda75e')
    f.box(.117,.055,.087,.109,.074,.13,'3c474f')
    _lead(f,[(.097,.035,.113),(.102,.063,.17),(.173,.096,.251)],'a6b1be',.032)
    f.rod((.159,.093,.236),(.261,.151,.337),.027,'126f91',sides=6)
    _lead(f,[(.26,.15,.334),(.315,.138,.284),(.314,.061,.089),(.29,-.073,.017),(-.012,-.128,.016),(-.076,-.083,.067)],'303846')
    if hero:
        f.box(.182,-.017,.055,.06,.062,.015,'edbe57')
        f.rod((-.037,.121,.075),(.026,.121,.075),.05,'939ead',sides=10)
        for x in [-.027,.015]:
            f.rod((x,.121,.075),(x+.009,.121,.075),.065,'db974b',sides=10)

def _audio(f,c):
    # Nearfield speaker pair and a discrete amplifier.
    for side in (-1,1):
        x=side*.207
        f.box(x,0,.219,.18,.261,.425,'91694f')
        f.panel(x,-.133,.221,.159,.392,INK)
        for z,r in [(.158,.076),(.332,.04)]:
            for i,t in enumerate([1,.86,.65,.38]):
                _circle(f,x,-.136-.002*i,z,r*t,[METAL,GLASS,'3e4556','c9b391'][i],.08,10)
    f.box(0,-.038,.088,.218,.285,.161,'b1afa0')
    f.panel(0,-.184,.112,.194,.036,INK)
    for i in range(6):
        f.panel(-.068+.026*i,-.188,.112,.016,.018,c,.83)
    for x in [-.058,.058]:
        _circle(f,x,-.184,.053,.021,INK)

def _parts(f,c,kind):
    # Presentation board holder above a half-height drawer display.
    f.box(0,.086,.293,.529,.117,.572,'263444')
    f.sign(0,.025,.308,.497,.493,'S',kind,.61)
    f.box(0,-.113,.085,.56,.316,.16,'a2a397')
    f.panel(0,-.274,.081,.534,.123,'31465a')
    for x in range(5):
        dx=.1*(x-2)
        f.box(dx,-.11,.206,.082,.207,.079,'273940')
        f.pad(dx,-.11,.248,.069,.187,c if x%2 else GOLD,.36)
        f.panel(dx,-.277,.091,.071,.017,c,.14)

def _lamp(f,w,c,deep):
    # Rigid shelf light, steady diffuser and vertical rear cable harness.
    for s in (-1,1):
        x=s*(w/2-.05)
        f.box(x,.339,.423,.044,.051,.845,INK)
        f.box(x,.093,.85,.05,.55,.037,METAL)
    f.box(0,-.152,.842,w-.037,.123,.073,'354558')
    f.box(0,-.158,.799,w-.113,.089,.015,'ffe7b9',1.63)
    f.panel(0,-.217,.852,w-.119,.027,c,.74)
    if deep:
        # Pair of braided signal lines behind the shelf.
        for z,cc in [(.674,'be6046'),(.617,'485666')]:
            _lead(f,[(-w*.45,.317,z),(-w*.25,.311,z-.08),(0,.311,z-.11),(w*.27,.311,z-.076),(w*.45,.317,z)],cc,.012)

def _finish(g,w,depth,i,c,header,inset):
    # Floor joints, inset entrance mat and worn perimeter. Follow the stepped
    # return in the left wall without placing a floor across the property line.
    n=max(6,round(w/.62));k=max(5,round(depth/.62))
    split,dx=inset
    lino=('978e85','818d95','859b99','a39984')[i%4]
    if dx:
        g.pad(0,(split+.085)/2,.122,w-.19,split-.085,lino)
        g.pad(dx*.5,(split+depth-.085)/2,.122,w-.19-dx,depth-split-.085,lino)
    else:g.pad(0,depth*.5,.122,w-.19,depth-.17,lino)
    for j in range(1,n):
        x=(j/n-.5)*w
        end=split if x < -w/2+dx+.1 else depth
        g.pad(x,end*.5,.124,.011,end-.25,'5b626d')
    for j in range(1,k):
        y=j*depth/k
        offset=dx if y>=split else 0
        g.pad(offset*.5,y,.125,w-.22-offset,.009,'585d68')
    g.pad(0,.413,.128,2.14,.784,'26333d')
    for j in range(12):
        g.pad(0,.088+.058*j,.131,2.04,.025,'3e4a58')
    for side in [-1,1]:
        g.pad(side*.991,.413,.134,.021,.741,c,.31)
        g.pad(side*1.115,depth*.51,.129,.022,depth-1.985,'c7c4ac')
    # Ceiling grilles, narrow track joints and a paired trunk with pipe clips.
    for j in range(1,k):
        y=j*depth/k
        left=-.44*w+(dx if y>=split else 0)
        g.face([(left,y-.008,3.072),(left,y+.008,3.072),(.44*w,y+.008,3.072),(.44*w,y-.008,3.072)],'525a63')
    for x,c0 in [(-.497,'49525d'),(-.414,'9ba1a1')]:
        g.rod((x,.113,3.019),(x,depth-.175,3.019),.032,c0,sides=5)
    for y in [.28,depth*.49,depth-.35]:
        g.box(-.457,y,3.032,.214,.048,.083,'353e46')
    g.box(.597,depth*.54,3.034,.58,.52,.074,METAL)
    for j in range(9):
        g.face([(.36,depth*.54-.207+.049*j,2.993),(.36,depth*.54-.183+.049*j,2.993),(.833,depth*.54-.183+.049*j,2.993),(.833,depth*.54-.207+.049*j,2.993)],INK)
    # Keep headroom under the sign greater than 2.25 m above the floor.
    for x in [-.79,.79]:g.box(x,1.052,2.969,.024,.03,.211,METAL)
    g.box(0,1.052,2.628,1.992,.098,.491,INK)
    g.sign(0,.999,2.628,1.928,.449,'H',header,.85)
    g.collide(0,1.052,2.628,1.992,.098,.491)

def detail(g,w,depth,i,*,front=None,header=6,inset=None,stock=None):
    """Called from blocks.store after walls, front counters and shelf runs."""
    hero=i==98
    rng=Random(4407+i)
    trim=rng.choice(['8d7663','956e58','517281','586270','3b7673'])
    c=('7ce4da','ffbf76','ffa07b','9ad9ff','eedf9d','ef9885','faa66d')[i%7]
    _finish(g,w,depth,i,c,header,inset or (depth,0))
    depth=front or depth
    # Front endcaps end at y=.54. Rear shelves project .755 m into the bay.
    # Worktops span 1.285 <= |x| <= w/2-1.255. The centre line stays open.
    span=min(1.896,w*.5-2.54)
    if span<.96:return
    for side in [-1,1]:
        primary=side==(-1 if i%2==0 else 1)
        y=depth*(.428 if primary else .58)
        if depth<=4:y=depth*.51
        f=g.at(side*(1.285+span/2),y,1.019)
        _bench(f,span,c,trim,primary)
        if stock and stock(f,span,primary,c,i):
            if primary:_lamp(f,span,c,False)
        elif primary:
            _lamp(f,span,c,hero)
            mode=0 if hero else (i//2)%4
            q=f.at(-.367 if span>=1.5 else 0,.079,.003)
            if mode==0:_scope(q,c,i,hero)
            elif mode==1:_audio(q,c)
            elif mode==2:_solder(q,False)
            else:_parts(q,c,5)
            if span>=1.5:
                a=f.at(.356,.082,.003)
                if mode==0:_solder(a,hero)
                elif mode==1:_parts(a,c,7)
                elif mode==2:_scope(a,c,i,False)
                else:_parts(a,c,2)
                if mode==0:_board(f.at(.374,-.253,.003),hero)
        else:
            a=f.at(.356 if span>=1.5 else 0,.056,.003)
            kind=(0,1,2,3,5,6,7)[i%7]
            _parts(a,c,kind)
            if span>=1.5:
                k=f.at(-.366,.068,.003)
                if hero:_audio(k,c)
                elif i%2:_board(k,False)
                else:_parts(k,c,(kind+1)%8)
            if hero:_lamp(f,span,c,True)
            _cable_display(f,span,c,hero)
        _pendant(f,span,side,c,hero)

def _pendant(f,w,side,c,hero):
    # The existing parallel ceiling lights are at ±.24 times the storefront width.
    # Pendants run inboard of both, at ±1.54 m in all stores.
    p=f.at(-side*(w/2-.255),-.016,0)
    p.rod((0,0,2.052),(0,0,1.414),.011,INK,sides=4)
    p.box(0,0,1.422,.074,.074,.129,INK)
    n=10 if hero else 8
    for j in range(n):
        a,b=2*pi*j/n,2*pi*(j+1)/n
        p.face([(.179*cos(a),.179*sin(a),1.228),(.179*cos(b),.179*sin(b),1.228),
                (.063*cos(b),.063*sin(b),1.379),(.063*cos(a),.063*sin(a),1.379)],
                c if side<0 else '75614e',.085)
        p.face([(0,0,1.232),(.174*cos(b),.174*sin(b),1.232),(.174*cos(a),.174*sin(a),1.232)],
               'ffdea2',1.45)
    p.box(0,0,1.209,.089,.089,.046,'fff4bc',1.44)

def _cable_display(f,w,c,hero):
    # Standing cable sample rack. Top beam stays below the overhead lighting.
    for side in (-1,1):
        f.box(side*(w/2-.13),.286,.67,.033,.033,1.339,INK)
    f.box(0,.289,1.326,w-.19,.055,.054,'a8b3ba')
    colors=[c,'e3784c','284d69','d8b96e','a3ad9e','cc5948']
    nc=6 if hero else 4
    pitch=(w-.39)/nc
    for q in range(nc):
        x=(q-(nc-1)*.5)*pitch
        z=.905+((q*7)%3)*.047
        a=pitch*.29
        _lead(f,[(x-a,.257,1.329),(x-a,.227,z+.079),(x-a*.66,.211,z+.013),
                 (x,.205,z),(x+a*.66,.211,z+.013),(x+a,.227,z+.079),(x+a,.257,1.329)],colors[q],.013)
        f.panel(x,.258,1.325,pitch*.49,.035,colors[q],.25)
    if hero:
        # Vertical service strip with paired visible terminal covers,
        # enamel panel seams and coloured pilot lamps.
        for s in (-1,1):
            p=f.at(s*(w*.5-.123),-.232,.002)
            p.box(0,.103,.173,.117,.36,.341,'304357')
            p.panel(0,-.082,.162,.092,.296,'b4b9ad')
            for k in range(3):
                for x in [-.021,.021]:p.panel(x,-.085,.058+k*.08,.01,.037,'152336')
            _circle(p,0,-.086,.276,.019,'c15836',1.2)
            for k in range(3):p.pad(0,.048+k*.064,.346,.082,.017,INK)
            _lead(p,[(0,.273,.249),(0,.346,.198),(.038*s,.464,.179),(.038*s,.467,.013)],DARK,.009)
