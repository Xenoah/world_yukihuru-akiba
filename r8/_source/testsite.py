from playwright.sync_api import sync_playwright
import os,time,json,sys,hashlib
from pathlib import Path
from urllib.parse import urlsplit
url=os.getenv("URL","http://127.0.0.1:8581/world_yukihuru-akiba/r8/")
base=Path(__file__).resolve().parents[1]
def run(b,mode):
 touch=mode=='mobile'
 w,h=(390,844) if touch else (1440,945)
 t=b.new_page(viewport=dict(width=w,height=h),has_touch=touch,is_mobile=touch,device_scale_factor=2 if touch else 1,locale='ja-JP',reduced_motion='reduce')
 t.set_default_timeout(45000)
 t.add_init_script('window.__tourQA=true')
 requests=[];errors=[];failed=[]
 t.on('request',lambda r:requests.append(r.url))
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.on('response',lambda r:failed.append((r.status,r.url)) if r.status>=400 else None)
 ev=t.evaluate
 click=t.tap if touch else t.click
 t.goto(url,wait_until='networkidle')
 assert not any(x.endswith('.mp4') or '/walk/' in x or 'old.webp' in x or 'map-sm' in x for x in requests),requests
 assert all(x.startswith(url) for x in requests),requests
 print(mode,'initial unique files',len(set(requests)), 'bytes',sum((base/x[len(url):]).stat().st_size if x!=url else (base/'index.html').stat().st_size for x in set(requests)))
 assert ev('document.documentElement.scrollWidth===innerWidth')
 assert t.locator('.thumb').count()==8
 if touch:
  click('#menu');assert t.is_visible('#nav')
  click('#nav a[href="#compare"]');assert not t.is_visible('#nav')
  ev('scrollTo(0,0)')
  c=t.context.new_cdp_session(t)
  def touchEvent(event,xy):c.send('Input.dispatchTouchEvent',dict(type=event,touchPoints=[dict(x=xy,y=217)] if xy else []))
  touchEvent('touchStart',270);touchEvent('touchMove',145);touchEvent('touchEnd',0)
  t.wait_for_function("document.querySelector('#count').innerText==='04'")
 for i in [1,4,7,2,5,3,6,8]:
  click(f'.thumb[data-n="{i}"]')
  assert ev('document.querySelector(".intro .cta").href')==url+'walk/?corner='+str(i)
  assert ev('document.querySelector("#spot").value')==str(i)
  t.wait_for_function("document.querySelector('#view').complete && document.querySelector('#view').naturalWidth>0")
 assert t.url==url+'?view=8',t.url
 click('#large');assert t.is_visible('#cinema img')
 click('.steps [data-step="1"]')
 assert t.locator('#count').inner_text()=='01'
 t.keyboard.press('ArrowLeft')
 assert t.locator('#count').inner_text()=='08'
 t.keyboard.press('Escape')
 click('#movie')
 t.wait_for_function("document.querySelector('video')?.currentTime>0.1")
 print(mode,'movie',ev('''()=>{let v=document.querySelector('video');return [v.duration,v.currentTime,v.videoWidth,v.muted]}'''))
 click('#dismiss');t.wait_for_function("!document.querySelector('video')")
 t.locator('#scrub').scroll_into_view_if_needed()
 for n in reversed(range(1,9)):
  t.select_option('#spot',str(n))
  t.wait_for_function("['#now','#then'].every(id=>{const e=document.querySelector(id);return e.complete&&e.naturalWidth===1600})")
  assert ev("document.querySelector('#then').src").endswith('/'+str(n)+'-old.webp')
 t.locator('#scrub').focus();t.keyboard.press('Home');assert ev("document.querySelector('#scrub').value")=='0'
 box=t.locator('#scrub').bounding_box()
 click('#scrub',position={'x':int(box['width']*.7),'y':55})
 assert 65<float(ev("document.querySelector('#scrub').value"))<76
 click('summary')
 assert t.is_visible('table')
 t.locator('.mapimage').scroll_into_view_if_needed()
 t.wait_for_function("document.querySelector('.mapimage img').naturalWidth===1260")
 with t.expect_popup() as event:click('.mapimage')
 tab=event.value;tab.wait_for_load_state()
 assert tab.url==url+'map.html' and tab.evaluate("document.images[0].naturalWidth")==4800
 initial=tab.evaluate('document.images[0].width')
 tab.click('#more')
 assert tab.evaluate('document.images[0].width')>initial
 tab.click('#full');assert tab.evaluate('document.images[0].width')==4800
 tab.click('#fit');assert tab.evaluate('document.images[0].width')==initial
 assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth')
 tab.close()
 assert not errors and not failed,(errors,failed)
 print(mode,'8 scenes, modal, before/after, map OK')
 t.reload(wait_until='networkidle')
 assert t.locator('#count').inner_text()=='08'
 assert not any('/walk/' in x for x in requests)
 click('.intro .start')
 t.wait_for_selector('#hud:not([hidden])')
 t.wait_for_function('window.districtProof && document.querySelector("#location").textContent==="路地の食堂"')
 assert not any('.flac' in x for x in requests)
 assert not any('Unity' in x or '/art/' in x or not x.startswith(url) for x in requests)
 print(mode,'CTA WebGL route', t.url,ev('[districtProof.player.x,districtProof.player.y]'))
 if not touch:
  t.keyboard.press('b')
  t.wait_for_function('document.querySelector("#location").textContent==="駅前のアーケード"')
 click('#back')
 t.wait_for_url(url+('?view=8' if touch else '?view=1'),timeout=12000)
 t.wait_for_load_state('networkidle')
 assert t.url==url+('?view=8' if touch else '?view=1'),t.url
 assert not errors and not failed,(errors,failed)
 t.close()
def fail(b):
 p=b.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
 p.route('**/city.dat',lambda r:r.fulfill(status=503,body='expected'))
 p.goto(url+'?view=5');p.tap('.quick')
 p.wait_for_selector('#retry')
 print('expected city.dat failure',p.inner_text('#loading span'))
 p.unroute('**/city.dat')
 p.tap('#retry');p.wait_for_selector('#hud:not([hidden])',timeout=60000)
 p.wait_for_function('document.querySelector("#location").textContent==="東のビル街"')
 p.close()
 p=b.new_page()
 p.add_init_script("HTMLCanvasElement.prototype.getContext=()=>null")
 p.goto(url);p.click('.intro .cta');p.wait_for_selector('#retry')
 assert 'WebGL' in p.inner_text('#loading span')
 p.click('#recovery a');p.wait_for_selector('#view')
 p.route('**/walk.mp4',lambda r:r.fulfill(status=404,body='expected'))
 p.click('#movie');p.wait_for_selector('#screen p a')
 p.keyboard.press('Escape');p.click('#large');p.wait_for_selector('#cinema img')
 print('webgl missing and video fail: fallback OK')
 p.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--use-gl=angle','--use-angle=gl-egl','--enable-webgl','--ignore-gpu-blocklist','--disable-dev-shm-usage','--disable-vulkan','--disk-cache-size=1048576'],env=dict(os.environ,EGL_PLATFORM='surfaceless',LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='4'))
 for mode in sys.argv[1:] or ['desktop','mobile','fail']:
  if mode=='fail':fail(b)
  else: run(b,mode)
 print('ALL PASS',b.version)
 b.close()
