"""Reassemble the preview's post-cut geometry, including the static r7 markets.
Exercise the same station, interior and street checks against a temporary copy.
"""
import argparse,hashlib,json,sys,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]


def verify(out):
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='frontage-',dir=out) as folder:
        directory=Path(folder)
        info={k:json.loads((ROOT/('art/'+k+'.json')).read_bytes()) for k in ('city','district7','front8')}
        base=info['city']
        original=base['meshes']
        base['meshes']=[]
        active=directory/'district8.json'
        with active.with_suffix('.bin').open('wb') as dest:
            for k in ('city','district7','front8'):
                raw=(ROOT/('art/'+k+'.bin')).read_bytes()
                if k!='district7':
                    assert hashlib.sha256(raw).hexdigest()==info['front8']['base' if k=='city' else 'sha']
                for i,m in enumerate(original if k=='city' else info[k]['meshes']):
                    if 'actors' in m:continue
                    start=m['offset']
                    n=m['count']
                    spans=info['front8']['cuts'].get(str(i),[]) if k=='city' else []
                    at=dest.tell()
                    v=0
                    for a,b in spans+[[n,n]]:
                        assert 0<=v<=a<=b<=n
                        dest.write(raw[start+48*v:start+48*a])
                        v=b
                    kept=(dest.tell()-at)//48
                    if kept:base['meshes'].append(dict(name=m['name'],material=m['material'],offset=at,count=kept))
            check=info['front8']['stats']
            assert dest.tell()==144*(check['oldTris']+check['delta']+info['district7']['stats']['market']['triangles'])
        active.write_text(json.dumps(base,ensure_ascii=False,separators=(',',':')))
        for script,options in [('check_access',[]),('station_verify',['--no-map'])]:
            subprocess.run([sys.executable,'-B',str(ROOT/'tools'/(script+'.py')),
                            '--city',str(active),'--out',str(out),*options],check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'checks/r8')
    verify(p.parse_args().out)
