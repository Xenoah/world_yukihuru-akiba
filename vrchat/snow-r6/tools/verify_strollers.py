"""Measure the saved moving meshes against the loaded city, without an Editor.

Run python -B tools/verify_strollers.py from the release root.
The conservative XY footprint encloses vertex motion over the whole stride,
including arm motion and turns. Shoe contact is a separate numerical check.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import shapely as sh
from checkwalk import BASE,clipped_xy
from station_verify import Space
from mobility import walk

ROUND=6
PROBE=1.0
FINISH=.03

def rnd(x):return round(float(x),ROUND)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    return h.hexdigest()

class World:
    def __init__(self,d,bin_path):
        self.space=Space(d,d['station_walk'])
        self.base=sh.Polygon(d['walk_ring'])
        self.w={};fixed=[];labels=[];car=[]
        v=np.memmap(bin_path,dtype='<f4',mode='r').reshape((-1,12))
        for m in d['meshes']:
            j=m['offset']//48
            points=v[j:j+m['count'],:3]
            if m['name'].startswith('Stroll'):
                assert m['material']=='solid' and m['name'] not in self.w
                self.w[m['name']]=points.astype(float)
            elif m['material']=='train':
                car.append(points)
            elif m['material']!='halo':
                t=points.reshape(-1,3,3)
                keep=(t[:,:,2].min(axis=1)<10.5)&(t[:,:,2].max(axis=1)>0.)
                if keep.any():
                    block=t[keep]
                    fixed.append(block);labels.extend([m['name']]*len(block))
        self.t=np.concatenate(fixed)
        self.labels=labels
        a=self.t.min(axis=1);b=self.t.max(axis=1)
        self.tree=sh.STRtree(sh.box(a[:,0],a[:,1],b[:,0],b[:,1]))
        self.lo=a[:,2];self.hi=b[:,2]
        dx,dy,dz=d['train']['vector']
        assert not dz
        self.norm=np.array([-dy,dx])/math.hypot(dx,dy)
        pts=np.concatenate(car)
        along=pts[:,:2]@self.norm
        self.train=(along.min(),along.max(),pts[:,2].min(),pts[:,2].max())

    def inspect(self,spec):
        start=np.array(spec['start'])
        end=np.array(spec['end'])
        assert start[2]==end[2]
        z=start[2];p=tuple(start[:2]);q=tuple(end[:2])
        track=sh.LineString([p,q]);space=self.space
        radius,height,soles,count=envelope(spec,self.w)
        assert radius<.56 and height<1.94 and count>500
        low=z+FINISH;high=z+height
        floor=self.base if z<1 else space.platform
        assert floor.covers(track)
        floor_gap=floor.boundary.distance(track)
        support=[]
        for a,b,ids,body_ids in space.spans(p,q):
            h,_=space.support(ids,z)
            support.append(abs(h-z))
        delta=max(support)
        assert delta<.025,(spec['name'],delta)
        boxes=[]
        for i in space.tree.query(track,predicate='dwithin',distance=PROBE):
            base,top=space.heights[i]
            if top>low and base<high:boxes.append(track.distance(space.shapes[i]))
        if z<1:
            for i in space.wall_tree.query(track,predicate='dwithin',distance=PROBE):
                boxes.append(track.distance(space.walls[i]))
        collider_gap=min(boxes,default=PROBE)
        gap=PROBE;hit=None
        ids=self.tree.query(track,predicate='dwithin',distance=PROBE)
        ids=ids[(self.lo[ids]<high)&(self.hi[ids]>low)]
        for i in ids:
            g=clipped_xy(self.t[i].astype(float),low,high)
            if g is not None:
                distance=g.distance(track)
                if distance<gap:gap=distance;hit=self.labels[i]
        a,b,car_low,car_high=self.train
        train_gap=None
        if high>car_low and car_high>low:
            u,v=sorted([np.dot(pt,self.norm) for pt in (p,q)])
            train_gap=max(0.,a-v,u-b)
        clear=min([floor_gap,collider_gap,gap]+([] if train_gap is None else [train_gap]))
        margin=clear-radius
        assert margin>0,(spec['name'],margin,hit,train_gap,collider_gap)
        cycle=2*(spec['travel']+spec['pause'])
        sample=[]
        for i,t in enumerate([0.,spec['travel'],cycle*.5,cycle*.5+spec['travel'],cycle]):
            pos,yaw,swing=walk(spec,t-spec['phase'])
            goal=end if i in (1,2) else start
            turn=math.pi if i in (2,3) else 0.
            assert np.linalg.norm(pos-goal)<1e-6
            assert math.cos(yaw-spec['heading']-turn)>.99999
            assert abs(swing)<1e-6
            sample.append(dict(time_s=rnd(t),reversed=i in (2,3)))
        phase=spec['travel']+.5*spec['pause']-spec['phase']
        p0,a0,sw0=walk(spec,phase)
        assert np.linalg.norm(p0-end)<1e-6 and abs(sw0)<1e-6
        assert abs(math.cos(a0-spec['heading']))<1e-6
        return dict(name=spec['name'],triangles=count,route_m=rnd(track.length),cycle_s=rnd(cycle),
                    seconds_per_leg=rnd(spec['travel']),step_pair_m=rnd(track.length/spec['steps']),
                    pause_s=spec['pause'],speed_m_s=rnd(track.length/spec['travel']),
                    start=spec['start'],end=spec['end'],height_bound_m=rnd(height),
                    radius_bound_m=rnd(radius),nearest_static=hit,mesh_center_gap_m=rnd(gap),
                    collider_center_gap_m=rnd(collider_gap),train_center_gap_m=None if train_gap is None else rnd(train_gap),
                    floor_edge_m=rnd(floor_gap),max_support_delta_m=rnd(delta),
                    swept_margin_m=rnd(margin),triangle_candidates=len(ids),sole_range_m=soles,
                    motion_samples=sample)

def envelope(spec,walkers):
    origin=np.array(spec['start']);heading=spec['heading']
    c=math.cos(heading);s=math.sin(heading)
    radius=0.;height=0.;feet=[];count=0
    angles=np.linspace(-.39,.39,391)
    drop=.8*(1-np.cos(np.maximum(0,np.abs(angles)-.14)))
    for part in ['body','legL','legR','armL','armR']:
        points=walkers[spec['name']+'_'+part+'_solid']
        count+=len(points)//3
        v=np.unique(points-origin,axis=0)
        x=v[:,0]*c+v[:,1]*s
        y=v[:,1]*c-v[:,0]*s
        z=v[:,2]
        pivot,limit=(.80,.39) if part.startswith('leg') else (1.39,.31) if part.startswith('arm') else (0.,0.)
        # |cos(angle)| <= 1.  |sin(angle)| <= sin(limit).  The foot
        # extension and arm reach are both covered even while turning.
        max_x=np.abs(x)+np.abs(z-pivot)*math.sin(limit)
        max_z=pivot+np.maximum(z-pivot,0.)+np.abs(x)*math.sin(limit)
        radius=max(radius,float(np.hypot(max_x,y).max()))
        height=max(height,float(max_z.max()))
        if part.startswith('leg'):
            a=angles[:,None]*(1 if part=='legL' else -1)
            feet.append((pivot+(z-pivot)*np.cos(a)-x*np.sin(a)).min(axis=1)-drop)
    support=np.minimum(*feet)
    assert support.min()>-.001 and support.max()<.012,(spec['name'],support.min(),support.max())
    return radius,height,[rnd(support.min()),rnd(support.max())],count

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--city',type=Path,default=BASE/'art/city.json')
    ap.add_argument('--out',type=Path,default=BASE/'checks/strollers.json')
    args=ap.parse_args()
    data=json.loads(args.city.read_bytes())
    bin_path=args.city.with_suffix('.bin')
    world=World(data,bin_path)
    report=[world.inspect(w) for w in data['walkers']]
    assert len(report)==11 and len(world.w)==5*len(report)
    separation=[]
    for i,w in enumerate(report):
        track=sh.LineString([w['start'][:2],w['end'][:2]])
        for v in report[:i]:
            if abs(v['start'][2]-w['start'][2])>2:continue
            other=sh.LineString([v['start'][:2],v['end'][:2]])
            separation.append(track.distance(other)-w['radius_bound_m']-v['radius_bound_m'])
    assert min(separation)>0
    summary=dict(passed=True,count=len(report),meshes=len(world.w),
        triangles=sum(w['triangles'] for w in report),one_way_m=rnd(sum(w['route_m'] for w in report)),
        min_clearance_outside_envelope_m=min(w['swept_margin_m'] for w in report),
        min_separation_between_envelopes_m=rnd(min(separation)),
        floor_error_limit_m=.025,shoe_contact_bounds_m=[min(r['sole_range_m'][0] for r in report),
            max(r['sole_range_m'][1] for r in report)])
    results=dict(summary=summary,source_sha256=digest(bin_path),city_sha256=digest(args.city),
        method=['Rest meshes projected on actor basis. Horizontal radius bounds swing and yaw at all times.',
                'Measure each full planar segment to every relevant clipped static triangle, collider and wall. Gap capped at 1 m. Ignore halos.',
                'Allow 3 cm for painted markings and tactile finishes. Floor is tested at all support changes along the centreline.',
                'Upper platform tested against the infinite swept train prism. Other patrols compared for all phases, without timed avoidance.',
                'Sole separation from the nominal foot plane sampled at 391 swing angles with the roll-corrected hip bob.',
                'Mobility phase boundaries and stationary turn midpoint tested. No Unity runtime, avatars or headset measurements.'],
        patrols=report)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(results,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(summary))
if __name__=='__main__':main()
