"""Set SITE to the preview walk URL ending in a slash. Requires Chromium, Playwright and Pillow."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,os,time,math,sys,traceback
from urllib.parse import urlparse,urljoin
from PIL import Image,ImageStat
base=os.environ.get('SITE','http://127.0.0.1:8581/world_yukihuru-akiba/r8/walk/')
points=[[109,-18],[73,-6.7],[5,-22],[10,-6.4],[3,51],[16,42],[16,137],[-71.7,175.2]]
root=Path(os.environ.get('SHOTS','.')).resolve()
t0=time.monotonic()
def log(*args):print(round(time.monotonic()-t0,2),*args,flush=True)
routes="""async input=>{
 const {loadFile}=await import('./packed.js'),{itinerary,collision}=await import('./motion.js');
 const city=await loadFile('../art/city.json'),ground=collision(city);
 function test(line,r=false){
  line=r?line.slice().reverse():line;
  let [x,y,z=0]=line[0],p={x,y,z},n=0,stairs=0,prev=z;
  const {length,advance}=itinerary(line);
  const {blocked,m}=advance(0,length,p,ground,(dist,i)=>{n++;if(Math.abs(p.z-prev)>.1)stairs++;prev=p.z});
  return {blocked,m:+m.toFixed(2),n,stairs,end:p.z};
 }
 const junk=city.junk,station=city.station_walk,retail=city.retail_walks;
 const corners=input.points.map(([x,y])=>[ground(x,y,0),Math.min(10,ground.headroom(x,y,0))]);
 const presets=city.views.map(({eye:[x,y],floor:z=0})=>ground(x,y,z));
 const perimeter={n:0,free:0};
 for(const [i,[x,y]] of city.walk_ring.entries()){
   const [u,v]=city.walk_ring[(i+1)%city.walk_ring.length],n=Math.ceil(Math.hypot(u-x,v-y)/.1);
   for(let j=0;j<=n;j++){perimeter.n++;if(Number.isFinite(ground(x+(u-x)*j/n,y+(v-y)*j/n,0)))perimeter.free++}
 }
 const shops=retail.concat([city.cafe_walk]).map(line=>[test(line),test(line,true)]);
 const blockers=city.boxes.filter(({center:[x,y,z],size:[w,l,h]})=>z+h/2>.3&&z-h/2<1.7);
 return {corners,presets,perimeter,blockers:[blockers.length,blockers.filter(({center:[x,y]})=>Number.isFinite(ground(x,y,0))).length],
  junk:[test(junk),test(junk,true)],station:[test(station),test(station,true)],street:[test(city.route),test(city.route,true)],
  shops:[shops.length,shops.flat().filter(r=>r.blocked)]};
}"""
def startup(b,touch,n=3):
    dims=(390,844) if touch else (980,625)
    p=b.new_page(viewport=dict(zip(['width','height'],dims)),has_touch=touch,is_mobile=touch,device_scale_factor=2 if touch else 1)
    p.set_default_timeout(40000)
    p.add_init_script("""window.__tourQA=true;window.peak=0;window.framesN=0;function sample(){if(window.districtProof){peak=Math.max(peak,districtProof.player.lift||0);framesN++;}requestAnimationFrame(sample)};sample();""")
    errors=[];urls=[]
    p.on('pageerror',lambda e:(errors.append(str(e)),log('error',str(e)[:240])))
    p.on('console',lambda e:log('console',e.type,e.text[:300]) if e.type=='error' else None)
    p.on('request',lambda req:urls.append(req.url))
    p.on('response',lambda r:errors.append((r.status,r.url)) if r.status>=400 else None)
    p.on('requestfailed',lambda r:errors.append((r.failure,r.url)))
    p.goto(base+'?corner='+str(n),wait_until='domcontentloaded')
    p.wait_for_function("document.body.classList.contains('ready')||document.querySelector('progress').hidden",timeout=130000)
    assert p.evaluate('document.body.classList.contains("ready")'),(errors,p.locator('#loading span').inner_text())
    state=p.evaluate("""()=>{let c=document.querySelector('#street'),gl=c.getContext('webgl2'),ext=gl.getExtension('WEBGL_debug_renderer_info');return {size:[c.width,c.height],dpr:devicePixelRatio,renderer:gl.getParameter(ext.UNMASKED_RENDERER_WEBGL),r8:r8QA.enabled,crowd:r7Test.actors.length,gait:districtProof.walkers.length,player:districtProof.player,tracks:soundProof().tracks.length,keys:document.querySelectorAll('#stops button').length}}""")
    log('loaded','touch' if touch else 'PC',state,'requests',len(urls),[urlparse(u).path.split('/')[-1] for u in urls if 'webp' in u or 'png' in u])
    assert state['r8'] and state['crowd']>0 and state['gait']==11 and state['tracks']==0 and state['keys']==23
    assert [state['player'][k] for k in 'xy']==points[n-1]
    assert not any(s.lower().endswith(('.wav','.mp3','.ogg','.m4a','.flac')) for s in urls)
    if touch:assert state['size']==list(dims)
    return p,urls,errors
def capture(p,name):
    path=root/('testwalk-'+name+'.jpg')
    p.screenshot(path=str(path),type='jpeg',quality=78,scale='css')
    i=Image.open(path);std=sum(ImageStat.Stat(i.crop((0,i.height//3,i.width,2*i.height//3))).stddev)
    log('screen',name,path.stat().st_size,round(std,1))
    assert std>22
def origin(p): return p.evaluate('districtProof.player')
def wait(p,expr): p.wait_for_function(expr,timeout=20000)
def tap(p,sel): p.locator(sel).tap()
def jump(p,touch=False):
    p.evaluate('peak=0')
    if touch:tap(p,'#jump')
    else:p.keyboard.press('Space')
    wait(p,'peak>.39 && !districtProof.player.lift')
    peak=p.evaluate('peak')
    log('jump',touch,peak)
    assert .39<peak<.47
def audio(p,touch=False):
    if touch:tap(p,'#audio')
    else:p.locator('#audio').click()
    wait(p,"soundProof().enabled||!!document.querySelector('#audio').dataset.failed")
    assert p.evaluate('soundProof().enabled')
    wait(p,'soundProof().rms>.0001')
    s=p.evaluate('soundProof()')
    log('audio',s['state'],round(s['rms'],6),[(v['name'],round(v['duration'],3)) for v in s['tracks']])
    assert len(s['tracks'])==10 and all(v['playing'] and v['loop'] for v in s['tracks'])
def off(p,touch=False):
    if touch:tap(p,'#audio')
    else:p.locator('#audio').click()
    wait(p,'!soundProof().enabled && soundProof().rms<.0001')
def finish(p,urls,errors):
    assert not errors,errors
    assert all(url.startswith(base) or url==urljoin(base,'../crystal.svg') or url.startswith(('data:','blob:')) for url in urls),[u for u in urls if not u.startswith(base)]
    p.close()
def checkroutes(p):
    check=p.evaluate(routes,dict(points=points))
    log('route',check)
    assert all(z is not None and h>0 for z,h in check['corners'])
    assert check['blockers'][1]==0 and check['perimeter']['free']==0
    assert len(check['presets'])==23 and all(z is not None for z in check['presets'])
    assert check['shops'][0]==17
    assert all(not t['blocked'] for k in ['station','junk','street'] for t in check[k])
    assert all(t['stairs']==52 for t in check['station'])
    assert not check['shops'][1]
def fast(b):
    p=b.new_page()
    p.route('**/favicon.ico',lambda route:route.fulfill(status=204))
    p.goto(base+'district.js')
    checkroutes(p)
    p.close()
def checklook(p):
    # Browser input only. No replacement for the Pointer Lock API or its events.
    locked="document.pointerLockElement===document.querySelector('#street') && document.querySelector('#street').dataset.look==='locked'"
    free="!document.pointerLockElement && document.querySelector('#street').dataset.look==='ready'"
    p.evaluate("""()=>{ window.deltas=[];
     document.addEventListener('mousemove',e=>{
      if(document.pointerLockElement&&e.isTrusted)deltas.push([e.movementX,e.movementY,e.buttons])
     }) }""")
    p.mouse.click(405,230);wait(p,locked)
    prior=origin(p);p.mouse.move(510,280)
    wait(p,'Math.abs(districtProof.player.yaw-'+str(prior['yaw'])+')>.01')
    delta=p.evaluate('deltas')
    assert delta and all(row[2]==0 for row in delta),delta
    log('native pointer lock, no buttons',delta,prior['yaw'],origin(p)['yaw'])
    p.keyboard.down('w')
    wait(p,'districtProof.player.y>'+str(prior['y']+.12))
    p.keyboard.press('Escape');wait(p,free)
    # Repeat from a still-held key must not restart walking after capture loss.
    p.keyboard.down('w')
    p.evaluate('afterExit=framesN');wait(p,'framesN>afterExit+1')
    stopped=origin(p)
    p.mouse.move(430,270)
    p.evaluate('afterExit=framesN');wait(p,'framesN>afterExit+1')
    assert all(stopped[k]==origin(p)[k] for k in ('x','y','yaw','pitch'))
    p.keyboard.up('w')
    p.mouse.click(425,255);wait(p,locked)
    jump(p)
    p.keyboard.press('b');wait(p,'districtProof.player.x===10')
    p.keyboard.press('Shift+b');wait(p,'districtProof.player.x===5')
    assert p.evaluate(locked)
    p.keyboard.press('i');wait(p,"!document.pointerLockElement && document.querySelector('#about').open")
    p.keyboard.press('Escape');wait(p,"!document.querySelector('#about').open")
    log('Esc, held W reset, recapture, jump, B, help and menu OK')
def desktop(b):
    p,urls,errors=startup(b,False)
    capture(p,'pc')
    checkroutes(p)
    for i in [*range(3,8),0,1,2]:
        p.keyboard.press('b')
        wait(p,'districtProof.player.x==='+str(points[i][0])+' && districtProof.player.y==='+str(points[i][1]))
    p.keyboard.press('Shift+b');wait(p,'districtProof.player.x===73')
    p.keyboard.press('b');wait(p,'districtProof.player.x===5')
    log('8 corners B and Shift+B OK')
    jump(p)
    p.keyboard.down('w');wait(p,'districtProof.player.y>-21.3');p.keyboard.up('w')
    log('W position',origin(p))
    checklook(p)
    for v in [.5,0,1]:
        p.keyboard.press('c');wait(p,'r7Test.density==='+str(v))
        if v==0:wait(p,'!r7Test.actors.some(a=>a.alpha)')
        else:wait(p,'r7Test.actors.some(a=>a.alpha)')
    log('density and mouse look OK')
    p.keyboard.press('j');wait(p,'districtProof.player.x===-57.49')
    p.locator('#loop-go').click();wait(p,'districtProof.player.y>81.7')
    p.locator('#loop-go').click();wait(p,"document.querySelector('#journey').dataset.state==='paused'")
    p.locator('#loop-go').click();wait(p,"document.querySelector('#journey').dataset.state==='walking'")
    p.keyboard.down('a');wait(p,"document.querySelector('#journey').dataset.state==='idle'");p.keyboard.up('a')
    log('guide walk / pause / resume / WASD cancel OK')
    p.keyboard.press('0');wait(p,'districtProof.player.x===118.8')
    p.locator('#stops button').nth(13).click();wait(p,'districtProof.player.z>=8.27')
    audio(p)
    watch=[]
    for phase in ('districtProof.rail.speed>0 && districtProof.rail.t<36','!districtProof.rail.speed','districtProof.rail.speed>0 && districtProof.rail.t>=44'):
        wait(p,phase)
        watch.append(p.evaluate('({rail:districtProof.rail,train:districtProof.train,gain:soundProof().scene.Rail.gain})'))
        if len(watch)==1: jump(p)
    log('train',[(round(w['rail']['t'],2),round(w['rail']['speed'],3),round(w['train'][0],3),round(w['gain'],4)) for w in watch])
    assert all(abs(w['train'][0]-w['rail']['dx'])<1e-5 for w in watch)
    p.locator('#shops-tab').click()
    for i,genre in enumerate(['Maid','PC','Discount']):
        p.locator('#stops button').nth(20+i).click()
        wait(p,'soundProof().scene.'+genre+'.gain>0')
        levels=p.evaluate("['Maid','PC','Discount','Parts'].map(g=>soundProof().scene[g].gain)")
        log('shop',genre,levels);assert sum(x>0 for x in levels)==1
    off(p)
    finish(p,urls,errors)
def mobile(b):
    p,urls,errors=startup(b,True)
    capture(p,'touch')
    jump(p,True)
    ses=p.context.new_cdp_session(p)
    def event(kind,*pts):
        ses.send('Input.dispatchTouchEvent',{'type':'touch'+kind,'touchPoints':[dict(x=x,y=y,id=i+1) for i,(x,y) in enumerate(pts)]})
    box=p.locator('#pad').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
    event('Start',(x,y));event('Move',(x,y-45));wait(p,'districtProof.player.y>-21.6')
    event('Start',(x,y-45),(210,306));event('Move',(x,y-45),(268,327));wait(p,'districtProof.player.yaw>.29')
    event('End')
    assert p.evaluate("!document.pointerLockElement && document.querySelector('#street').dataset.look==='touch'")
    log('two touches',origin(p))
    tap(p,'#density');wait(p,"r7Test.density===.5")
    tap(p,'#help');tap(p,'#corners8 button:last-child');wait(p,'districtProof.player.x===-71.7')
    capture(p,'junk')
    tap(p,'#loop-go');wait(p,'districtProof.player.y>81.7')
    tap(p,'#loop-go');tap(p,'#terminal-tab')
    p.locator('#stops button').nth(13).tap();wait(p,'districtProof.player.z>=8.27')
    audio(p,True);off(p,True)
    p.set_viewport_size(dict(width=844,height=390));wait(p,'document.querySelector("#street").width===844')
    tap(p,'#junk-tab');tap(p,'#loop-go');wait(p,'districtProof.player.y>81.7')
    capture(p,'wide');tap(p,'#loop-go');tap(p,'#city-tab')
    p.locator('#stops button').nth(0).tap();wait(p,'districtProof.player.x===112')
    finish(p,urls,errors)
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--use-gl=angle','--use-angle=gl-egl','--enable-webgl','--ignore-gpu-blocklist','--disable-dev-shm-usage','--disable-vulkan','--disk-cache-size=1048576'],env=dict(os.environ,EGL_PLATFORM='surfaceless',LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='4'))
        log('chromium',b.version)
        failed=[]
        for name in sys.argv[1:] or ['desktop','mobile']:
            try:
                globals()[name](b);log(name,'PASS')
            except Exception:
                traceback.print_exc();failed.append(name)
            finally:
                for c in b.contexts:c.close()
        b.close()
        if failed:raise SystemExit(str(failed))
