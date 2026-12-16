"""Second-storey light boxes attached to real, oriented building edges.

Local X goes along the PLATEAU exterior edge, local -Y faces the street.
Only GlowRun's shallow round lamps carry a chase phase. All letter panels and
all other fittings are steady. No projected lights, colliders or sound sources.
"""
from math import hypot, atan2, pi, cos, sin
import json
import shapely as sh
from mesh import D,G,ROOT

# District, viewpoint index, building and edge IDs, local X displacement, centre
# height, width, height, tile, luminous edge treatment and frame colour.
# Narrow side bays avoid the old projecting signs, condensers and window sills.
PANELS=[
 ('Chuo',1,104,2,4.44,7.42,5.02,2.67,'H10','rim','fbc368'),
 ('Chuo',1,191,4,.63,15.84,9.64,3.45,'H1','bulbs','ffbe63'),
 ('Chuo',1,92,2,3.95,7.22,4.71,3.47,'P4','bulbs','74f5cf'),
 ('Chuo',1,46,1,-.28,6.63,5.91,2.49,'H5','rim','81c0ff'),
 ('Chuo',1,46,1,-.34,15.21,5.43,5.12,'P1','spots','88c3ff'),
 ('Chuo',1,173,3,.23,8.99,3.79,6.84,'V13','rim','ffc57d'),
 ('Chuo',8,183,3,4.83,9.8,3.51,8.92,'V12','rim','4ff7e0'),
 ('Chuo',8,183,3,.51,16.27,11.57,3.96,'H12','bulbs','7cfff3'),
 ('Chuo',8,99,5,.42,15.51,5.76,5.36,'P2','spots','e993ff'),
 ('Chuo',8,229,1,6.47,9.68,7.31,7.53,'P5','bulbs','fc8b7a'),
 ('Cross',2,57,1,4.97,9.73,3.41,8.24,'V10','rim','ffe262'),
 ('Cross',2,43,0,-.06,8.62,10.69,4.09,'H15','bulbs','ff85ba'),
 ('Cross',2,247,0,.19,15.79,10.11,3.34,'H9','rim','ae97ff'),
 ('Cross',2,173,0,.31,15.33,9.87,3.14,'H13','spots','ffb65c'),
 ('Cross',8,183,2,.06,9.09,10.98,6.53,'X54','bulbs','72ebff'),
 ('Cross',8,169,5,.29,15.92,10.86,3.49,'H8','rim','7dc5ff'),
 ('Cross',8,106,6,.07,16.34,12.21,3.84,'H3','spots','ffe570'),
 ('South',0,46,3,6.37,9.35,6.87,7.12,'P7','spots','f8c774'),
 ('South',0,224,4,0,8.67,6.79,5.83,'P5','bulbs','62ffcc'),
 ('South',0,93,7,5.72,9.08,5.54,5.77,'P0','rim','f986d0'),
 ('South',0,200,3,.23,16.46,12.21,4.13,'H11','spots','ffb7af'),
 ('Kanda',16,156,3,.27,8.07,4.21,5.34,'P3','rim','ff9864'),
 ('Kanda',16,418,10,-12.67,10.84,12.7,7.94,'X07','bulbs','f3c46d'),
 ('Kanda',16,194,2,5.5,8.59,12.41,3.36,'H2','spots','f6ad66'),
 ('Junk',17,156,2,1.02,7.27,9.76,3.06,'H14','rim','ffe698'),
 ('Junk',17,178,4,.426,6.89,5.25,2.31,'H2','bulbs','fc9251'),
 ('Junk',17,369,3,3.95,8.71,4.33,6.47,'V6','rim','72efa1'),
 ('Junk',17,392,2,-3.96,8.35,4.17,6.01,'V2','spots','ffc578'),
 ('Junk',18,315,5,-.73,9.85,8.62,3.29,'H9','rim','7ef7ec'),
 ('Junk',18,352,2,5.31,10.04,4.93,4.16,'P6','bulbs','ffba83')
]
METAL='334355'
MID='a7b5ba'
DARK='151b2a'
def lamps(g,w,h,variant):
    # Uniform perimeter pitch. Four broad luminous crests travel around each
    # border; no full-frame flash or camera-dependent billboard rotation.
    f=g.at(name='GlowRun')
    a=w*.5-.171;b=h*.5-.171
    cols=max(5,round(2*a/.388));rows=max(4,round(2*b/.388))
    n=2*(cols+rows)
    path=[(-a+2*a*j/cols,b) for j in range(cols)]
    path.extend((a,b-2*b*j/rows) for j in range(rows))
    path.extend((a-2*a*j/cols,-b) for j in range(cols))
    path.extend((-a,-b+2*b*j/rows) for j in range(rows))
    for k,(x,z) in enumerate(path):
        phase=(k*4/n+variant*.137)%1
        u=-5-phase
        radius=min(.121,a*.80/cols,b*.80/rows)
        ring=[(x+cos(v*pi/4)*radius,-.124,z+sin(v*pi/4)*radius) for v in range(8)]
        for j in range(8):
            f.face([(x,-.196,z),ring[j-1],ring[j]],'ffcd82',2.5,'solid',(u,1,u,1))
    return n

def spot(g,w,h):
    # Fixed hoods aimed upward at the printed panel. Light is an emissive
    # aperture on the fixture, not a runtime light with a shadow pass.
    count=max(2,round(w/2.32))
    for j in range(count):
        x=((j+.5)/count-.5)*w
        f=g.at(x,0,-h/2)
        f.box(0,-.24,.041,.06,.761,.065,METAL)
        f.box(0,-.621,.11,.492,.308,.166,METAL)
        f.face([(-.211,-.776,.226),(.211,-.776,.226),(.211,-.48,.195),(-.211,-.48,.195)],'fff2d1',2.4)
        f.panel(0,-.781,.09,.428,.029,'ffce8a',.86)
        for s in [-1,1]:
            f.box(s*.232,-.62,.191,.028,.339,.153,MID)
# Cabinet index to original artwork. Winter, café, bench, sound and photo.
ILLUSTRATED={4:4,5:1,6:2,8:3,10:1,14:0,17:4,19:3,20:0,21:1,22:0,26:2,27:1,29:4}
def display(g,w,h,tile,kind,hue,i):
    # The face origin sits 0.68 m from the wall. The cabinet is entirely ahead
    # of concrete window ledges and is carried on return brackets.
    g.box(0,.162,0,w,.324,h,DARK)
    for s in (-1,1):
        g.box(s*w*.398,.488,0,.113,.419,h*.797,METAL)
        g.box(0,.177,s*(h*.5-.043),w+.041,.448,.105,MID)
        g.box(s*(w*.5-.027),-.029,0,.059,.098,h-.182,MID)
    g.box(0,.178,h*.5+.065,w+.052,.442,.081,'dce3ef')
    g.panel(0,-.011,0,w-.081,h-.147,hue,1.56 if kind=='rim' else .66)
    g.panel(0,-.022,0,w-.188,h-.229,DARK,.06)
    stroke=.34 if kind=='bulbs' else .179
    W=w-stroke*2;H=h-stroke*2
    g.panel(0,-.037,0,W+.078,H+.078,hue,1.05)
    if i in ILLUSTRATED:
        # Use the existing cabinet, including the old weather cap and chase.
        # Preserve the illustration's aspect, fitting a title into narrow or wide margins.
        art=ILLUSTRATED[i]
        ratio=[16/9,2/3,2/3,1,1][art]
        if W/H<ratio*.82:
            ha=W/ratio
            g.sign(0,-.057,(H-ha)*.5,W,ha,'A',art,.99)
            free=H-ha
            n=max(1,round(free/(W*.36)))
            # Two distinct supporting strips on deep portrait signs.
            for j in range(n):
                typ,idx=[('A',5),('H',12 if art==2 else 15),('H',6 if art==2 else 11)][j]
                g.sign(0,-.057,-H*.5+free*(j+.5)/n,W,free/n-.035,typ,idx,.93)
        elif i==20:
            # Three masks side by side at the station, no horizontal stretching.
            wa=H*ratio
            g.sign(0,-.057,0,wa,H,'A',art,1.03)
            for side,j in [(-1,1),(1,2)]:
                g.sign(side*(wa+W)*.25,-.057,0,(W-wa)*.5-.028,H,'A',j,.97)
        elif W/H>ratio*1.22:
            g.sign(0,-.057,0,H*ratio,H,'A',art,1.0)
            for side in [-1,1]:
                g.panel(side*(W+H*ratio)/4,-.057,0,.052,H*.97,'ffe498',.75)
        else:
            g.sign(0,-.057,0,W,H,'A',art,.98)
    elif tile[0]=='X':
        # A two-panel advertisement with two technical demonstrations presented
        # side by side like illuminated, square department posters.
        for k in range(2):
            g.sign((k-.5)*W*.5,-.057,0,W*.5-.06,H,'P',int(tile[1+k]),1.49)
    else:
        g.sign(0,-.057,0,W,H,tile[0],int(tile[1:]),1.37 if kind=='spots' else 1.59)
    for s in (-1,1):
        g.box(0,-.052,s*(h*.5-.098),w-.212,.086,.028,hue,1.29 if kind=='rim' else .34)
    if kind=='spots':spot(g,w,h)
    return lamps(g,w,h,i) if kind=='bulbs' else 0

def build():
    source={b['id']:b for b in json.loads((ROOT/'geo/plateau/buildings.json').read_text())}
    boards=[]
    for idx,(area,view,bid,edge,x,z,w,h,tile,kind,tint) in enumerate(PANELS):
        b=source[bid]
        poly=sh.orient_polygons(sh.Polygon(b['ring']))
        a,p=list(poly.exterior.coords)[edge:edge+2]
        dx=p[0]-a[0];dy=p[1]-a[1];width=hypot(dx,dy)
        assert abs(x)+w*.5<width*.5-.21 and z+h*.5+.12<b['height'] and z-h*.5>=5.12,(bid,edge)
        base=G('Marquee'+area,(a[0]+p[0])*.5,(a[1]+p[1])*.5,0,atan2(dy,dx))
        f=base.at(x,-.68,z)
        count=display(f,w,h,tile,kind,tint,idx)
        boards.append(dict(id=idx,building=bid,edge=edge,location=area,view=view,center=f.pt(0,-.057,0),
                           normal=[dy/width,-dx/width,0],size=[w,h],kind=kind,tile=tile,
                           bulbs=count,phase_count=count,illustration=ILLUSTRATED.get(idx)))
    D['billboards']=boards
