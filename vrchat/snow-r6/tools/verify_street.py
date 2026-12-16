"""Measure float32 r5 surfaces against the independent geographic inputs.
This compares the authored conversion, not survey accuracy. See geo/osm/README.md.
"""
import numpy as np,math,json,hashlib
from pathlib import Path
from shapely import LineString,Point,Polygon,box,union_all
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads((R/p).read_bytes())
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
d=read('art/city.json')
a=np.memmap(R/'art/city.bin',dtype='<f4',mode='r').reshape(-1,12)
assert np.isfinite(a).all()
def coords(m):
 i=m['offset']//48;return a[i:i+m['count'],:3].astype(float)
r=read('geo/osm/extension.json')
raw={t['id']:t for t in read('geo/osm/geometry-source.json')['lines']}
lines={t['id']:t for t in read('geo/osm/roads.json')}
def metres(ll):return [(ll[0]-139.7712)*90490,(ll[1]-35.6983)*110950]
def proj(k):return np.array([metres(p) for p in raw[k]['ll']])
summary={};way_data=[];asphalt={}
for m in d['meshes']:
 if m['name'].startswith('Road') and m['material']=='asphalt':
  k=int(m['name'].split('_')[0][4:]);ref=lines[k];q=coords(m).reshape((-1,12,3))[:,:,:2]
  assert np.max(abs(q[:,[5,2]]-q[:,[6,7]]))<.0001
  widths=np.linalg.norm(q[:,[0,1]]-q[:,[11,8]],axis=2)
  center=(q[:,[0,1]]+q[:,[11,8]])*.5
  assert np.max(abs(center-q[:,[5,2]]))<.0001
  assert len(q)==1 or np.max(abs(center[:-1,1]-center[1:,0]))<.0001
  points=np.concatenate((center[:,0],center[-1:,1]),axis=0)
  start=int(np.argmin(np.linalg.norm(np.array(ref['line'])-points[0],axis=1)))
  expected=np.array(ref['line'][start:start+len(points)])
  xy_error=float(np.linalg.norm(expected-points,axis=1).max())
  assert xy_error<.00005
  width_error=float(abs(widths-ref['width']).max());assert width_error<.00005
  # Match original, unrounded snapshot vertices by position. A few roads
  # have fragments outside the capture box, which cannot be checked here.
  src=proj(k)
  delta=np.min(np.linalg.norm(points[:,None,:]-src[None,:,:],axis=2),axis=1)
  matched=delta[delta<.008]
  if k in (46982301,46982708,228766720,41519045,41260712,23260460,46982270):
   assert len(matched)==len(points)
  way_data.append(dict(way=k,segments=len(q),source_vertices=len(matched),width_model_m=ref['width'],width_source='estimated' if raw[k]['width'] is None else 'width tag',
   max_delta_to_snapshotted_geometry_m=float(matched.max()) if len(matched) else None,
   max_delta_to_projected_line_m=xy_error,max_delta_to_design_width_m=width_error))
  asphalt[k]=LineString(points)
assert len(asphalt)==15
# Each endpoint of the short alley and each named road junction must lie on
# both actual asphalt strips, including transverse roads and the r4 seam.
join=[]
for k,h,x,y in [(228766720,32122590,-55.87,96.4),(228766720,89220059,-54.57,116.63),(228766720,23260460,-50.71,157.26),(23260460,46982301,-75.04,159.38),
 (46982301,46982712,-72.64,197.97),(46982301,41260712,-70.59,219.76),(46982301,46982708,-68.94,242.49),
 (46982301,41519052,-68.65,253.9),(46982301,41519045,-67.14,285.87),(41519045,46982270,-26.88,283.0),
 (46982270,46982708,-30.78,239.36),(46982270,41260712,-32.72,216.01)]:
 delta=max(asphalt[k].distance(Point(x,y)),asphalt[h].distance(Point(x,y)))
 assert delta<.00005
 join.append(dict(ways=[k,h],max_m=delta))
def sections(points):
 # Reference building-to-building distances in a 36 m corridor, no canopies.
 walls=union_all([Polygon(w) for w in d['walls']]);l=LineString(points);pairs=[]
 for i in range(1,int(l.length)+1):
  p=l.interpolate(i);x,y=p.coords[0];u,v=l.interpolate(i+.2).coords[0];a=math.atan2(v-y,u-x)
  side=[LineString([(x,y),(x-18*t*math.sin(a),y+18*t*math.cos(a))]) for t in [-1,1]]
  cuts=[s.intersection(walls) for s in side]
  if all(not c.is_empty for c in cuts):pairs.append(sum(c.distance(p) for c in cuts))
 return dict(probes=int(l.length),both_sides=len(pairs),min_m=min(pairs),median_m=float(np.median(pairs)))
walk=read('checks/walk.json')
assert walk['passed'] and walk['visual_geometry']['city_bin_sha256']==sha('art/city.bin') and walk['city_sha256']==sha('art/city.json')
assert d['junk']==r['loop'] and d['cut']==r['cut'] and d['junk'][0]==d['route'][-1]==d['junk'][-1]
for name in ('junk','cut'):
 for i,t in enumerate(walk['paths'][name]):
  assert t['passed'] and t['path']==d[name][i:i+2] and t['mesh_clearance_m_capped_at_probe']>=.30
# OSM crosswalk axis vs centre of the painted zebra pattern.
stripe=next(coords(m).reshape(-1,6,3) for m in d['meshes'] if m['name']=='Pavement_Crossings_solid')
axis=LineString(lines[376220313]['line'])
plates=[p.mean(axis=0)[:2] for p in stripe if abs(p[0,2]-.031)<.000001 and Point(p.mean(axis=0)[:2]).distance(axis)<.02]
cross_errors=[axis.distance(Point(p)) for p in plates]
assert len(plates)==int(axis.length/.92) and max(cross_errors)<.004
c=LineString(d['junk']);p=Polygon(d['walk_ring'])
assert p.covers(c) and len(d['waymarks'])==9 and {v['label'] for v in d['waymarks']}=={'電気街口','中央通り','ジャンク通り'}
assert len(d['shops'])==17 and len(d['station_walk'])==62
summary=dict(passed=True,model_sha256=sha('art/city.bin'),origin_lon_lat=[139.7712,35.6983],axes='east, north, up, metres',
 model_extent_m2=p.area,north_added_m2=p.area-255.5*159,road_strips=len(way_data),segments=sum(s['segments'] for s in way_data),junctions=len(join),
 max_centre_to_projected_road_m=max(s['max_delta_to_projected_line_m'] for s in way_data),
 max_centre_to_unrounded_source_m=max(s['max_delta_to_snapshotted_geometry_m'] or 0 for s in way_data),
 max_width_to_design_m=max(s['max_delta_to_design_width_m'] for s in way_data),
 crosswalk_bars=len(plates),crosswalk_centres_max_offset_m=max(cross_errors),
 facade_gap_not_road_width={k:sections(r[k]) for k in ('junk','cut')},
 loop_m=c.length,old_endpoint_to_north_turn_m=LineString(r['loop'][:19]).length,north_of_old_boundary_m=c.intersection(box(-95,108,52,300)).length,
 old_boundary_to_north_turn_m=LineString(r['loop'][:19]).intersection(box(-95,108,52,300)).length,
 adopted_junk_m=LineString(r['junk']).length,junk_on_walk_m=LineString(r['junk'][1:]).length,side_street_m=LineString(r['cut']).length,
 all_main_m=LineString(d['route']).length+c.length,
 notes='ENU projection offsets compare data transformations only. Asphalt widths are design estimates. No on-site survey. Bounds include inaccessible buildings. Facade gaps sample pairs inside 18 m per side, each metre.')
(R/'checks/streets.json').write_text(json.dumps(dict(summary=summary,roads=way_data,intersections=join),indent=2)+'\n')
print(json.dumps(summary,indent=2))
