"""Ground-floor walkability of r5 city.json, in east/north metres.
Requires Python 3.10+, Shapely >= 2.1 with GEOS >= 3.10, NumPy, Pillow and a CJK font.
Run: python tools/checkwalk.py  (writes checks/walk.json and checks/walk.png).
Use --no-map for the JSON report without local CJK fonts.
No sampling grid. Every accepted path is distance-checked along its entire curve.
"""
from pathlib import Path
import argparse, json, math, hashlib, heapq, os
import shapely as shp
from shapely import Point, LineString, Polygon, box
from PIL import Image, ImageDraw, ImageFont
BASE=Path(__file__).resolve().parents[1]
STEP=.16
CLEAR_HEAD=1.80
ARC=10

def point(v):
    return float(v[0]),float(v[1])

def segments(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from segments(p)

def polygon(v):
    p=Polygon(list(map(point,v)))
    return p if p.is_valid else shp.make_valid(p)

def obstacles(d):
    solids=[]; names=[]; ignored=[]
    for i,b in enumerate(d['boxes']):
        x,y,z=b['center'];w,l,h=b['size']
        if z+h/2<=STEP+1e-8 or z-h/2>CLEAR_HEAD+STEP:
            ignored.append(i);continue
        a=math.radians(b.get('angle',0));c=math.cos(a);s=math.sin(a)
        if min(w,l,h)<=0:raise ValueError('Nonpositive dimensions in box '+str(i))
        p=Polygon([(x+u*c-v*s,y+u*s+v*c) for u,v in ((w/2,l/2),(-w/2,l/2),(-w/2,-l/2),(w/2,-l/2))])
        names.append('box:'+str(i));solids.append(p)
    for i,w in enumerate(d['walls']):
        if isinstance(w,dict):w=w['ring']
        p=polygon(w)
        if p.is_empty or p.area<1e-9:raise ValueError('Empty wall polygon '+str(i))
        names.append('wall:'+str(i));solids.append(p)
    return solids,names,ignored

def domain(d,solids,goals):
    if d.get('walk_ring'):return polygon(d['walk_ring']),'walk_ring'
    if d.get('walk_bounds'):return box(*d['walk_bounds']),'walk_bounds'
    x,y=zip(*goals);a,b,c,e=min(x),min(y),max(x),max(y)
    for g in solids:
        l,m,r,n=g.bounds;a=min(a,l);b=min(b,m);c=max(c,r);e=max(e,n)
    return box(a-1,b-1,c+1,e+1),'fallback AABB of obstacles and goals + 1 m. Floor extent not specified.'

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def shrink(start,end,portals):
    """Shortest path in a triangle corridor by tightening the visible wedge."""
    gates=[(start,start),*portals,(end,end)]
    result=[start];origin=left=right=start;li=ri=0;i=1
    while i<len(gates):
        l,r=gates[i]
        if cross(origin,right,r)>=0:
            if right==origin or cross(origin,left,r)<0:
                right,ri=r,i
            else:
                result.append(left);origin=left;right=left;ri=li;i=li+1
                continue
        if cross(origin,left,l)<=0:
            if left==origin or cross(origin,right,l)>0:
                left,li=l,i
            else:
                result.append(right);origin=right;left=right;li=ri;i=ri+1
                continue
        i+=1
    if result[-1]!=end:result.append(end)
    return result

class Walk:
    def __init__(self,solids,names,floor,r):
        self.solids=solids+[floor.boundary]
        self.names=names+['floor boundary']
        self.tree=shp.STRtree(self.solids);self.floor=floor;self.r=r
        # Circumscribed rather than inscribed buffer to keep all chord points
        # outside the requested radius. A very tight gap can be rejected.
        self.padded=(r+1e-6)/math.cos(math.pi/(4*ARC))
        exterior=floor.buffer(-self.padded,quad_segs=ARC)
        merged=shp.union_all(solids) if solids else Polygon()
        self.blockers=merged
        free=exterior.difference(merged.buffer(self.padded,quad_segs=ARC))
        self.regions=sorted(segments(free),key=lambda v:-v.area)
        self.graphs={}
        for p in self.regions:shp.prepare(p)
    def closest(self,g):
        idx=int(self.tree.nearest(g))
        return g.distance(self.solids[idx]),self.names[idx]
    def inspect(self,v):
        p=Point(v);sep,nearest=self.closest(p)
        region=next((i for i,b in enumerate(self.regions) if b.covers(p)),None)
        rec={'xy':v,'clearance_m':round(sep,5),'nearest':nearest,'component':region}
        if not self.floor.covers(p):rec['error']='outside floor'
        elif sep<self.r:rec['error']='inside obstacle or required clearance'
        elif region is None:rec['error']='within buffer tolerance'
        return rec
    def triangulate(self,n):
        if n in self.graphs:return self.graphs[n]
        cells=list(shp.constrained_delaunay_triangles(self.regions[n]).geoms)
        adjacency=[{} for _ in cells];centres=[];left={}
        for i,g in enumerate(cells):
            verts=list(g.exterior.coords)
            centres.append(tuple(g.centroid.coords[0]))
            for a,b in zip(verts,verts[1:]):
                key=(a,b) if a<b else (b,a)
                if key in left:
                    j=left.pop(key)
                    # Orient the shared edge left/right along our travel direction.
                    adjacency[i][j]=(a,b) if cross(centres[i],centres[j],a)>0 else (b,a)
                    adjacency[j][i]=adjacency[i][j][::-1]
                else:left[key]=i
        data=shp.STRtree(cells),adjacency,centres
        self.graphs[n]=data
        return data
    def plan(self,a,b):
        start=a['xy'];end=b['xy'];n=a['component']
        if n is None or b['component'] is None:return None,'endpoint unavailable'
        if n!=b['component']:return None,'different connected components'
        if start==end:return [start,end],None
        region=self.regions[n]
        if region.covers(LineString([start,end])):return [start,end],None
        tree,adj,centres=self.triangulate(n)
        s=int(tree.nearest(Point(start)));t=int(tree.nearest(Point(end)))
        queue=[(0.,0.,s)];dist={s:0.};prev={s:None}
        while queue:
            _,cost,i=heapq.heappop(queue)
            if cost!=dist[i]:continue
            if i==t:break
            for j,p in adj[i].items():
                total=cost+math.dist(centres[i],centres[j])
                if total<dist.get(j,math.inf):
                    dist[j]=total;prev[j]=i
                    heapq.heappush(queue,(total+math.dist(centres[j],centres[t]),total,j))
        if t not in prev:return None,'triangulation did not connect'
        portals=[];j=t
        while j!=s:
            i=prev[j];portals.append(adj[i][j]);j=i
        portals.reverse()
        tight=shrink(start,end,portals)
        if region.covers(LineString(tight)):
            return tight,None
        # Numerical degeneracies at shared vertices can put the tightened path
        # just outside the polygon. Fall back to safe portal midpoints.
        pts=[start]+[((a[0]+b[0])/2,(a[1]+b[1])/2) for a,b in portals]+[end]
        # Pull the chain tight with exact segment tests. Use near-monotonic
        # bisection for long corridors, then check for later shortcuts.
        out=[pts[0]];i=0
        while i<len(pts)-1:
            lo=i+1;hi=len(pts)-1
            if region.covers(LineString([pts[i],pts[hi]])):lo=hi
            else:
                while hi-lo>1:
                    m=(hi+lo)//2
                    if region.covers(LineString([pts[i],pts[m]])):lo=m
                    else:hi=m
            i=lo
            if out[-1]!=pts[i]:out.append(pts[i])
        return out,None
    def journey(self,name,a,b):
        record={'leg':name,'from':a,'to':b,'straight_m':round(math.dist(a['xy'],b['xy']),4)}
        path,reason=self.plan(a,b)
        if reason:return dict(record,passed=False,reason=reason)
        g=LineString(path) if path[0]!=path[-1] else Point(path[0])
        sep,nearest=self.closest(g)
        # Independent certificate against the unexpanded, individually indexed
        # source obstacles, not just the triangulation or sampled positions.
        if sep+1e-8<self.r or not self.floor.covers(g):
            return dict(record,passed=False,reason='failed full swept disk test',clearance_m=sep,nearest=nearest)
        return dict(record,passed=True,path=path,detour=len(path)>2,length_m=round(g.length,4),clearance_m=round(sep,5),nearest=nearest)

import numpy as np

def clipped_xy(triangle,bottom=STEP,top=CLEAR_HEAD+STEP):
    # Vertical Sutherland-Hodgman clipping to our conservative avatar slab.
    pts=[tuple(v) for v in triangle]
    for z,side in [(bottom+1e-7,1),(top-1e-7,-1)]:
        poly=[]
        for a,b in zip(pts,pts[1:]+pts[:1]):
            inside=side*(a[2]-z)>=0
            if inside:poly.append(a)
            if inside!=(side*(b[2]-z)>=0):
                t=(z-a[2])/(b[2]-a[2]);poly.append(tuple(x+t*(y-x) for x,y in zip(a,b)))
        pts=poly
    if not pts:return None
    return shp.MultiPoint([(x,y) for x,y,z in pts]).convex_hull

def shell_check(d,source,report):
    vertices=np.memmap(source,dtype='<f4',mode='r').reshape((-1,12))
    labels=[];triangles=[]
    for m in d['meshes']:
        if m['material'] in ('halo','train') or m['name'].startswith('Stroll'):continue
        st=m['offset']//48;tris=vertices[st:st+m['count'],:3].reshape((-1,3,3))
        t=tris[(tris[:,:,2].min(axis=1)<CLEAR_HEAD+STEP)&(tris[:,:,2].max(axis=1)>STEP)]
        if len(t):
            labels.extend([m['name']]*len(t));triangles.append(t)
    if not triangles:return {}
    tris=np.concatenate(triangles).astype(float)
    lo=tris[:,:,:2].min(axis=1);hi=tris[:,:,:2].max(axis=1)
    tree=shp.STRtree(shp.box(lo[:,0],lo[:,1],hi[:,0],hi[:,1]))
    cache={};failed=[];tested=0;min_sep=max(1.,report['player_radius_m'])
    r=report['player_radius_m'];probe=max(r,1.)
    for entries in report.get('observation_points',{}).values():
        for rec in entries:
            pos=Point(rec['xy']);clear=probe
            for idx in tree.query(pos,predicate='dwithin',distance=probe):
                if idx not in cache:cache[idx]=clipped_xy(tris[idx])
                if cache[idx] is not None:clear=min(clear,pos.distance(cache[idx]))
            rec['mesh_clearance_m_capped_at_probe']=round(clear,5)
            rec['mesh_clear']=clear>=r
    for legs in report['paths'].values():
        for leg in legs:
            if not leg['passed']:continue
            g=LineString(leg['path']) if len(set(map(tuple,leg['path'])))>1 else Point(leg['path'][0])
            best=probe;hit=None;tested+=1
            for idx in tree.query(g,predicate='dwithin',distance=probe):
                if idx not in cache:cache[idx]=clipped_xy(tris[idx])
                shape=cache[idx]
                if shape is None:continue
                sep=g.distance(shape)
                if sep<best:best=sep;hit=labels[idx]
            leg['mesh_clearance_m_capped_at_probe']=round(best,5)
            if hit is not None:leg['nearest_mesh']=hit
            min_sep=min(best,min_sep)
            if best+1e-8<r:failed.append(leg['leg'])
    return {'passed':not failed,'failed_legs':failed,'legs_tested':tested,'band_triangles':len(tris),'narrow_phase_triangles':len(cache),
        'probe_m':probe,'min_mesh_clearance_m_capped_at_probe':round(min_sep,5),
        'method':'Clip static triangles to walk slab, project XY and check swept path distances. Excludes halo effects, walking figures and train. Off-platform analytic mesh test.',
        'city_bin_sha256':hashlib.sha256(source.read_bytes()).hexdigest()}

def retail_paths(sequences,nav,shops,kind='retail'):
    """Verify the actual authored trajectories behind the storefronts."""
    rows=[]
    for i,record in enumerate(sequences,1):
        seq=record
        if isinstance(record,dict):
            seq=record.get('path',record.get('line',record.get('points')))
        if not seq or len(seq)<2:raise ValueError('Retail walk needs at least two points')
        path=[point(v) for v in seq]
        # Start or finish each path at its closest tested shop. The connector
        # is tested as a real segment, so an inaccessible shop cannot pass.
        _,j,flip=min((math.dist(s['xy'],path[-1 if flip else 0]),j,flip)
                     for j,s in enumerate(shops) for flip in (False,True))
        if flip:path.reverse()
        if path[0]!=shops[j]['xy']:path.insert(0,shops[j]['xy'])
        line=LineString(path);sep,near=nav.closest(line)
        leg={'leg':f'{kind} {i} from shop {j+1}','shop_index':j,'from':shops[j],
             'to':nav.inspect(path[-1]),'straight_m':round(math.dist(path[0],path[-1]),4),
             'length_m':round(line.length,4),'path':path,'clearance_m':round(sep,5),
             'nearest':near,'passed':bool(line.length>0 and sep+1e-8>=nav.r and nav.floor.covers(line))}
        if not leg['passed']:leg['reason']='supplied interior route or its shop connection is blocked'
        rows.append(leg)
    return rows

def validate(d,radius):
    solids,names,ignored=obstacles(d)
    points={k:[point(v) for v in d[k]] for k in ('route','spawns','shops')}
    if len(points['route'])<2 or not points['spawns']:raise ValueError('Need route and spawn points')
    floor,source=domain(d,solids,[p for pts in points.values() for p in pts])
    nav=Walk(solids,names,floor,radius)
    refs={k:[nav.inspect(v) for v in vs] for k,vs in points.items()}
    route=refs['route']
    observations={'machine_front_85cm':[],'reference_views':[],'board_front_1m':[]}
    def observe(label,p):
        item=nav.inspect(p)
        item['same_region_as_route']=item['component'] is not None and item['component']==route[0]['component']
        item['label']=label
        return item
    for i,pt in enumerate(d.get('vending',[])):
        # Trigger centres sit just in front of the corresponding cabinet.
        cabinet=min(d['boxes'],key=lambda b:math.dist(b['center'][:2],pt[:2]))
        x,y=point(pt);cx,cy=point(cabinet['center']);length=math.hypot(x-cx,y-cy)
        if length:
            front=(x+.85*(x-cx)/length,y+.85*(y-cy)/length)
            observations['machine_front_85cm'].append(observe(i+1,front))
    for v in d.get('views',[]):
        if v.get('floor',0)>STEP:continue
        eye=point(v['eye']);target=point(v['target'])
        observations['reference_views'].append(observe(v['name'],eye))
        if v['name']=='街区案内' and target!=eye:
            at_one=tuple(b+(a-b)/math.dist(eye,target) for a,b in zip(eye,target))
            observations['board_front_1m'].append(observe(v['name'],at_one))
    legs=[nav.journey(f'route {i+1} to {i+2}',a,b) for i,(a,b) in enumerate(zip(route,route[1:]))]
    paths={'route':legs}
    for key in ('junk','cut'):
        if key not in d:continue
        coords=[point(v) for v in d[key]]
        if key=='junk':assert coords[0]==coords[-1]==point(d['route'][-1])
        else:assert list(coords[0]) in d['junk'] and list(coords[-1]) in d['junk']
        refs[key]=[nav.inspect(v) for v in coords]
        paths[key]=[]
        for i,(a,b) in enumerate(zip(coords,coords[1:])):
            segment=LineString([a,b]);sep,near=nav.closest(segment)
            paths[key].append({'leg':f'{key} {i+1}', 'from':refs[key][i], 'to':refs[key][i+1],
                'straight_m':segment.length, 'length_m':segment.length, 'path':[a,b], 'clearance_m':round(sep,5),
                'nearest':near, 'passed':bool(sep+1e-8>=nav.r and floor.covers(segment))})
    # Prefer real clearance around display shelves, facade projections and trim.
    shop_nav=Walk([p.buffer(.22,join_style='mitre') if k.startswith('wall') else p
                  for p,k in zip(solids,names)],names,floor,max(radius,.5)) if refs['shops'] else nav
    for kind in ['spawns','shops']:
        paths[kind]=[]
        for i,src in enumerate(refs[kind]):
            j=min(range(len(route)),key=lambda j:math.dist(src['xy'],route[j]['xy']))
            name=f'{kind} {i+1} to route {j+1}'
            leg=nav.journey(name,src,route[j])
            if kind=='shops' and leg['passed']:
                wider=shop_nav.journey(name,shop_nav.inspect(src['xy']),shop_nav.inspect(route[j]['xy']))
                if wider['passed']:
                    sep,near=nav.closest(LineString(wider['path']))
                    if sep>=radius:
                        leg=dict(wider,clearance_m=round(sep,5),nearest=near,to=route[j],**{'from':src})
                        leg['extra_facade_margin']=True
            paths[kind].append(leg)
    if d.get('retail_walks'):
        paths['retail']=retail_paths(d['retail_walks'],nav,refs['shops'])
    if d.get('cafe_walk'):
        paths['cafe']=retail_paths([d['cafe_walk']],nav,refs['shops'],'cafe')
    all_legs=[j for group in paths.values() for j in group];bad=[j['leg'] for j in all_legs if not j['passed']]
    report={'passed':not bad,'failed_legs':bad,'floor_model':source,'floor_bounds':floor.bounds,
     'tested':'2D collision projection from city.json. No Unity physics, NavMesh, dynamic objects, slope or headset measurements.',
     'method':'Connected components after disk inflation, constrained triangulation and A* corridor detour. A funnel algorithm shortens the route through shared edges. Final centre-line distances to original obstacles are checked continuously by a spatial index. Detours are feasible examples, not optimal lengths.',
     'shop_path_preference':'Where possible allow at least 0.50 m to collision boxes plus 0.22 m beyond building outlines for window trim. Final distances measured against original colliders.',
     'player_radius_m':radius,'conservative_buffer_m':nav.padded,'step_m':STEP,'avatar_height_m':CLEAR_HEAD,
     'floor_assumption':'Continuous ground z=0. Obstacles with top <=0.16 m are walkable, overhead obstacles above 1.96 m intentionally ignored. Walls treated as closed solids from 0 to 5 m.',
     'source_boxes':len(d['boxes']),'source_walls':len(d['walls']),'ignored_low_or_overhead_boxes':len(ignored),
     'free_regions':len(nav.regions),'points':refs,'paths':paths,'observation_points':observations,
     'upper_views_checked_by_station_verify':[v['name'] for v in d.get('views',[]) if v.get('floor',0)>STEP],
     'summary':{k:{'passed':sum(p['passed'] for p in vs),'tested':len(vs),'detours':sum(p.get('detour',False) for p in vs),
       'min_clearance_m':min((p['clearance_m'] for p in vs if p['passed']),default=None),
       'tested_path_total_m':round(sum(p['length_m'] for p in vs if p['passed']),3)} for k,vs in paths.items()}}
    return report,nav

def draw_map(report,nav,path):
    # Camera follows the tested district rather than far-background collision.
    pts=[p['xy'] for vs in report['points'].values() for p in vs]
    pts.extend(p for vs in report['paths'].values() for leg in vs for p in leg.get('path',[]))
    x,y=zip(*pts);x0=min(x)-16;y0=min(y)-16;x1=max(x)+16;y1=max(y)+16
    W,H=1780,1170;scale=min((W-146)/(x1-x0),(H-308)/(y1-y0))
    cx,cy=(x0+x1)/2,(y0+y1)/2;canvas_y=135;view_h=H-308
    def project(p):
        return (round(W/2+(p[0]-cx)*scale),round(canvas_y+view_h/2-(p[1]-cy)*scale))
    image=Image.new('RGB',(W,H),'#0a1825');d=ImageDraw.Draw(image)
    fonts=Path(os.environ.get('CITY_FONTS','/usr/share/fonts/opentype/noto'))
    def font(n,bold=False):
        return ImageFont.truetype(str(fonts/('NotoSansCJK-Bold.ttc' if bold else 'NotoSansCJK-Regular.ttc')),n)
    def text(x,y,value,col,n=20,bold=False,anchor='lm'):
        d.text((x,y),value,font=font(n,bold),fill=col,anchor=anchor)
    bg='#0e2737';area=box(cx-W/(2*scale),cy-view_h/(2*scale),cx+W/(2*scale),cy+view_h/(2*scale))
    for g in segments(nav.floor.intersection(area)):
        d.polygon([project(p) for p in g.exterior.coords],fill=bg)
    x0,y0,x1,y1=area.bounds
    for v in range(math.ceil(x0/20)*20,math.ceil(x1),20):
        d.line([project((v,y0)),project((v,y1))],fill='#183345')
    for v in range(math.ceil(y0/20)*20,math.ceil(y1),20):
        d.line([project((x0,v)),project((x1,v))],fill='#183345')
    for g in segments(nav.blockers.intersection(area)):
        d.polygon([project(p) for p in g.exterior.coords],fill='#354959',outline='#4d6675')
        for inner in g.interiors:d.polygon([project(p) for p in inner.coords],fill=bg)
    colors={'route':'#77fae2','spawns':'#f1a7ec','shops':'#ffc377','retail':'#fff6b8','cafe':'#8ec8ff','junk':'#ff92b7','cut':'#cbb2fa'}
    for group in ('shops','spawns','route','retail','cafe','junk','cut'):
        if group not in report['paths']:continue
        for leg in report['paths'][group]:
            if leg['passed'] and leg['leg'] not in report['failed_legs']:
                d.line([project(p) for p in leg['path']],fill=colors[group],width=6 if group=='route' else 3,joint='curve')
            else:
                a,b=[project(leg[t]['xy']) for t in ('from','to')]
                n=max(1,math.ceil(math.dist(a,b)/18))
                for i in range(n):
                    d.line([tuple(round(s+(t-s)*k/n) for s,t in zip(a,b)) for k in (i,i+.5)],'#ff5e5e',width=4)
    for group in ('route','shops','spawns'):
        for i,rec in enumerate(report['points'][group]):
            px,py=project(rec['xy']);r=5 if group=='route' else 8
            d.ellipse((px-r,py-r,px+r,py+r),fill='#ff5e5e' if 'error' in rec else colors[group],outline='#091520',width=2)
            if 'error' in rec:
                d.ellipse((px-17,py-17,px+17,py+17),outline='#ff5e5e',width=3)
    for leg in report['paths'].get('retail',[]):
        px,py=project(leg['path'][-1])
        fill='#ff5e5e' if leg['leg'] in report['failed_legs'] else colors['retail']
        d.rectangle((px-4,py-4,px+4,py+4),fill=fill,outline='#091520',width=1)
    route=[p['xy'] for p in report['points']['route']+report['points'].get('junk',[])]
    labels=[((126,11),'電気街口',24,-79),((19,-6),'中央通り',-158,50),
            ((6,24),'高架下の横断歩道',-40,-99),((-57,81),'裏路地',24,-40),((-72.64,197.97),'ジャンク通り',-206,32),((-67.14,285.87),'北折返し',44,8)]
    for anchor,label,dx,dy in labels:
        q=min(route,key=lambda p:math.dist(p,anchor))
        if math.dist(q,anchor)>9:continue
        px,py=project(q);tw=round(d.textlength(label,font=font(21,True)))+32
        lx=max(12,min(W-tw-12,px+dx));ly=max(canvas_y+30,min(canvas_y+view_h-30,py+dy))
        d.line([(px,py),(lx+tw//2,ly)],fill='#b2d1d6',width=2)
        d.rounded_rectangle((lx,ly-21,lx+tw,ly+21),radius=8,fill='#0a1825',outline='#647e88')
        text(lx+16,ly,label,'#f2f8f4',21,True)
    text(58,44,'秋葉原　電気街口からジャンク通りへ', '#eaf8ff',35,True)
    text(58,96,'歩行経路の検査図　　平面衝突判定　／　半径 %.2f m　　段差 %.2f m まで'%(report['player_radius_m'],report['step_m']),'#94baca',22)
    for j,(group,label) in enumerate([('route','経路区間'),('spawns','出現地点'),('shops','店内')]):
        s=report['summary'][group]
        text(1050+j*228,52,label+'　%d/%d'%(s['passed'],s['tested']),colors[group],22,True)
    total=sum(report['summary'][k]['tested_path_total_m'] for k in ('route','junk'))
    text(1050,94,'駅から一周後まで　%.1f m　　'%total+('全地点接続' if report['passed'] else '赤線の区間に問題あり'),'#eaf8ff' if report['passed'] else '#ff5e5e',22)
    d.line((W-180,114,W-180+scale*10,114),fill='#f6faff',width=3)
    text(W-198,106,'10 m','#bfdbeb',16,anchor='rm')
    text(W-78,83,'↑ 北','#bfdbeb',19,True)
    text(58,H-136,'線は歩行者中心の通過例です。建物と障害物を灰色で示しています。実環境での通行案内には使えません。','#ddedf5',20)
    if 'retail' in report['summary']:
        r=report['summary']['retail']
        text(1150,H-136,'■　店内奥の経路　%d/%d'%(r['passed'],r['tested']),colors['retail'],20,True)
    if 'cafe' in report['summary']:
        r=report['summary']['cafe']
        text(1450,H-136,'売店・喫茶　%d/%d'%(r['passed'],r['tested']),colors['cafe'],20,True)
    text(58,H-88,'道路・経路　© OpenStreetMap contributors　 https://www.openstreetmap.org/copyright　 ODbL 1.0','#a5c3d5',19)
    text(58,H-47,'建物外形　東京都・国土交通省都市局「3D都市モデル（Project PLATEAU）千代田区（2025年度）」を加工　 CC BY 4.0　 https://creativecommons.org/licenses/by/4.0/','#a5c3d5',18)
    image.save(path)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--city',type=Path,default=BASE/'art/city.json')
    parser.add_argument('--out',type=Path,default=BASE/'checks')
    parser.add_argument('--radius',type=float,default=.30)
    parser.add_argument('--no-map',action='store_true',help='Write JSON only. Existing PNGs are left untouched.')
    args=parser.parse_args();args.out.mkdir(exist_ok=True,parents=True)
    if not (math.isfinite(args.radius) and args.radius>0):parser.error('radius must be finite and positive')
    raw=args.city.read_bytes();d=json.loads(raw);report,nav=validate(d,args.radius)
    source=args.city.with_suffix('.bin')
    if source.is_file() and d.get('meshes'):
        report['visual_geometry']=shell_check(d,source,report)
        extras=[p for vs in report['observation_points'].values() for p in vs]
        report['observation_summary']={k:sum(bool(p.get('mesh_clear') and p['same_region_as_route']) for p in vs) for k,vs in report['observation_points'].items()}
        report['observation_count']=len(extras)
        if report['visual_geometry'].get('failed_legs'):
            report['passed']=False
            report['failed_legs'].extend(report['visual_geometry']['failed_legs'])
            for kind,legs in report['paths'].items():
                report['summary'][kind]['passed']=sum(p['leg'] not in report['failed_legs'] for p in legs)
        print(json.dumps(report['visual_geometry'],indent=2))
    report['city_sha256']=hashlib.sha256(raw).hexdigest()
    (args.out/'walk.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    if not args.no_map:draw_map(report,nav,args.out/'walk.png')
    print(json.dumps(report['summary'],indent=2))
    if report['failed_legs']:
        print('Failed legs',report['failed_legs'])
        raise SystemExit(1)
if __name__=='__main__':main()
