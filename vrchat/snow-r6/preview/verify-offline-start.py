"""Exercise the optional loopback launcher supplied with the standalone tour."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import Popen,PIPE,DEVNULL
from urllib.request import urlopen
from urllib.error import HTTPError
import argparse,hashlib,json,re,shutil,sys,time
from verify import ROOT,launch,sync_playwright

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--out',type=Path,default=ROOT/'OfflineTour')
p.add_argument('--scale',type=float,default=1.)
p.add_argument('--chromium',default=shutil.which('chromium'))
args=p.parse_args();out=args.out.resolve()
build=json.loads((out/'build.json').read_bytes())
report={'sha256':build['sha256'],'tested_windows_cmd':False,
        'user_entry':'Python loopback launcher from isolated copy, browser opened by Playwright',
        'errors':[],'resource_requests':[],'clock_stepped':False,'scale':args.scale}
with TemporaryDirectory() as directory:
 folder=Path(directory)/'駅と店内 単独版';folder.mkdir()
 for name in ('Walk.html','Start.cmd','serve_tour.py'):shutil.copyfile(out/name,folder/name)
 script=(folder/'Start.cmd').read_text(encoding='ascii')
 assert 'serve_tour.py --open' in script and 'pushd "%~dp0"' in script
 with Popen([sys.executable,'-B','serve_tour.py'],cwd=folder,stdout=PIPE,stderr=DEVNULL,text=True) as server:
  try:
   url=server.stdout.readline().strip()
   assert re.fullmatch(r'http://127\.0\.0\.1:\d+/Walk\.html',url)
   with urlopen(url,timeout=20) as response:
    assert response.getheader('Content-Type').startswith('text/html')
    assert hashlib.sha256(response.read()).hexdigest()==build['sha256']
   try:urlopen(url.replace('Walk.html','Start.cmd'),timeout=10)
   except HTTPError as e:assert e.code==404
   else:raise AssertionError('The launcher must only serve the single document')
   report['served_document_identical']=True
   with sync_playwright() as pw:
    browser=launch(pw,args.chromium)
    page=browser.new_page(viewport={'width':960,'height':540},device_scale_factor=args.scale)
    page.on('pageerror',lambda e:report['errors'].append(str(e)))
    page.on('console',lambda item:report['errors'].append(item.text) if item.type=='error' else None)
    page.on('request',lambda req:report['resource_requests'].append(req.url) if req.url!=url and req.url.startswith(('http:','https:','file:')) else None)
    page.set_default_timeout(160000)
    page.goto(url,wait_until='domcontentloaded',timeout=160000)
    end=time.monotonic()+300
    while not page.evaluate("document.body.classList.contains('ready')"):
     if time.monotonic()>end or page.evaluate("document.querySelector('progress').hidden"):raise RuntimeError('Startup failed')
     page.wait_for_timeout(300)
    page.context.set_offline(True)
    report['viewpoints']=page.locator('#stops button').count()
    report['entry_title']=page.locator('h1').text_content()
    assert report['viewpoints']==len(build['viewpoints']) and report['viewpoints']>=15
    page.screenshot(path=str(out/'entry-live.png'),timeout=360000)
    browser.close()
  finally:
   server.terminate()
assert not report['resource_requests'] and not report['errors']
report['status']='PASS'
(out/'entry-live.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
