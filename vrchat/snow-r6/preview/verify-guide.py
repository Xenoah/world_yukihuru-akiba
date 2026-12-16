"""Show the opening credits and the actual sign viewed from one metre away."""
import argparse,hashlib,json,math,struct
from pathlib import Path
from verify import ROOT,sync_playwright,local,launch,ready,pixels

p=argparse.ArgumentParser();p.add_argument('--chromium')
p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'checks')
args=p.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
meta=(ROOT/'art/city.json').read_bytes()
world=json.loads(meta)
mesh=next(m for m in world['meshes'] if m['material']=='board')
with (ROOT/'art/city.bin').open('rb') as f:
 f.seek(mesh['offset'])
 corners=list(struct.iter_unpack('<12f',f.read(mesh['count']*48)))
normal=corners[0][3:6]
assert abs(normal[2])<.001 and abs(math.hypot(*normal)-1)<.001
center=[(min(c[k] for c in corners)+max(c[k] for c in corners))/2 for k in range(3)]
eye=[center[0]+normal[0],center[1]+normal[1],1.60]
# The field of view is the regular 60 degrees. Look towards the lower
# attribution panel while standing, without changing the camera focal length.
pose=dict(x=eye[0],y=eye[1],z=0,overrideZ=eye[2],yaw=math.atan2(-normal[0],-normal[1]),pitch=math.atan2(center[2]-.285-eye[2],1))
report=dict(citySHA256=hashlib.sha256(meta).hexdigest(),mesh=mesh['name'],panel_center_m=center,normal=normal,
            eye_m=eye,normal_distance_m=sum((eye[k]-center[k])*normal[k] for k in range(3)),
            pitch_degrees=math.degrees(pose['pitch']),renderer='WebGL',errors=[])
server,url=local()
with sync_playwright() as pw:
 browser=launch(pw,args.chromium);page=browser.new_page(viewport={'width':1600,'height':900})
 page.on('pageerror',lambda e:report['errors'].append(str(e)))
 page.on('console',lambda e:report['errors'].append(e.text) if e.type=='error' else None)
 def opening(route):
  report['attribution_on_load']=page.locator('#data-badge').inner_text()
  page.screenshot(path=str(out/'credits-on-load.png'),timeout=120000)
  route.continue_()
 page.route('**/art/city.bin',opening)
 ready(page,url+'?still&hide&time=18')
 report['walkable']=page.evaluate('p=>{Object.assign(pose,p);frame(null,18);return Number.isFinite(check(p.x,p.y,p.z))}',pose)
 path=out/'guide-at-1m.png';path.write_bytes(pixels(page))
 report['imageSHA256']=hashlib.sha256(path.read_bytes()).hexdigest()
 browser.close()
server.shutdown()
assert report['walkable'] and not report['errors']
assert 'OpenStreetMap' in report['attribution_on_load'] and 'PLATEAU' in report['attribution_on_load']
(out/'guide-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
