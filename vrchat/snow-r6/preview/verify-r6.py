"""Read-only telemetry from normal WebGL entry. Chromium animation clock stepped.
The Web Audio device clock keeps running. This does not test PC/VR headsets."""
import argparse,hashlib,json,math,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlsplit
from verify import start_entry,launch,press,sync_playwright,ROOT,wait_for_test
from PIL import Image,ImageStat,ImageChops

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--chromium')
 parser.add_argument('--scale',type=float,default=.75)
 parser.add_argument('--out',type=Path,default=ROOT/'preview/checks')
 args=parser.parse_args()
 out=args.out;out.mkdir(exist_ok=True,parents=True)
 report=dict(scope=__doc__,errors=[],foreign=[],screens=[],stores=[],train=[],traces={})
 files=['art/city.json','art/city.bin',*('preview/'+n for n in ['index.html','night.css','motion.js','district.js','walk.js','serve.py','city.glsl.js'])]
 files+=[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'Unity/Assets/City/Audio').glob('*.wav')) if p.stem!='Chime']
 report['sha256']={k:digest(ROOT/k) for k in files}
 with subprocess.Popen([sys.executable,'-B','serve.py','--port','0'],cwd=ROOT/'preview',stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True) as server:
  try:
   url=server.stdout.readline().strip()
   assert urlsplit(url).hostname=='127.0.0.1' and url.endswith('/preview/')
   with sync_playwright() as pw:
    browser=launch(pw,args.chromium)
    p=browser.new_page(viewport={'width':960,'height':540},device_scale_factor=args.scale)
    p.add_init_script('window.__tourQA=true')
    p.on('console',lambda m:report['errors'].append(m.text) if m.type=='error' else None)
    p.on('pageerror',lambda e:report['errors'].append(str(e)))
    p.on('request',lambda r:report['foreign'].append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(url[:-8]) else None)
    start_entry(p,url,True)
    assert p.url==url
    def click(selector):press(p,p.locator(selector))
    def tick(ms=100):
     p.clock.fast_forward(ms)
     return p.evaluate('districtProof')
    def shot(name):
     q=out/('r6-'+name+'.png')
     p.screenshot(path=q,timeout=200000)
     report['screens'].append(dict(file=q.name,sha256=digest(q)))
     return Image.open(q).convert('RGB')
    def changed(a,b):
     diff=ImageChops.difference(a,b).convert('L')
     return sum(diff.histogram()[20:])/(a.width*a.height)
    def jump(key):
     start=p.evaluate('districtProof')
     p.keyboard.press('Space')
     frames=[tick() for _ in range(8)]
     rise=[round(s['eye']-start['eye'],5) for s in frames]
     assert .44<max(rise)<.48 and abs(rise[-1])<.01,(key,rise,start['player'],frames[-1]['player'])
     assert frames[-1]['player']['lift']==0 and frames[-1]['player']['z']==start['player']['z']
     report['traces'][key]=dict(floor_m=start['player']['z'],eye_m=start['eye'],rise_100ms_m=rise)
     print(key,'jump',rise,flush=True)
    print('Ready',flush=True)
    click('#audio')
    wait_for_test(p,"document.querySelector('#audio').getAttribute('aria-pressed')==='true'")
    jump('street')
    a=tick(14200);im=shot('walk-15')
    b=tick(3000);im2=shot('walk-18')
    first=lambda s:next(w for w in s['walkers'] if w['key']=='Stroll00')
    points=[first(s)['xyz'] for s in (a,b)]
    delta=math.dist(*points);assert 3.67<delta<3.81,(points,delta)
    assert len(a['walkers'])>0 and first(a)['joints']!=first(b)['joints']
    report['walkers']=dict(count=len(a['walkers']),points=points,metres=delta,changed_pixels=changed(im,im2),
      t=[s['rail']['t'] for s in (a,b)],articulated_joints=len(first(b)['joints']))
    print('Patrol',delta,flush=True)
    p.keyboard.press('3');tick()
    def audioInfo():
     p.wait_for_timeout(300)
     state=p.evaluate('soundProof()')
     assert state['state']=='running' and state['rms']>0 and len(state['tracks'])==10,state
     return state
    report['street_audio']=audioInfo()
    assert report['street_audio']['scene']['Rail']['gain']>.15
    click('#shops-tab')
    for i,name in enumerate(['Maid','PC','Discount']):
     click('#stops button:nth-child('+str(21+i)+')')
     tick();s=audioInfo()
     active=[t for t in s['tracks'] if t['name'] in ['Maid','PC','Discount','Parts'] and t['gain']>.002]
     assert len(active)==1 and active[0]['name']==name and active[0]['gain']>.1,(name,s)
     report['stores'].append(dict(name=name,shop=s['shop'],active=active,rms=s['rms']))
     print('Music',name,'key',s['shop'],'rms',s['rms'],flush=True)
    jump('discount')
    click('#terminal-tab');click('#stops button:nth-child(14)')
    for delta,label in [(100,'approach'),(10000,'stopped'),(7000,'wait'),(8000,'departure')]:
     f=tick(delta);r=f['rail'];s=audioInfo()
     assert math.dist(f['train'],[r['dx'],r['dy'],0])<1e-6
     assert abs(s['worldSeconds']%60-r['t'])<1e-6
     rail_tracks=[t for t in s['tracks'] if t['name'] in ['Rail','Platform']]
     assert rail_tracks[0]['start']==rail_tracks[1]['start']
     assert rail_tracks[0]['offset']==rail_tracks[1]['offset']
     sync_error=max(abs(math.remainder(t['offset']-t['start']+s['anchor'],60)) for t in rail_tracks)
     assert sync_error<1e-6
     report['train'].append(dict(label=label,pose=r,scheduled_audio_error_s=sync_error,renderedTranslation=f['train'],target=s['scene']['Rail'],rms=s['rms'],
         loopDurations=[t['duration'] for t in s['tracks'] if t['name'] in ['Rail','Platform']]))
     shot(label)
     print('Rail',label,r['t'],r['speed'],flush=True)
    r=report['train']
    assert all(i['loopDurations']==[60,60] for i in r)
    assert r[1]['pose']['speed']==r[2]['pose']['speed']==0 and r[1]['pose']['d']==r[2]['pose']['d']==392
    assert r[0]['pose']['speed']>0 and r[3]['pose']['speed']>0
    assert r[0]['pose']['d']<392<r[3]['pose']['d']
    jump('platform')
    click('#audio');assert not p.evaluate('soundProof().enabled')
    browser.close()
  finally:server.terminate()
 assert not report['errors'] and not report['foreign'],report
 assert all(digest(ROOT/k)==v for k,v in report['sha256'].items())
 report['status']='PASS'
 (out/'r6-entry.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('PASS')
if __name__=='__main__':main()
