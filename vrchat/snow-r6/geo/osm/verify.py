"""Rebuild the exact included snapshot and audit shape, types, metadata."""
import tempfile,pathlib,json,sys,subprocess
root=pathlib.Path(__file__).resolve().parent
load=lambda name:json.loads((root/(name+'.json')).read_text(encoding='utf-8'))
with tempfile.TemporaryDirectory() as tmp:
 for name in ['extract','routes']:
  subprocess.run([sys.executable,str(root/(name+'.py')),'--out',tmp],check=True)
 for name in ['roads.json','road_flags.json','routes.json','footprints.json']:
  assert (pathlib.Path(tmp)/name).read_bytes()==(root/name).read_bytes(),name
src=load('geometry-source')
assert set(src)=={'url','acquired_utc','xml_sha256','bounds_m','copyright','attribution','license','lines','footprints','entrances'}
for r in src['lines']:
 assert set(r)=={'id','kind','ll','width','lanes','bridge','crossing','sidewalk','passage','oneway'}
 assert r['kind'] in 'rail secondary trunk tertiary unclassified service residential pedestrian footway steps path'.split()
 assert all(type(r[k])==bool for k in ['bridge','crossing','sidewalk','passage','oneway'])
 assert all(r[k] is None or isinstance(r[k],(int,float)) for k in ['width','lanes'])
 assert type(r['id'])==int
 assert all(len(p)==2 and all(type(c)==float for c in p) for p in r['ll'])
for b in src['footprints']:
 assert set(b)=={'id','ll','height','levels'}
 assert type(b['id'])==int
 assert all(b[k] is None or isinstance(b[k],(float,int)) for k in ['height','levels'])
 assert all(len(p)==2 and all(type(c)==float for c in p) for p in b['ll'])
for node,ll in src['entrances']:
 assert type(node)==int and len(ll)==2 and all(type(c)==float for c in ll)
roads=load('roads')
assert len(roads)==len({str(r['id']) for r in roads})
for r in roads:
 assert all(-230<=x<=275 and -160<=y<=350 for x,y in r['line'])
 assert r['width']>0
 assert len(r['line'])>1
assert load('routes')['walk']['line'][0]==load('road_flags')['station_entrances'][1]['point']
print('Rebuild byte-identical. Metadata allowlists, segment bounds, identifiers and route joins passed.')
