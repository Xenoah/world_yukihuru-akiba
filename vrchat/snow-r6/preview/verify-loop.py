"""Exercise the complete route through the ordinary preview/serve.py entry.

No still or capture flags, camera writes or imported movement functions. The
observer consumes events emitted by the page after a successful physical step.
"""
from pathlib import Path
import argparse,hashlib,json,math,subprocess,sys,time
from urllib.parse import urlsplit
from verify import launch,start_entry,press,sync_playwright,ROOT
from PIL import Image,ImageStat

def digest(p):
 return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--out',type=Path,default=ROOT/'preview/checks')
 parser.add_argument('--chromium')
 parser.add_argument('--step-frames',action='store_true',help='Step browser time between rendered frames with Playwright')
 parser.add_argument('--scale',type=float,default=1.,help='Browser device scale factor')
 parser.add_argument('--first-metres',type=float,help='Short smoke test only. Never reports a completed loop.')
 args=parser.parse_args()
 out=args.out;out.mkdir(parents=True,exist_ok=True)
 files=['art/city.json','art/city.bin','preview/index.html','preview/night.css','preview/walk.js','preview/motion.js','preview/district.js','preview/city.glsl.js','preview/serve.py']
 inputs={f:digest(ROOT/f) for f in files}
 world=json.loads((ROOT/'art/city.json').read_bytes())
 route=world['junk'];wanted=world['views'][15]
 assert len(route)>2 and route[0]==route[-1]==wanted['eye'][:2]
 distance=[0.]
 for a,b in zip(route,route[1:]):distance.append(distance[-1]+math.dist(a,b))
 total=distance[-1]
 report={'description':'Browser entry from the supplied Python server. Clicked the area, the start and the guided walk control. Read-only event observation after each collision-checked stride. No camera writes. No headset, Unity or VRChat measurements.',
         'inputs_SHA256':inputs,'viewpoints':len(world['views']),'entry':'/preview/','step_frames':args.step_frames,
         'viewport_css':[930,536],'device_scale_factor':args.scale,'errors':[],'external':[],
         'route_metres':total,'screens':[]}
 with subprocess.Popen([sys.executable,'-B','serve.py','--port','0'],cwd=ROOT/'preview',stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True) as server:
  try:
   url=server.stdout.readline().strip()
   u=urlsplit(url)
   assert u.hostname=='127.0.0.1' and u.path==report['entry'] and not u.query
   with sync_playwright() as pw:
    browser=launch(pw,args.chromium)
    page=browser.new_page(viewport={'width':930,'height':536},device_scale_factor=args.scale)
    page.on('pageerror',lambda e:report['errors'].append(str(e)))
    page.on('console',lambda m:report['errors'].append(m.text) if m.type=='error' else None)
    page.on('request',lambda r:report['external'].append(r.url) if r.url.startswith(('http:','https:')) and urlsplit(r.url).netloc!=u.netloc else None)
    start_entry(page,url,args.step_frames)
    assert page.url==url and page.evaluate("!!document.querySelector('#street').getContext('webgl2')")
    print('Started ordinary entry, WebGL 2',flush=True)
    def click(selector):press(page,page.locator(selector))
    def pulse(ms):
     if args.step_frames:page.clock.fast_forward(ms)
     else:page.wait_for_timeout(ms)
    def sample():
     return page.evaluate("""()=>({state:document.querySelector('#journey').dataset.state,at:window.steps.at(-1),
        label:document.querySelector('#location').textContent})""")
    def screen(name):
     p=out/('loop-'+name+'.png')
     page.screenshot(path=str(p),timeout=220000)
     im=Image.open(p).convert('RGB')
     assert sum(ImageStat.Stat(im.crop((im.width*.16,im.height*.25,im.width*.72,im.height*.68))).stddev)>12
     report['screens'].append({'file':p.name,'sha256':digest(p),**sample()})
    click('#junk-tab')
    assert page.locator('#junk-tab').get_attribute('aria-pressed')=='true'
    click('#stops button:nth-child(16)')
    assert page.locator('#location').inner_text()==wanted['name']
    assert page.locator('#journey').is_visible()
    # Capture browser events only. No writes into the application state.
    page.evaluate("""()=>{
      window.steps=[];document.querySelector('#journey').addEventListener('walkstep',e=>window.steps.push(e.detail));
    }""")
    pulse(80);screen('start')
    def await_step(previous):
     end=time.monotonic()+240
     while sample()['at']['distance']<=previous:
      assert time.monotonic()<end,'No physical steps while the route is active.'
      pulse(220)
    click('#loop-go');pulse(440)
    await_step(0)
    click('#loop-go');a=sample();pulse(340)
    assert a['state']=='paused' and a==sample()
    click('#loop-go');pulse(300)
    await_step(a['at']['distance'])
    page.keyboard.down('w')
    try:
     pulse(120)
     end=time.monotonic()+80
     while sample()['state']!='idle':
      assert time.monotonic()<end
      pulse(120)
    finally:page.keyboard.up('w')
    assert sample()['label']=='散策中'
    report['pause_resume_and_manual_takeover']=True
    print('Pause, resume, manual keyboard takeover OK',flush=True)
    page.keyboard.press('j')
    assert sample()['label']==wanted['name']
    page.evaluate('window.steps.length=0')
    started=time.monotonic()
    click('#loop-go')
    state=sample()
    assert state['state']=='walking'
    gates=[(.19,'approach'),(.34,'northbound'),(.49,'turn'),(.61,'east'),(.82,'return')]
    pcent=0
    while state['state']=='walking':
     assert time.monotonic()-started<2600
     pulse(1850 if args.step_frames else 1500)
     state=sample();d=state['at']['distance']
     if d>=total*pcent/100:
      print('Walked %.2f / %.2f m in %.1f wall seconds'%(d,total,time.monotonic()-started),flush=True);pcent+=10
     if gates and d>=gates[0][0]*total:
      screen(gates.pop(0)[1])
     if args.first_metres and d>=args.first_metres:
      print('Short test, not a completed loop.',state,flush=True)
      browser.close();return
    assert state['state']=='done' and state['label']=='一周完了',state
    report['wall_seconds']=round(time.monotonic()-started,3)
    pulse(140);screen('finish')
    steps=page.evaluate('window.steps')
    browser.close()
  finally:server.terminate()
 assert not report['errors'] and not report['external']
 assert all(digest(ROOT/k)==v for k,v in inputs.items()),'Source files changed while walking.'
 assert steps[0]['distance']==0 and abs(steps[-1]['distance']-total)<1e-6
 assert len(steps)>2 and len(steps)>=total/.08
 xy=lambda q:(q['x'],q['y'])
 assert math.dist(xy(steps[0]),route[0])<1e-6
 strides=[];seen={0};actual=0;err=0
 for previous,current in zip(steps,steps[1:]):
  i=current['segment'];a,b=route[i-1:i+1]
  assert 1<=i<len(route)
  d=current['distance']
  assert distance[i-1]-1e-7<=d<=distance[i]+1e-7
  f=(d-distance[i-1])/(distance[i]-distance[i-1])
  err=max(err,math.dist(xy(current),[v+(w-v)*f for v,w in zip(a,b)]))
  s=math.dist(xy(previous),xy(current))
  assert 0<s<=.080001 and -.31<=current['z']-previous['z']<=.265
  actual+=s;strides.append(s)
  if abs(d-distance[i])<1e-6:seen.add(i)
 assert len(seen)==len(route) and err<1e-5
 assert abs(actual-total)<1e-5
 assert math.dist(xy(steps[-1]),route[0])<1e-6
 # This compact trace is measured physical movement, with a sample for every step.
 trace=out/'loop-path.csv'
 with trace.open('w',encoding='ascii',newline='') as file:
  file.write('distance_m,segment,x_east_m,y_north_m,feet_m\n')
  for s in steps:file.write('{distance:.6f},{segment},{x:.6f},{y:.6f},{z:.6f}\n'.format(**s))
 report.update(status='PASS',trace_sha256=digest(trace),start=steps[0],finish=steps[-1],waypoints=len(seen),
               visited_segments=len(seen)-1,steps=len(strides),max_stride_m=max(strides),distance_walked_m=actual,
               max_deviation_m=err,closure_m=math.dist(xy(steps[0]),xy(steps[-1])),
               furthest_north_m=max(s['y'] for s in steps),furthest_west_m=min(s['x'] for s in steps))
 (out/'loop-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('PASS',report['steps'],'strides,',actual,'m, closure',report['closure_m'],'m',flush=True)

if __name__=='__main__':main()
