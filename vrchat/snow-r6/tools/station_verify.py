"""Station route, platform and stair audit for the authored SnowTerminal geometry.

Run python tools/station_verify.py from the extracted source. Requires NumPy,
Shapely 2.1+ and checkwalk.py. No Unity, rendering or external downloads.
Coordinates are east/north/up in metres. See checks/station.json for results.
"""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import math
import os
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import shapely as sh
from shapely import Point, Polygon, LineString, box
from checkwalk import BASE, STEP, CLEAR_HEAD, Walk, clipped_xy, point, polygon, segments
from check_access import sightline

R=.30
EPS=1e-6
FINISH=.030  # paint, tactile dots and nonstructural tread edging
TOP=8.28
COUNT=52
RISE=TOP/COUNT

def short(x):return round(float(x),6)
def xyz(p,z):return [short(p[0]),short(p[1]),short(z)]

def shape_of(b):
    x,y,z=b['center'];w,l,h=b['size'];a=math.radians(b.get('angle',0))
    c=math.cos(a);s=math.sin(a)
    return Polygon([(x+c*u-s*v,y+s*u+c*v) for u,v in
                    ((-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2))])

def along_box(start,axis,length,b,r):
    """Exact parameter interval intersecting an oriented box rounded by radius r.

    The local rounded rectangle is two rectangles and four quarter disks. Full
    disks at the four corners are equivalent after taking the union. Its
    intersection with a line is convex, so only the extremes are required.
    """
    x,y,_=b['center'];w,d,_=b['size'];w*=.5;d*=.5
    theta=math.radians(b.get('angle',0))
    c=math.cos(theta);s=math.sin(theta)
    def local(u,v):return c*u+s*v,-s*u+c*v
    u,v=local(start[0]-x,start[1]-y);du,dv=local(*axis)
    ranges=[]
    for hw,hd in ([(w,d)] if not r else [(w+r,d),(w,d+r)]):
        low=0.;high=length
        for p,t,h in [(u,du,hw),(v,dv,hd)]:
            if abs(t)<1e-12:
                if abs(p)>h+1e-10:high=-1
            else:
                a=(-h-p)/t;b0=(h-p)/t
                low=max(low,min(a,b0));high=min(high,max(a,b0))
        if high>low+1e-9:ranges.append((low,high))
    if r:
        for x0 in (-w,w):
            for y0 in (-d,d):
                m=(x0-u)*du+(y0-v)*dv
                h2=r*r-((x0-u)*dv-(y0-v)*du)**2
                if h2<=0:continue
                h=math.sqrt(h2);a=max(0.,m-h);b0=min(length,m+h)
                if b0>a+1e-9:ranges.append((a,b0))
    if ranges:return min(a for a,b in ranges),max(b for a,b in ranges)

class Space:
    def __init__(self,d,route):
        self.boxes=d['boxes']
        self.shapes=[shape_of(b) for b in self.boxes]
        self.tree=sh.STRtree(self.shapes)
        self.heights=[(b['center'][2]-b['size'][2]*.5,b['center'][2]+b['size'][2]*.5) for b in self.boxes]
        self.walls=[polygon(w['ring'] if isinstance(w,dict) else w) for w in d['walls']]
        self.wall_tree=sh.STRtree(self.walls)
        self.bounds=box(*d['walk_bounds'])
        self.line=LineString([point(p) for p in route])
        self.platform=sh.union_all([shape for shape,(_,h) in zip(self.shapes,self.heights)
                                   if abs(h-TOP)<EPS],grid_size=.00001)
    def spans(self,a,b):
        """Subdivide a leg exactly wherever centre or disk support can change."""
        length=math.dist(a,b)
        if length<=EPS:return
        axis=((b[0]-a[0])/length,(b[1]-a[1])/length)
        events={0.,length};intersections=[]
        for j in self.tree.query(LineString([a,b]),predicate='dwithin',distance=R+EPS):
            i=int(j)
            c=along_box(a,axis,length,self.boxes[i],0.)
            disk=along_box(a,axis,length,self.boxes[i],R)
            if disk is None:continue
            events.update(disk)
            if c:events.update(c)
            intersections.append((i,c,disk))
        steps=sorted(events)
        def at(t):return (a[0]+axis[0]*t,a[1]+axis[1]*t)
        for u,v in zip(steps,steps[1:]):
            if v-u<1e-8:continue
            mid=(u+v)/2
            centre=[i for i,c,_ in intersections if c and c[0]<mid<c[1]]
            body=[i for i,_,d in intersections if d[0]<mid<d[1]]
            yield at(u),at(v),centre,body
    def support(self,active,z):
        # No instantaneous jumps to surfaces that sit more than one riser above
        # the previous support. Reachability is checked again on descent.
        return max([(0.,-1)]+[(self.heights[j][1],j) for j in active if self.heights[j][1]<=z+STEP+EPS])
    def edge(self):
        """Screen the platform perimeter for openings other than the stair."""
        # Snap shared rotated edges at 0.01 mm to avoid treating floating-point
        # seams between a coplanar top tread and platform as open drop-offs.
        platform=self.platform
        rails=sh.union_all([shape for shape,(z,h) in zip(self.shapes,self.heights)
                            if z<=TOP+STEP and h>=TOP+.90])
        steps=sh.union_all([shape for shape,(_,h) in zip(self.shapes,self.heights)
                            if abs(h-(TOP-RISE))<.001])
        if platform.is_empty:return {'passed':False,'error':'no upper support'}
        boundary=platform.boundary
        gap=boundary.difference(rails.buffer(R-.0001,quad_segs=24).union(steps.buffer(.002)))
        return dict(passed=bool(gap.length<.001),area_m2=short(platform.area),
                    perimeter_m=short(boundary.length),unprotected_m=short(gap.length),
                    open_sections=[list(map(short,s.bounds)) for s in sh.get_parts(gap) if s.length>.001][:12])
    def walk(self,route,leading):
        z=route[0][2];s=0.;errors=[];profile=[];changes=[];min_head=float('inf')
        max_rise=0.;max_drop=0.;offsets=[]
        def fail(msg,p,**fields):
            if len(errors)<20:errors.append(dict(issue=msg,feet=xyz(p,z),**fields))
        for index,(p,q) in enumerate(zip(route,route[1:])):
            a,b=point(p),point(q)
            if math.dist(a,b)<EPS and abs(p[2]-q[2])>STEP+EPS:fail('vertical teleport',a)
            for u,v,center,body in self.spans(a,b):
                new,under=self.support(body if leading else center,z)
                diff=new-z;max_rise=max(max_rise,diff);max_drop=max(max_drop,-diff)
                if abs(diff)>STEP+EPS:fail('step exceeds limit',u,delta_m=short(diff))
                if abs(diff)>EPS:
                    changes.append(dict(s_m=short(s),feet=xyz(u,new),rise_m=short(diff),box=under))
                # The centre model already includes a one-step allowance for
                # the toe. The leading model lifts at first disk contact.
                toe=EPS if leading else STEP+EPS
                for j in body:
                    low,high=self.heights[j]
                    if high<=new+toe:continue
                    if low<max(z,new)+CLEAR_HEAD-EPS:
                        fail('body collider',u,box=j,box_z_m=[short(low),short(high)],support_m=short(new))
                    elif low>=new:min_head=min(min_head,low-new)
                if new<5-EPS:
                    line=LineString([u,v])
                    for i in self.wall_tree.query(line,predicate='dwithin',distance=R-EPS):
                        fail('building wall',u,wall=int(i))
                z=new;length=math.dist(u,v)
                profile.append((u,v,z,under,s,length))
                s+=length
            delta=abs(z-q[2]);offsets.append(delta)
            # A declared vertex can lie on a riser. Either adjacent level is
            # admissible for its centre, plus the toe offset for disk support.
            if delta>(2 if leading else 1)*STEP+.002:
                fail('route elevation differs from support',b,waypoint=index+1,declared_m=q[2])
        if not self.bounds.covers(self.line) or self.line.distance(self.bounds.boundary)<R-EPS:
            fail('outside walkable bounds',point(route[0]))
        if abs(z-route[-1][2])>.025:fail('did not reach destination floor',point(route[-1]))
        moves=[c for c in changes if abs(c['rise_m'])>.12]
        widths=[short(b['s_m']-a['s_m']) for a,b in zip(moves,moves[1:])]
        landing_runs=[w for w in widths if w>=.98]
        lengths=Counter()
        for a,b,h,under,s0,length in profile:
            if EPS<h<TOP-EPS:lengths[under]+=length
        landings=[short(w) for w in lengths.values() if w>=.98]
        runs=[w for w in widths if w<.98]
        if len(moves)!=COUNT or len(landing_runs)!=2 or len(landings)!=2 or any(w<.2998 for w in runs):
            fail('expected 52 steps, treads at least .30 m and two landings of at least 1 m',point(route[-1]))
        if any(abs(abs(m['rise_m'])-RISE)>.002 for m in moves):
            fail('riser pitch inconsistent',point(route[-1]))
        return dict(passed=not errors,errors=errors,spans=len(profile),length_xy_m=short(s),
                    risers=len(moves),landings_m=landings,landing_plus_tread_m=landing_runs,
                    min_run_m=min(runs,default=None),
                    max_rise_m=short(max_rise),max_drop_m=short(max_drop),
                    min_overhead_box_m=short(min_head) if math.isfinite(min_head) else None,
                    max_waypoint_height_offset_m=short(max(offsets,default=0.)),
                    final_floor_m=short(z),steps=changes),profile

class SurfaceCheck:
    """Separate collision audit of the visible triangle stream at varying z."""
    def __init__(self,d,source,space):
        v=np.memmap(source,dtype='<f4',mode='r').reshape(-1,12)
        blocks=[];names=[];car=[];self.displays=[]
        pts=[space.line,space.platform,*[Point(point(x['eye'])) for x in d['views'] if x.get('floor',0)>STEP]]
        x,y,u,vmax=sh.total_bounds(pts)
        for m in d['meshes']:
            if m['material']=='halo' or m['name'].startswith('Stroll'):continue
            j=m['offset']//48
            tri=v[j:j+m['count'],:3].reshape(-1,3,3)
            if m['name']=='PlatformDrinks_print':
                self.displays.extend(v[j:j+m['count'],:6].astype(float).reshape(-1,6,6))
            if m['material']=='train':
                car.append(tri.reshape(-1,3))
                continue
            take=((tri.max(axis=1)>=[x-R-.01,y-R-.01,0.]).all(axis=1)&
                  (tri.min(axis=1)<=[u+R+.01,vmax+R+.01,TOP+6.0]).all(axis=1))
            blocks.append(tri[take]);names.extend([m['name']]*int(take.sum()))
        self.labels=names
        self.tri=np.concatenate(blocks).astype(float)
        lo=self.tri.min(axis=1);hi=self.tri.max(axis=1)
        self.tree=sh.STRtree(sh.box(lo[:,0],lo[:,1],hi[:,0],hi[:,1]))
        self.minz=lo[:,2];self.maxz=hi[:,2];self.cache={}
        # Every point of a translating train stays inside this infinite prism,
        # covering all phases without temporal sampling.
        dx,dy,dz=d['train']['vector']
        if abs(dz)>EPS:raise ValueError('Vertical train motion needs a different envelope')
        self.norm=np.array([-dy,dx])/math.hypot(dx,dy)
        points=np.concatenate(car).astype(float)
        normal=points[:,:2]@self.norm
        self.car=(float(normal.min()),float(normal.max()),float(points[:,2].min()),float(points[:,2].max()))
    def contacts(self,a,b,z,allow):
        line=LineString([a,b]) if a!=b else Point(a)
        low=z+allow;high=z+CLEAR_HEAD
        cand=self.tree.query(line,predicate='dwithin',distance=R+EPS)
        hits=[]
        for i in cand[(self.minz[cand]<high)&(self.maxz[cand]>low)]:
            key=(i,round(low,7),round(high,7))
            if key not in self.cache:self.cache[key]=clipped_xy(self.tri[i],low,high)
            section=self.cache[key]
            if section is None:continue
            distance=section.distance(line)
            # Binary positions are float32. A touching tread edge is allowed,
            # while penetration by more than 0.1 mm is recorded.
            if distance<R-.0001:
                hits.append((self.labels[i],short(distance),list(map(short,section.bounds))))
        c,d,l,h=self.car
        gap=math.inf
        if h>z and l<high:
            a0,b0=sorted((np.dot(a,self.norm),np.dot(b,self.norm)))
            gap=max(0.,c-b0,a0-d)
        return hits,gap
    def profile(self,path,leading):
        counts=Counter();failures=[];gap=math.inf;room=math.inf;overhead=None
        for a,b,z,under,s,length in path:
            hits,sep=self.contacts(a,b,z,FINISH if leading else STEP+FINISH)
            gap=min(gap,sep)
            # Minimum visible head clearance is independent of the collider
            # overhead. The signs, clocks and luminaires have no box proxies.
            line=LineString([a,b])
            ids=self.tree.query(line,predicate='dwithin',distance=R)
            ids=ids[(self.maxz[ids]>z+CLEAR_HEAD)&(self.minz[ids]<z+room)]
            for j in ids[np.argsort(self.minz[ids])]:
                if self.minz[j]>=z+room:break
                lo=max(z+CLEAR_HEAD,self.minz[j]);hi=min(z+room,self.maxz[j]+EPS)
                def touches(top):
                    projection=clipped_xy(self.tri[j],z+CLEAR_HEAD,top)
                    return projection is not None and line.distance(projection)<R-.0001
                if not touches(hi):continue
                while hi-lo>.0001:
                    mid=(lo+hi)/2
                    if touches(mid):hi=mid
                    else:lo=mid
                room=hi-z;overhead=self.labels[j]
            if hits:
                counts.update(n for n,_,_ in hits)
                if len(failures)<12:
                    name,dist,bounds=min(hits,key=lambda h:h[1])
                    failures.append(dict(at_m=short(s),feet=xyz(a,z),mesh=name,distance_m=dist,xy_bounds=bounds))
        return dict(passed=bool(not counts and gap>=R),contacts=dict(counts),examples=failures,
                    closest_overhead_mesh=overhead,min_visible_headroom_m=short(room) if math.isfinite(room) else None,
                    min_to_train_envelope_m=short(gap) if math.isfinite(gap) else None)

def platform_displays(space,visual,profile):
    """The two upper vending machines are scenery, independent of street audio."""
    areas=[(p,'box:'+str(i)) for i,(p,(z,t)) in enumerate(zip(space.shapes,space.heights))
           if t>TOP+STEP and z<TOP+CLEAR_HEAD and p.intersects(space.platform)]
    blockers=[p for p,_ in areas];names=[n for _,n in areas]
    if not visual.displays:return []
    route=sh.union_all([LineString([a,b]) for a,b,z,*_ in profile if abs(z-TOP)<EPS])
    navs=[Walk(blockers,names,space.platform,r) for r in (.40,R)] if not route.is_empty else []
    checks=[]
    for i,v in enumerate(visual.displays):
        a,b,c,e=v[[0,1,2,5],:3];n=v[0,3:6]
        eye=(a+c)*.5+n*.956
        eye[2]=TOP+1.6
        position=point(eye)
        if navs:dest=point(sh.shortest_line(Point(position),route).coords[-1])
        result=dict(index=i+1,eye=xyz(eye,eye[2]),sightlines=25)
        for nav in navs:
            leg=nav.journey(f'platform cabinet {i+1}',nav.inspect(position),nav.inspect(dest))
            if not leg['passed']:continue
            path=leg['path']
            if all(not hits and gap>=R for hits,gap in
                   [visual.contacts(p,q,TOP,FINISH) for p,q in zip(path,path[1:])]):
                result.update(connected=True,path=path,clearance_m=leg['clearance_m']);break
        bounds=np.stack([a,b,c,e,eye])
        candidates=visual.tree.query(box(*bounds.min(axis=0)[:2],*bounds.max(axis=0)[:2]))
        tri=visual.tri[candidates[(visual.maxz[candidates]>=bounds[:,2].min())&
                                  (visual.minz[candidates]<=bounds[:,2].max())]]
        count=sum(sightline(eye,a+(b-a)*u+(e-a)*t,tri) is not None
                  for u in np.linspace(.02,.98,5) for t in np.linspace(.03,.97,5))
        result.update(blocked=count,passed=count==0 and result.get('connected',False))
        checks.append(result)
    return checks

def upper_views(d,space,visual):
    results=[]
    for v in d.get('views',[]):
        z=v.get('floor',0.)
        if z<=STEP:continue
        xy=point(v['eye']);pos=Point(xy)
        support,under=space.support(space.tree.query(pos,predicate='intersects').tolist(),z)
        conflicts=[]
        for j in space.tree.query(pos,predicate='dwithin',distance=R-EPS):
            lo,hi=space.heights[j]
            if hi>z+STEP+EPS and lo<z+CLEAR_HEAD-EPS:conflicts.append(int(j))
        hits,gap=visual.contacts(xy,xy,z,STEP+FINISH)
        results.append(dict(name=v['name'],feet=xyz(xy,z),eye_offset_m=short(v['eye'][2]-z),
                            actual_floor_m=short(support),support_box=under,conflicts=sorted(conflicts),
                            static_contacts=sorted(set(h[0] for h in hits)),train_gap_m=short(gap) if math.isfinite(gap) else None,
                            passed=bool(abs(support-z)<.02 and not conflicts and not hits and gap>=R)))
    return results

def verify(d,source,diagram_path=None):
    route=d['station_walk']
    if len(route)<2 or any(len(p)!=3 or not all(map(math.isfinite,p)) for p in route):
        raise ValueError('station_walk must contain at least two finite XYZ waypoints')
    if abs(route[0][2])>STEP or abs(route[-1][2]-TOP)>.02:
        raise ValueError('station_walk must start on the ground and finish on the platform')
    # Verify an actual connector to a spawn or already audited street waypoint.
    candidates=[(math.dist(point(p),point(route[0])),kind,i,p)
                for kind in ('spawns','route') for i,p in enumerate(d[kind])]
    dist,kind,i,p=min(candidates)
    connector=[*point(p),0.]
    if dist>EPS:route=[connector]+route
    space=Space(d,route);visual=SurfaceCheck(d,source,space)
    edge=space.edge()
    views=upper_views(d,space,visual)
    tests={}
    for strategy,leading in [('centre',False),('leading_disk',True)]:
        for direction,x in [('up',route),('down',route[::-1])]:
            record,profile=space.walk(x,leading)
            if not leading and direction=='up':section=profile
            record['visible_geometry']=visual.profile(profile,leading)
            record['passed']=record['passed'] and record['visible_geometry']['passed']
            tests[strategy+'_'+direction]=record
    drinks=platform_displays(space,visual,section)
    summary=dict(passed=all(r['passed'] for r in tests.values()) and all(v['passed'] for v in views)
                 and edge['passed'] and all(v['passed'] for v in drinks),
                 walks_passed=sum(r['passed'] for r in tests.values()),walks_tested=len(tests),
                 platform_displays_passed=sum(v['passed'] for v in drinks),platform_displays_tested=len(drinks),
                 platform_sightlines=sum(v['sightlines'] for v in drinks),
                 platform_sightlines_obstructed=sum(v['blocked'] for v in drinks),
                 upper_views_passed=sum(v['passed'] for v in views),upper_views_tested=len(views),
                 platform_edge=edge['passed'],station_waypoints=len(d['station_walk']),
                 static_triangles_in_zone=len(visual.tri),model_height_m=CLEAR_HEAD,
                 model_radius_m=R,step_limit_m=STEP,platform_m=TOP)
    if diagram_path:diagram(d,space,summary,section,tests,drinks,diagram_path)
    return dict(summary=summary,connector=dict(group=kind,one_based_index=i+1,xy_m=short(dist)),
                platform_edge=edge,upper_views=views,platform_displays=drinks,walks=tests,
                method=['Intersect every oriented collider analytically against each segment and a 30 cm swept disk. Subdivide at all support events.',
                        'Traverse both ways, first lifting at centre contact with one riser toe allowance, then at the first leading disk contact. Floor height is solved from collider tops.',
                        'Check static triangles in a vertical slab at each solved elevation. First 30 mm are reserved for surface finishes. Centre case allows one more 160 mm step at the toe. Ignore halo effects.',
                        'The train is bounded by its complete infinite swept prism along the declared horizontal path. Distance is from the walker centre line.',
                        'Test 8.28 m slab edges for continuous coverage within one radius by barriers from at most 0.16 m up to at least 0.90 m, except the stair entrance.'],
                limits='Static authored geometry and moving-train envelope only. No measured controller physics, Unity, VR or multiplayer performance. Connector joins an independently checked street waypoint or spawn. Edge coverage does not test jumping or climbing.')

def diagram(data,space,summary,profile,tests,drinks,path):
    """Draw the tested collider cross-sections and solved support elevations."""
    fonts=Path(os.environ.get('CITY_FONTS','/usr/share/fonts/opentype/noto'))
    names=[fonts/f'NotoSansCJK-{weight}.ttc' for weight in ['Regular','Bold']]
    if not all(f.is_file() for f in names):
        print('Diagram skipped. Point CITY_FONTS at the Noto Sans CJK collection.')
        return
    if not profile:return
    W=1820;H=1220
    canvas=Image.new('RGB',(W,H),'#081725')
    pen=ImageDraw.Draw(canvas)
    def text(x,y,label,col='#deeffa',size=21,bold=False,anchor='lm'):
        pen.text((x,y),label,fill=col,font=ImageFont.truetype(str(names[int(bold)]),size),anchor=anchor)
    gold='#ffc573';aqua='#64e8d9';sky='#89c6ff';muted='#aac8da';grid='#204153'
    passed=summary['passed'];status=aqua if passed else '#ff867d'
    base=tests['centre_up'];distance=base['length_xy_m']
    text(55,51,'秋葉原　改札からホームまで',size=36,bold=True)
    text(55,103,'歩行経路の立体検査　　身長 1.80 m　／　半径 0.30 m　／　段差上限 0.16 m',muted,22)
    text(1765,51,'往復検査　%d / %d　　%s'%(summary['walks_passed'],summary['walks_tested'],
          '全項目通過' if passed else '要確認'),status,27,True,'rm')
    text(1765,102,'歩行中心と円の前端でそれぞれ昇降　　片道の水平距離 %.2f m'%distance,muted,21,False,'rm')
    # Keep both floors at the same scale.
    upper=sh.union_all([p for p,(_,h) in zip(space.shapes,space.heights) if abs(h-TOP)<EPS])
    x0,y0,x1,y1=space.line.union(upper).bounds
    scale=min(778/(x1-x0+3),397/max(y1-y0+3,26));cx=(x0+x1)/2
    def classify(z):return 0 if z<=STEP*.5 else 2 if z>=TOP-EPS else 1
    for panel,level in enumerate((0.,TOP)):
        cy=(y0+y1)/2 if panel else 8.85
        left=53+panel*875;right=left+838
        pen.rounded_rectangle((left,154,right,653),15,fill='#102b3b')
        text(left+24,189,'地上　改札と構内通路' if not panel else '上層　ホームと階段口',size=24,bold=True)
        text(right-27,189,f'床面 +{level:.2f} m　　↑ 北',muted,19,False,'rm')
        def pos(p):return (round((left+right)*.5+(p[0]-cx)*scale),round(432-(p[1]-cy)*scale))
        bounds=box(cx-407/scale,cy-201/scale,cx+407/scale,cy+201/scale)
        def fill(g,color,edge):
            for k in segments(g.intersection(bounds)):
                pen.polygon([pos(p) for p in k.exterior.coords],fill=color,outline=edge)
                for ring in k.interiors:pen.polygon([pos(p) for p in ring.coords],fill='#102b3b')
        if panel:fill(upper,'#1e4658','#45697b')
        else:
            for wall in space.walls:
                if wall.intersects(bounds):fill(wall,'#334c5d','#4f687a')
        for i in space.tree.query(bounds):
            z,t=space.heights[i]
            if z<=level+CLEAR_HEAD and t>level+STEP:fill(space.shapes[i],'#455e6d','#5c788a')
            if RISE-EPS<=t<TOP-EPS and abs(t/RISE-round(t/RISE))<.0001:
                fill(space.shapes[i],'#564e43','#867054')
        for a,b,z,*_ in profile:
            label=classify(z)
            if label not in (panel*2,1):continue
            pen.line([pos(a),pos(b)],fill=[aqua,gold,sky][label],width=6)
        for k,q in enumerate((profile[0][0],profile[-1][1])):
            if k!=panel:continue
            x,y=pos(q)
            pen.ellipse((x-10,y-10,x+10,y+10),fill=sky if panel else aqua,outline='#081725',width=3)
        if not panel:
            if data.get('cafe_walk'):pen.line([pos(p) for p in data['cafe_walk']],fill=sky,width=3)
            shop=max(data['shops'],key=lambda p:p[0]) if data.get('shops') else None
            if shop and shop[0]>140:
                x,y=pos(shop)
                pen.ellipse((x-7,y-7,x+7,y+7),fill=gold,outline='#081725',width=2)
                text(x-13,y+17,'構内売店',gold,17,True,'rm')
        elif drinks and all(v.get('connected') for v in drinks):
            for screen in drinks:
                x,y=pos(screen['eye'])
                pen.line([pos(p) for p in screen['path']],fill=gold,width=3)
                pen.ellipse((x-5,y-5,x+5,y+5),fill=gold)
            pen.line([(x,y),(x+25,y+68)],fill=gold,width=1)
            text(x+34,y+68,'ホームの自販機',gold,17,True)
        if panel:
            overhead=base['visible_geometry']['min_visible_headroom_m']
            gap=base['visible_geometry']['min_to_train_envelope_m']
            if overhead and gap:
                text(left+26,254,f'経路上の最小有効高さ　{overhead:.3f} m',muted,18)
                text(left+26,291,f'歩行中心から列車の移動範囲まで　最短 {gap:.3f} m',muted,18)
        px=right-32 if panel else left+189;py=625 if panel else 263
        pen.line([(px-5*scale,py),(px,py)],fill='#eff5ff',width=3)
        text(px-5*scale-12,py,'5 m',muted,16,False,'rm')
    n=base['risers'];pitch=base['max_rise_m']
    text(55,703,'歩行中心の高さ断面',size=25,bold=True)
    text(1765,703,f'{n} 段　　最大段差 {pitch*1000:.2f} mm　　踊り場 {len(base["landings_m"])} か所',gold,22,True,'rm')
    xstart=147;xend=1764;bottom=993;unit=(xend-xstart)/max(distance,1.)
    def section(s,z):return round(xstart+unit*s),round(bottom-z*27)
    for level in [0,2,4,6,TOP]:
        _,v=section(0,level);pen.line([(xstart,v),(xend,v)],fill=grid,width=1)
        text(xstart-17,v,f'{level:g} m',muted,18,False,'rm')
    for h in range(0,math.ceil(distance),10):
        x,_=section(h,0)
        pen.line([(x,755),(x,bottom+6)],fill=grid,width=1)
        text(x,bottom+28,f'{h} m',muted,17,False,'mm')
    old=profile[0][2]
    for a,b,z,under,s,length in profile:
        pa,pb=section(s,z),section(s+length,z)
        shade=[aqua,gold,sky][classify(z)]
        pen.line([section(s,old),pa,pb],fill=shade,width=4)
        old=z
    text(55,1075,'横軸は経路に沿った水平距離です。灰色は通行を遮る構造物、橙色は階段区間です。実機での歩行挙動は別途確認が必要です。',size=20)
    text(55,1133,'道路・経路　© OpenStreetMap contributors　 https://www.openstreetmap.org/copyright　 ODbL 1.0　　駅構内とホームの形状は創作です。',muted,18)
    text(55,1178,'建物外形　東京都・国土交通省都市局「3D都市モデル（Project PLATEAU）千代田区（2025年度）」を加工　 CC BY 4.0　 https://creativecommons.org/licenses/by/4.0/',muted,18)
    canvas.save(path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--city',type=Path,default=BASE/'art/city.json')
    p.add_argument('--out',type=Path,default=BASE/'checks')
    p.add_argument('--no-map',action='store_true',help='Suppress optional Japanese diagram')
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    raw=a.city.read_bytes();d=json.loads(raw);source=a.city.with_suffix('.bin')
    r=verify(d,source,None if a.no_map else a.out/'station.png')
    r['city_sha256']=hashlib.sha256(raw).hexdigest()
    r['city_bin_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
    (a.out/'station.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(r['summary'],ensure_ascii=False,indent=2))
    if not r['summary']['passed']:
        for k,t in r['walks'].items():
            if not t['passed']:print(k,t['errors'][:2],t['visible_geometry']['examples'][:2])
        print(r['platform_edge'],[v for v in r['upper_views'] if not v['passed']])
        raise SystemExit(1)

if __name__=='__main__':main()
