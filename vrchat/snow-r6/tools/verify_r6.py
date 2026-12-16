"""Check physical wheel/rail placement against exact PCM event times and r5 anchors."""
import argparse,json,hashlib,math
import numpy as np
from pathlib import Path
from mobility import offset
import six_sound as sound
root=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def scene(path):return json.loads((path/'art/city.json').read_bytes())
def compare(old,new):
 a=scene(old)
 assert digest(old/'art/city.bin')=='b50f9af13f5de145f48c6be406d452509e8ccb7e1c243b35ccf8b03cff6fbc95'
 assert digest(old/'art/city.json')=='d34c4a394441c97faa0f011a8ca392d914ab33fbe1ed7b3a902590064bbc586d'
 fields='walls roofs spawns vending shops route credits snowBounds walk_bounds walk_ring bridge retail_walks north_promoted station_walk cafe_walk junk cut waymarks'.split()
 for k in fields:assert a[k]==new[k],k
 for i,cam in enumerate(a['views']):
  for k in ['eye','target','name']: assert cam[k]==new['views'][i][k]
 def streams(folder,world):
  out={}
  with open(folder/'art/city.bin','rb') as f:
   for m in world['meshes']:
    f.seek(m['offset']);out[m['name']]=hashlib.sha256(f.read(m['count']*48)).digest()
  return out
 A=streams(old,a);B=streams(root,new)
 fixed=[k for k in A if k.startswith(('WestExit','Platform','Guide','Train','Junk'))]
 for k in fixed:assert A[k]==B.get(k),k
 same=[k for k in A if A[k]==B.get(k)]
 geo=[p for p in (old/'geo').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
 for p in geo: assert digest(root/p.relative_to(old))==digest(p)
 return dict(unchanged_fields=fields,identical_geo_files=len(geo),prior_streams=len(A),identical_streams=len(same),protected_streams=len(fixed),same_cameras=20)
def verify(d):
 data=np.memmap(root/'art/city.bin',mode='r',dtype='<f4').reshape((-1,12))
 def xyz(name):
  m=next(v for v in d['meshes'] if v['name']==name)
  i=m['offset']//48
  return data[i:i+m['count'],:3].astype(float)
 forward=np.array([1,-.103,0.])/math.hypot(1,.103)
 across=np.array([.103,1.,0.])/math.hypot(1,.103)
 train=xyz('Train_train');rail=xyz('RunningRail_solid')
 at=np.array(d['train']['start'])
 axles=np.unique(np.round((train[train[:,2]<7.19001]-at)@forward,3))
 np.testing.assert_allclose(axles,sound.AXLES,atol=1.e-5)
 both=(rail[abs(rail[:,2]-7.19)<1.e-5]-at)
 low,high=both@forward,(both@across)
 assert min(low)<-29 and max(low)>sound.LENGTH+29
 joints=(rail[abs(rail[:,2]-7.1906)<1.e-5]-at).reshape(-1,6,3).mean(1)
 rails=[]
 for transverse in [.52,-.50]:
  centers=joints[np.abs((joints@across)-transverse)<.001]@forward
  assert len(centers)>=20
  rails.append(centers)
 err=[];stop=np.array(offset(36))
 for _,a,t,_,_ in sound.contacts():
  assert not 36<=t<=44
  location=np.array(offset(round(t*sound.SR)/sound.SR))@forward+axles[a]
  for strip in rails:err.append(float(min(abs(strip-location))))
 assert max(err)<.0003 and len(err)==480
 np.testing.assert_allclose(offset(18),[252,-25.956,0])
 assert np.all(stop==offset(44)) and np.all(stop==offset(40))
 return dict(cycle_s=60,track_m=round(sound.LENGTH,6),distinct_joints=20,axles=len(axles),contacts=len(err)//2,
   max_joint_to_pcm_m=max(err),support_margin_m=[round(float(-min(low)-29),3),round(float(max(low)-sound.LENGTH-29),3)],
   at_station_ENU=(at+stop).tolist(),dwell_s=8,method='Swept wheel positions vs paired rail marks at PCM sample indices. Not measured output latency.')
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--r5',type=Path);args=parser.parse_args()
 d=scene(root)
 out=dict(city_sha256=digest(root/'art/city.json'),rail=verify(d))
 if args.r5:out['r5']=compare(args.r5,d)
 print(json.dumps(out))
 (root/'checks'/('r5-compare.json' if args.r5 else 'rail.json')).write_text(json.dumps(out,indent=2)+'\n')
