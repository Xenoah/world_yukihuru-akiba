"""Akihabara OSM geometry layer. Python 3.10+, standard library only.
Default: rebuild locally from the included, strictly whitelisted extract.
--download: use current OSM API, refreshing this layer in a new destination.
"""
import argparse, collections, datetime, hashlib, json, math, pathlib, re, urllib.request, xml.etree.ElementTree as ET
HERE=pathlib.Path(__file__).resolve().parent
URL='https://api.openstreetmap.org/api/0.6/map?bbox=139.76865828,35.69685791,139.77423901,35.70145457'
BOUNDS=(-230,-160,275,350)
def dump(path,obj):
 path.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
def numeric(s):
 m=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)(?:\s*m)?',s or '')
 return float(m[1]) if m else None
def xy(ll):return [round((ll[0]-139.7712)*90490,2),round((ll[1]-35.6983)*110950,2)]
def keep_attrs(w):
 keys={'highway','bridge','railway','tunnel','footway','layer','level','area','indoor','building','height','building:levels','lanes','oneway','access','width'}
 return {t.get('k'):t.get('v') for t in w.findall('tag') if t.get('k') in keys}
def make_source(raw,stamp):
 root=ET.fromstring(raw)
 coords={n.get('id'):[float(n.get('lon')),float(n.get('lat'))] for n in root.findall('node')}
 geo={'url':URL,'acquired_utc':stamp,'xml_sha256':hashlib.sha256(raw).hexdigest(),'bounds_m':BOUNDS,
 'copyright':'© OpenStreetMap contributors','attribution':'https://www.openstreetmap.org/copyright',
 'license':'https://opendatacommons.org/licenses/odbl/1-0/','lines':[],'footprints':[],'entrances':[]}
 for n in root.findall('node'):
  if keep_attrs(n).get('railway')=='train_station_entrance':
   geo['entrances'].append([int(n.get('id')),coords[n.get('id')]])
 for w in root.findall('way'):
  d=keep_attrs(w);points=[coords[nd.get('ref')] for nd in w.findall('nd')];ident=int(w.get('id'))
  if 'building' in d and d['building']!='no' and len(points)>3 and points[0]==points[-1]:
   geo['footprints'].append({'id':ident,'ll':points,'height':numeric(d.get('height')),'levels':numeric(d.get('building:levels'))})
  rail=d.get('railway')=='rail';kind='rail' if rail else d.get('highway')
  if kind not in ('rail','secondary','trunk','tertiary','unclassified','service','residential','pedestrian','footway','steps','path'):continue
  if d.get('access') in ('private','no') or d.get('area')=='yes' or d.get('tunnel')=='yes' or len(points)<2:continue
  if d.get('layer','0').startswith('-') or d.get('level','0').startswith('-'):continue
  if not rail and (d.get('level','0')!='0' or d.get('layer','0')!='0' or d.get('indoor')=='yes') and ident!=1393267744:continue
  # Retain only enumerated types, coordinates, boolean flags and numeric dimensions.
  geo['lines'].append({'id':ident,'kind':kind,'ll':points,'width':numeric(d.get('width')),
   'lanes':numeric(d.get('lanes')),'bridge':d.get('bridge') in ('yes','viaduct') or rail and numeric(d.get('layer')) is not None and numeric(d.get('layer'))>0,
   'crossing':d.get('footway')=='crossing','sidewalk':d.get('footway')=='sidewalk',
   'passage':d.get('tunnel')=='building_passage' or d.get('indoor')=='yes','oneway':d.get('oneway') in ('yes','-1')})
 return geo
def clip(a,b):
 x,y=a;dx=b[0]-x;dy=b[1]-y;x0,y0,x1,y1=BOUNDS
 lo=0.;hi=1.
 for p,q in [(-dx,x-x0),(dx,x1-x),(-dy,y-y0),(dy,y1-y)]:
  if not p and q<0:return None
  if p<0:lo=max(lo,q/p)
  if p>0:hi=min(hi,q/p)
  if hi<=lo:return None
 return [[round(x+t*dx,2),round(y+t*dy,2)] for t in (lo,hi)]
def parts(points):
 lines=[]
 for a,b in zip(points,points[1:]):
  ab=clip(a,b)
  if not ab or ab[0]==ab[1]:continue
  if not lines or lines[-1][-1]!=ab[0]:lines.append([ab[0]])
  lines[-1].append(ab[1])
 return lines
def width(w):
 if w['width']:return w['width']
 if w['crossing']:return 4.5
 if w['passage']:return 3.4
 if w['sidewalk']:return 3.1
 if w['kind'] in ('secondary','trunk','tertiary') and w['lanes']:return round(w['lanes']*3.05+.5,2)
 return {'trunk':7,'secondary':8.8,'tertiary':6.4,'unclassified':4.9 if w['oneway'] else 5.9,
 'service':3.9,'residential':5.1,'pedestrian':4.3,'footway':2.2,'steps':1.9,'path':1.5,'rail':3.6}[w['kind']]
def write_files(geo,out):
 roads=[];buildings=[];classes=collections.defaultdict(list)
 for w in geo['lines']:
  for no,pts in enumerate(parts(list(map(xy,w['ll'])))):
   ident=w['id'] if no==0 else str(w['id'])+'_'+str(no)
   roads.append({'id':ident,'kind':w['kind'],'line':pts,'width':width(w),'bridge':w['bridge']})
   for attr in ('sidewalk','crossing','passage','oneway','width'):
    if w[attr]:classes[attr].append(ident)
 for b in geo['footprints']:
  ring=list(map(xy,b['ll']))
  if not parts(ring):continue
  buildings.append({'id':b['id'],'ring':ring,'height':b['height'] or round(b['levels']*3.6,2) if b['levels'] or b['height'] else None,
   'height_source':'osm' if b['height'] else 'levels_estimate' if b['levels'] else 'absent'})
 classes['station_entrances']=[{'id':i,'point':xy(ll)} for i,ll in geo['entrances']]
 dump(out/'roads.json',roads);dump(out/'road_flags.json',classes);dump(out/'footprints.json',buildings)
 print(collections.Counter(r['kind'] for r in roads),len(buildings))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=pathlib.Path,default=HERE);group=p.add_mutually_exclusive_group();group.add_argument('--download',action='store_true');group.add_argument('--xml',type=pathlib.Path)
 a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
 if a.download or a.xml:
  if (out/'geometry-source.json').exists():raise SystemExit('Select an empty --out directory to preserve the source snapshot.')
  if a.download:
   with urllib.request.urlopen(urllib.request.Request(URL,headers={'User-Agent':'SnowCircuit street geometry 1.0'}),timeout=60) as resp:raw=resp.read()
   stamp=datetime.datetime.now(datetime.timezone.utc)
  else:
   raw=a.xml.read_bytes();stamp=datetime.datetime.fromtimestamp(a.xml.stat().st_mtime,datetime.timezone.utc)
  geo=make_source(raw,stamp.isoformat(timespec='seconds'));dump(out/'geometry-source.json',geo)
 else:geo=json.loads((HERE/'geometry-source.json').read_text(encoding='utf-8'))
 write_files(geo,out)
