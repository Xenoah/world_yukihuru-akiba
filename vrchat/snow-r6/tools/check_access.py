"""Optional screen sightline and access audit of city.json + city.bin.
From the project directory: python tools/check_access.py
Requires NumPy, Shapely 2.1+, and the project checkwalk.py dependencies.
Writes checks/walk-access.json. No Unity Editor required and no scene writes.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from shapely import LineString, Polygon, box, union_all
from checkwalk import BASE, validate, shell_check, point, clipped_xy, Walk, STEP, CLEAR_HEAD

def sightline(eye,target,triangles):
    """Two-sided finite-segment intersections. The endpoint is the display plane."""
    a=triangles[:,0];e1=triangles[:,1]-a;e2=triangles[:,2]-a
    d=target-eye;h=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,h)
    ok=np.abs(det)>1e-10
    inv=np.divide(1.,det,out=np.zeros_like(det),where=ok)
    offset=eye-a;q=np.cross(offset,e1)
    u=inv*np.einsum('ij,ij->i',offset,h);v=inv*(q@d)
    t=inv*np.einsum('ij,ij->i',e2,q)
    good=ok&(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1.+1.e-8)&(t>1e-5)&(t<1.-1e-5)
    return int(np.argmin(np.where(good,t,np.inf))) if good.any() else None

class Displays:
    def __init__(self,city,binfile):
        self.v=np.memmap(binfile,dtype='<f4',mode='r').reshape((-1,12))
        self.meshes={m['name']:m for m in city['meshes']}
        solids=[];labels=[];self.names=[]
        for m in city['meshes']:
            # No display can be blocked by the overhead moving train or a halo.
            if m['material'] in ('halo','train') or m['name'].startswith('Stroll'):continue
            t=self.mesh_data(m['name'])[:,:3].reshape(-1,3,3)
            t=t[(t[:,:,2].min(axis=1)<2.5)&(t[:,:,2].max(axis=1)>0.)]
            solids.append(t);labels.append(np.full(len(t),len(self.names),dtype=int))
            self.names.append(m['name'])
        self.triangles=np.concatenate(solids);self.labels=np.concatenate(labels)
        self.low=self.triangles.min(axis=1);self.high=self.triangles.max(axis=1)
    def mesh_data(self,name):
        m=self.meshes[name];start=m['offset']//48
        return self.v[start:start+m['count']].astype(float)
    def floor(self,data,nav):
        """Check the authored floor triangles, perimeter barriers and spawning feet."""
        faces=[]
        for m in data['meshes']:
            if m['material']!='asphalt':continue
            for tri in self.mesh_data(m['name'])[:,:3].reshape(-1,3,3):
                if np.max(np.abs(tri[:,2]))<=.02:
                    faces.append(Polygon(tri[:,:2]))
        uncovered=nav.floor.difference(union_all(faces))
        barriers=[]
        for i,b in enumerate(data['boxes']):
            z=b['center'][2];h=b['size'][2];name='box:'+str(i)
            if z-h/2>STEP or z+h/2<CLEAR_HEAD+STEP:continue
            shape=nav.solids[nav.names.index(name)]
            if shape.intersects(nav.floor.boundary):barriers.append(shape)
        gap=nav.floor.boundary.difference(union_all(barriers))
        # This reproduces the source floor bounds calculation in tools/unity/scene.py.
        # It does not load the Unity scene, which is independently checked by unity_verify.py.
        x,y,u,v=data['snowBounds']
        collision_floor=box(x-1.,y-1.,u+1.,v+1.)
        support=collision_floor.covers(nav.floor)
        feet=[]
        for x,y,z,*_ in data['spawns']:
            level=0.
            for b in data['boxes']:
                cx,cy,cz=b['center'];w,l,h=b['size'];a=math.radians(b.get('angle',0))
                top=cz+h*.5
                if not (level<top<=STEP):continue
                dx=(x-cx)*math.cos(a)+(y-cy)*math.sin(a)
                dy=(y-cy)*math.cos(a)-(x-cx)*math.sin(a)
                if abs(dx)<=w*.5 and abs(dy)<=l*.5:level=top
            feet.append(round(z-level,5))
        return dict(walk_area_m2=round(nav.floor.area,5),ground_triangles=len(faces),
                    uncovered_visual_floor_m2=round(uncovered.area,6),open_boundary_m=round(gap.length,5),
                    generated_floor_covers_bounds=bool(support),spawn_feet_above_support_m=feet,
                    passed=bool(uncovered.area<1e-8 and gap.length<1e-8 and support and min(feet)>=0))
    def case(self,name,trigger,data,nav):
        """Test the cabinet footprint against other colliders and display meshes."""
        probe=1.
        i=min(range(len(data['boxes'])),key=lambda j:math.dist(data['boxes'][j]['center'][:2],trigger[:2]))
        box='box:'+str(i)
        base=nav.solids[nav.names.index(box)]
        other_boxes=nav.tree.query(base,predicate='dwithin',distance=probe)
        collisions={};nearest_box=None;box_distance=probe
        for j in other_boxes:
            if nav.names[j]==box:continue
            distance=base.distance(nav.solids[j])
            if distance<box_distance:box_distance=distance;nearest_box=nav.names[j]
            if distance==0.:
                overlap=base.intersection(nav.solids[j]).area
                if overlap>1e-8:collisions[nav.names[j]]=round(overlap,6)
        x,y,u,v=base.bounds
        mask=((self.low<=[u+probe,v+probe,STEP+CLEAR_HEAD]).all(axis=1)
              &(self.high>=[x-probe,y-probe,STEP]).all(axis=1))
        mesh_hits={};nearest_mesh=None;mesh_distance=probe
        prefix=name.rsplit('_',1)[0]+'_'
        for label,tri in zip(self.labels[mask],self.triangles[mask]):
            other=self.names[label]
            if other.startswith(prefix):continue
            shape=clipped_xy(tri.astype(float))
            if shape is None:continue
            distance=shape.distance(base)
            if distance<mesh_distance:mesh_distance=distance;nearest_mesh=other
            if distance==0.:mesh_hits[other]=mesh_hits.get(other,0)+1
        return dict(collider=box,overlap_m2=collisions,foreign_triangles=mesh_hits,
                    clearance_probe_m=probe,nearest_collider=nearest_box,
                    collider_clearance_m_capped_at_probe=round(box_distance,5),
                    nearest_mesh=nearest_mesh,mesh_clearance_m_capped_at_probe=round(mesh_distance,5),
                    passed=not (collisions or mesh_hits))
    def panel(self,name,position,wide=False):
        v=self.mesh_data(name)
        if len(v)!=6:raise ValueError(f'{name} has {len(v)} vertices, expected one quad')
        a,b,c,d=v[[0,1,2,5],:3];n=v[0,3:6]
        if not (np.allclose(a+c,b+d,atol=.0001,rtol=0)
                and np.allclose(v[[3,4],:3],v[[0,2],:3],atol=.0001,rtol=0)):
            raise ValueError(f'{name} panel geometry mismatch')
        centre=(a+c)/2;eye=np.array([*position,1.6])
        facing=float(np.dot(eye-centre,n))
        # Include glass, posts, parked vehicles and the cabinet's physical buttons.
        corners=np.stack([a,b,c,d,eye])
        mask=((self.low<=corners.max(axis=0)).all(axis=1)&(self.high>=corners.min(axis=0)).all(axis=1))
        labels=self.labels[mask];tri=self.triangles[mask].astype(float)
        keep=labels!=self.names.index(name)
        tri=tri[keep];labels=labels[keep]
        hits=[];count=0
        for u in np.linspace(.02,.98,9 if wide else 5):
            for t in np.linspace(.03,.97,5):
                aim=a+(b-a)*u+(d-a)*t
                idx=sightline(eye,aim,tri);count+=1
                if idx is not None:hits.append(dict(uv=[float(u),float(t)],obstruction=self.names[labels[idx]]))
        return dict(display=name,eye_m=eye.tolist(),signed_front_distance_m=round(facing,5),
                    screen_size_m=[round(float(np.linalg.norm(b-a)),4),round(float(np.linalg.norm(d-a)),4)],
                    sightlines=count,blocked=hits,passed=not hits and facing>0.)

def approaches(nav,targets,route):
    """Connect each display to the nearest route waypoint before shell testing."""
    trim=[p.buffer(.22,join_style='mitre') if k.startswith('wall') else p
          for p,k in zip(nav.solids[:-1],nav.names[:-1])]
    generous=Walk(trim,nav.names[:-1],nav.floor,.5)
    result=[]
    for name,src,_ in targets:
        j=min(range(len(route)),key=lambda i:math.dist(src['xy'],route[i]['xy']))
        dest=route[j]
        title=f'{name} to route {j+1}'
        leg=generous.journey(title,generous.inspect(src['xy']),generous.inspect(dest['xy']))
        if leg['passed']:
            sep,near=nav.closest(LineString(leg['path']))
            leg.update(clearance_m=round(sep,5),nearest=near)
            if sep<nav.r:leg['passed']=False
        if not leg['passed']:
            leg=nav.journey(title,src,dest)
        result.append(leg)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--city',type=Path,default=BASE/'art/city.json')
    p.add_argument('--out',type=Path,default=BASE/'checks')
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    raw=a.city.read_bytes();data=json.loads(raw);binfile=a.city.with_suffix('.bin')
    report,nav=validate(data,.30)
    displays=Displays(data,binfile)
    floor=displays.floor(data,nav)
    front=report['observation_points']['machine_front_85cm']
    targets=[]
    if len(front)!=len(data['vending']) or not front:raise ValueError('Missing vending target')
    for i,rec in enumerate(front):
        name='Drinks%02d_print'%i
        targets.append((name,rec,False))
    # Derive the exact point one metre normal to the visible panel itself.
    g=displays.mesh_data('Guide_board')
    mid=(g[0,:3]+g[2,:3])*.5
    board=nav.inspect(point(mid+g[0,3:6]))
    board['same_region_as_route']=board['component'] is not None and board['component']==report['points']['route'][0]['component']
    report['observation_points']['guide_exact_1m']=[board]
    targets.append(('Guide_board',board,True))
    report['paths']['displays']=approaches(nav,targets,report['points']['route'])
    shell=shell_check(data,binfile,report)
    screens=[]
    for i,(name,rec,wide) in enumerate(targets):
        check=displays.panel(name,rec['xy'],wide)
        check['position']=rec
        approach=report['paths']['displays'][i]
        check['approach']=approach
        check['approach_clear']=approach['passed'] and approach['leg'] not in shell['failed_legs']
        if not wide:
            check['cabinet']=displays.case(name,data['vending'][i],data,nav)
        check['passed']=bool(check['passed'] and rec['same_region_as_route'] and rec['mesh_clear']
                             and check['approach_clear'] and (wide or check['cabinet']['passed']))
        screens.append(check)
    def path_checks(group,endpoint):
        return [dict(leg=leg['leg'],target=leg[endpoint]['xy'],
                     passed=bool(leg['passed'] and leg['leg'] not in shell['failed_legs']),
                     via_m=leg.get('length_m'),collider_clearance_m=leg.get('clearance_m'),
                     visual_clearance_m_capped_at_1m=leg.get('mesh_clearance_m_capped_at_probe'))
                for leg in report['paths'].get(group,[])]
    shops=path_checks('shops','from')
    retail=path_checks('retail','to')
    cafe=path_checks('cafe','to')
    summary={'passed':bool(report['passed'] and shell['passed'] and all(s['passed'] for s in screens) and shops and floor['passed']),
             'city_sha256':hashlib.sha256(raw).hexdigest(),'city_bin_sha256':shell['city_bin_sha256'],
             'floor_and_boundary':floor['passed'],
             'shop_connections':sum(s['passed'] for s in shops),'shop_count':len(shops),
             'interior_paths_clear':sum(s['passed'] for s in retail),'interior_paths':len(retail),
             'cafe_paths_clear':sum(s['passed'] for s in cafe),'cafe_paths':len(cafe),
             'machine_fronts':sum(s['passed'] for s in screens[:-1]),'machines':len(front),
             'cabinet_clear':sum(s['cabinet']['passed'] for s in screens[:-1]),
             'min_cabinet_to_other_static_mesh_m_capped_at_1m':min(
                 s['cabinet']['mesh_clearance_m_capped_at_probe'] for s in screens[:-1]),
             'display_paths_clear':sum(s['approach_clear'] for s in screens),
             'guide':screens[-1]['passed'],'sightlines':sum(s['sightlines'] for s in screens),
             'blocked_sightlines':sum(len(s['blocked']) for s in screens)}
    full={'summary':summary,'screens':screens,'shops':shops,'retail':retail,'cafe':cafe,'floor':floor,'paths_with_mesh_contact':shell['failed_legs'],
          'scope':'Static geometry audit only. Machine eye stands 85 cm in front of its interaction point. Guide eye stands 1 m normal to its panel. Eye elevation 1.60 m above reference ground. All display and shop connections must clear colliders and static triangles along a full example path with 30 cm avatar radius. The machine collider footprint is checked for intrusion by other colliders and static triangles in the 0.16 to 1.96 m slab.',
          'limits':'Finite rays to panel samples. Checks geometric obstructions only. Font legibility, Unity rendering, physics and trigger events require separate tests. Cabinet buttons, casings and glass count as potential obstructions. No moving people, dynamic train or halo effects included. Floor coverage uses authored ground geometry and the floor bounds formula in tools/unity/scene.py.'}
    (a.out/'walk-access.json').write_text(json.dumps(full,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))
    if not summary['passed']:raise SystemExit(1)
if __name__=='__main__':main()
