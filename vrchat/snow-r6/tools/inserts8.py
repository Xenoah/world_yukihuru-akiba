"""Folded print skins for the surviving r6.1/r7 street fittings.

No changes to legacy generators or interior shops. Use matched r8 ground
bays, never a radial nearest-shop search around corners. All dimensions
(including the small projection from a lightbox) are in metres.
"""
from collections import Counter
from math import atan2, cos, pi, radians, sin
import json

from mesh import G, ROOT
from frontage8 import PLAN
import junk_detail
import shop_scene
import signage8

# The station passage mounts in shop_scene._boulevard(), before local rotation.
_GATE = ((66.17,-3.32,0),(73.9,-3.48,1),(81.64,-3.64,10),
         (89.37,-3.8,5),(98.14,-3.98,0),(108.02,-4.18,6))
# Compatible generic old H/V copy in tools/paint_print.py. P0-P7 are all
# electronics demonstrations. Sound equipment can also serve a record store.
_OLD = {
    'electronics': {0,1,2,3,5,6,8,9,10,12,14},
    'phone': {9},
    'other': {1,13},
    'hobby': {7},
    'game': {15},
    'food': {4,11},
    'maid': {4},
}


def _shop(entries, frame, reach=.03):
    """Project a mount onto the real edge. Return only a new, active window."""
    for e in entries:
        if cos(frame.a-e['angle']) < .99:
            continue
        c,s = cos(e['angle']),sin(e['angle'])
        u,v = frame.x-e['center'][0],frame.y-e['center'][1]
        x,y = u*c+v*s, v*c-u*s
        if abs(y)>reach or abs(x)>e['width']*.5:
            continue
        code = PLAN[e['building'],e['edge']][2]
        for j,r in enumerate(q for q in e['rows'] if q['level']=='ground'):
            if r['status']!='display' or abs(x-r['x'])>r['width']*.5:
                continue
            frame.name = 'Street8'+e['group']
            if e['style']=='phone' or ('P' in code and code[j]=='P'):
                return 'phone'
            return r['use']
    return None


def _fits(use, old):
    t,k = old
    if t=='P':
        return use=='electronics' or (use=='other' and k in (0,2))
    return k in _OLD.get(use,())


def _art(use, kind, n):
    if use=='phone':
        return 'vacant', 'display' if kind=='sign' else kind, 0
    return use,kind,n%(3 if kind in ('hero','blade') else 2)


def _mounts():
    # shop_scene._boulevard and shop_scene.build use different offsets and
    # squareness rules. The old fascia positions are *not* the PLATEAU wall.
    for i,(x,y,k) in enumerate(_GATE):
        f=G('',x,y,0,radians(-1.18)).at(0,.441).at(2.52,0)
        yield f,k,i%2,3.14 if i%2 else 3.63,i
    for junk,signs in ((False,shop_scene._CHUO),(True,shop_scene._JUNK)):
        for i,(x,y,a,k,dx) in enumerate(signs):
            f=G('',x,y,0,radians(a)).at(dx,.378 if junk else .441)
            square=k<8 and i%3!=0
            yield f,k,square,3.056 if square else 3.51+.061*(i%4),i


def _blades(entries):
    for f,k,square,z,i in _mounts():
        use=_shop(entries,f)
        old=('P' if square else 'V', k)
        if not use or _fits(use,old):
            continue
        d,h=(.729,.735) if square else (.441,1.782)
        art=_art(use,'hero' if square else 'blade',i)
        for side in (-1,1):
            plane=f.at(.066*side,-1.279-d/2,z,side*pi/2)
            yield 'blade',plane,d-.041,h-.055,old,art,.955
    # The four miniature fixed product cards suspended under each shelf lip.
    for j,(x,y,a) in enumerate(shop_scene._SHELVES):
        f=G('',x,y,0,radians(a))
        use=_shop(entries,f,.103)
        for i in range(4):
            old=('P',(j+i)%8)
            if use and not _fits(use,old):
                g=f.at((i-1.5)*.27,-.038,1.947).at(0,-.016,-.019)
                yield 'stock',g,.191,.191,old,_art(use,'hero',i+j),.68


def _carts(entries):
    """Follow the baked curb line in junk_detail.build, including its slight yaw."""
    road=json.loads((ROOT/'geo/osm/extension.json').read_bytes())['junk']
    for k,(side,y,offset,kind,w,head,end,_) in enumerate(junk_detail._SITES):
        if kind=='tea':
            continue
        (u,v),(U,V)=next((a,b) for a,b in zip(road,road[1:]) if a[1]<=y<b[1])
        yaw=-atan2(U-u,V-v)
        x=u+(U-u)*(y-v)/(V-v)+side*offset/cos(yaw)
        f=G('',x,y,-.003,yaw-side*pi/2)
        use=_shop(entries,f,1.57)
        if not use or _fits(use,('H',head)):
            continue
        # The cable cart under the noodle awning gets a warm menu on both
        # its light box and delivery drawers. Keep the actual stock geometry.
        choice=0 if kind=='cables' else 1
        front=_art(use,'sign',choice)
        sideart=_art(use,'blade',choice*2)
        if kind=='drawers':
            yield 'rack',f.at(0,-.296,1.859),w-.042,.258,('H',head),front,.89
            for s in (-1,1):
                g=f.at(s*w*.5,0,.989,s*pi/2).at(0,-.002)
                yield 'rack',g,.351,1.327,('V',end),sideart,.79
            yield 'rack',f.at(0,-.126,.932),w-.106,1.484,('S',2 if head==0 else 4),_art(use,'hero',choice),.61
            continue
        yield 'cart',f.at(0,-.412,1.993),w-.08,.274,('H',head),front,.89
        g=f.at(side*(w*.5-.069),.121,1.487,side*pi/2).at(0,-.041)
        yield 'cart',g,.269,1.143,('V',end),sideart,.92
        if kind=='cables':
            for s in (-1,1):
                g=f.at(s*(w-.254)/4,-.318,.515)
                old=('S',2+(s+1)//2)
                yield 'cart',g,(w-.279)/2,.465,old,_art(use,'hero',0 if s<0 else 1),.56
            if use=='food':
                # Reuse the existing hanger. Enclose the four coils and their
                # leads above the bins; stay within the cart's original rails.
                yield 'menu',f.at(0,.102,1.426),1.495,.62,None,('food','display',0),.78
        if kind in ('bench','boards') and k not in (0,5,12,14):
            # Technical ad on the rear rail. Illustrated A-series art is retained.
            old=('P',6 if kind=='bench' else 4)
            yield 'cart',f.at(.215,.225,1.384),.737,.729,old,_art(use,'hero',k),.68


def _marquees(entries):
    """Only non-illustrated, conflicting marquee copy at remade premises.
    The original bulb/spot assemblies stay in place. Mixed traders at the
    circuitry and food frontage still have their radio sign over both bays.
    """
    edges={(e['building'],e['edge']):e for e in entries}
    # Existing cabinet IDs in art/city.json. Each placement has been checked
    # against the original title. Do not overwrite future illustrated artwork.
    choices={0:('H10','other','sign',0), 2:('P4','game','hero',2),
             3:('H5','phone','sign',0), 15:('H8','game','sign',1),
             24:('H14','hobby','sign',1)}
    for b in json.loads((ROOT/'art/city.json').read_bytes())['billboards']:
        e=edges.get((b['building'],b['edge']))
        if not e or b['id'] not in choices or b['illustration'] is not None:
            continue
        tag,use,kind,index=choices[b['id']]
        if b['tile']!=tag:
            continue
        if not any(r['level']=='ground' and r['status'] in ('display','return')
                   and r['use']==('electronics' if use=='phone' else use) for r in e['rows']):
            continue
        nx,ny,_=b['normal']
        f=G('Street8'+e['group'],*b['center'],atan2(nx,-ny))
        margin=.34 if b['kind']=='bulbs' else .179
        w,h=[v-2*margin for v in b['size']]
        yield 'marquee',f,w,h,(tag[0],int(tag[1:])),_art(use,kind,index),1.12


def _jobs(entries):
    yield from _blades(entries)
    yield from _carts(entries)
    yield from _marquees(entries)


def _fold(f,w,h,uv,power,depth):
    """Opaque edge returns prevent a sliver of old art at oblique angles."""
    f.panel(0,0,0,w,h,'ffffff',power,'front',uv)
    x,z=w/2,h/2
    corners=[(-x,-z),(x,-z),(x,z),(-x,z)]
    u,v,_,_=uv
    edge=(u,v,u+2/4096,v+2/4096)
    for (a,b),(c,d) in zip(corners,corners[1:]+corners[:1]):
        f.face([(a,0,b),(a,depth,b),(c,depth,d),(c,0,d)],'83909d',.27,'front',edge)


def _skin(f,w,h,art,power):
    # 9 mm projection, 1.5 mm overhang all around, 1 mm recess.
    _fold(f.at(0,-.009),w+.003,h+.003,signage8.uv(*art),power,.010)


def _menu(f,w,h,art,power):
    # First three dishes from the five-item strip. The gutter ends at x=610.
    u,v,_,V=signage8.uv(*art)
    uv=(u,v,u+604/4096,V)
    _fold(f,w,h,uv,power,.173)
    f.at(0,.173,0,pi).panel(0,0,0,w,h,'ffffff',power,'front',uv)


def build(entries):
    counts=Counter()
    for kind,f,w,h,old,art,power in _jobs(entries):
        if kind=='menu':
            _menu(f,w,h,art,power)
        else:
            _skin(f,w,h,art,power)
        counts[kind]+=1
    return dict(counts)
