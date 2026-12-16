"""r6 motion in metres and seconds. Coordinates are east/north/up."""
from math import pi, sin, cos, hypot
def travel(s):
    t=s%60
    if t<20:return 14*t
    if t<36:return 392-.4375*(36-t)**2
    if t<44:return 392.
    return 392+.4375*(t-44)**2

def offset(s):
    d=travel(s)
    return d,-.103*d,0.

def walk(spec,s):
    duration=spec['travel']
    half=duration+spec['pause']
    u=(s+spec['phase'])%(2*half)
    backward=u>=half
    t=u-half if backward else u
    alpha=min(1.,t/duration)
    pause=max(0,(t-duration)/spec['pause'])
    phase=1-alpha if backward else alpha
    swing=sin(alpha*(2*pi)*spec['steps']) if t<duration else 0.
    base=[x+phase*(y-x) for x,y in zip(spec['start'],spec['end'])]
    base[2]-=.8*(1-cos(max(0,abs(.39*swing)-.14)))
    return (base,
            spec['heading']+pi*(int(backward)+pause*pause*(3-2*pause)), swing)

def populate(data):
    from pathlib import Path
    import json
    from strollers import build
    data['train']=dict(vector=[504,-51.912,0],period=60,start=[4-250-2.06*.103/hypot(1,.103),
         24.02+25.75-2.06/hypot(1,.103),7.19],brake=20,arrival=36,departure=44,cruiseX=14)
    build()
    data['venues']=json.loads(Path(__file__).with_name('venues.json').read_text(encoding='utf8'))
    for genre,name in [('maid','メイドカフェ'),('pc','中古パソコン'),('discount','ディスカウント')]:
        v=next(v for v in data['venues'] if v['genre']==genre and (genre!='pc' or v['id']==224))
        data['views'].append(dict(name=name,eye=v['camera'],target=v['target'],lens=19.5))
