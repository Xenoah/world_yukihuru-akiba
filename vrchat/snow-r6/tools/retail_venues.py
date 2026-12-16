"""Music positions and room frames derived from the public shop-floor geometry in metres."""
from pathlib import Path
import json, math
ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent
PROGRAM={
 43:('maid','メイドカフェ'),191:('maid','メイドカフェ'),200:('maid','メイドカフェ'),
 46:('discount','ディスカウント'),57:('discount','ディスカウント'),106:('discount','ディスカウント'),
 183:('pc','中古パソコン'),224:('pc','中古パソコン'),247:('pc','中古パソコン'),
 98:('parts','電子部品'),12:('parts','電子部品'),204:('parts','工具・計測器'),
 128:('other','真空管・無線'),155:('other','音響機器'),158:('other','中古カメラ'),173:('other','古本・雑誌')
}
def plan(city):
 out=[]
 for meta,path in zip(city['retail'],city['retail_walks']):
  i=meta['id'];k,name=PROGRAM[i];a=path[0];b=path[1]
  ux,uy=((z-y)/math.dist(a,b) for y,z in zip(a,b))
  d=meta['depth']
  def p(x,y,h):
   return [round(a[0]+x*uy+(y-1.85)*ux,6),round(a[1]-x*ux+(y-1.85)*uy,6),h]
  out.append(dict(id=i,name=name,genre=k,speaker=p(0,d*.48,2.68),camera=p(-.22,1.85,1.72),
                  target=p(.63,min(6.6,d-.68),1.37),entrance=p(0,0,0),walk=p(0,1.85,.12),
                  width=round(meta['width'],6),depth=d,inward=[round(ux,8),round(uy,8)]))
 out.append(dict(id=0,name='構内売店',genre='other',speaker=[150.168,11.45,2.6],camera=[147.6,11.45,1.60],target=[152,12,1.34],entrance=[145.40,11.45,0],walk=[147.6,11.45,0],width=11.6775,depth=14.287,inward=[1,0]))
 return out
if __name__=='__main__':
 out=plan(json.loads((ROOT/'art/city.json').read_bytes()))
 (HERE/'venues.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
