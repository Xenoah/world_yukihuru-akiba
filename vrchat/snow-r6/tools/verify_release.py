"""Verify the delivery manifest with Python's standard library, without modifying the project."""
from pathlib import Path
import json,hashlib,sys,re
base=Path(__file__).resolve().parents[1]
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def check():
 seen=set();nbyte=0;errors=[]
 for row in (base/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
  h,k=row.split('  ',1)
  p=base/k
  if not re.fullmatch(r'[0-9a-f]{64}',h) or k.casefold() in seen or base not in p.resolve().parents:raise ValueError(k)
  seen.add(k.casefold())
  if not p.is_file() or digest(p)!=h:errors.append(k)
  else:nbyte+=p.stat().st_size
 print(len(seen),'files checked,',nbyte,'bytes verified')
 if errors:
  print('Missing or changed:',*errors,sep='\n')
  sys.exit(1)
 print('OK')
if __name__=='__main__':check()
