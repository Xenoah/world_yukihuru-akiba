"""r8 ground finish between existing street edges and ground-floor walls.

The curb tangent comes from the original raised sidewalk collider, the private
threshold edge from a projection of the LOD1 outer ring. No new collision.
At the narrow northern street, use the outer edge of its existing drain.
"""
import json
from math import atan2,cos,sin,radians,dist,ceil
import shapely as sh
from shapely.affinity import affine_transform
from mesh import G,ROOT

PALETTE=('616a7b','646c7c','616979','686f7f','62697a','5f687a')
GROUND=.006

def _load(p):
    return json.loads((ROOT/p).read_bytes())

def _rect(b):
    x,y,z=b['center']
    w,d,h=b['size']
    a=radians(b['angle'])
    return affine_transform(sh.box(-w*.5,-d*.5,w*.5,d*.5),(cos(a),-sin(a),sin(a),cos(a),x,y))

def _projector(b):
    """Exterior frame. Local +y points away from the road, x follows curb."""
    x,y,z=b['center']
    w,d,h=b['size']
    a=radians(b['angle'])
    if (w,d,h)==(4.9,3.025,.1) and y>-48:
        s=1 if x>10 else -1
        n=(s*cos(a),s*sin(a))
        extent,length,name=w*.5,d,'Avenue'
    elif (w,d,h)==(4,3.5,.105) and x<113.5:
        s=1 if y>-13 else -1
        n=(-s*sin(a),s*cos(a))
        extent,length,name=d*.5,w,'Link'
    elif (d,h) in ((4.89,.108),(3.66,.102)) and 96<y<132:
        n=(sin(a),-cos(a))
        extent,length,name=d*.5,w,'Avenue'
    else:
        return
    return G('Apron8'+name,x+n[0]*extent,y+n[1]*extent,0,atan2(-n[0],n[1])),length,z+h/2

def _junk():
    road=next(e for e in _load('geo/osm/roads.json') if e['id']==46982301)
    for a,b in zip(road['line'],road['line'][1:]):
        if a[1]<171 or b[1]>197:continue
        y0,y1=max(171.1,b[1]),min(197,a[1])
        if y0>=y1:continue
        def at(y):return b[0]+(a[0]-b[0])*(y-b[1])/(a[1]-b[1]),y
        w=road['width']*.5+.316
        p,q=at(y0),at(y1)
        for s in (-1,1):
            g=G('Apron8Lane',*at((y0+y1)/2),0,atan2(q[1]-p[1],q[0]-p[0])+(3.141592653589793 if s<0 else 0))
            yield g.at(0,w),dist(p,q),GROUND

def _local(g,p):
    return affine_transform(p,(g.c,g.s,-g.s,g.c,-g.c*g.x-g.s*g.y,g.s*g.x-g.c*g.y))

def _world(g,p):
    return affine_transform(p,(g.c,-g.s,g.s,g.c,g.x,g.y))

def _visible(g,length,tree,edges,static,taken):
    """Only pave where a relatively parallel wall faces this street edge."""
    corridor=sh.box(-length/2,0,length/2,5.18)
    world=_world(g,corridor)
    fan=[]
    for k in sorted(tree.query(world,predicate='intersects')):
        (x,y),(u,v)=_local(g,edges[k]).coords
        if abs(x-u)<max(.2,abs(y-v)*.87):continue
        y=max(0,y);v=max(0,v)
        if y+v<=.02:continue
        arc=sh.Polygon([(x,0),(u,0),(u,v),(x,y)])
        if arc.area>.001:fan.append(arc)
    if not fan:return sh.Polygon()
    reach=sh.union_all(fan).intersection(corridor)
    occupied=sh.union_all([static.geometries[k] for k in sorted(static.query(world,predicate='intersects'))]+[p for p in taken if sh.intersects(p,world)])
    available=sh.difference(_world(g,reach),occupied,grid_size=.00001)
    toe=_world(g,sh.LineString([(-length/2,0),(length/2,0)]))
    # Do not pave a rear/side alley hidden behind the nearest street frontage.
    return sh.union_all([q for q in sh.get_parts(available)
                         if q.area>.004 and q.distance(toe)<.02])

def _layer(g,area,colour,z):
    """A simple polygon with no duplicate surfaces, including clipped returns."""
    if area.is_empty or area.area<.0001:return
    for p in sh.get_parts(sh.constrained_delaunay_triangles(area)):
        if p.area<.00001:continue
        points=list(sh.orient_polygons(p).exterior.coords)[:-1]
        g.face([(x,y,z(y) if callable(z) else z) for x,y in points],colour)

def _finish(g,length,h,p,seed):
    # Bevel the exposed side of the existing slab down to street level.
    # The low portion sits just above the asphalt. No cantilevered concrete.
    bevel=.178 if h>GROUND else 0
    if bevel:
        _layer(g,p.intersection(sh.box(-length,-.002,length,bevel)),'808997',
            lambda y: h-(h-GROUND)*min(1,max(0,y/bevel)))
    n=ceil(length/1.08)
    for i in range(n):
        x0=(i/n-.5)*length
        x1=((i+1)/n-.5)*length
        q=p.intersection(sh.box(x0,bevel,x1,5.18))
        if q.area<.001:continue
        _layer(g,q,PALETTE[(seed*3+i)%6],GROUND)
        # Narrow inlaid mortar line. No identical-depth decal pairs.
        _layer(g,q.intersection(sh.box(x0,.32,x0+.016,5.18)),'404958',.009)
        if i%2:
            _layer(g,q.intersection(sh.box(x0,1.24,x1,1.258)),'454f60',.0096)
    if not bevel:return
    drain=p.intersection(sh.box(-length,.178,length,.307))
    _layer(g,drain,'424b59',.009)
    _layer(g,drain.intersection(sh.box(-length,.274,length,.298)),'828c99',.011)
    # Occasional stainless covers and stamped slots only on uninterrupted runs.
    if seed%3==1 or length>7:
        for j in range(max(1,int(length/6))):
            u=(j-(max(1,int(length/6))-1)*.5)*5.5
            if p.covers(sh.box(u-.39,.177,u+.39,.32)):
                g.pad(u,.243,.013,.74,.126,'202938')
                for i in range(9):g.pad(u+(i-4)*.081,.243,.015,.022,.119,'858f9b')

def build():
    data=_load('art/city.json')
    rings=[]
    for b in _load('geo/plateau/buildings.json'):
        if b['id'] in {27,71,228,233}:continue
        q=sh.Polygon(b['ring'])
        if b['id']==98:q=q.intersection(sh.box(0,-40,113,70))
        rings.append(q)
    edges=[sh.LineString([a,b]) for p in rings for a,b in zip(p.exterior.coords,p.exterior.coords[1:])]
    tree=sh.STRtree(edges)
    blocks=list(rings)
    # The three original side roads in district.street carry white lines
    # and their own 0.37 m channel, centred 3.16 m from the centreline.
    for axis in [((-67,-23),(-57.49,81.2)),((-64,21),(-10,15)),((-66,47),(-5,40))]:
        blocks.append(sh.LineString(axis).buffer(3.345,cap_style='flat'))
    runs=[]
    for b in data['boxes']:
        x,y,z=b['center']
        if z-b['size'][2]/2<.11 and z+b['size'][2]/2>0:
            blocks.append(_rect(b))
        if f:=_projector(b):runs.append(f)
    for venue in data['venues']:
        # Keep a clear rectangle across the existing doorway and threshold.
        x,y=venue['entrance'][:2]
        a,b=venue['inward']
        blocks.append(affine_transform(sh.box(-1.19,-.59,1.19,.2),(b,a,-a,b,x,y)))
    static=sh.STRtree(blocks)
    taken=[]
    for i,(g,length,h) in enumerate(runs+list(_junk())):
        area=_visible(g,length,tree,edges,static,taken)
        if area.area<.01:continue
        taken.append(area.buffer(.00003,join_style='mitre'))
        _finish(g,length,h,sh.set_precision(_local(g,area),.00001),i)
