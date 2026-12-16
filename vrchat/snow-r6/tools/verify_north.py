"""Validate actual north building triangles and collision rings against PLATEAU.

Run python tools/verify_north.py after tools/district.py. This is an offline
geometry test. It never rebuilds the city, edits the survey or launches Unity.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import shapely as sh

ROOT=Path(__file__).resolve().parents[1]
EPS=.00005  # Absolute metres, allowing for the final float32 export.


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def check(ok,msg):
    if not ok:raise ValueError(msg)


def digest(p):
    with p.open('rb') as f:
        h=sha256()
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()


def xy(v):
    return tuple(float(x) for x in np.float32(v[:2]))


def _vertices(q):
    return list(q.exterior.coords)[:-1]


def _edges(q):
    ring=_vertices(q)
    return [(xy(a),xy(b)) for a,b in zip(ring,ring[1:]+ring[:1])]


def _plane(triangles,z,p):
    # Full planar caps each consist of a constrained triangulation. Many
    # buildings may share a sector and a nominal height, so test all vertices.
    same=np.max(np.abs(triangles[:,:,2]-z),axis=1)<EPS
    at=triangles[same,:,:2]
    hit=np.all(sh.intersects_xy(p.buffer(EPS),at[:,:,0],at[:,:,1]),axis=1)
    return at[hit]


def inspect(root):
    folder=root/'art'
    d=read(folder/'city.json')
    rows=read(root/'checks/buildings.json')
    source=read(root/'geo/plateau/buildings.json')
    heights={r['id']:r['height'] for r in source}
    models=read(root/'geo/plateau/lod2.json')
    all_polys={r['id']:sh.orient_polygons(sh.Polygon(r['ring'])) for r in source}
    area=sh.box(-95,108,52,300)
    before=sh.box(-103,-65,149,119)
    surround=sh.box(-159,-110,219,188)
    expected={i:p for i,p in all_polys.items() if p.intersects(area) and not p.intersects(before)}
    retained=[i for i,p in all_polys.items() if p.intersects(area) and p.intersects(before)]
    promoted={i for i,p in expected.items() if not p.intersects(surround)}
    evidence={b['id']:b for b in rows if b.get('north')}
    check(set(evidence)==set(expected),'Northern inventory disagrees with the source extent')
    check(set(d['north_promoted'])==promoted,'Incorrect distant-shell substitution')
    check(len(d['shops'])==17 and sum(b['open_shop'] for b in rows)==16,
          'Expected all 16 street shops and the station shop')
    check(not any(b['open_shop'] for b in evidence.values()),'North facades must stay closed')
    check(len({b['wall'] for b in evidence.values()})==len(expected),'Reused wall indices')
    check(len({r['id'] for r in rows})==len(rows),'Duplicate building identifiers')

    data=np.memmap(folder/'city.bin',dtype='<f4',mode='r').reshape(-1,12)
    meshes={m['name']:m for m in d['meshes']}
    check(len(meshes)==len(d['meshes']),'Duplicate mesh names')
    def xyz(name):
        m=meshes[name]
        a=m['offset']//48
        return data[a:a+m['count'],:3].reshape(-1,3,3).astype(float)

    # Bottom edges of every original quadrilateral are the first two
    # vertices. This independently tests the binary after float conversion.
    shells={}
    surface_counts=Counter()
    far=set()
    minimum=float('inf')
    for name,m in meshes.items():
        if name.startswith('FarBuildings') and m['material']=='solid':
            t=xyz(name)[::2]
            for q in t[np.max(np.abs(t[:,:2,2]),axis=1)<EPS]:
                far.add((xy(q[0]),xy(q[1])))
        if not name.startswith(('ZoneNorthBody','FacadeNorth','RooftopsNorth')):continue
        t=xyz(name)
        normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        areas=.5*np.linalg.norm(normal,axis=1)
        check(np.isfinite(t).all() and areas.min()>0,'Collapsed or non-finite face '+name)
        minimum=min(minimum,float(areas.min()))
        surface_counts[m['material']]+=len(t)
        if not name.startswith('ZoneNorthBody') or m['material']!='solid':continue
        check(len(t)%2==0,'Incomplete hull quad '+name)
        low=t[::2]
        high=t[1::2]
        check(np.array_equal(low[:,0],high[:,0]) and np.array_equal(low[:,2],high[:,1]),
              'Damaged diagonal on '+name)
        check(np.array_equal(low[:,0,:2],high[:,2,:2]) and
              np.array_equal(low[:,1,:2],low[:,2,:2]),'Non-vertical wall '+name)
        check(np.all(low[:,0,2]==low[:,1,2]) and np.all(low[:,2,2]==high[:,2,2]) and
              np.all(low[:,0,2]<low[:,2,2]),'Unexpected wall levels '+name)
        base=low[low[:,0,2]<0]
        top=low[low[:,0,2]>=0]
        pairs={(xy(q[0]),xy(q[1])):q for q in base}
        check(len(pairs)==len(base),'Duplicate north exterior wall '+name)
        shells[name[:-6]]=(pairs,top,xyz(name[:-6]+'_snowbank'))
    stats=[]
    for i,p in expected.items():
        b=evidence[i]
        base,upper,caps=shells[b['shell']]
        edge=_edges(p)
        check(all(e in base for e in edge),f'{i} missing exact footprint edge')
        check(not any(e in far for e in edge),f'{i} old skyline still overlaps north wall')
        check(heights[i]==b['height'],f'{i} reference height changed')
        collision=sh.Polygon(d['walls'][b['wall']])
        check(collision.is_valid and _edges(collision)==edge and p.equals(collision),
              f'{i} collider is not the full original ring')
        rows3=np.asarray([base[e] for e in edge])
        err=float(np.max(np.abs(rows3[:,0,:2]-np.asarray(_vertices(p)))))
        check(err<EPS,f'{i} excessive footprint error')
        z=float(rows3[0,2,2])
        check(np.max(np.abs(rows3[:,2,2]-z))<EPS and abs(z-b['ledge'])<EPS,
              f'{i} misaligned base wall')
        plate=_plane(caps,z,p)
        check(len(plate),f'{i} missing roof/terrace')
        shell=sh.union_all(sh.polygons(plate))
        diff=float(p.symmetric_difference(shell).area)
        check(diff<=p.length*EPS,f'{i} cap does not cover base ring')
        h=heights[i]
        area_top=0.
        highest=z
        if b['step_loops']:
            # The break level must match a real LOD2 roof elevation rather
            # than a floor-count approximation or decoration on the building.
            check(any(abs(z-min(v[2] for v in q))<EPS for q in models[str(i)]['roof']),
                  f'{i} terrace not supported by roof data')
            roof=_plane(caps,h,p)
            check(h-z>2.31 and len(roof),f'{i} missing upper roof')
            top=sh.union_all(sh.polygons(roof))
            area_top=float(top.area)
            check(.339*p.area<area_top<.921*p.area,f'{i} unexpected upper step')
            st=upper[np.abs(upper[:,0,2]-z)<EPS]
            st=st[np.all(sh.intersects_xy(p.buffer(EPS),st[:,:,0],st[:,:,1]),axis=1)]
            check(len(st)>0 and np.max(np.abs(st[:,2,2]-h))<EPS,
                  f'{i} missing or misplaced upper walls')
            boundary=sh.union_all(sh.linestrings(st[:,:2,:2]))
            # Adjacent wings may keep their common partition even where
            # the upper roof polygons meet. All outside edges must close.
            check(top.boundary.difference(boundary.buffer(EPS)).length<EPS and
                  boundary.difference(top.buffer(EPS)).length<EPS,f'{i} upper roof seam')
            check(abs(sum(t.area for t in sh.polygons(roof))-top.area)<EPS,
                  f'{i} overlapping upper roofs')
            highest=float(st[:,2,2].max())
        delta=abs(highest-h)
        check(delta<EPS,f'{i} height mismatch')
        stats.append(dict(id=i,previous=b['previous'],footprint_vertices=len(edge),
                          footprint_m2=round(float(p.area),5),upper_terrace=z<h-EPS,
                          first_roof_m=round(z,5),upper_roof_m2=round(area_top,5),
                          source_height_m=h,exported_body_height_m=round(highest,6),
                          max_xy_error_m=round(err,9),height_error_m=round(delta,9),
                          difference_m2=round(diff,7)))
    count=sum(len(v[0]) for v in shells.values())
    check(count==sum(s['footprint_vertices'] for s in stats),'Extra building body edges')
    summary=dict(passed=True,reference_buildings=len(source),body_extent_enu_m=[-95,108,52,300],
                 retained_in_extent=len(retained),new_collision_buildings=len(stats),
                 prior_middle_distance=len(stats)-len(promoted),prior_skyline=len(promoted),
                 exported_detailed_and_middle=len(rows),city_collision_walls=len(d['walls']),
                 shops=len(d['shops']),setback_buildings=sum(v['upper_terrace'] for v in stats),
                 footprint_edges_checked=count,minimum_height_m=min(v['source_height_m'] for v in stats),
                 maximum_height_m=max(v['source_height_m'] for v in stats),
                 max_xy_error_m=max(v['max_xy_error_m'] for v in stats),
                 max_height_error_m=max(v['height_error_m'] for v in stats),
                 details={k:sum(v[k] for v in evidence.values()) for k in
                          ('windows','shutters','awnings','blades','roof_plates')},
                 north_mesh_triangles=sum(surface_counts.values()),by_material=dict(surface_counts),
                 min_triangle_area_m2=minimum)
    return dict(summary=summary,buildings=stats,
                method='PLATEAU outer footprints and height attributes versus float32 base edges, roof triangles and vertical walls in city.bin, plus city.json collision rings. Setbacks approximate a single ledge at an observed LOD2 roof level. Excludes roof equipment from body heights. Checks exported geometry, not real-world positional accuracy or Unity collision response.',
                sha256={k:digest(root/k) for k in ('art/city.bin','art/city.json',
                         'geo/plateau/buildings.json','geo/plateau/lod2.json','checks/buildings.json')})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    result=inspect(args.root)
    out=args.out or args.root/'checks/north-buildings.json'
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',
                   encoding='utf-8')
    print(json.dumps(result['summary'],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
