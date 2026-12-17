"""Serve the offline viewer and only the resources required to explore the city."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,unquote
import argparse,mimetypes,re,webbrowser,threading
ROOT=Path(__file__).resolve().parent.parent
def allowed():
 files=['preview/'+x for x in ('index.html','night.css','walk.js','motion.js','district.js','crowd7.js','pose7.js','city.glsl.js','vendor/three.module.min.js','vendor/three.core.min.js','vendor/LICENSE','vendor/source.txt')]
 files.extend(['art/city.bin','art/city.json','art/district7.json','art/district7.bin','art/front8.json','art/front8.bin','Unity/Assets/Winter8/Textures/Front.png'])
 files.extend(['Unity/Assets/City/Textures/'+x+'.png' for x in ('Asphalt','Print','Guide')])
 files.extend(['Unity/Assets/City/Audio/'+x+'.wav' for x in ('Night','Street','Rail','Hum','Hall','Platform','Maid','PC','Discount','Parts')])
 # Only the two packaged guide pages, their static illustrations and cited notes.
 files.extend(['STORES.html','OPEN.html','checks/station.png','checks/walk.png',
  'checks/Akihabara-r6-Map.png','docs/SOUND6.md',
  'preview/checks/guide-at-1m.png','geo/osm/README.md','geo/plateau/README.md'])
 files.extend('docs/'+s+'.md' for s in ('SOURCES','WORLD','UNITY','BUILD','CHECKS'))
 files.extend('preview/checks/view-%02d.png'%i for i in range(23))
 files.extend('Unity/Verification/VisualProof/View%02d.jpg'%i for i in range(1,26))
 return {('/'+x):ROOT/x for x in files}
FILES=allowed()
class Handler(BaseHTTPRequestHandler):
 def do_HEAD(self):self.do_GET()
 def do_GET(self):
  key=unquote(urlsplit(self.path).path)
  if key in ('/','/preview'):
   self.send_response(302);self.send_header('Location','/preview/');self.end_headers();return
  if key=='/preview/':key+='index.html'
  p=FILES.get(key)
  if not p or not p.is_file() or ROOT not in p.resolve().parents:self.send_error(404);return
  length=p.stat().st_size;start,end=0,length-1
  span=re.fullmatch(r'bytes=(\d{0,18})-(\d{0,18})',self.headers.get('Range',''))
  if span and any(span.groups()):
   a,b=span.groups()
   if a:start=int(a);end=min(end,int(b)) if b else end
   else:start=max(0,length-int(b))
   if start>end:
    self.send_response(416);self.send_header('Content-Range','bytes */%d'%length);self.end_headers();return
   self.send_response(206)
   self.send_header('Content-Range','bytes %d-%d/%d'%(start,end,length))
  else:self.send_response(200)
  remaining=end-start+1
  self.send_header('Accept-Ranges','bytes')
  self.send_header('Content-Type',{'.md':'text/plain; charset=utf-8','.js':'text/javascript','.wav':'audio/wav'}.get(p.suffix) or mimetypes.guess_type(str(p))[0] or 'application/octet-stream')
  self.send_header('Content-Length',str(remaining));self.send_header('Cache-Control','no-cache');self.end_headers()
  if self.command=='HEAD':return
  try:
   with p.open('rb') as stream:
    stream.seek(start)
    while remaining:
     buf=stream.read(min(262144,remaining))
     if not buf:break
     self.wfile.write(buf);remaining-=len(buf)
  except (ConnectionResetError,BrokenPipeError):pass
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--bind',default='127.0.0.1');p.add_argument('--port',type=int,default=8036);p.add_argument('--open',action='store_true');args=p.parse_args()
 httpd=ThreadingHTTPServer((args.bind,args.port),Handler)
 url='http://127.0.0.1:%d/preview/'%httpd.server_port
 print(url,flush=True)
 if args.open:threading.Timer(.35,lambda:webbrowser.open(url)).start()
 httpd.serve_forever()
