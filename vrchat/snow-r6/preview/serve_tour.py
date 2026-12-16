"""Serve only the adjacent self-contained Walk.html, via the loopback device."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import argparse,threading,webbrowser,shutil

page=Path(__file__).resolve().with_name('Walk.html')
class Handler(BaseHTTPRequestHandler):
 def do_HEAD(self):self.do_GET()
 def do_GET(self):
  if self.path!='/Walk.html' or not page.is_file():self.send_error(404);return
  self.send_response(200)
  self.send_header('Content-Type','text/html; charset=utf-8')
  self.send_header('Content-Length',str(page.stat().st_size))
  self.send_header('Cache-Control','no-store')
  self.end_headers()
  if self.command=='HEAD':return
  try:
   with page.open('rb') as f:shutil.copyfileobj(f,self.wfile,262144)
  except (ConnectionResetError,BrokenPipeError):pass

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--open',action='store_true')
 args=parser.parse_args()
 if not page.is_file():parser.error('Copy this launcher next to Walk.html')
 with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
  address='http://127.0.0.1:%d/Walk.html'%server.server_port
  print(address,flush=True)
  if args.open:threading.Timer(.2,lambda:webbrowser.open(address)).start()
  try:server.serve_forever()
  except KeyboardInterrupt:pass
