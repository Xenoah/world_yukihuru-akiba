"""Use actual local browser entry, report rendering and save viewpoint checks."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,argparse,threading,base64,hashlib,time,io
from PIL import Image,ImageStat,ImageChops
from serve import ThreadingHTTPServer,Handler,ROOT

class Silent(Handler):
 def log_message(self,*a): pass

def local():
 server=ThreadingHTTPServer(('127.0.0.1',0),Silent)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 return server,'http://127.0.0.1:%d/preview/'%server.server_port

def launch(pw,exe=None):
 return pw.chromium.launch(executable_path=exe,args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage'])

def pixels(page):
 return base64.b64decode(page.evaluate('document.getElementById("street").toDataURL("image/png").split(",")[1]'))

def ready(page,url):
 page.set_default_timeout(160000)
 page.goto(url,wait_until='domcontentloaded',timeout=150000)
 page.wait_for_function("document.body.classList.contains('ready')||document.querySelector('progress').hidden",timeout=240000)
 if page.evaluate("document.querySelector('progress').hidden"):raise RuntimeError(page.locator('#loading span').inner_text())

def wait_for_test(page,expression):
 limit=time.monotonic()+300
 while not page.evaluate(expression):
  if time.monotonic()>limit:raise RuntimeError('Timed out checking '+expression)
  page.wait_for_timeout(250)

def start_entry(page,url,step):
 if not step:return ready(page,url)
 # Slow software graphics can be checked without rendering unused frames
 # between UI events. The normal entry point and all inputs remain unchanged.
 now=int(time.time());page.clock.install(time=now);page.clock.pause_at(now+60)
 page.set_default_timeout(160000)
 page.goto(url,wait_until='domcontentloaded',timeout=160000)
 wait_for_test(page,"document.body.classList.contains('ready')||document.querySelector('progress').hidden")
 if page.evaluate("document.querySelector('progress').hidden"):raise RuntimeError(page.locator('#loading span').inner_text())

def press(page,button,tap=False):
 x,y=button.evaluate("""el=>{
  const b=el.getBoundingClientRect(),x=(b.left+b.right)*.5,y=(b.top+b.bottom)*.5;
  if(!el.contains(document.elementFromPoint(x,y)))throw Error('Cannot select '+el.textContent);
  return [x,y];
 }""")
 if tap:page.touchscreen.tap(x,y)
 else:page.mouse.click(x,y)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--chromium');p.add_argument('--width',type=int,default=960);p.add_argument('--height',type=int,default=540)
 p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'checks');p.add_argument('--time',type=float,default=12)
 p.add_argument('--input-scale',type=float,default=1.,help='Browser device scale for input-only screens')
 p.add_argument('--marquee',type=int,nargs='+',default=[],help='Render each specified city view a second time, half a bulb cycle later')
 p.add_argument('--entry-only',action='store_true');p.add_argument('--views-only',action='store_true');p.add_argument('--only',nargs='+',type=int)
 p.add_argument('--step-frames',action='store_true',help='Advance the animation clock manually while testing physical input under software rendering')
 p.add_argument('--compare-detail',action='store_true',help='Compare each capture to all solid triangles at the same place and time')
 args=p.parse_args();out=args.out;out.mkdir(exist_ok=True,parents=True)
 city_data=(ROOT/'art/city.json').read_bytes()
 world=json.loads(city_data)
 server,url=local()
 report={'description':'Local WebGL browser renderer only. No Unity or headset measurements.','views':[],'errors':[],'warnings':[],'foreign_requests':[]}
 report['citySHA256']=hashlib.sha256(city_data).hexdigest()
 report['geometrySHA256']=hashlib.sha256((ROOT/'art/city.bin').read_bytes()).hexdigest()
 if not args.entry_only:report['scene_time_s']=args.time
 def attach(page):
  page.on('pageerror',lambda e:report['errors'].append(str(e)))
  page.on('console',lambda e:report['errors'].append(e.text) if e.type=='error' else report['warnings'].append(e.text) if e.type=='warning' and 'ReadPixels' not in e.text else None)
  page.on('request',lambda req:report['foreign_requests'].append(req.url) if req.url.startswith(('http:','https:')) and not req.url.startswith(url[:-8]) else None)
 with sync_playwright() as pw:
  b=launch(pw,args.chromium)
  if not args.entry_only:
   page=b.new_page(viewport={'width':args.width,'height':args.height});attach(page)
   ready(page,url+'?still&time='+str(args.time));page.set_default_timeout(120000)
   for i,item in enumerate(world['views']):
    if args.only and i not in args.only:continue
    is_platform='ホーム' in item['name'] and item.get('floor',0)>8
    scene_time=item.get('time',39) if is_platform else args.time
    page.evaluate('([i,t])=>frame(i,t)',[i,scene_time])
    im=pixels(page)
    file=out/('view-%02d.png'%i)
    file.write_bytes(im)
    test=Image.open(io.BytesIO(im)).convert('RGB');stats=ImageStat.Stat(test)
    assert sum(stats.stddev)>6
    camera=page.evaluate('()=>({x:pose.x,y:pose.y,z:pose.overrideZ,floor_m:pose.z,walkable:Number.isFinite(check(pose.x,pose.y,pose.z))})')
    assert camera['walkable'] and [camera[v] for v in 'xyz']==item['eye'],(item,camera)
    assert abs(camera['floor_m']-item.get('floor',0))<=.27
    data={'name':item['name'],'file':file.name,'size':test.size,'eye_m':camera,'scene_time_s':scene_time,'sha256':hashlib.sha256(im).hexdigest()}
    data['drawing']=page.evaluate('window.frameInfo')
    if args.compare_detail:
     page.evaluate('t=>frame(null,t,true)',scene_time)
     full=pixels(page)
     full_stats=page.evaluate('window.frameInfo')
     delta=ImageChops.difference(test,Image.open(io.BytesIO(full)).convert('RGB'))
     rows=['sceneTriangles','reflectionTriangles']
     original=sum(full_stats[k] for k in rows)
     reduced=sum(data['drawing'][k] for k in rows)
     data['full_detail']={'drawing':full_stats,'sha256':hashlib.sha256(full).hexdigest(),
                         'saved_triangles':original-reduced,'triangle_reduction':1-reduced/original,
                         'mean_abs_rgb_255':ImageStat.Stat(delta).mean,
                         'fraction_luma_difference_over_15':sum(delta.convert('L').histogram()[16:])/(test.width*test.height)}
     assert reduced<=original,data
    if i in args.marquee:
     phase_time=scene_time+2.5
     page.evaluate('t=>frame(null,t)',phase_time)
     half=pixels(page);name='bulbs-%02d-half.png'%i
     (out/name).write_bytes(half)
     delta=ImageChops.difference(test,Image.open(io.BytesIO(half)).convert('RGB'))
     data['alternate_phase']={'t':phase_time,'file':name,'sha256':hashlib.sha256(half).hexdigest(),
       'fraction_luma_difference_over_15':sum(delta.convert('L').histogram()[16:])/(test.width*test.height)}
     assert half!=im,'Scene clock did not advance'
    if is_platform:
     page.evaluate('t=>frame(null,t)',scene_time-16)
     empty=pixels(page);(out/'platform-before.png').write_bytes(empty)
     delta=ImageChops.difference(test,Image.open(io.BytesIO(empty)).convert('RGB')).convert('L').histogram()
     data['before_train_time_s']=scene_time-16
     data['before_sha256']=hashlib.sha256(empty).hexdigest()
     data['changed_fraction_over_30']=sum(delta[31:])/(test.width*test.height)
     assert data['changed_fraction_over_30']>.008,data
    report['views'].append(data);print(json.dumps(data,ensure_ascii=False),flush=True)
   page.close()
  if not args.views_only:
   report['input_scale']=args.input_scale
   report['stepped_animation_frames']=args.step_frames
   def advance():
    if args.step_frames:page.clock.fast_forward(100)
   print('Testing interactive browser controls',flush=True)
   page=b.new_page(viewport={'width':720,'height':410},device_scale_factor=args.input_scale);attach(page)
   start_entry(page,url,args.step_frames);page.set_default_timeout(160000)
   press(page,page.locator('#help'))
   assert page.locator('dialog[open]').is_visible() and page.locator('#sources').inner_text().strip()
   report['data_panel']=page.locator('#sources').inner_text()
   assert '© OpenStreetMap contributors' in report['data_panel'] and 'PLATEAU' in report['data_panel']
   page.keyboard.press('Escape')
   press(page,page.locator('#stops button').nth(1))
   assert page.locator('#location').inner_text()==world['views'][1]['name']
   press(page,page.locator('#audio'))
   wait_for_test(page,'document.getElementById("audio").getAttribute("aria-pressed")==="true"')
   report['local_audio_started']=True
   print('Credits, location selection, audio OK',flush=True)
   press(page,page.locator('#audio'))
   page.keyboard.down('w');advance();wait_for_test(page,'document.getElementById("location").textContent==="散策中"')
   page.keyboard.up('w');page.keyboard.press('r');advance()
   assert page.locator('#location').inner_text()==world['views'][0]['name']
   page.screenshot(path=str(out/'browser-entry.png'),timeout=150000)
   report['normal_entry']={'presets':len(world['views']),'keyboard_movement_event':True,'restore_first_view':True,'credits_dialog':True}
   if len(world['views'])>9:
    page.keyboard.press('0');advance()
    assert page.locator('#location').inner_text()==world['views'][9]['name']
    assert page.locator('#station-hint').is_visible()
    page.screenshot(path=str(out/'gate-hint.png'),timeout=150000)
    report['normal_entry']['gate_shortcut_and_hint']=True
   page.close()
   print('Testing mobile viewport',flush=True)
   page=b.new_page(viewport={'width':390,'height':820},device_scale_factor=args.input_scale,has_touch=True,is_mobile=True);attach(page)
   start_entry(page,url,args.step_frames)
   assert page.locator('#pad').is_visible()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   assert page.evaluate("document.querySelector('#pad').getBoundingClientRect().bottom < document.querySelector('footer').getBoundingClientRect().top")
   if len(world['views'])>9:
    press(page,page.locator('#terminal-tab'),True)
    assert page.locator('#terminal-tab').get_attribute('aria-pressed')=='true'
    platform=next(i for i,v in enumerate(world['views']) if 'ホーム' in v['name'])
    press(page,page.locator('#stops button').nth(platform),True);advance()
    assert page.locator('#location').inner_text()==world['views'][platform]['name']
    page.screenshot(path=str(out/'mobile-platform.png'),timeout=150000)
    report['mobile_platform_tap']=True
   if len(world['views'])>15:
    press(page,page.locator('#junk-tab'),True)
    assert page.locator('#junk-tab').get_attribute('aria-pressed')=='true'
    for idx in range(15,20):
     button=page.locator('#stops button').nth(idx)
     assert button.evaluate('el=>el.clientWidth>=el.scrollWidth')
     press(page,button,True)
     assert page.locator('#location').inner_text()==world['views'][idx]['name']
    press(page,page.locator('#stops button').nth(15),True);advance()
    assert page.locator('#location').inner_text()==world['views'][15]['name']
    page.screenshot(path=str(out/'mobile-origin.png'),timeout=150000)
    press(page,page.locator('#stops button').nth(17),True);advance()
    assert page.locator('#journey').is_visible()
    page.screenshot(path=str(out/'mobile-north.png'),timeout=150000)
    press(page,page.locator('#loop-go'),True);advance()
    assert page.locator('#journey').get_attribute('data-state')=='walking'
    press(page,page.locator('#loop-go'),True)
    assert page.locator('#journey').get_attribute('data-state')=='paused'
    report['mobile_north_stops']=[v['name'] for v in world['views'][15:20]]
    report['mobile_loop_start_pause']=True
   if len(world['views'])>20:
    page.keyboard.press('j')
    press(page,page.locator('#shops-tab'),True)
    for idx in range(20,len(world['views'])):
     press(page,page.locator('#stops button').nth(idx),True);advance()
     assert page.locator('#location').inner_text()==world['views'][idx]['name']
    press(page,page.locator('#jump'),True);advance()
    report['touch_stores']=[v['name'] for v in world['views'][20:]]
   press(page,page.locator('#stops button').last,True)
   assert page.locator('#location').inner_text()==world['views'][-1]['name']
   page.keyboard.press('r');advance();page.screenshot(path=str(out/'mobile-entry.png'),timeout=150000)
   report['mobile_entry']={'viewport':[390,820],'touch_pad_visible':True,'last_preset_tap':True,'horizontal_page_overflow':False}
   page.close()
  b.close()
 server.shutdown()
 assert (ROOT/'art/city.json').read_bytes()==city_data,'The geometry changed while testing. Re-run on the latest export.'
 (out/('browser-report.json' if not args.entry_only else 'input-report.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('Errors',report['errors'],'External requests',report['foreign_requests'],flush=True)
 assert not report['errors'] and not report['foreign_requests']
