"""Test the actual static page and its local-server paths in Chromium."""
import argparse,hashlib,json,sys,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--chromium',default='/usr/bin/chromium')
 args=parser.parse_args()
 docs=[v['name'] for v in json.loads((ROOT/'art/city.json').read_bytes())['views']]
 with subprocess.Popen([sys.executable,'-B',str(ROOT/'preview/serve.py'),'--port','0'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True) as server:
  try:
   url=server.stdout.readline().strip();assert urlsplit(url).hostname=='127.0.0.1'
   page_url=url[:-8]+'OPEN.html'
   with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,headless=True)
    errors=[];tested=[]
    for target,w,h in [(page_url,1366,768),(page_url,390,820)]:
     page=browser.new_page(viewport={'width':w,'height':h});page.set_default_timeout(120000)
     page.on('pageerror',lambda err:errors.append(str(err)))
     page.on('response',lambda v:errors.append(str(v.url)) if v.status>=400 else None)
     page.goto(target,wait_until='load')
     choices=page.locator('#places button')
     assert choices.all_text_contents()==docs
     assert choices.nth(20).get_attribute('aria-pressed')=='true'
     if target.startswith('http'):
      for href in page.locator('a[href]').evaluate_all('(links)=>links.map(a=>a.href)'):
       if urlsplit(href).netloc!=urlsplit(url).netloc:continue
       with urlopen(href,timeout=120) as check:assert check.status==200
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
     for mode in ('web','saved'):
      page.locator('#'+mode).click()
      for i,k in enumerate(docs):
       choices.nth(i).click()
       path=f'preview/checks/view-{i:02d}.png' if mode=='web' else f'Unity/Verification/VisualProof/View{i+1:02d}.jpg'
       assert page.locator('#scene').get_attribute('src')==path
       assert page.locator('#zoom').get_attribute('href')==path
       assert page.locator('#scene').get_attribute('alt')==k
       result=page.locator('#scene').evaluate('async im=>{await im.decode();return [im.naturalWidth,im.naturalHeight]}')
       assert result==([1280,720] if mode=='web' else [1920,1080])
       assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
      tested.append(dict(mode=mode,source=urlsplit(target).scheme,width=w,height=h,views=len(docs)))
     page.close()
    browser.close()
    assert not errors,errors
    print(json.dumps(dict(passed=True,scope='Static OPEN.html, loopback desktop and mobile layouts',sha256=hashlib.sha256((ROOT/'OPEN.html').read_bytes()).hexdigest(),tested=tested,errors=errors)))
  finally:server.terminate()
if __name__=='__main__':main()
