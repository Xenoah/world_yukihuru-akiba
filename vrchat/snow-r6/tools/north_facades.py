"""Retain the north buildings' PLATEAU LOD1 base rings and reference heights.

LOD2 roof patches determine a simplified upper step when there is a significant
change of level. The circulation lines only select which walls receive the
fictional street fit-out. They do not move, split, or rescale any footprint.
"""
from math import atan2, cos, sin, pi, dist, floor, ceil
from random import Random
import json
import shapely as sh
from mesh import G, D, ROOT

AREA = (-95,108,52,300)
OLD_NEAR = (-159,-110,219,188)
OLD_CORE = (-103,-65,149,119)
OMIT = {27,71,228,233}
INK='172232'
STEEL='465567'
ALLOY='9dabb1'
PAPER='ffe5ac'
SNOW='dce7ef'
BRASS='bf8449'
PAINT=('787c7c','9d897b','6e8290','aa998a','717782','8c807c','746b69','96817a','7d8990','aeaaa1')
# Existing generic stock, sign, display and window indices. H4 is reserved.
DEPTS=((0,2,4,'ffca67'),(1,1,0,'6de1ed'),(2,3,3,'ff9053'),(3,3,6,'8af5d8'),
       (5,4,1,'70e2b5'),(6,5,4,'61d9c8'),(7,4,6,'ffcc63'),(8,6,2,'e383b8'),
       (9,3,6,'ff9a74'),(10,0,3,'e0fc8f'),(12,5,5,'80e2ff'),(13,4,7,'ffe2a1'),
       (14,7,7,'72d0ff'))


def selection(source):
    area=sh.box(*AREA)
    core=sh.box(*OLD_CORE)
    return {v['id']:p for v in source if v['id'] not in OMIT
            and (p:=sh.orient_polygons(sh.Polygon(v['ring']))).intersects(area)
            and not p.intersects(core)}


def _polygons(g):
    if g.geom_type=='Polygon':
        yield g
    elif hasattr(g,'geoms'):
        for t in g.geoms:yield from _polygons(t)


def _step(poly,h,roof):
    """Return one terrace line and the actual projection of the upper roofs.

    Prefer wide, street-visible changes over roof furniture or small dormers.
    Merge close levels, simplify to 5 cm and discard tiny islands. Never alter
    the lower ring or exceed the measured vertical limit of the main volume.
    """
    if h<8 or poly.area<24:return h,[]
    levels=[]
    for q in roof:
        z=min(pt[2] for pt in q)
        p=sh.Polygon([pt[:2] for pt in q]).buffer(0)
        if p.area>.18:levels.append((z,p))
    steps=sorted(((p.area,z) for z,p in levels if 4.9<=z<=h-2.32),reverse=True)
    for area,z in steps:
        if area<max(4.0,poly.area*.057):break
        projections=[p for level,p in levels if level>=z+1.64]
        if not projections:continue
        union=sh.union_all(projections).intersection(poly)
        # Include only substantial upper volumes; isolated fixtures are
        # handled separately, above the height reference.
        tops=[]
        for patch in _polygons(union):
            if patch.area<max(6.0,poly.area*.071):continue
            simple=sh.Polygon(patch.exterior).simplify(.05).intersection(poly)
            for t in _polygons(simple):
                if t.area<5.92 or not t.is_valid:continue
                # An intersection may yield adjacent vertices less than a
                # float32 ULP apart. Remove these before triangulating the cap.
                t=sh.remove_repeated_points(t,tolerance=.0001)
                if t.is_valid and not t.is_empty:tops.append(sh.orient_polygons(t))
        a=sum(t.area for t in tops)
        if .34*poly.area<a<.92*poly.area:return z,tops
    return h,[]


def _edges(p):
    q=list(p.exterior.coords)
    for i,(a,b) in enumerate(zip(q,q[1:])):
        L=dist(a,b)
        if L>.00015:yield i,a,b,L


def _slab(g,p,z0,z1,c):
    for i,a,b,w in _edges(p):
        g.face([(*a,z0),(*b,z0),(*b,z1),(*a,z1)],c)
    for q in sh.constrained_delaunay_triangles(p).geoms:
        g.face([(*v,z1) for v in list(sh.orient_polygons(q).exterior.coords)[:3]],
               SNOW,0,'snowbank')


def _roof_risers(g,b,roof):
    # Old finish.shadowline() owns the existing penthouse region.
    x,y=b['ring'][0]
    if -118<x<143 and -61<y<148:return 0
    h=b['height']
    n=0
    for q in roof:
        z=min(v[2] for v in q)
        p=sh.Polygon([v[:2] for v in q]).buffer(0)
        if z<=h+.24 or p.area<1.5 or p.geom_type!='Polygon':continue
        _slab(g,sh.orient_polygons(p),h,z,'657381')
        n+=1
    return n


def _streets():
    data=json.loads((ROOT/'geo/osm/extension.json').read_text())
    roads=json.loads((ROOT/'geo/osm/roads.json').read_text())
    path=sh.union_all([sh.LineString(data[k]) for k in ('loop','cut')])
    more=sh.union_all([sh.LineString(v['line']) for v in roads
                       if v['id'] in (23260460,41260712,41519045,41519052,
                                      46982270,46982301,1410539141,328531802)])
    return path,more


def _grade(f,poly,neighbors,roads):
    # Cast along the outward normal as well as the shortest distance, since
    # the closest point on a curved line may lie around the next corner.
    pt=sh.Point(f.x,f.y)
    front=sh.Point(f.pt(0,-2.5,0)[:2])
    run=sh.LineString([f.pt(0,-.17,0)[:2],front.coords[0]])
    if poly.intersects(run) or any(p.intersects(run) for p in neighbors):return 0
    for idx,path in enumerate(roads):
        d=pt.distance(path)
        if d>(14.1 if not idx else 12.4) or front.distance(path)>d-1.13:continue
        ray=sh.shortest_line(pt,path)
        if any(p.intersects(ray) for p in neighbors):continue
        if idx:return 1
        return 3 if d<7.5 else 2
    return 0


def _context(source,polys):
    existing={v['id']:sh.Polygon(v['ring']) for v in source if v['id'] not in OMIT}
    roads=_streets()
    lod=json.loads((ROOT/'geo/plateau/lod2.json').read_text())
    for b in source:
        i=b['id']
        if i not in polys:continue
        p=polys[i]
        h=b['height']
        roof=lod[str(i)]['roof']
        cut,tops=_step(p,h,roof)
        adjacent=[q for k,q in existing.items() if k!=i and sh.dwithin(p,q,15.)]
        suffix='%+03d%+03d'%(p.centroid.x//38,p.centroid.y//38)
        frames=[]
        for k,a,b0,w in _edges(p):
            f=G('FacadeNorth'+suffix,(a[0]+b0[0])/2,(a[1]+b0[1])/2,0,
                atan2(b0[1]-a[1],b0[0]-a[0]))
            grade=_grade(f,p,adjacent,roads) if w>1.48 else 0
            frames.append((k,f,w,grade))
        yield b,p,roof,cut,tops,suffix,frames,adjacent


def _awning(g,w,colour,r,kind):
    """Raised lattice, drain lip, two braces and a small snow cap."""
    projection=r.uniform(.83,1.15)
    if kind:
        count=max(5,round(w/.55))
        for i in range(count):
            x=w*(i/count-.5);X=x+w/count
            g.face([(x,-.08,3.294),(x,-projection,2.978),(X,-projection,2.978),(X,-.08,3.294)],
                   colour if i%2 else 'e8ddc3')
            # The underside is visible from below the canopy.
            g.face([(x,-.08,3.28),(X,-.08,3.28),(X,-projection,2.964),(x,-projection,2.964)],
                   'a89e8f')
            g.panel(.5*(x+X),-projection,2.91,w/count,.147,
                    colour if i%2 else 'e8ddc3',.12)
        g.face([(-w/2,-.116,3.316),(-w/2,-projection+.093,3.04),
                (w/2,-projection+.093,3.04),(w/2,-.116,3.316)],SNOW,0,'snowbank')
    else:
        g.box(0,-projection*.49,3.076,w,projection,.164,STEEL)
        g.box(0,-projection,3.06,w,.08,.124,colour,.48)
        g.pad(0,-projection*.47,3.181,w-.05,projection-.107,SNOW,0,'snowbank')
        for i in range(3):
            g.panel(0,-projection-.047,3.026+i*.037,w-.071,.013,INK)
    g.box(0,-.612,2.909,w*.904,.1,.038,'ffdb9e' if kind else 'e6faff',2.11)
    for x in (-.432*w,.432*w):
        g.rod((x,-.117,2.569),(x,-projection+.11,2.94),.027,STEEL,sides=4)
        g.rod((x,-.116,2.95),(x,-projection+.07,2.956),.023,ALLOY,sides=4)


def _shutter(g,w,h,density):
    # Closely spaced rib highlights and recessed latch, no patterned logos.
    g.box(0,-.058,h/2,w,.102,h,'3d484f')
    g.panel(0,-.123,h/2,w-.133,h-.14,'84949e',.068)
    rows=max(6,round(h/(.102 if density==3 else .174)))
    for j in range(rows):
        z=(j+.56)*h/rows
        g.panel(0,-.13,z,w-.154,.021,STEEL)
        if density==3:g.panel(0,-.134,z+.025,w-.179,.008,'b7bac0',.084)
    g.box(0,-.15,.115,w-.056,.08,.135,STEEL)
    g.box(0,-.152,.659,.242,.057,.112,INK)
    g.panel(0,-.187,.665,.184,.024,ALLOY)
    if density==3:
        for x in (-w*.487,w*.487):g.box(x,-.13,h/2,.057,.089,h,'5c636b')


def _display(g,w,h,dept,r,quality):
    """Layered merchandise, pass-throughs, local frames and low kick plate."""
    title,stock,poster,accent=dept
    bays=max(1,round(w/1.44))
    pitch=w/bays
    g.box(0,-.034,h/2,w,.05,h,INK)
    if quality==3:
        g.box(0,-.136,.214,w-.031,.184,.331,'5f5954')
        g.box(0,-.15,.408,w-.027,.169,.053,ALLOY)
    else:
        g.panel(0,-.078,.227,w-.026,.398,'6b6261')
    for j in range(bays):
        x=(j+.5)*pitch-w/2
        a=g.at(x)
        bright=r.uniform(.54,.79)
        case=(j==bays-1 and bays>2) or (bays>1 and j==0 and r.random()<.28)
        if case:
            # Fully closed door and fixed pull. No implied entry beyond a wall.
            a.sign(0,-.073,1.422,pitch-.106,1.93,'W',r.randrange(8),.32)
            a.box(0,-.129,.385,pitch-.069,.086,.331,STEEL)
            x1=pitch*.323
            a.box(x1,-.199,1.184,.043,.054,.573,ALLOY)
            for z in (.94,1.41):a.box(x1,-.141,z,.051,.1,.031,STEEL)
            if quality==3:
                a.sign(-.091*pitch,-.111,1.728,min(.657,.562*pitch),.631,'P',poster,.93)
                a.box(0,-.129,2.466,pitch-.065,.086,.08,STEEL)
        else:
            a.sign(0,-.071,.5*(h+.305),pitch-.081,h-.522,'S',stock,bright)
            if quality==3:
                # A handful of solid boxes interrupt the flat rear shelves.
                at=1 if stock==1 else 2 if stock in (3,5,6,7) else 3
                for k in range(at):
                    z=.769+k*.442
                    a.box(0,-.141,z,pitch-.071,.151,.029,ALLOY)
                    a.panel(0,-.221,z+.006,pitch-.12,.027,'f5d69a',.321)
                    if k==0 and (j+stock)%2:
                        for x0 in (-.293,0,.293):
                            width=pitch*.21
                            ht=r.uniform(.132,.244)
                            a.box(x0*pitch,-.137,z+.017+ht/2,width,.094,ht,
                                  r.choice(('894d40','477184','bca775','949281','313640')))
                            a.panel(x0*pitch,-.189,z+.075,width*.651,.047,'f3debc',.22)
            elif quality==2:
                for z in (.913,1.51):a.panel(0,-.155,z,pitch-.061,.04,ALLOY)
        if quality==3:
            a.box(-.5*pitch+.027,-.132,h*.519,.047,.166,h*.942,ALLOY)
            a.box(0,-.113,h-.117,pitch-.068,.109,.051,PAPER,1.45)
            if case:
                a.panel(0,-.167,1.52,pitch-.066,1.803,'a4c6cc',0,'glass')
        else:
            a.panel(-.5*pitch+.041,-.146,h*.53,.065,h*.928,ALLOY)
    g.box(0,-.116,h+.015,w,.138,.13,STEEL)


def _bay(g,w,h,quality,r,dept,closed,details):
    title,stock,poster,accent=dept
    if h<4.38 or w<2.37:
        _shutter(g,w,min(2.656,h-.192),quality)
        if h>3.7:
            g.sign(0,-.164,3.146,w*.904,.584,'H',title,.58)
        details['shutters']+=1
        return
    if closed:
        _shutter(g,w,2.758,quality)
        details['shutters']+=1
    else:
        _display(g,w,2.701,dept,r,quality)
        details['windows']+=1
    if quality>=2:
        _awning(g,w,accent,r,bool(r.randrange(3)==0))
        details['awnings']+=1
    else:
        g.box(0,-.34,3.056,w,.702,.113,STEEL)
        g.panel(0,-.711,3.056,w-.127,.048,accent,.746)
    hh=min(1.353,h-3.429,w*.258)
    z=3.33+hh*.5
    g.box(0,-.184,z,w-.042,.363,hh+.122,INK)
    g.sign(0,-.378,z,w-.146,hh,'H',title,.668 if closed else 1.094)
    if quality==3:
        g.box(0,-.303,z+hh*.5+.068,w,.241,.058,ALLOY)
        for x in (-w*.431,w*.431):
            g.box(x,-.428,z+hh*.5+.139,.048,.407,.049,STEEL)
            g.box(x,-.578,z+hh*.5+.09,.176,.131,.079,INK)
            g.box(x,-.589,z+hh*.5+.047,.138,.116,.026,PAPER,1.473)
        # Baked light pool, no realtime projector or shadow.
        if not closed:
            g.light(0,-1.4,2.477,accent,.93,4.8)
        if not closed and r.random()<.32:
            g.halo(0,-.415,z,w*1.21,hh*2.1,accent,.108)


def _blade(g,w,h,dept,side):
    # Gutter-side double-sided blade in enamelled steel with a dim edge line.
    title,stock,poster,accent=dept
    H=min(7.8,h-4.742)
    x=side*(w*.5-.411)
    depth=min(1.48,H*.30)
    z=4.57+H/2
    g.box(x,-.346-depth*.5,z,.245,depth,H,INK)
    for k in (-1,1):
        g.at(x+k*.129,-.346-depth*.5,0,pi/2*k).sign(0,0,z,depth-.082,H-.121,'V',title,1.115)
        g.box(x,-.263,z+k*(H*.5-.402),.19,.616,.126,STEEL)
    g.box(x,-.365-depth,z,.113,.046,H-.045,accent,1.17)
    g.pad(x,-.346-depth*.5,z+H*.5+.044,.213,depth-.081,SNOW,0,'snowbank')


def _upper(g,w,z0,h,r,grade,body,office):
    # Compose repeated storeys at approximately three-metre centres. Back and
    # upper storeys use flat panels; close sills and bands have real depth.
    if w<1.961 or h<z0+1.78:return
    rows=max(1,round((h-z0)/(3.54 if office else 3.18)))
    row=(h-z0)/rows
    n=max(1,round(w/(2.07 if office else 2.49)))
    pitch=w/n
    lit=('efe3ba','f4c993','89b7c3','a6c8d4','d1b482')
    dark=('223746','364452','2a3440','424e5c')
    for level in range(rows):
        z=z0+row*(level+.465)
        if grade>=2 and level<3:
            g.box(0,-.064,z-.331*row,w-.029,.185,.113,STEEL)
        elif n>3:
            g.panel(0,-.062,z-.328*row,w-.046,.109,STEEL)
        if office and (level>=4 or grade==0):
            g.panel(0,-.022,z,w-.149,row*.577,
                    r.choice(lit) if r.random()<.21 else r.choice(dark),.155)
            if grade and level<14:
                for j in range(1,n):
                    g.panel(-w/2+pitch*j,-.039,z,.093,row*.601,STEEL)
            continue
        for j in range(n):
            x=-w/2+(j+.5)*pitch
            litbay=r.random()<(.62 if level<3 else .284)
            if grade and level<(4 if grade>1 else 2):
                g.sign(x,-.028,z,pitch-.166,.556*row,'W',r.randrange(8),
                       r.uniform(.356,.735) if litbay else .137)
                if grade==3 and level<3:
                    g.box(x,-.084,z-.29*row,pitch-.088,.187,.094,ALLOY)
                    g.panel(x,-.041,z,.054,row*.553,body)
                    if (j+level)%4==0:
                        for k in range(4):
                            g.panel(x,-.054,z+(.117+.04*k)*row,
                                    pitch-.187,.055,'a8b1b2',.061)
            else:
                g.panel(x,-.029,z,pitch-.244,.532*row,
                        r.choice(lit) if litbay else r.choice(dark),.288 if litbay else .041)


def _pipes(g,w,h,side):
    x=(.5*w-.16)*side
    top=min(17.42,h-.409)
    g.rod((x,-.143,.224),(x,-.143,top),.061,'798387',sides=7)
    g.rod((x,-.143,top),(x,-.021,top+.108),.059,ALLOY,sides=6)
    for z in range(1,int(top),3):
        g.box(x,-.124,z,.144,.18,.056,ALLOY)
    if w>4.167 and h>7.16:
        # Exposed compressor grille above the customer zone.
        x-=side*.621
        g.box(x,-.256,5.19,.962,.491,.767,'b5b5aa')
        g.panel(x-.068,-.507,5.192,.668,.572,'445464')
        for j in range(8):g.panel(x-.068,-.515,4.95+.067*j,.628,.024,'a2aba9')
        g.box(x,-.289,4.796,1.061,.611,.058,STEEL)
        for u in (-.368,.368):
            g.rod((x+u,-.045,4.553),(x+u,-.513,4.782),.021,STEEL,sides=4)


def _office_front(g,w,h,r):
    # Distinct tower setback on the return avenue, clear of the shop sequence.
    n=max(1,round(w/2.717))
    pitch=w/n
    g.box(0,-.101,.293,w-.022,.187,.553,STEEL)
    g.box(0,-.491,4.502,w-.073,1.003,.175,STEEL)
    g.box(0,-.966,4.481,w-.091,.074,.048,PAPER,1.35)
    for j in range(n):
        x=(j+.5)*pitch-w/2
        g.sign(x,-.048,2.501,pitch-.138,3.721,'W',r.randrange(8),.348)
        g.box(x-pitch*.5+.039,-.106,2.217,.074,.205,4.42,ALLOY)
        g.panel(x,-.124,3.772,pitch-.076,.072,STEEL)
        if j%4==1:g.box(x,-.089,2.331,.061,.122,3.712,STEEL)


def _fit_edge(i,p,k,f,w,h,grade,base,details):
    r=Random(8632*i+k*301)
    if not grade:
        _upper(f,w,.715,h,r,0,base,i==418)
        return
    # The low return and its collision apron share the same reference edge.
    # No visitor obstacle is added beyond 25 cm from the surveyed wall.
    f.collide(0,-.124,1.133,w-.016,.248,2.251)
    if i==418 and w>2.95:
        _office_front(f,w,h,r)
    else:
        n=max(1,round(w/(6.31 if grade==3 else 7.84)))
        pitch=w/n
        line=r.randrange(len(DEPTS))
        for j in range(n):
            dept=DEPTS[(line+j*5)%len(DEPTS)]
            closed=(i+3*k+j)%7==0 or (grade==1 and j%4==1)
            _bay(f.at(-w/2+(j+.5)*pitch),pitch-.064,h,grade,r,dept,closed,details)
        side=(-1,1)[i%2]
        if grade==3 and w>3.42 and h>=7.8:
            _blade(f,w,h,DEPTS[line],side)
            details['blades']+=1
            if w>6.64 and h>=8.64 and (i+k)%3!=2:
                size=min(3.753,.471*w,h-5.224)
                x=-side*.035*w
                f.box(x,-.241,4.92+.5*size,size+.12,.309,size+.125,STEEL)
                f.sign(x,-.413,4.92+.5*size,size,size,'P',DEPTS[line][2],.982)
        if grade==3 and h>4.2:_pipes(f,w,h,-side)
    _upper(f,w,4.78,h,r,grade,base,i==418)


def build(source,polys,record=None):
    """Promote walls in place. Store indexes for independent exported-mesh QA."""
    added=[]
    near=sh.box(*OLD_NEAR)
    promoted=sorted(i for i,p in polys.items() if not p.intersects(near))
    D['north_promoted']=promoted
    for b,p,roof,cut,tops,suffix,frames,adjacent in _context(source,polys):
        i=b['id']
        h=b['height']
        colour=Random(i+961).choice(PAINT)
        body=G('ZoneNorthBody'+suffix)
        if record:record.slab(i,p,body)
        _slab(body,p,-.035,cut,colour)
        for top in tops:
            _slab(body,top,cut,h,colour)
            for k,a,end,w in _edges(top):
                t=G('FacadeNorth'+suffix,(a[0]+end[0])/2,(a[1]+end[1])/2,
                    0,atan2(end[1]-a[1],end[0]-a[0]))
                _upper(t,w,cut,h,Random(i*8451+k),0,colour,False)
        count=_roof_risers(G('RooftopsNorth'+suffix),b,roof)
        shape=list(p.exterior.coords)[:-1]
        if i in promoted:D['roofs'].append(shape)
        idx=len(D['walls'])
        D['walls'].append(shape)
        details=dict(windows=0,shutters=0,awnings=0,blades=0)
        for k,f,w,grade in frames:
            if record:record.edge(i,k,f,w,cut,colour,None,None)
            _fit_edge(i,p,k,f,w,cut,grade,colour,details)
            if record:record.close()
        added.append(dict(id=i,height=h,frontage=True,open_shop=False,
                          north=True,previous='distant' if i in promoted else 'middle',
                          wall=idx,shell=body.name,ledge=cut,step_loops=len(tops),
                          roof_plates=count,**details))
    return added
