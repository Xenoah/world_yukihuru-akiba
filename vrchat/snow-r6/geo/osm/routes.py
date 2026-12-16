"""Compose selected, continuous paths from the included ODbL linework."""
import json,math,pathlib
ROOT=pathlib.Path(__file__).resolve().parent
def write(out):
 roads={w['id']:w for w in json.loads((out/'roads.json').read_text(encoding='utf-8'))}
 def path(parts):
  pts=[]
  for ident,sl in parts:
   segment=roads[ident]['line'][sl]
   if pts:assert pts[-1]==segment[0],ident
   pts.extend(segment[1:] if pts else segment)
  return {'way_ids':[i for i,s in parts],'line':pts,'length_m':round(sum(math.dist(a,b) for a,b in zip(pts,pts[1:])),2)}
 fw=slice(None);rv=slice(None,None,-1)
 walk=path([(1393267744,rv),(1396564190,fw),(438080428,fw),(438080429,rv),(666649670,slice(-1,-3,-1)),(188546067,rv),(1160631536,slice(1,None)),(1160631535,slice(0,2)),(32122517,slice(0,2)),(31958280,slice(3,None)),(228766720,slice(0,3))])
 route={'walk':walk,
 'walk_north_exit':path([(1393267744,rv),(188546071,fw),(1083720965,rv),(321401136,slice(1,None)),(666653508,fw),(666649670,slice(0,4)),(188546067,rv)]),
 'rail_north_track':path([(i,fw) for i in [137958727,1410539132,1410539131,181579925]]),
 'rail_south_track':path([(i,fw) for i in [181579926,1410539133,1410539134,181579928]]),
 'avenue_west_side':path([(i,fw) for i in [682712373,24024045,1410539143,1410539135,1410539140,1410539144,1410539141]]),
 'avenue_east_side':path([(i,fw) for i in [328531802,1410539142,1410539139,1410539137,1410539138]])}
 (out/'routes.json').write_text(json.dumps(route,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 return route
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,default=ROOT)
 print({k:v['length_m'] for k,v in write(p.parse_args().out).items()})
