"""Reproducible local rendering tests. Requires Playwright and Chromium."""
from pathlib import Path
from checks import check,bench,live
from playwright.sync_api import sync_playwright
import sys, os, json
base=Path(__file__).resolve().parent
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from functools import partial
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=base))
Thread(target=srv.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(srv.server_port)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME','/usr/bin/chromium'),args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':960,'height':576})
 errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)) or print(e))
 page.on('console',lambda m: (errors.append(m.text) if m.type=='error' else None,print(m.text[:2500])))
 print('WebGL2',page.evaluate("!!document.createElement('canvas').getContext('webgl2')"))
 if len(sys.argv)==1: sys.exit()
 page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
 page.goto(url+'/index.html?test')
 page.wait_for_function('window.ready || document.body.innerText.includes("WebGL")',timeout=40000)
 assert not errors, errors
 for arg in sys.argv[1:]:
  if arg in ("live","touch","offline"):
   live(b,base,url,arg=="touch",arg=="offline")
   continue
  if arg in ('check','bench'):
   results=(check(page,base) if arg=='check' else bench(page))
   (base/'verification'/f'{arg}.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
   continue
  if arg in ('light','full'):
   page.evaluate('(value)=>test.quality(value)',arg=='full')
   continue
  name,camera,*size=arg.split(':')
  if size: page.set_viewport_size({'width':int(size[0]),'height':int(size[1])})
  page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))')
  data=page.evaluate('(v)=>window.shot(v)',camera)
  print(name,data,flush=True)
  if name.startswith('final/'):
   path=base/'verification'/'final'/'counts.json'
   counts=json.loads(path.read_text()) if path.exists() else {}
   counts[name]=data
   path.write_text(json.dumps(counts,indent=2))
  page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>resolve(true)))')
  page.screenshot(path=str(base/'verification'/f'{name}.jpg'),quality=96 if name.startswith('photos/') else 93,timeout=100000)
 b.close()
 assert not errors,errors
