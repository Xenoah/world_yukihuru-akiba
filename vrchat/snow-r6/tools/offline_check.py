"""Exercise the packaged Walk.html without access to its source directory.

Usage: python tools/offline_check.py --chromium /usr/bin/chromium
Browser automation requires Playwright and Pillow. Chromium's WebGL 2
software renderer is permitted for validation. By default no web server is
launched. --loopback-only also tests loading the single HTML via localhost.
Use --step-frames for deterministic inputs on slow software renderers.
This controls browser frame timing, without replacing the WebGL renderer,
control handlers, events, file downloads or Web Audio playback.
"""
from pathlib import Path
from base64 import b64decode
from io import BytesIO
from tempfile import TemporaryDirectory
from urllib.parse import urlparse
import argparse, gzip, html, json, math, platform, re, shutil, time, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright, Error
from offline import DEFAULT, PAGE, ROOT, digest

def check_archive(out):
    result=json.loads((out/'build.json').read_text(encoding='utf-8'))
    if any(digest((ROOT/name).read_bytes())!=sha for name,sha in result['inputs'].items()):
        raise RuntimeError('Source snapshot has changed. Rebuild with tools/offline.py first.')
    page=(out/PAGE).read_bytes()
    assert digest(page)==result['sha256'] and len(page)==result['bytes']
    assert html.escape((ROOT/'preview/vendor/LICENSE').read_text(encoding='utf-8')).encode() in page
    index=page.split(b'<script id="contents"',1)[0]
    assert b'<script src=' not in index and b'rel="stylesheet"' not in index
    assert b"connect-src 'none'" in index and b'http-equiv="x-dns-prefetch-control"' in index
    manifest=json.loads(page.split(b'<script id="contents" type="application/json">',1)[1].split(b'</script>',1)[0])
    assert manifest==result['embedded']
    payloads={m[1].decode():m[2] for m in re.finditer(rb'<script id="(asset-\d+)" type="application/octet-stream">([A-Za-z0-9+/=]+)</script>',page)}
    assert len(payloads)==len(manifest)
    verified=[];archives={}
    for name,item in manifest.items():
        payload=b64decode(payloads[item['node']],validate=True)
        assert len(payload)==item['stored']
        body=gzip.decompress(payload) if item['gzip'] else payload
        assert len(body)==item['length'] and digest(body)==item['sha256']
        if name.startswith('../'):
            assert body==(ROOT/name[3:]).read_bytes(),name
            verified.append(name[3:])
        elif name.startswith('./') and name!='./walk.js':
            assert body==(ROOT/'preview'/name[2:]).read_bytes(),name
            verified.append('preview/'+name[2:])
        if name.endswith('.zip'):
            with zipfile.ZipFile(BytesIO(body)) as z:
                assert z.testzip() is None
                layer=name.split('.')[0]
                assert layer+'/README.md' in z.namelist()
                for member in z.namelist():
                    assert member.startswith(layer+'/') and '..' not in member
                    assert z.read(member)==(ROOT/'geo'/member).read_bytes()
                archives[name]=item['sha256']
    assert len(verified)>=13
    assert {'preview/pose7.js','preview/crowd7.js','art/district7.json','art/district7.bin','art/front8.bin','art/front8.json','Unity/Assets/Winter8/Textures/Front.png'} <= set(verified)
    return result,verified,archives

# Read-only instrumentation. The actual HTML, WebGL draws and media playback
# paths are used. No simulated image, audio, control or network responses.
OBSERVE="""
window.__tourQA = true;
"""

def loopback(page,portable,report):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            report['server_paths'].append(self.path)
            if self.path!='/'+PAGE:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(portable.stat().st_size))
            self.end_headers()
            with portable.open('rb') as fp:
                shutil.copyfileobj(fp,self.wfile)
    report['server_paths']=[]
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as httpd:
        Thread(target=httpd.serve_forever,daemon=True).start()
        url='http://127.0.0.1:'+str(httpd.server_port)+'/'+PAGE
        try:
            page.context.set_offline(False)
            response=page.goto(url,wait_until='domcontentloaded',timeout=200000)
            assert response.status==200
        finally:
            page.context.set_offline(True)
            httpd.shutdown()
        assert report['server_paths']==['/'+PAGE]
        assert report['http_requests']==[url]
        report['http_requests'].clear()
        report['document_requests']=1

def poll(page,predicate,argument=None):
    # wait_for_function internally uses a delayed eval, which the document's
    # content policy rejects. Inspect the current state from the test driver.
    start=time.monotonic()
    while time.monotonic()-start<340:
        if page.evaluate(predicate,argument):return
        page.wait_for_timeout(250)
    raise RuntimeError('Condition never became true: '+predicate)

def click(page,selector):
    # Still send real mouse input even on software rendering systems where
    # two-frame stability checks alone can take more than a minute.
    x,y=page.evaluate("""selector=>{
        const element=document.querySelector(selector);
        element.scrollIntoView({block:'center',inline:'center',behavior:'instant'});
        const box=element.getBoundingClientRect();
        const x=box.x+box.width*.5,y=box.y+box.height*.5;
        if(!element.contains(document.elementFromPoint(x,y)))throw new Error('Cannot hit '+selector);
        return [x,y];
    }""",selector)
    page.mouse.click(x,y)

def exercise(page,out,build,archiveHashes,report):
    print('Waiting for WebGL presentation',flush=True)
    poll(page,"()=>document.body.classList.contains('ready')||document.querySelector('progress')?.hidden")
    if page.evaluate("document.querySelector('progress').hidden"):
        raise RuntimeError(page.locator('#loading span').inner_text())
    assert page.evaluate("window.tourPosition && !navigator.onLine && document.querySelector('canvas').getContext('webgl2')!==null")
    report['webgl2']=True
    print('WebGL 2 active, network disabled',flush=True)
    badge=page.locator('#data-badge').text_content()
    assert all(s in badge for s in ('© OpenStreetMap contributors','PLATEAU','CC BY 4.0','ODbL 1.0'))
    report['loading_text']=badge.strip()
    assert page.locator('#location').inner_text()==build['viewpoints'][0]
    assert page.locator('#stops button').count()==len(build['viewpoints'])
    print('World presented. Testing controls',flush=True)
    shot=page.screenshot(path=str(out/('entry-loopback.png' if 'server_paths' in report else 'entry.png')))
    image=Image.open(BytesIO(shot)).convert('RGB')
    assert sum(ImageStat.Stat(image.crop((65,90,720,340))).stddev)>8
    assert page.evaluate('r8QA.enabled && r8QA.stats.faces===74')
    stops=[]
    for i,(x,y) in enumerate([(109,-18),(73,-6.7),(5,-22),(10,-6.4),(3,51),(16,42),(16,137),(-71.7,175.2)]):
        page.keyboard.press('b')
        if report['stepped_animation_frames']:page.clock.fast_forward(50)
        poll(page,"([x,y])=>{const p=districtProof.player;return p.x===x&&p.y===y&&Math.abs(districtProof.eye-p.z-1.6)<.002}",[x,y])
        stops.append(page.locator('#location').inner_text())
    assert len(set(stops))==8
    page.keyboard.press('Shift+b')
    assert page.locator('#location').inner_text()==stops[-2]
    click(page,'#help')
    click(page,'#corners8 button:first-child')
    assert page.locator('#location').inner_text()==stops[0]
    page.keyboard.press('r')
    if report['stepped_animation_frames']:page.clock.fast_forward(50)
    poll(page,"()=>districtProof.player.x===112")
    report['frontage8_stops']=stops
    print('Verified B, reverse, dialog and return to station',stops,flush=True)
    # Exercise the actual r7 controls. These counts are CPU fade estimates at
    # the starting position, not the number of on-screen pixels or draws.
    actors=json.loads((ROOT/'art/district7.json').read_bytes())['actors']
    counts=[]
    for key,label,density in [(None,'多',1),('c','少',.5),('c','切',0),('button','多',1)]:
        if key:
            if key=='button':click(page,'#density')
            else:page.keyboard.press(key)
            if report['stepped_animation_frames']:page.clock.fast_forward(50)
        assert page.locator('#density').inner_text().strip()=='群衆 '+label
        poll(page,"d=>r7Test.enabled && r7Test.density===d && r7Test.actors.every(a=>a.rank<d || a.alpha===0)",density)
        state=page.evaluate("""()=>({total:r7Test.actors.length,
                    active:r7Test.actors.filter(a=>a.alpha>0).length,
                    walkers:districtProof.walkers.length,density:r7Test.density})""")
        assert state['total']==len(actors) and state['walkers']==11
        counts.append(state)
    assert counts[0]['active']>counts[1]['active']>counts[2]['active']==0
    assert counts[3]['active']>counts[1]['active']
    report['crowd_cpu_estimates']=counts
    print('Verified C, C, crowd button and existing walkers',counts,flush=True)
    click(page,'#help')
    assert page.locator('dialog[open]').is_visible()
    report['sources']=page.locator('#sources').inner_text().strip()
    assert all(s in report['sources'] for s in ('© OpenStreetMap contributors','PLATEAU','CC BY 4.0','ODbL 1.0'))
    assert page.locator('#osm a').get_attribute('href')=='https://www.openstreetmap.org/copyright'
    report['downloads']={}
    for key,filename in [('osm-database','osm.zip'),('buildings-database','plateau.zip')]:
        with page.expect_download(timeout=300000) as capture:
            click(page,'#'+key)
        entry=capture.value
        assert entry.suggested_filename==filename and not entry.failure()
        sha=digest(Path(entry.path()).read_bytes())
        assert sha==archiveHashes[filename]
        report['downloads'][filename]=sha
    page.keyboard.press('Escape')
    assert not page.locator('dialog[open]').count()
    print('Attribution and database downloads verified',flush=True)
    click(page,'#audio')
    tracks=[key for key in build['embedded'] if key.endswith('.wav')]
    poll(page,"""n => document.querySelector('#audio').getAttribute('aria-pressed')==='true' &&
      soundProof().tracks.length===n && soundProof().tracks.every(a=>a.playing && a.loop && a.duration>0) &&
      soundProof().state==='running'""",len(tracks))
    start=page.evaluate('soundProof().clock')
    poll(page,'t=>soundProof().clock>t+.30',start)
    report['playing_audio']=page.evaluate('soundProof().tracks')
    assert sorted(a['name'] for a in report['playing_audio'])==sorted(Path(path).stem for path in tracks)
    assert all(abs(a['duration']-60)<.001 for a in report['playing_audio'] if a['name'] in ('Rail','Platform'))
    click(page,'#audio')
    assert page.evaluate('()=>soundProof().tracks.every(a=>!a.playing)')
    print('All local tracks advanced and stopped',len(tracks),flush=True)
    # Choose every stop and verify both the label and numerical camera pose.
    world=json.loads((ROOT/'art/city.json').read_text(encoding='utf-8'))
    visited=[]
    for i,view in enumerate(world['views']):
        if i==9:
            click(page,'#terminal-tab')
            assert page.locator('#terminal-tab').get_attribute('aria-pressed')=='true'
        if i==20:
            click(page,'#shops-tab')
            assert page.locator('#shops-tab').get_attribute('aria-pressed')=='true'
        if i==15:
            click(page,'#junk-tab')
            assert page.locator('#junk-tab').get_attribute('aria-pressed')=='true'
        if i==1:click(page,'#stops button:nth-child(2)')
        elif i<9:page.keyboard.press(str(i+1))
        else:click(page,'#stops button:nth-child('+str(i+1)+')')
        pose=page.evaluate('tourPosition()')
        assert [pose[k] for k in ('x','y','overrideZ')]==view['eye']
        assert abs(pose['z']-view.get('floor',0))<.27
        if '改札' in view['name']:assert page.locator('#station-hint').is_visible()
        assert page.locator('#location').inner_text()==view['name']
        visited.append(view['name'])
    report['viewpoints']=visited
    if world.get('junk'):
        click(page,'#junk-tab')
        click(page,'#loop-go')
        if report['stepped_animation_frames']:page.clock.fast_forward(240)
        first=world['junk'][0]
        poll(page,"([x,y])=>Math.hypot(tourPosition().x-x,tourPosition().y-y)>.1",first)
        click(page,'#loop-go')
        assert page.locator('#journey').get_attribute('data-state')=='paused'
        pos=page.evaluate('tourPosition()')
        if report['stepped_animation_frames']:page.clock.fast_forward(120)
        assert page.evaluate('tourPosition()')==pos
        report['guided_walk']={'start_m':first,'paused_pose':pos}
        page.keyboard.press('j')
        assert page.locator('#journey').get_attribute('data-state')=='idle'
        assert page.locator('#location').inner_text()==world['views'][15]['name']
    if world.get('station_walk'):
        report['station']=page.evaluate("""path=>{
          const walk=points=>{
            let z=points[0][2],n=0,min=z,max=z;
            for(let i=1;i<points.length;i++){
              const [x,y]=points[i-1],[X,Y]=points[i],k=Math.max(1,Math.ceil(Math.hypot(X-x,Y-y)/.055));
              for(let j=0;j<=k;j++){
                z=tourGround(x+(X-x)*j/k,y+(Y-y)*j/k,z);n++;
                if(!Number.isFinite(z))throw Error('Blocked station path at '+i);
                min=Math.min(min,z);max=Math.max(max,z);
              }
            }
            return {samples:n,min,max,end:z};
          };
          return {up:walk(path),down:walk([...path].reverse())};
        }""",world['station_walk'])
        assert abs(report['station']['up']['end']-8.28)<.27
        assert report['station']['down']['end']<.27
        click(page,'#city-tab')
    page.keyboard.press('r')
    assert page.locator('#location').inner_text()==build['viewpoints'][0]
    orig=page.evaluate('tourPosition()')
    page.keyboard.down('w')
    try:
        if report['stepped_animation_frames']:
            page.clock.fast_forward(100)
        poll(page,"([x,y])=>Math.hypot(tourPosition().x-x,tourPosition().y-y)>.09",[orig['x'],orig['y']])
    finally:page.keyboard.up('w')
    walked=page.evaluate('tourPosition()')
    dist=math.hypot(walked['x']-orig['x'],walked['y']-orig['y'])
    assert dist>.09 and page.locator('#location').inner_text()=='散策中'
    page.mouse.move(266,191);page.mouse.down();page.mouse.move(356,213);page.mouse.up()
    turned=page.evaluate('tourPosition()')
    assert abs(turned['yaw']-walked['yaw'])>.1 and abs(turned['pitch']-walked['pitch'])>.015
    page.keyboard.press('h');assert page.locator('#hud').is_hidden()
    click(page,'#show');assert page.locator('#hud').is_visible()
    page.keyboard.press('i');assert page.locator('dialog[open]').is_visible()
    page.keyboard.press('Escape');page.keyboard.press('r')
    assert page.evaluate('tourPosition()')==orig
    report['controls']={'start':orig,'after_w':walked,'after_drag':turned,'distance_m':dist,
                        'reset':True,'hide_and_show':True,'help_button_and_key':True}
    report['http_resource_entries']=page.evaluate("performance.getEntriesByType('resource').filter(r=>/^https?:/.test(r.name)).map(r=>r.name)")
    assert not report['http_resource_entries']
    print('Visited all stops, walked, dragged, restored origin',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    p.add_argument('--chromium',default=shutil.which('chromium'))
    p.add_argument('--step-frames',action='store_true',help='Step the animation clock using Playwright, with real WebGL, input, audio and downloads.')
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--memory-only',action='store_true',help='Use only the offline in-memory document test on machines known to block local file navigation.')
    modes.add_argument('--loopback-only',action='store_true',help='Serve only Walk.html locally. Shut down and disconnect before exercising the world.')
    args=p.parse_args();out=args.out.resolve()
    build,verified,archives=check_archive(out)
    print('Verified embedded sources and media',len(verified),flush=True)
    report={'sha256':build['sha256'],'platform':platform.system(),'tested_physical_windows_pc':False,
            'unity_or_vr_test':False,'errors':[],'http_requests':[],'other_files':[],
            'stepped_animation_frames':args.step_frames,
            'byte_identical_originals':verified,'three_license_present':True,'offline_context':True,
            'file_entry':'skipped by --memory-only' if args.memory_only else 'not attempted'}
    with TemporaryDirectory(prefix='冬の街 歩行 ',dir=out) as folder,sync_playwright() as p:
        portable=Path(folder)/PAGE
        try:
            portable.hardlink_to(out/PAGE)
        except OSError:
            shutil.copyfile(out/PAGE,portable)
        browser=p.chromium.launch(executable_path=args.chromium,args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage'],timeout=160000)
        report['browser']='Chromium '+browser.version
        ctx=browser.new_context(offline=True,accept_downloads=True,viewport={'width':850,'height':490})
        ctx.set_default_timeout(360000)
        ctx.add_init_script(OBSERVE)
        def attach():
            page=ctx.new_page()
            def record_error(msg):
                print('Browser error:',msg,flush=True)
                report['errors'].append(msg)
            page.on('pageerror',lambda e:record_error(str(e)))
            page.on('console',lambda e:record_error(e.text) if e.type=='error' else None)
            def track(req):
                scheme=urlparse(req.url).scheme
                if scheme in ('http','https','ws','wss'):report['http_requests'].append(req.url)
                if scheme=='file' and not req.is_navigation_request():report['other_files'].append(req.url)
            page.on('request',track)
            return page
        try:
            page=attach()
            if args.step_frames:
                now=int(time.time())
                page.clock.install(time=now)
                page.clock.pause_at(now+60)
            if args.loopback_only:
                report['file_entry']='not attempted in loopback mode'
                report['entry_test']='one 127.0.0.1 document request, followed by offline operations'
                loopback(page,portable,report)
            elif not args.memory_only:
                try:
                    page.goto(portable.as_uri(),wait_until='domcontentloaded',timeout=200000)
                    report['file_entry']='direct file navigation'
                except Error as exc:
                    if 'ERR_BLOCKED_BY_ADMINISTRATOR' not in str(exc):raise
                    report['file_entry']='blocked by Chromium policy (net::ERR_BLOCKED_BY_ADMINISTRATOR)'
                    print(report['file_entry'],flush=True)
                    page.close();page=attach()
            if args.loopback_only:pass
            elif report['file_entry']!='direct file navigation':
                # Do not modify browser policy. Feed the exact saved document
                # bytes to an independent blank, offline page instead.
                report['entry_test']='in-memory offline document, original local file URL not verified'
                # Keep each automation message small. Hand the exact source
                # to the HTML parser as a single string, without changing it.
                if not page.evaluate('!!window.__tourQA'):page.evaluate(OBSERVE)
                page.evaluate('window.__parts=[]')
                with portable.open('r',encoding='utf-8',newline='') as fp:
                    while chunk:=fp.read(512*1024):
                        page.evaluate('part=>{window.__parts.push(part)}',chunk)
                page.evaluate("""()=>{const src=__parts.join('');delete window.__parts;
                    document.open();document.write(src);document.close()}""")
                print('Loaded exact standalone HTML in memory',flush=True)
            else:report['entry_test']='direct local copy with no adjacent resources'
            exercise(page,out,build,archives,report)
            assert not report['errors'] and not report['http_requests'] and not report['other_files']
            assert (out/PAGE).read_bytes()==portable.read_bytes()
            assert all(digest((ROOT/name).read_bytes())==sha for name,sha in build['inputs'].items()),'Sources changed during validation.'
            report['status']='PASS'
        finally:
            ctx.close();browser.close()
            report.setdefault('status','INCOMPLETE')
            name='loopback-check.json' if args.loopback_only else 'offline-check.json'
            (out/name).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(report['status'],report['file_entry'],flush=True)

if __name__=='__main__':main()
