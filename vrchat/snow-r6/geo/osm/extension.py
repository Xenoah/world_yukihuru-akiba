"""Reconstruct the r5 ODbL walking references from the bundled r4 extract.
No network, no scene dependencies. With no --out, only check bundled bytes.
"""
import argparse
import hashlib
import json
import math
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path

import extract

ROOT = Path(__file__).resolve().parent
# Each tuple specifies (OSM way, first line vertex, last line vertex), inclusive.
# The walking direction may run against one-way vehicle traffic.
LOOP = [
 (228766720,2,6),(47982414,1,2),(685204930,0,1),(376220313,2,0),
 (437407922,2,0),(550637362,2,1),(46982301,11,4),(41519045,4,2),
 (46982270,5,0),(41260712,7,9),(550638586,1,0),(437407922,6,4),
 (321403305,0,4),(1160631540,0,2),(1160631539,0,1),(32122590,1,2),
 (228766720,3,2)]
JUNK = [(46982301,12,4)]
CUT = [(46982708,0,1)]
CARRIAGE = [(228766720,2,7),(23260460,6,4),(46982301,12,4)]
NORTH_R4 = 108.0
WIDTH_GROUPS = {
    4.9: [228766720,46982301,41519045,46982270,41260712,32122590],
    6.6: [23260460],
    3.9: [46982708],
    4.5: [47982414,376220313,550637362,550638586,321403305,1160631539],
    3.1: [685204930,437407922,1160631540],
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(name):
    return json.loads((ROOT / (name + '.json')).read_bytes())


def length(points):
    return math.fsum(math.dist(a,b) for a,b in zip(points,points[1:]))


def compose(roads, spec):
    points = []
    for way, first, last in spec:
        line = roads[way]['line']
        direction = 1 if last > first else -1
        leg = [line[i] for i in range(first,last+direction,direction)]
        require(not points or points[-1] == leg[0], f'Gap at way {way}')
        points.extend(leg[1:] if points else leg)
    return points


def rebuild():
    src = read('geometry-source')
    roads = {r['id']: r for r in read('roads')}
    source = {r['id']: r for r in src['lines']}
    ids = {w for w,_,_ in LOOP + JUNK + CUT + CARRIAGE}
    require(ids == {w for group in WIDTH_GROUPS.values() for w in group}, 'Way inventory')
    for width, group in WIDTH_GROUPS.items():
        for w in group:
            r = source[w]
            require(not r['bridge'] and r['width'] is None, f'Width provenance {w}')
            require(roads[w]['width'] == extract.width(r) == width, f'Width {w}')
            reconstructed = extract.parts([extract.xy(ll) for ll in r['ll']])
            require(reconstructed == [roads[w]['line']], f'Centreline {w}')
            require(r['crossing'] == (width == 4.5) and
                    r['sidewalk'] == (width == 3.1), f'Footway flags {w}')
    # Double-check original WGS84 endpoints to avoid false joins due to rounding.
    original = {}
    for w in ids:
        coords = {tuple(extract.xy(ll)):ll for ll in source[w]['ll']}
        require(len(coords)==len(source[w]['ll']), f'Rounding collision {w}')
        original[w] = {'line':[coords.get(tuple(point)) for point in roads[w]['line']]}
    for way, first, last in LOOP + JUNK + CUT + CARRIAGE:
        require(all(original[way]['line'][i] for i in range(min(first,last),max(first,last)+1)),
                f'Clipped synthetic endpoint in reference line {way}')
    check_joins(original)
    loop, junk, cut = check_joins(roads)
    prior = read('routes')['walk']['line']
    require(loop[0] == prior[-1], 'r4 join')
    return {'loop':loop, 'junk':junk, 'cut':cut}, prior


def check_joins(dataset):
    loop = compose(dataset, LOOP)
    junk = compose(dataset, JUNK)
    cut = compose(dataset, CUT)
    carriage = compose(dataset, CARRIAGE)
    require(carriage[-len(junk):] == junk and loop[0] == loop[-1], 'Closure')
    require(loop[1] == loop[-2] and len({tuple(p) if isinstance(p,list) else p for p in loop}) == len(loop)-2,
            'Unexpected repeated point')
    start = loop.index(junk[1])
    require(loop[start:start+len(junk)-1] == junk[1:], 'Junk street path')
    require(cut[0] in junk and cut[1] in dataset[46982270]['line'] and
            all(p in loop for p in cut), 'Cross alley')
    require(dataset[23260460]['line'][5] == dataset[376220313]['line'][1],
            'Crosswalk alignment')
    return loop, junk, cut


def check_xml(path):
    """Optional independent check when the exact original map XML is available."""
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==read('geometry-source')['xml_sha256'],
            'Different XML snapshot')
    root = ET.fromstring(raw)
    coords = {int(n.get('id')):tuple(extract.xy([float(n.get('lon')),float(n.get('lat'))]))
              for n in root.findall('node')}
    wanted = {w for group in WIDTH_GROUPS.values() for w in group}
    ways = {int(w.get('id')):w for w in root.findall('way') if int(w.get('id')) in wanted}
    for way, version, field, expected in [(46982301,26,'alt_name','秋葉原ジャンク通り'),
                                          (23260460,52,'name','神田明神通り')]:
        el = ways[way]
        require(int(el.get('version')) == version and
                any(t.get('k')==field and t.get('v')==expected for t in el.findall('tag')),
                f'Geographic identifier {way}')
    roads = {r['id']:r['line'] for r in read('roads')}
    nodes = {}
    for w,el in ways.items():
        ids = [int(n.get('ref')) for n in el.findall('nd')]
        require(not any(t.get('k')=='width' for t in el.findall('tag')),f'Width field {w}')
        by_xy = {coords[i]:i for i in ids}
        require(len(by_xy)==len(ids),f'Ambiguous vertex {w}')
        nodes[w] = {'line':[by_xy.get(tuple(point)) for point in roads[w]]}
    loop, junk, cut = check_joins(nodes)
    require(None not in loop+junk+cut, 'Unknown map node')
    require(junk[0]==360671642 and junk[-1]==508385231 and cut==[599504701,1013400439],
            'Unexpected junction identities')
    print('Matched geographic aliases, widths and shared OSM node IDs in original XML.')


def cross(u,v):
    return u[0]*v[1]-u[1]*v[0]


def frontage(points, edges):
    """Projected gaps between OSM footprints, for design checks only."""
    both, sides = [], []
    for step in range(1,math.ceil(length(points))):
        remaining = step
        for a,b in zip(points,points[1:]):
            size = math.dist(a,b)
            if remaining <= size:
                break
            remaining -= size
        d = ((b[0]-a[0])/size, (b[1]-a[1])/size)
        x,y = a[0]+remaining*d[0],a[1]+remaining*d[1]
        normal = (-d[1],d[0])
        left,right = math.inf,math.inf
        for u,v in edges:
            edge = (v[0]-u[0],v[1]-u[1])
            offset = (u[0]-x,u[1]-y)
            det = cross(normal,edge)
            if abs(det) < 1e-9 or not 0<=cross(offset,normal)/det<=1:
                continue
            distance = cross(offset,edge)/det
            if 0<distance<=18:
                left = min(left,distance)
            elif -18<=distance<0:
                right = min(right,-distance)
        sides.extend(dist for dist in (left,right) if math.isfinite(dist))
        if math.isfinite(left+right):
            both.append(left+right)
    require(bool(both), 'No paired frontage observations')
    return dict(paired=len(both),samples=step,side_min_m=round(min(sides),2),
                gap_min_m=round(min(both),2),gap_median_m=round(statistics.median(both),2))


def report(data, prior):
    loop = data['loop']
    outside = 0
    crossings = []
    for a,b in zip(loop,loop[1:]):
        a,b = sorted((a,b),key=lambda p:p[1])
        if b[1] <= NORTH_R4:
            continue
        f = 0
        if a[1] < NORTH_R4:
            f = (NORTH_R4-a[1])/(b[1]-a[1])
            crossings.append(round(a[0]+f*(b[0]-a[0]),2))
        outside += math.dist(a,b)*(1-f)
    require(len(crossings) == 2, 'Unexpected number of r4 boundary crossings')
    stats = {
        'loop_vertices':len(loop), 'loop_m':length(loop),
        'distinct_segments_m':length(loop[:-1]), 'shared_stem_m':length(loop[:2]),
        'r4_plus_loop_m':length(prior)+length(loop), 'north_of_r4_m':outside,
        'north_gain_m':max(y for x,y in loop)-NORTH_R4,
        'junk_m':length(data['junk']), 'junk_in_loop_m':length(data['junk'][1:]),
        'cut_m':length(data['cut'])
    }
    print(json.dumps({k:round(v,2) for k,v in stats.items()} |
                     {'r4_crossing_x_m':crossings}, ensure_ascii=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--xml',type=Path,help='Also audit the original exact OSM XML, if available')
    p.add_argument('--sections',action='store_true',help='Estimate gaps between OSM footprints')
    p.add_argument('--out',type=Path,help='Write extension.json into this directory')
    opt = p.parse_args()
    data, prior = rebuild()
    report(data,prior)
    if opt.xml:
        check_xml(opt.xml)
    if opt.sections:
        edges = [(a,b) for f in read('footprints') for a,b in zip(f['ring'],f['ring'][1:])]
        for key in ['junk','cut']:
            print(key, json.dumps(frontage(data[key],edges)))
    blob = (json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode('utf-8')
    if opt.out is not None:
        opt.out.mkdir(parents=True,exist_ok=True)
        (opt.out/'extension.json').write_bytes(blob)
    else:
        require((ROOT/'extension.json').read_bytes()==blob, 'Reproduction mismatch')
    print('OK',hashlib.sha256(blob).hexdigest())
