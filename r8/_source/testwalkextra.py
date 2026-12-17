from testwalk import *
def extra(b):
    p,urls,errors=startup(b,True,n=8)
    sel=['#back','#help','#audio','#density','#pad','#jump','#loop-go','#city-tab','#terminal-tab','#junk-tab','#shops-tab']
    for x,y in [(320,568),(360,640),(390,844),(412,778),(430,932),(568,320),(640,360),(667,375),(720,360),(740,366),(741,366),(844,390),(896,414)]:
        p.set_viewport_size(dict(width=x,height=y))
        wait(p,'document.querySelector("#street").width==='+str(x))
        test=p.evaluate("""sel=>{
          let nodes=sel.map(s=>document.querySelector(s)),results=[];
          for(const a of nodes){
            const b=a.getBoundingClientRect(),c=document.elementFromPoint((b.left+b.right)/2,(b.top+b.bottom)/2);
            if(!a.contains(c)||b.left<-.5||b.right>innerWidth+.5||b.bottom>innerHeight+.5||b.top<-.5)results.push([a.id, c?.id,b.x,b.y,b.width,b.height])
          }
          return results;
        }""",sel)
        log(x,y,'hit',test)
        if test: capture(p,str(x))
    p.set_viewport_size(dict(width=390,height=844))
    p.route('**/Rail.flac',lambda route:route.fulfill(status=503,body='deliberate audio test'),times=1)
    tap(p,'#audio')
    wait(p,"!!document.querySelector('#audio').dataset.failed")
    log('503',p.locator('#audio').get_attribute('aria-label'))
    p.wait_for_timeout(1800)
    await_errors=[(code,url.rsplit('/',1)[-1]) for code,url in errors]
    log('expected',await_errors)
    assert await_errors==[(503,'Rail.flac')],await_errors
    errors.clear()
    audio(p,True);off(p,True)
    log('retry PASS')
    finish(p,urls,errors)
def fade(b):
    p=b.new_page(viewport=dict(width=640,height=400))
    p.add_init_script("window.__tourQA=true")
    p.goto(base+'?corner=8&still&time=12')
    p.wait_for_function("!!window.frame",timeout=90000)
    result=p.evaluate("""()=>{
       const a=r7Test.actors.sort((a,b)=>a.dist-b.dist)[0],trace=[];
       for(const x of [3,2.35,2,1.5,1,.2,3]){
          r7Test.feet=[a.x+x,a.y,a.z];frame(null,12);
          trace.push(r7Test.actors.find(v=>v.name===a.name).alpha)
       }
       return {name:a.name,trace}
    }""")
    log('trace',result)
    t=result['trace']
    assert t[0]==1 and t[0]>t[1]>t[2]>t[3]>t[4]==t[5]==0 and t[6]==1
    p.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--use-gl=angle','--use-angle=gl-egl','--enable-webgl','--ignore-gpu-blocklist','--disable-dev-shm-usage','--disable-vulkan','--disk-cache-size=1048576'],env=dict(os.environ,EGL_PLATFORM='surfaceless',LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='4'))
    try:extra(b)
    finally:fade(b);b.close()
