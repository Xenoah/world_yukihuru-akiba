"""Three original storefront systems in shop-local metres, positive Y into the room.

The nine new interiors honour the same unobstructed floor paths as before. Every
low object remains inside the footprint of a display or a wall rack. The motifs
are ordinary descriptions of goods and services, with no business names.
"""
from pathlib import Path
import json, math
from math import sin,cos,pi
from functools import lru_cache
from random import Random
from mesh import ROOT, D
from retail_venues import PROGRAM
from workshop import _circle,_lead

PAPER='fff1d3'
INK='151d30'
METAL='a4a9b4'
BRASS='dbab64'
RED='dc4032'
GOLD='ffdf53'
# wall, case, accent, recess, lamp, unused legacy atlas slot
THEMES={
 43: ('ac6389','fcdcc7','ff92b9','522942','ffdab5',()),
 191:('527e83','ffe0aa','65dfca','173844','ffe4b9',()),
 200:('91414f','ffc884','ffafb7','451633','ffc899',()),
 183:('295579','7591ac','7dfef0','10263e','b9e6ff',()),
 224:('187066','93b8a0','8eff9e','113647','d6f4ef',()),
 247:('503567','b8a5ca','e798ff','232038','d3dbff',()),
 46: ('cb3a32','f5cc53','ffe957','6b252f','fff7d2',()),
 57: ('17645a','ffc043','fcfc7d','193636','fff2b7',()),
 106:('334e93','ffa15f','ffdf76','152d54','fffdda',())
}
WORDS=['メイドカフェ','中古パソコン','ディスカウント','ケーキ','紅茶','おかえりなさい','動作確認','買取','再生品','日用品','特価','均一']
TYPE=ROOT/'docs'/'StoreType.json'
def make():
    import waymark
    waymark.SOURCE=TYPE
    waymark.NAMES=WORDS
    waymark.make()
if __name__=='__main__':make()

@lru_cache(None)
def alphabet():
    labels=json.loads(TYPE.read_text(encoding='utf8'))['plates']
    assert list(labels)==WORDS
    return labels
def word(g,label,x,y,z,s,col=PAPER,e=.91):
    for t in alphabet()[label]:g.face([(x+u*s/.183,y,z+v*s/.183) for u,v in t],col,e)
def bow(g,x,y,z,s,col):
    for t in (-1,1):
        def pts(uv):return [(x+t*s*u,y,z+s*v) for u,v in uv][::t]
        g.face(pts([(0,0),(.91,-.45),(1,.47)]),col,.37)
        g.face(pts([(0,0),(.21,-.86),(.52,-.71),(.1,0)]),col,.29)
    _circle(g,x,y-.004,z,.19*s,BRASS,.64,8)
def heart(g,x,y,z,s,col,e=.5):
    # Split the heart on its vertical axis. No tessellation outside the concave notch.
    for t in (-1,1):
        side=[(0,.375),(.28,.689),(.61,.758),(.91,.586),(1,.26),(.934,-.055),(.73,-.349),(0,-.98)]
        for a,b in zip(side,side[1:]):
            g.face([(x+t*u*s,y,z+v*s) for u,v in [(0,0),a,b]][::-t],col,e)

def marquee(g,w,i):
    c,trim,neon,shade,light,_=THEMES[i]
    kind,label=PROGRAM[i]
    # Matte frame, double enamel reveal and warm edge lamps under the snow cap.
    g.box(0,-.21,4.25,w-.12,.43,1.46,shade)
    g.panel(0,-.44,4.25,w-.185,1.365,neon,.94)
    g.panel(0,-.448,4.25,w-.26,1.269,c,.43)
    g.panel(0,-.456,4.25,w-.36,1.157,shade if kind!='discount' else GOLD,.40)
    size=min(.911,(w-2.23)/len(label))
    word(g,label,0,-.464,4.25,size,INK if kind=='discount' else PAPER,.13 if kind=='discount' else 1.05)
    for sign in [-1,1]:
        x=sign*w*.398
        if kind=='maid':
            heart(g,x,-.47,4.29,.441,neon,1.18)
            bow(g,x,-.48,4.26,.252,shade)
        elif kind=='pc':
            # An abstract screen and an animated-looking, but steady, raster.
            g.panel(x,-.47,4.28,.81,.57,neon,1.48)
            g.panel(x,-.474,4.28,.71,.47,shade)
            g.panel(x,-.476,3.905,.489,.06,neon,1.18)
            g.panel(x,-.476,3.976,.063,.139,neon,1.18)
            for k in range(5):
                h=.092+((k*7)%5)*.052
                g.panel(x+.123*(k-2),-.478,4.11+h/2,.074,h,PAPER,.91)
        else:
            for k in range(3):
                u=x+(k-1)*.23
                g.face([(u-.15,-.47,3.83),(u+.004,-.47,3.83),(u+.18,-.47,4.67),(u+.026,-.47,4.67)],RED,.46)
    g.halo(0,-.49,4.14,w*1.26,3.12,neon,.145)
    g.light(0,-1.63,2.95,neon,1.01,6.05)
    if kind=='maid':
        n=int(w/.39)
        for j in range(n):
            x=(j+.5)*w/n-w*.5
            g.panel(x,-1.142,3.227,w/n,.228,trim if j%2 else c,.27)
            _circle(g,x,-1.146,3.117,w/n*.488,trim if j%2 else c,.27,10)
    if kind=='discount':
        for j in range(16):
            x=(j+.5)*(w-.14)/16-(w-.14)*.5
            g.face([(x,-1.13,2.822),(x+.226,-1.13,3.252),(x-.226,-1.13,3.252)],(GOLD,c,RED)[j%3],.41)

def ceiling(g,w,d,i):
    wall,trim,neon,shade,light,_=THEMES[i]
    kind=PROGRAM[i][0]
    # Carpet and boards, rubber laboratory floor, or cream tiles.
    base={'maid':'805142','pc':'475d69','discount':'b09c89'}[kind]
    g.pad(0,d/2,.122,w-.18,d-.18,base)
    n=max(8,round(w/(.256 if kind=='maid' else .652)))
    for j in range(1,n):
        g.pad(w*(j/n-.5),d*.5,.124,.01,d-.19,shade)
    for j in range(1,round(d/(1.9 if kind=='maid' else .652))):
        g.pad(0,j*d/round(d/(1.9 if kind=='maid' else .652)),.125,w-.19,.008,shade)
    g.pad(0,.37,.127,2.34,.61,shade)
    for s in (-1,1):
        g.pad(1.057*s,d*.5,.129,.042,d-.55,trim,.24)
    if kind=='maid':
        if i==200:
            for j in range(1,round(d/.624)-1):
                for s in (-1,1):
                    for k in range(5):
                        if (j+k)%2:g.pad(s*(1.45+.674*k),.64*j+.302,.126,.657,.618,trim,.12)
        g.pad(0,d*.5,.126,2.04,d-.77,shade,.08)
        for x in (-.948,.948):
            g.pad(x,d*.5,.127,.012,d-.89,BRASS,.18)
        g.pad(0,.341,.128,2.04,.15,trim,.18)
        for k in range(3):
            y=2.37+k*(d-4.01)/2
            f=g.at(0,y,2.533)
            f.rod((0,0,.135),(0,0,.54),.019,BRASS,sides=5)
            for j in range(6):
                a=j*pi/3
                x=.332*cos(a);v=.332*sin(a)
                _lead(f,[(0,0,.153),(x,v,-.038),(x,v,.018)],BRASS,.012)
                f.rod((x,v,.018),(x,v,.163),.041,light,2.07,6)
            f.box(0,0,.069,.089,.086,.208,BRASS)
            f.box(0,0,-.088,.059,.059,.106,light,1.32)
        for j in range(1,5):
            g.box(0,d*j/5,2.952,w-.15,.092,.095,shade)
    else:
        for j in range(max(1,int(d/2.33))):
            y=(j+.5)*d/int(d/2.33)
            g.box(0,y,2.951,1.97,.17,.077,shade)
            g.box(0,y,2.906,1.84,.098,.02,light,1.82)
        for j in range(7):g.box(0,(j+1)*d/8,3.021,w-.19,.043,.098,METAL)
    # Speaker mount is linked to the sound emitter in the shared venue record.
    g.box(0,d*.48,2.93,.056,.041,.283,INK)
    g.box(0,d*.48,2.68,.216,.185,.256,shade)
    _circle(g,0,d*.48-.098,2.69,.078,METAL,0,10)
    _circle(g,0,d*.48-.102,2.69,.057,INK,0,10)

def digit(g,x,y,z,number,s,col=INK):
    for k,ch in enumerate(str(number)):
        mask=[63,6,91,79,102,109,125,7,127,111][int(ch)]
        xx=x+(k-(len(str(number))-1)*.5)*.695*s
        for i,(u,v) in enumerate(((0,.467),(.238,.235),(.238,-.235),(0,-.467),(-.238,-.235),(-.238,.235),(0,0))):
            if mask & (1<<i):
                g.panel(xx+s*u,y,z+s*v,s*(.105 if u else .435),s*(.412 if u else .10),col,.08)
def roundtop(g,x,y,z,r,c,e=0,n=10):
    rim=[(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n),z) for i in range(n)]
    for j in range(1,n-1):g.face([rim[0],rim[j],rim[j+1]],c,e)
def tea(g,x,y,h):
    f=g.at(x,y,h)
    roundtop(f,0,0,.003,.104,PAPER,.14)
    f.rod((0,0,.004),(0,0,.09),.063,PAPER,.11,8)
    roundtop(f,0,0,.091,.064,BRASS,.17,8)
    roundtop(f,0,0,.092,.054,'6e3725',0,8)
    _lead(f,[(.053,0,.02),(.093,0,.028),(.099,0,.064),(.053,0,.079)],PAPER,.009)
def dessert(g,x,y,z,k):
    f=g.at(x,y,z)
    cream=('ffe0ba','fca4c4','8f5b47','d1db97')[k%4]
    roundtop(f,0,0,.004,.138,PAPER,.21,8)
    if k%2:
        f.rod((0,0,.006),(0,0,.167),.047,'dd947c',.13,6)
        f.rod((0,0,.153),(0,0,.217),.096,cream,.17,8)
        roundtop(f,0,0,.217,.097,PAPER,.11,8)
        f.box(0,0,.239,.054,.051,.05,RED,.24)
        _lead(f,[(.031,0,.192),(.102,.04,.362)],BRASS,.011)
    else:
        f.box(0,0,.061,.166,.142,.11,cream,.11)
        f.panel(0,-.072,.068,.165,.018,'a82e4b',.1)
        f.box(0,0,.128,.169,.148,.023,PAPER,.24)
        f.box(.032,0,.169,.044,.051,.059,RED,.18)

def tester(g,t):
    # Hinge, open screen, keyboard, tracking pad, grading sticker and test output.
    c=('76f7cb','7abdfa','e0b2fc')[t%3];case=(METAL,'626e7e',INK)[t%3]
    g.box(0,0,.016,.426,.273,.031,case)
    g.box(0,.127,.037,.347,.023,.024,INK)
    g.box(0,.141,.169,.417,.022,.248,INK)
    g.panel(0,.128,.169,.383,.215,'123655',.11)
    for j in range(6):
        h=.087+(.042*cos(t+j))
        g.panel((j-2.5)*.051,.124,.088+h/2,.031,h,c,.85)
    g.panel(0,.124,.251,.344,.012,PAPER,.39)
    for j in range(5):g.pad(0,.088-j*.031,.033,.378,.023,INK if case!=INK else '536472')
    g.pad(0,-.089,.034,.113,.074,'3e4956')
    g.pad(-.153,-.093,.034,.041,.043,GOLD,.22)
    g.panel(.179,-.139,.015,.019,.005,c,.85)

def tower(g,k):
    body=[INK,METAL,'454859'][k%3]
    g.box(0,0,.176,.166,.236,.352,body)
    g.panel(0,-.119,.272,.137,.076,'26384c')
    g.panel(0,-.121,.312,.118,.008,METAL)
    g.panel(.053,-.121,.216,.017,.017,'83fbe9',.86)
    for z in (.046,.077,.108,.139):g.panel(0,-.121,z,.118,.013,'101523')
    g.panel(-.021,-.123,.183,.072,.03,GOLD,.16)
def tray(g,x,y,z,w,d,h,body):
    # Shelf stock can only be observed through its open face. Its back faces
    # the wall. The tray sits flush on the shelf so there is no exposed bottom.
    g.panel(x,y-d*.5,z,w,h,body)
    g.pad(x,y,z+h*.5,w,d,body)
    for side in (-1,1):
        g.at(x+side*w*.5,y,z,side*pi*.5).panel(0,0,0,d,h,body)

def goods(g,tone,x,y,z,j,full=True):
    # Completely unbranded soaps, dispenser pumps, tissue boxes and paper rolls.
    f=g.at(x,y,z)
    if j%4==0:
        f.box(0,0,.1,.141,.139,.2,tone)
        f.box(0,0,.225,.059,.063,.05,PAPER)
        f.panel(0,-.071,.096,.112,.091,PAPER,.18)
        f.panel(0,-.072,.118,.078,.031,tone,.11)
        if full:f.box(.021,0,.259,.104,.038,.018,INK)
    elif j%4==1:
        f.box(0,0,.074,.194,.162,.147,tone)
        f.panel(0,-.082,.075,.137,.074,PAPER,.18)
        if full:
            f.box(0,0,.165,.081,.028,.045,PAPER)
            f.pad(0,0,.15,.134,.055,INK)
    elif j%4==2:
        f.box(0,0,.119,.139,.121,.234,PAPER)
        f.panel(0,-.062,.044,.139,.06,tone,.18)
        f.panel(0,-.063,.159,.087,.047,tone,.15)
        if full:
            f.box(0,0,.254,.085,.071,.036,tone)
    else:
        f.rod((0,0,.004),(0,0,.154),.093,PAPER,.06,7)
        roundtop(f,0,0,.155,.093,PAPER,.06,7)
        roundtop(f,0,0,.156,.029,INK,0,7)
        f.panel(0,-.095,.071,.096,.083,tone,.11)

PALETTE=['fdfeee','80ccde','a7ce80','f8a972','bbd878','e3a0ab','76acba','de7b68']

def curtain(f,w,c,shade,trim):
    # Twin swept fabric curtains with alternating folds and brass tiebacks.
    for t in (-1,1):
        for k in range(5):
            a,b=k/5,(k+1)/5
            def at(s,z):
                x=.492-s*{.373:.228,1.37:.103,2.462:.404}[z]
                return t*w*x,-.218-(.033 if round(s*5)%2 else 0),z
            for lo,hi in [(.373,1.37),(1.37,2.462)]:
                f.face([at(a,lo),at(b,lo),at(b,hi),at(a,hi)][::-t],c if k%2 else shade,.11)
        f.panel(t*w*.44,-.26,1.377,.121*w,.07,trim,.31)
    f.box(0,-.228,2.477,w,.093,.049,BRASS)
    f.panel(0,-.292,2.406,w,.124,trim,.22)
    for j in range(10):
        _circle(f,((j+.5)/10-.5)*w,-.298,2.354,w*.05,trim,.22,6)

def cafe_wall(f,w,n,i,back):
    wall,trim,neon,shade,light,_=THEMES[i]
    f.box(0,.104,1.282,w,.237,2.552,shade)
    f.panel(0,-.033,1.58,w-.137,1.646,trim,.12)
    if back and n==10:
        # Rear welcome arch, proscenium and a pleated, heart-shaped menu backdrop.
        curtain(f,w,wall,shade,trim)
        f.panel(0,-.158,1.557,w*.76,1.577,shade,.28)
        heart(f,0,-.17,1.683,.576,neon,.73)
        heart(f,0,-.172,1.689,.513,wall,.16)
        bow(f,0,-.178,1.748,.228,trim)
        word(f,'おかえりなさい',0,-.264,.938,min(.203,w*.095),PAPER,1.19)
        f.box(0,-.149,.297,w-.05,.402,.592,wall)
        for t in [-1,1]:
            f.panel(0,-.355,.334+t*.14,w-.06,.025,BRASS,.21)
    elif (n+i)%3 and not back:
        # Fitted corner booth: backrest and seat with vertical stitches.
        curtain(f,w,wall,shade,trim)
        for k in range(4):
            xx=(k-1.5)*w/4
            f.box(xx,-.104,.845,w*.25-.012,.182,.542,wall)
            f.box(xx,-.208,.487,w*.25-.012,.319,.156,wall)
            _circle(f,xx,-.197,.894,.022,trim,.14,6)
        f.box(0,-.169,.244,w-.024,.337,.319,shade)
        f.panel(0,-.342,.354,w-.043,.025,BRASS,.29)
        # Original framed cameo on the wall, without a character or a logo.
        _circle(f,0,-.054,1.818,.302,BRASS,.25,14)
        _circle(f,0,-.059,1.818,.276,shade,.15,14)
        if n%2:bow(f,0,-.064,1.818,.186,neon)
        else:heart(f,0,-.064,1.833,.193,trim,.39)
    else:
        # Walnut hutch, panelled cabinets, jars of tea, porcelain, layered cakes.
        f.box(0,-.133,.391,w-.045,.411,.777,wall)
        f.box(0,-.146,.809,w-.027,.437,.059,trim)
        for s in [-1,1]:
            f.panel(w*.24*s,-.344,.438,w*.44,.601,shade)
            f.panel(w*.24*s,-.35,.438,w*.41,.539,wall)
            _circle(f,s*w*.077,-.354,.604,.024,BRASS,.54,7)
        for j in range(2):
            f.box(0,-.168,1.342+j*.52,w-.044,.298,.043,shade)
            f.panel(0,-.324,1.348+j*.52,w-.051,.018,light,.9)
        for j in range(6):
            x=w*(j-2.5)/7
            f.box(x,-.153,1.472,.117,.132,.214,[shade,wall,'537773'][j%3])
            f.box(x,-.153,1.589,.123,.135,.02,BRASS,.14)
            f.panel(x,-.225,1.461,.083,.093,PAPER,.17)
        if back:
            word(f,'ケーキ' if n==9 else '紅茶',0,-.101,2.163,.271,shade,.23)
            for j in (-1,0,1):dessert(f,j*.398,-.205,.842,n+j)
        else:
            for j in (-1,1):
                tea(f,j*.252,-.201,.84)
                f.box(j*.282,-.112,2.019,.236,.133,.262,wall)
                f.panel(j*.282,-.181,2.061,.127,.056,PAPER,.16)
    for t in (-1,1):f.box(t*(w*.5-.028),-.107,1.307,.047,.257,2.602,trim)

def computer_wall(f,w,n,i,back):
    wall,trim,neon,shade,light,_=THEMES[i]
    f.box(0,.092,1.262,w,.249,2.504,shade)
    for j in (-1,1):f.box(j*(w*.5-.024),-.171,1.18,.047,.374,2.34,trim)
    for level in range(4):
        z=.161+.521*level
        f.box(0,-.158,z,w-.058,.42,.038,trim)
        f.panel(0,-.373,z-.018,w-.065,.048,neon,.53)
        count=max(2,int(w/.498))
        for k in range(count):
            x=w*((k+.5)/count-.5)
            p=f.at(x,-.188,z+.021)
            # Alternating racks of towers and folded laptops with banded labels.
            if (k+level*2+n+i)%4==0 and level>0:
                tester(p,i+k+level)
            elif (n+level+i)%3==2 or k==1:
                tower(p,k+n+level)
            else:
                tray(p,0,0,.074,.398,.256,.136,INK)
                for j in range(3):
                    p.panel(0,-.13,.033+j*.047,.398,.039,[INK,METAL,'8596a1'][(i+j+k)%3])
                    p.panel(.124,-.132,.033+j*.047,.071,.028,PAPER,.22)
            p.panel(0,-.186,-.027,.161,.047,PAPER,.35)
            p.panel(-.044,-.19,-.027,.051,.026,RED,.26)
    f.box(0,-.128,2.343,w-.073,.284,.348,wall)
    f.panel(0,-.276,2.357,w-.123,.029,light,.74)
    f.box(0,-.299,2.169,w-.077,.058,.041,light,1.88)
    if back:
        f.panel(0,-.286,2.334,w-.093,.314,shade,.25)
        word(f,('買取','動作確認','再生品')[n-9],0,-.298,2.334,.244,neon,1.13)
    else:
        for k in range(6):
            f.panel((k-2.5)*.122,-.293,2.334,.084,.139,neon if k<3+n%4 else METAL,.46)
        digit(f,w*.31,-.277,2.334,n+1,.167,PAPER)
    if back and n==10:
        f.box(0,-.303,2.673,w-.147,.106,.156,shade)
        for j in range(16):f.panel((j-7.5)*.085,-.36,2.676,.045,.046,neon if j%4 else GOLD,1.22)

def bargain_wall(f,w,n,i,back):
    wall,trim,neon,shade,light,_=THEMES[i]
    f.box(0,.098,1.22,w,.241,2.426,shade)
    for t in (-1,1):
        f.box((w*.5-.017)*t,-.157,1.187,.034,.377,2.354,METAL)
    for level in range(5):
        z=.147+.412*level
        f.box(0,-.169,z,w-.037,.391,.037,trim)
        f.panel(0,-.372,z-.009,w-.047,.06,wall,.37)
        # Flat wrapped rear trays and smaller detailed objects on the front row.
        typ=(level+n+i)%4
        cnt=max(3,int(w/.236))
        col=PALETTE[(n+i+level)%len(PALETTE)]
        for j in range(cnt):
            x=w*((j+.5)/cnt-.5);code=typ+(j//4)
            if j==1 or (j==cnt-2 and level in [1,2]):
                goods(f,col,x,-.173,z+.021,code,False)
            else:
                ht=(.284,.241,.317,.22)[code%4]
                tray(f,x,-.156,z+.019+ht*.5,w/cnt-.027,.233,ht,col if j%2 else PAPER)
                f.panel(x,-.277,z+.092,w/cnt-.054,.091,wall if j%2 else col,.14)
                f.panel(x,-.279,z+.195,w/cnt-.093,.022,shade)
        for s in (-1,1):
            f.panel(s*w*.27,-.375,z-.018,.218,.075,PAPER,.31)
            f.panel(s*w*.27-.063,-.377,z-.018,.068,.043,RED,.21)
    f.box(0,-.184,2.134,w-.046,.331,.067,trim)
    f.box(0,-.292,2.081,w-.072,.091,.036,light,1.33)
    f.panel(0,-.151,2.352,w-.071,.303,neon,.5)
    if back:word(f,('特価','日用品','均一')[n-9],0,-.163,2.352,.256,shade,.12)
    else:
        digit(f,0,-.161,2.352,[98,198,280,390,500][n%5],.229,RED)
        for s in (-1,1):
            f.panel(w*.36*s,-.155,2.356,w*.177,.205,wall,.27)

def case(g,w,n,i,back):
    g.collide(0,-.068,1.313,w,.618,2.627)
    {'maid':cafe_wall,'pc':computer_wall,'discount':bargain_wall}[PROGRAM[i][0]](g,w,n,i,back)

def seat(g,x,y,s,c):
    f=g.at(x,y,0,pi if s<0 else 0)
    f.box(0,0,.579,.385,.361,.082,c)
    f.box(0,.16,.81,.366,.057,.423,c)
    for t in (-1,1):
        for u in (-1,1):f.box(.145*t,.126*u,.332,.039,.038,.416,'54333a')
    f.panel(0,.128,.895,.231,.017,BRASS,.24)
def tables(g,w,b,i):
    wall,trim,neon,shade,light,_=THEMES[i]
    # The bistro chairs are tucked against the tables along the island length.
    n=max(1,int(w/1.51))
    for j in range(n):
        f=g.at((j+.5)*w/n-w/2)
        f.box(0,0,.184,.326,.327,.081,shade)
        f.rod((0,0,.221),(0,0,.834),.058,BRASS,sides=6)
        if i==191:
            f.rod((0,0,.822),(0,0,.89),.387,trim,.09,12)
            roundtop(f,0,0,.89,.387,trim,.09,12)
        else:f.box(0,0,.856,.659,.745,.068,trim)
        f.box(0,0,.799,.656,.742,.046,shade)
        for t in (-1,1):
            f.pad(t*.164,0,.895,.276,.538,wall,.12)
            tea(f,t*.161,-.128,.898)
            dessert(f,t*.161,.105,.898,t+j+1)
            if w/n>1.306:
                seat(f.at(a=-t*pi/2),0,.405,1,wall)
        # Thin lamps and route-side menu holders.
        f.box(0,.29,1.001,.066,.057,.204,BRASS)
        f.box(0,.29,1.127,.13,.124,.142,light,1.13)
    if w>1.64:
        for sign in (-1,1):
            f=g.at(a=sign*pi/2)
            f.box(0,-w*.5+.066,.721,.057,.072,1.14,shade)
            f.box(0,-w*.5+.066,1.411,.528,.087,.529,BRASS)
            f.panel(0,-w*.5+.019,1.411,.489,.484,shade)
            heart(f,0,-w*.5+.012,1.493,.124,neon)
            for k in range(3):f.panel(0,-w*.5+.009,1.236+k*.047,.32-k*.035,.019,PAPER,.47)

def register(g,x,y,k,c):
    f=g.at(x,y)
    f.box(0,0,.064,.376,.304,.126,c)
    f.panel(-.022,-.157,.074,.282,.046,INK)
    f.box(0,.068,.209,.041,.042,.159,METAL)
    f.box(0,.063,.306,.373,.063,.226,INK)
    f.panel(0,.029,.306,.328,.184,'204958',.31)
    digit(f,0,.018,.306,[350,650,800][k%3],.09,'acfdec')
    for j in range(4):
        for m in range(7):f.pad(.043*(m-3),-.109+j*.038,.13,.039,.03,INK if m!=6 else GOLD)
def patisserie(g,w,d,i,primary):
    wall,trim,neon,shade,light,_=THEMES[i]
    g.box(0,0,.529,w-.024,d-.065,.794,shade)
    g.box(0,0,.948,w,d,.071,trim)
    g.panel(0,-d*.5+.028,.589,w-.079,.537,wall)
    g.panel(0,-d*.5+.023,.328,w-.091,.019,BRASS,.41)
    bow(g,0,-d*.5+.017,.648,.24,neon)
    if primary:
        # Brass and glass pastry case with two individually lit shelves.
        for t in (-1,1):
            for s in (-1,1):
                g.box(t*(w*.5-.026),s*.258,1.358,.032,.021,.754,BRASS)
        for step in range(2):
            h=1.012+.359*step
            g.box(0,0,h,w-.029,.549,.031,shade)
            g.panel(0,-.28,h-.008,w-.042,.024,light,1.12)
            for j in range(5):
                x=(j-2)*.328
                dessert(g,x,.029,h+.021,i+step+j)
                g.panel(x,-.288,h+.026,.125,.046,PAPER,.26)
        g.panel(0,-.291,1.364,w-.067,.71,'e6b4c7',.09,'glass')
        g.box(0,0,1.717,w,.555,.047,trim)
        word(g,'ケーキ',0,-d*.5+.017,.425,.126,PAPER,.66)
    else:
        register(g,-.429,-.073,i,wall)
        for k in range(3):tea(g,.142+k*.239,-.118,.984)
        g.box(.38,.146,1.181,.624,.236,.385,wall)
        g.panel(.38,.025,1.206,.502,.251,shade)
        for x in (-.215,.201):g.box(.38+x,-.016,1.191,.042,.074,.126,BRASS)
        for x in (-.166,-.073,.029):_circle(g,.38+x,.019,1.247,.027,neon,1.2,7)
        g.box(0,.302,1.877,w,.101,.42,shade)
        word(g,'紅茶',0,.244,1.872,.249,trim,1.28)
        for t in (-1,1):g.box(t*(w*.5-.035),.309,1.373,.049,.059,.82,BRASS)

def used(g,w,d,i,mode):
    # Workstations at the entrance. Deeper rows alternate diagnostic counters
    # and a double stack of reconditioned machines.
    wall,trim,neon,shade,light,_=THEMES[i]
    g.box(0,0,.484,w-.07,d-.089,.714,shade)
    g.box(0,0,.861,w,d,.061,trim)
    g.pad(0,0,.896,w-.031,d-.042,'285357')
    g.panel(0,-d*.5+.039,.608,w-.131,.298,wall,.08)
    g.panel(0,-d*.5+.029,.263,w-.13,.027,neon,.84)
    n=max(1,int(w/.5));pitch=w/n
    if mode==0:
        word(g,'動作確認',0,-d*.5+.031,.605,min(.193,w*.157),PAPER,1.23)
        # A test rig with a visible motherboard, connector bay and diagnostics.
        x=-w*.25
        f=g.at(x,0,.9)
        f.box(0,.089,.226,.466,.053,.238,INK)
        f.panel(0,.059,.223,.433,.197,'18272f',.27)
        for j in range(8):
            f.panel(-.112,.057,.153+.021*j,.139,.009,'98e6ef',.66)
            f.panel(.053,.057,.153+.021*j,.135,.009,neon,.91)
            f.panel(.155,.057,.153+.021*j,.046,.009,GOLD if j==3 else '9cf0b8',1.07)
        f.box(0,.127,.1,.051,.046,.205,METAL)
        f.box(0,-.12,.021,.395,.265,.042,'19665f')
        for j in range(4):f.pad(-.135+j*.028,-.126,.046,.022,.229,INK)
        f.box(.056,-.124,.093,.179,.142,.098,INK)
        roundtop(f,.056,-.124,.148,.066,METAL,0,12)
        for k in range(6):
            p=f.at(.056,-.124,.149,k*pi/3)
            p.pad(0,.034,0,.026,.046,INK)
        _lead(f,[(.165,-.048,.051),(.208,.087,.067),(.183,.211,.387),(.031,.137,.181)],RED,.01)
        tester(g.at(w*.25,-.02,.9),i)
    else:
        for j in range(n):
            x=pitch*(j-(n-1)/2);f=g.at(x,0,.9)
            if j%3==2:
                tower(f.at(-.11,.029),j)
                tower(f.at(.11,.029),j+1)
            else:tester(f,i+j)
            f.panel(0,-d*.5-.002,-.039,.196,.053,PAPER,.21)
            f.panel(-.054,-d*.5-.004,-.039,.045,.041,RED,.17)
            if mode==2 and d>.89:
                tester(f.at(0,.328,0,pi),i+j+2)
        if mode==1:
            word(g,'買取',0,-d*.5+.031,.605,.213,PAPER,1.23)
    if mode<2 or w>1.3:
        for t in (-1,1):g.box(t*(w*.5-.028),.221,1.412,.037,.046,1.049,INK)
        g.box(0,.218,1.94,w,.198,.061,shade)
        g.box(0,.17,1.891,w-.085,.077,.03,light,1.53)
        if mode==0:
            for j in range(4):
                x=(j-1.5)*.162
                _lead(g,[(x,.251,1.932),(x,.22,1.524),(x+.061,.211,1.436),(x+.098,.219,1.515),(x+.098,.241,1.916)],(neon,BRASS,RED,METAL)[j],.011)
        else:
            g.box(0,.199,1.674,w-.09,.043,.387,wall)
            g.panel(0,.173,1.677,w-.16,.303,shade)
            digit(g,0,.168,1.681,[7800,12800,24900][(i+mode)%3],.215,neon)
            if mode==2:
                rear=g.at(a=pi)
                rear.panel(0,-.227,1.677,w-.16,.303,shade)
                digit(rear,0,-.232,1.681,[7800,12800,24900][(i+mode)%3],.215,neon)

def trolley(g,w,b,i,mode):
    wall,trim,neon,shade,light,_=THEMES[i]
    # Galvanised frame with a hanging price tag and paired castors.
    for t in (-1,1):
        for u in (-1,1):
            x=(w*.5-.102)*t;y=(b*.5-.071)*u
            g.box(x,y,.51,.045,.037,.654,METAL)
            g.rod((x,y-.026,.191),(x,y+.026,.191),.071,INK,0,7)
            _circle(g,x,y-.028,.191,.069,INK,0,7)
            _circle(g,x,y-.03,.191,.038,METAL,0,7)
    g.box(0,0,.287,w-.079,b-.068,.056,METAL)
    g.box(0,0,.523,w-.101,b-.059,.399,wall)
    g.panel(0,-b*.5+.014,.524,w-.151,.264,GOLD,.51)
    g.box(0,0,.734,w-.087,b-.038,.036,trim)
    if mode==1:word(g,'特価',0,-b*.5+.009,.522,.216,RED,.19)
    else:digit(g,0,-b*.5+.009,.519,[280,390,500][i%3],.18,RED)
    n=max(3,int((w-.103)/.216))
    for j in range(n):
        x=(j-(n-1)/2)*(w-.1)/n
        k=(j//(n//2)+i+mode)%4
        goods(g,PALETTE[(i+j)%8],x,-.171,.758,k)
        if mode!=1 or x>0:goods(g,PALETTE[(j+3)%8],x,.139,.758,2 if k==0 else 0,False)
    if mode==1:register(g.at(z=.754),-w*.214,.132,i,trim)
    for t in (-1,1):
        g.box(0,(b*.5-.036)*t,.869,w-.028,.026,.036,METAL)
        for j in range(n+1):
            g.box((j-n*.5)*(w-.057)/n,(b*.5-.036)*t,.795,.012,.02,.145,METAL)
        g.box(t*(w*.5-.029),0,.869,.022,b-.047,.031,METAL)
    if w>.93:
        g.box(0,b*.5-.061,1.209,.037,.034,.904,METAL)
        g.box(0,b*.5-.061,1.773,.839,.037,.491,RED)
        g.panel(0,b*.5-.083,1.773,.798,.452,neon,.65)
        digit(g,0,b*.5-.087,1.779,[128,298,580][i%3],.295,shade)
        g.box(0,b*.5-.059,2.025,.573,.127,.038,shade)
        if mode==2:
            rear=g.at(a=pi)
            rear.panel(0,-b*.5+.04,1.773,.798,.452,neon,.65)
            digit(rear,0,-b*.5+.034,1.779,[128,298,580][i%3],.295,shade)

def table(g,w,b,i,mode):
    if PROGRAM[i][0]=='maid':
        if mode==2:tables(g,w,b,i)
        else:patisserie(g,w,b,i,mode==0)
    elif PROGRAM[i][0]=='pc':used(g,w,b,i,mode)
    else:trolley(g,w,b,i,mode)
    height=2.118 if mode!=2 or PROGRAM[i][0]!='maid' else 1.712
    g.collide(0,0,(height+.12)*.5,w,b,height-.12)
def facade(g,w,i):
    kind=PROGRAM[i][0]
    wall,trim,neon,shade,light,_=THEMES[i]
    for side in (-1,1):
        g.box(side*(w/2-.09),-.025,1.6,.18,.24,3.15,shade)
        g.box(side*(w/2-.09),-.158,1.57,.06,.04,2.89,neon,1.25)
        a=(w-2.946)/2
        x=side*(w*.5-a*.5-.15)
        p=g.at(x,0)
        p.box(0,.27,.53,a,.54,.86,wall,collide=True)
        p.panel(0,-.009,.54,a-.115,.67,shade,.12)
        p.box(0,.26,1.01,a,.56,.06,trim,.34)
        p.box(-side*a*.5,-.05,1.56,.071,.075,2.94,trim)
        p.box(0,.255,2.916,a,.538,.167,shade)
        p.box(0,.06,2.816,a-.082,.079,.025,light,1.47)
        if kind=='maid':
            curtain(p.at(0,.407,.332),a,wall,shade,trim)
            p.panel(0,.333,1.831,a*.76,1.55,'fcdfcc',.34)
            word(p,'ケーキ' if side<0 else '紅茶',0,-.015,.534,.406,PAPER,1.08)
            # Fresh pastries and a suspended apron with a tied bow and lace hem.
            f=p.at(0,.059)
            f.panel(0,0,2.173,.461,.531,shade,.15)
            f.panel(0,-.005,2.129,.267,.4,PAPER,.49)
            for s in (-1,1):
                _circle(f,.218*s,.01,2.312,.152,shade,.41,10)
                f.panel(s*.122,-.007,2.345,.041,.206,PAPER,.48)
            f.face([(-.542,0,1.448),(.542,0,1.448),(.218,0,1.927),(-.218,0,1.927)],shade,.31)
            f.face([(-.362,-.011,1.531),(.362,-.011,1.531),(.154,-.011,1.956),(-.154,-.011,1.956)],PAPER,.48)
            for j in range(11):_circle(f,(j-5)*.094,-.013,1.433,.051,PAPER,.5,8)
            bow(f,0,-.022,2.318,.148,wall)
            bow(f,0,-.024,1.948,.152,neon)
            for k in [-1,1]:
                p.box(k*a*.31,.154,1.186,.512,.327,.288,trim)
                dessert(p,k*a*.31,.129,1.341,i+k+side)
            for k in (-1,0,1):dessert(p,.309*k,.156,1.041,i+k)
        elif kind=='pc':
            word(p,'買取' if side<0 else '再生品',0,-.014,.532,.351,neon,1.39)
            for step in range(2):
                for j in range(4):
                    q=p.at((j-1.5)*a*.234,.173,1.044+step*.557)
                    if step or j%2:tester(q,j+i)
                    else:tower(q,j)
                    q.panel(0,-.154,.025,.265,.079,PAPER,.31)
                    q.panel(-.069,-.159,.025,.063,.047,RED,.24)
                p.box(0,.187,1.568+step*.559,a-.1,.359,.048,shade)
                p.panel(0,.001,1.569+step*.559,a-.118,.017,light,1.14)
            p.box(0,.109,2.456,1.24,.059,.415,shade)
            for x0 in [-.44,.44]:p.box(x0,.123,2.742,.026,.027,.193,METAL)
            digit(p,0,.073,2.456,[9800,14800,17800][(i+(1 if side>0 else 0))%3],.275,neon)
        else:
            word(p,'日用品' if side<0 else '均一',0,-.014,.542,.363,neon,1.11)
            for k in (-1,1):
                p.box(k*a*.238,.271,2.308,a*.447,.053,.722,wall)
                p.panel(k*a*.238,.239,2.308,a*.412,.641,neon,.68)
                digit(p,k*a*.238,.227,2.31,[98,198,290,390][(i+k)%4],min(.316,a*.19),RED)
            for j in range(2):
                for n in range(int(a/.239)):
                    xx=(n-(int(a/.239)-1)*.5)*.223
                    goods(p,PALETTE[(j+n)%8],xx,.16,1.042+j*.413,i+j+n//4,False)
                p.box(0,.192,1.431+j*.413,a-.04,.357,.048,trim)
        p.panel(0,-.04,1.99,a,1.95,'eac9d2' if kind=='maid' else 'b9dbe9',0,'glass')
        p.collide(0,.27,1.969,a,.54,2.014)

def detail(g,w,depth,i,front):
    ceiling(g,w,depth,i)
    span=min(1.896,w*.5-2.54)
    for side in (-1,1):
        primary=side==(-1 if i%2==0 else 1)
        y=front*(.428 if primary else .58)
        if front<=4:y=front*.51
        k=g.at(side*(1.285+span/2),y)
        table(k,span,.792,i,0 if primary else 1)
