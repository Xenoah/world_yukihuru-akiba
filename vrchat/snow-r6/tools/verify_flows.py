"""Offline r7 occupancy checks in ENU metres. Run python tools/verify_flows.py.

Distances measure ENU route centres over both full legs and all timing offsets.
The safety envelope uses 0.49 m radius for bags and coats, 0.30 m for foot
support, and a vertical slab from 30 mm (above paint) to 2 m. The ground
baseline is the world floor at z=0. Elevated pavement tops are collider-derived.
Cosmetic halos, elevated rolling stock and the platform NPC are excluded.

Sightlines use the r6.1 camera azimuth and 70 degree horizontal field of view.
They measure chest visibility against static two-sided geometry alone, without
dynamic occlusion, animation detail, distance LOD, fog or stereo rendering.
Run with the original city.json, city.bin and accompanying geo/osm/routes.json.
Dependencies: NumPy, Shapely 2.1+ and Pillow. Use --out FILE to save a report.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import atan2, cos, dist, isfinite, radians, sin
from pathlib import Path

import numpy as np
import shapely as sh

from checkwalk import clipped_xy
from station_verify import Space
from flows import build
from mobility import walk


def track(p):
    a,b = p['start'][:2],p['end'][:2]
    return sh.Point(a) if a == b else sh.LineString([a,b])


class Mesh:
    def __init__(self,scene,source):
        v=np.memmap(source,dtype='<f4',mode='r').reshape(-1,12)
        arrays=[]
        self.names=[]
        self.starts=[]
        count=0
        for m in scene['meshes']:
            if m['name'].startswith(('Stroll','Crowd','Flow')) or m['material'] in ('train','halo'):
                continue
            n=m['offset']//48
            t=v[n:n+m['count'],:3].reshape(-1,3,3)
            t=t[(t[:,:,2].min(1)<2.14)&(t[:,:,2].max(1)>.03)]
            if len(t):
                self.starts.append(count)
                self.names.append(m['name'])
                arrays.append(t)
                count+=len(t)
        # Standalone r7 additions. Test them even when art/city.* is the
        # unmodified r6.1 base. Don't mix their global streams with a build.
        import mesh
        import shop_scene
        old_streams=mesh.streams
        mesh.streams={}
        try:
            shop_scene.build()
            self.shop_tris=0
            for (name,material),data in mesh.streams.items():
                t=np.asarray(data).reshape(-1,12)[:,:3].reshape(-1,3,3)
                self.shop_tris+=len(t)
                t=t[(t[:,:,2].min(1)<2.14)&(t[:,:,2].max(1)>.03)]
                if len(t):
                    self.starts.append(count)
                    self.names.append(name+'_'+material)
                    arrays.append(t)
                    count+=len(t)
        finally:
            mesh.streams=old_streams
        self.t=np.concatenate(arrays)
        self.lo=self.t.min(1)
        self.hi=self.t.max(1)
        self.tree=sh.STRtree(sh.box(self.lo[:,0],self.lo[:,1],self.hi[:,0],self.hi[:,1]))
        self.cache={}

    def distance(self,path,z):
        ids=self.tree.query(path,predicate='dwithin',distance=.61)
        ids=ids[(self.lo[ids,2] < z+2) & (self.hi[ids,2]>z+.03)]
        nearest=.61
        label=''
        for i in ids:
            if (i,z) not in self.cache:
                self.cache[i,z]=clipped_xy(self.t[i],z+.03,z+2)
            hull=self.cache[i,z]
            if hull is None: continue
            d=hull.distance(path)
            if d<nearest:
                nearest=d
                label=self.names[np.searchsorted(self.starts,i,side='right')-1]+str(tuple(round(float(c),3) for c in self.t[i].mean(0)))
                if d==0:break
        return nearest,label



def unoccluded(mesh,eye,target):
    """Segment vs triangle at chest height, two-sided. Pedestrians excluded."""
    ray=sh.LineString([eye[:2],target[:2]])
    ids=mesh.tree.query(ray,predicate='intersects')
    ids=ids[(mesh.lo[ids,2]<eye[2]) & (mesh.hi[ids,2]>target[2])]
    if len(ids)==0:
        return True
    a,b,c=mesh.t[ids].transpose(1,0,2)
    d=np.asarray(target)-eye
    e,f=b-a,c-a
    r=eye-a
    h=np.cross(d,f)
    q=np.cross(r,e)
    dot=lambda a,b:(a*b).sum(axis=-1)
    den=dot(e,h)
    keep=abs(den)>1e-9
    den=np.where(keep,den,1.)
    u,v,t=dot(r,h)/den,dot(d,q)/den,dot(f,q)/den
    return not np.any(keep&(u>=0)&(v>=0)&(u+v<=1)&(t>=0)&(t<=1))


def cameras(people,d,mesh):
    """Frustum proxy, then line-of-sight to a standing chest through fixed geometry."""
    result={}
    for index,(x,y,z,yaw) in enumerate(d['spawns']):
        angle=radians(90-yaw)
        result['spawn'+str(index)]=((x,y,1.6),angle)
    for view in d['views']:
        if view['name'] in ('交差点','駅前','ジャンク通り'):
            a,b=view['eye'],view['target']
            result[view['name']]=(tuple(a),atan2(b[1]-a[1],b[0]-a[0]))
    samples={}
    for name,(eye,yaw) in result.items():
        def seen(p,t):
            v=walk(p,t)[0]
            u=atan2(v[1]-eye[1],v[0]-eye[0])
            target=v[:2]+[v[2]+1.26]
            return (2.1<=dist(eye[:2],v[:2])<=42 and cos(u-yaw)>=cos(radians(35))
                    and unoccluded(mesh,eye,target))
        samples[name]={str(t):sum(seen(p,t) for p in people) for t in (0,6,12,18)}
    return samples


def avenue():
    """Use district.street's existing OSM inputs and 3 m pavement intervals."""
    src=Path(__file__).resolve().parents[1]/'geo/osm/routes.json'
    data=json.loads(src.read_text(encoding='utf8'))
    sides=[sh.LineString(data['avenue_'+side+'_side']['line']) for side in ('west','east')]
    def centre(y):
        cut=sh.LineString([(-50,y),(90,y)])
        return sum(edge.intersection(cut).x for edge in sides)/2
    axis=sh.LineString([(centre(y),y) for y in range(-72,99,3)])
    zebras=[(centre(y),y) for y in (24.31,-12.9,39)]
    return axis,zebras


def verify_trip(p):
    """Check centre, direction and timing against r6's analytical walk."""
    start,end=p['start'],p['end']
    run,wait=p['travel'],p['pause']
    for origin,dest,k in ((start,end,0),(end,start,1)):
        t=k*(run+wait)-p['phase']
        for fraction in (.01,.5,.99):
            xyz,direction,_=walk(p,t+run*fraction)
            expected=[a+(b-a)*fraction for a,b in zip(origin,dest)]
            assert dist(xyz[:2],expected[:2])<1e-6
            assert cos(direction-p['heading'])*(-1)**k>.99999
        position,_,swing=walk(p,t+run+.5*wait)
        assert dist(position,dest)<1e-6 and abs(swing)<1e-6

def audit(source):
    d=json.loads(source.read_text(encoding='utf8'))
    floor=Space(d,d['station_walk'])
    mesh=Mesh(d,source.with_suffix('.bin'))
    people=build()
    axis,zebras=avenue()
    crossing_counts=Counter()
    errors=[]
    minima={}
    def check(p,label,clearance,threshold,other):
        if clearance<minima.get(label,[1e8])[0]:
            minima[label]=[float(clearance),p['name'],other]
        if clearance<threshold-1e-6:
            errors.append([p['name'],label,round(float(clearance),4),other])
    visible=[sh.LineString([(120.5,10.98),(x,9.52)]) for x in (119.48,121.52)]
    pavements=sh.union_all([p for p,(_,z) in zip(floor.shapes,floor.heights)
                            if abs(z-.096)<.01],grid_size=.00001)
    paths=[]
    intervals=0
    max_gap=0
    for p in people:
        path=track(p)
        x,y,z=p['start']
        assert p['travel']>=1 and p['pause']>0 and 0<=p['phase']<2*(p['travel']+p['pause'])
        assert p['steps']>=0 and isfinite(p['heading']) and p['end'][2]==z
        if z>.04:
            check(p,'pavement_edge',path.distance(pavements.boundary),.30,'elevated')
        if p['steps']:
            verify_trip(p)
            assert .87<path.length/p['travel']<1.5
            assert abs(p['heading']-atan2(p['end'][1]-y,p['end'][0]-x))<1e-6
        else:
            assert path.length==0
        if p['zone']=='station':
            # Local station boulevard coordinates. The painted side line is
            # 3.35m from the centre, the sidewalk starts beyond 3.65m.
            road=sh.LineString([(65+u*cos(.015),-13-u*sin(.015)) for u in (-44,60)])
            check(p,'station_road_axis',path.distance(road),3.65+.30,'boulevard')
        if p['zone']=='chuo':
            if p['kind']=='cross':
                assert p['pause']>=5 and p['steps']
                cx,cy=min(zebras,key=lambda v:abs(v[1]-path.centroid.y))
                crossing_counts[str(cy)]+=1
                for x,y,z in (p['start'],p['end']):
                    transverse=(x-cx)*sin(.099)+(y-cy)*cos(.099)
                    # 4.18 m zebra width. Check full body, including both
                    # points beyond the lane paint where the walkers rest.
                    check(p,'zebra_edge',2.09-abs(transverse),.49,cy)
                    check(p,'crossing_rest',axis.distance(sh.Point(x,y)),11.,cy)
                assert (p['start'][0]-cx)*(p['end'][0]-cx)<0
            else:
                check(p,'avenue_axis',axis.distance(path),10.4+.49,'lane stripe')
        for old in d['walkers']:
            if old['start'][2] < 2:
                check(p,'r6',path.distance(track(old)),1.055,old['name'])
        for q,prior in paths:
            check(p,'pair',path.distance(prior),.99,q['name'])
        paths.append((p,path))
        for i,a in enumerate(d['spawns']):
            check(p,'spawn',path.distance(sh.Point(a[:2])),1.1,i)
        for g in visible:
            check(p,'guide',path.distance(g),.55,'guide')
        for j in floor.wall_tree.query(path,predicate='dwithin',distance=1):
            check(p,'wall',path.distance(floor.walls[j]),.49,int(j))
        for j in floor.tree.query(path,predicate='dwithin',distance=1):
            bottom,top=floor.heights[j]
            if top>z+.03 and bottom<z+2:
                check(p,'box',path.distance(floor.shapes[j]),.49,int(j))
        d0,tag=mesh.distance(path,z)
        check(p,'mesh',d0,.49,tag)
        supports=[(a,floor.tree.query(sh.Point(a[:2]),predicate='intersects')) for a in (p['start'],p['end'])]
        supports.extend((a,ids) for a,_,ids,_ in floor.spans(p['start'][:2],p['end'][:2]))
        for a,ids in supports:
            intervals+=1
            top,j=floor.support(ids,z)
            max_gap=max(max_gap,abs(top-z))
            if abs(top-z)>.026:
                errors.append([p['name'],'floor',[round(i,3) for i in a],top,int(j)])
                break
    assert len(crossing_counts)==3 and min(crossing_counts.values())>=2
    return dict(passed=not errors,failures=errors,
               config_sha256=sha256(json.dumps(people,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest(),
               counts=dict(zebras=crossing_counts,zone=Counter(p['zone'] for p in people),kind=Counter(p['kind'] for p in people),
               moving=sum(p['steps']>0 for p in people)),shop_triangles=mesh.shop_tris,minima=minima,intervals=intervals,max_floor_gap=max_gap,
               visible_chests_70deg_2p1_to_42m=cameras(people,d,mesh))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--city',type=Path,default=Path('art/city.json'))
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    report=audit(args.city)
    if args.out:
        args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,allow_nan=False))
    raise SystemExit(not report['passed'])
