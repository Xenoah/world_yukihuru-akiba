"""Input and frame timing probes used by verify.py."""
from pathlib import Path
import json
def check(page,base):
 results={}
 def read():return page.evaluate('test.player')
 def setpos(x,z,yaw,pitch=0):
  page.evaluate('([x,z,yaw,pitch])=>{test.reset();Object.assign(test.player,{x,z,yaw,pitch});test.update(.2)}',[x,z,yaw,pitch])
 def run(sec,keys=[]):
  for k in keys:page.keyboard.down(k)
  page.evaluate('(s)=>test.update(s)',sec)
  for k in keys:page.keyboard.up(k)
  return read()
 def record(k,v):
  print(k,v,flush=True);results[k]=v
 page.evaluate("shot('ui')")
 walk=run(1,['w']); assert walk['z']<8.6
 page.keyboard.press('r')
 sprint=run(1,['Shift','w']);assert sprint['z']<6.5
 record('forward_z',[walk['z'],sprint['z']])
 page.keyboard.press('r')
 assert read()['z']==9.16
 assert run(.46,['Space'])['y']>.94
 record('jump_peak',read()['y'])
 assert run(.65)['grounded']
 record('crouch',run(.4,['Control'])['height']);assert read()['height']<1.08
 page.keyboard.press('f');assert read()['torch']
 page.keyboard.press('f');assert not read()['torch']
 setpos(1,12,-1.570796)
 record('fence_stop',run(3,['d','a','w'])['x'])
 assert 8<read()['x']<8.43
 setpos(10.4,15,-1.570796)
 record('facade_stop',run(1.8,['w'])['x']);assert 11.64<read()['x']<12.71
 setpos(7.7,6.88,-1.570796)
 y=[run(.2,['w'])['y'] for _ in range(6)]
 record('curb_ramp_y',y);assert y[-1]>.09 and min(y)<.05
 setpos(3.21,-18.8,-1.570796)
 record('vehicle_stop',run(1.4,['w'])['x']);assert 5<read()['x']<5.61
 setpos(6.6,-7.55,-1.570796)
 record('pedestrian_stop',run(1.6,['w'])['x']);assert 7.8<read()['x']<8.6
 for sign in [-1,1]:
  setpos(sign*5.43,-41.25,-1.570796*sign)
  record('support_stop_'+str(sign),run(1.5,['w'])['x']);assert 7.95<abs(read()['x'])<8.39
 setpos(0,-24,0)
 record('underpass_z',run(6,['Shift','w'])['z']);assert read()['z']<-54
 setpos(-7.06,-4.75,.744,-.077)
 page.keyboard.press('e');assert '青' in page.inner_text('#toast')
 record('crossing',page.inner_text('#toast'))
 setpos(9.65,-9.42,-1.712,-.325)
 assert '買う' in page.inner_text('#verb')
 page.keyboard.press('e')
 assert '取り出す' in page.inner_text('#verb')
 page.evaluate("test.draw(8,0)")
 page.screenshot(path=str(base/'verification'/'test-vending.jpg'),quality=94)
 page.keyboard.press('e');assert '受け取り' in page.inner_text('#toast')
 record('vending',page.inner_text('#toast'))
 page.keyboard.press('r')
 page.click('#guide');assert page.is_visible('#help')
 page.click('#close')
 page.click('#quality');assert page.inner_text('#quality')=='軽量'
 page.click('#audio');assert page.get_attribute('#audio','aria-pressed')=='true'
 page.click('#audio');assert page.get_attribute('#audio','aria-pressed')=='false'
 page.mouse.click(401,298)
 page.wait_for_timeout(150)
 locked=page.evaluate('!!document.pointerLockElement')
 if not locked:page.mouse.down()
 page.mouse.move(477,345)
 if not locked:page.mouse.up()
 page.wait_for_timeout(100)
 record('pointer_lock',locked);record('yaw_after_mouse',read()['yaw'])
 assert abs(read()['yaw']+.56)>.01
 page.evaluate('document.exitPointerLock()')
 page.wait_for_timeout(120)
 page.set_viewport_size(dict(width=390,height=844))
 page.wait_for_timeout(100)
 page.evaluate('test.reset();test.update(.016);test.draw(3,0)')
 page.screenshot(path=str(base/'verification'/'test-portrait.jpg'),quality=94)
 b=page.locator('#pad').bounding_box()
 x=b['x']+50;y=b['y']+54
 page.mouse.move(x,y);page.mouse.down();page.mouse.move(x,y-68)
 record('pad_z',run(1)['z']);assert read()['z']<7
 page.mouse.up();page.click('#torch');assert read()['torch']
 page.click('#jump');assert read()['vy']>0
 page.click('#crouch');assert run(.45)['height']<1.08
 page.set_viewport_size(dict(width=844,height=390));page.wait_for_timeout(100)
 page.evaluate('test.reset();test.update(.016);test.draw(3,0)')
 page.screenshot(path=str(base/'verification'/'test-landscape.jpg'),quality=94)
 return results

def bench(page):
 page.set_viewport_size(dict(width=960,height=576))
 results=[]
 for high in [False,True]:
  result=page.evaluate('''async h=>{
   test.quality(h);test.reset();test.update(.016)
   const el=document.querySelector('canvas'),gl=el.getContext('webgl2'),buf=new Uint8Array(4)
   const frame=async i=>{
    await new Promise(r=>requestAnimationFrame(r))
    test.player.yaw+=.024;test.update(.017);test.moveTrain(2+.1*i);let stats=test.draw(2+i*.1,0)
    gl.readPixels(7,7,1,1,gl.RGBA,gl.UNSIGNED_BYTE,buf)
    return stats
   }
   let stats=await frame(0)
   const start=performance.now()
   for(let i=1;i<=6;i++)await frame(i)
   const totalMs=performance.now()-start
   return {mode:h?'high':'low',canvas:[el.width,el.height],frames:6,totalMs,fps:6000/totalMs,stats}
  }''',high)
  print(result,flush=True);results.append(result)
 return results

def live(browser,base,url,mobile=False,offline=False):
 """Run the unmodified real-time loop with real browser input."""
 options=dict(viewport=dict(width=844 if mobile else 1000,height=390 if mobile else 600),is_mobile=mobile,has_touch=mobile)
 context=browser.new_context(**options)
 tab=context.new_page()
 tab.set_default_timeout(100000)
 errors=[];external=[]
 tab.on('pageerror',lambda e: errors.append(str(e)))
 tab.on('console',lambda m: errors.append(m.text) if m.type=='error' else None)
 def route(r):
  if r.request.url.startswith(url+'/'): r.continue_()
  else:
   external.append(r.request.url);r.abort()
 tab.route('**/*',route)
 if offline:
  context.set_offline(True)
  tab.set_content((base/'index.html').read_text())
 else:tab.goto(url+'/index.html')
 tab.wait_for_function('window.ready',timeout=50000)
 tab.wait_for_function("document.querySelector('canvas').width>320")
 name='touch' if mobile else ('offline' if offline else 'live')
 print(name,'ready',flush=True)
 if mobile:
  print(tab.evaluate("[innerWidth,devicePixelRatio,matchMedia('(pointer:coarse)').matches,navigator.maxTouchPoints,document.querySelector('#quality').textContent,document.querySelector('#quality').innerText]"))
  assert tab.is_visible('#pad')
  assert tab.inner_text('#quality').strip()=='軽量'
  tab.screenshot(path=str(base/'verification'/'mobile-wide.jpg'),quality=92,timeout=60000)
  tab.tap('#torch')
  assert tab.locator('#torch').evaluate("el=>el.classList.contains('active')")
  tab.tap('#crouch')
  assert tab.locator('#crouch').evaluate("el=>el.classList.contains('active')")
  tab.tap('#jump')
  tab.tap('#guide');tab.tap('#reset')
  tab.set_viewport_size(dict(width=390,height=844))
  tab.wait_for_timeout(520)
  tab.screenshot(path=str(base/'verification'/'mobile-portrait.jpg'),quality=92,timeout=60000)
 else:
  tab.screenshot(path=str(base/'verification'/f'{name}.jpg'),quality=93,timeout=60000)
  tab.keyboard.down('w')
  tab.wait_for_timeout(1400)
  tab.keyboard.up('w')
  assert tab.is_hidden('#hint')
  tab.keyboard.press('f');tab.keyboard.press('r')
  tab.click('#quality')
  assert tab.inner_text('#quality').strip()=='軽量'
 assert not errors,errors
 assert not external,external
 print(name,'PASS',flush=True)
 context.close()
