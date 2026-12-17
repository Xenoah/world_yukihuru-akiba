"""Read-only ENU cross sections of r6.1/r7 street fronts and survey references.

No generation modules imported. The output is a numerical audit, not a survey.
See docs/GEOMETRY8.md for the sample grid, license boundaries and limitations.
"""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate, affine_transform

ROOT=Path(__file__).resolve().parents[1]
SECTIONS={'chuo':(-45,133),'connector':(21,114),'junk':(160,217),
          'chuoNorth':(134,184),'stationNorth':(32,119)}
EAST_STREETS={'connector','stationNorth'}
WALK_IDS={
    'chuo':((321401135,1160631535,1160631536,1160631537,1160631538,1160631539,1160631540),
            (473489334,438080516,666649670,1391738358,1159982074)),
    'connector':((438080425,),(438080429,)),
    'junk':((),()),'chuoNorth':((),()),'stationNorth':((),())}
WALK_ENDS={321401135:3,1159982074:3,438080425:7}
SKIPPED={27,71,228,233}
CUT=sh.box(0,-40,113,70)
def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def mesh(pointcloud,row):
    stride=row.get('stride',12)
    return np.ndarray((row['count']//3,3,stride),dtype='<f4',buffer=pointcloud,offset=row['offset'])

class Segments:
    """Planar segments with labels; sample along fixed east/north ordinates."""
    def __init__(self):
        self.pairs=[]
        self.tags=[]
    def line(self,pts,label):
        q=np.asarray(pts,dtype=float)
        self.pairs.extend(np.stack([q[:-1],q[1:]],axis=1))
        self.tags.extend([label]*(len(pts)-1))
    def plane(self,tri,label,z):
        t=tri[:,:,:3]
        t=t[(np.min(t[:,:,2],axis=1)<=z)&(z<np.max(t[:,:,2],axis=1))].astype(float)
        if not len(t):return
        e=t[:,[1,2,0]]
        idx=(t[:,:,2]>z)!=(e[:,:,2]>z)
        a,b=t[idx],e[idx]
        p=a[:,:2]+(b[:,:2]-a[:,:2])*((z-a[:,2])/(b[:,2]-a[:,2]))[:,None]
        self.pairs.extend(p.reshape(-1,2,2))
        self.tags.extend([label]*len(t))
    def freeze(self):
        self.q=np.asarray(self.pairs,dtype=float).reshape(-1,2,2)
        self.lo=self.q.min(axis=1)
        self.hi=self.q.max(axis=1)
        self.tags=np.asarray(self.tags,dtype=object)
        return self
    def hit(self,axis,v):
        ids=np.flatnonzero((self.lo[:,axis]<=v)&(v<self.hi[:,axis]))
        q=self.q[ids]
        t=(v-q[:,0,axis])/(q[:,1,axis]-q[:,0,axis])
        s=1-axis
        x=q[:,0,s]+(q[:,1,s]-q[:,0,s])*t
        return x,self.tags[ids]
    def nearest(self,axis,v,origin):
        x,tags=self.hit(axis,v)
        result=[]
        for d in (-1,1):
            dist=d*(x-origin)
            ii=np.where((dist>=0)&(dist<31))[0]
            if len(ii):
                j=ii[np.argmin(dist[ii])]
                result.append((round(float(x[j]),4),tags[j]))
            else:result.append((None,None))
        return result

def geometry(art):
    tables={k:Segments() for k in ['front','upper','r7','shell','slab','stripe','junk_surface','collision']}
    d=read(art/'city.json')
    for i,p in enumerate(d['walls']):
        tables['collision'].line(p+p[:1],i)
    for layer in ['city','district7']:
        binary=np.memmap(art/(layer+'.bin'),mode='r',dtype='u1')
        for row in read(art/(layer+'.json'))['meshes']:
            n=row['name']
            t=mesh(binary,row)
            if row['material'] in ('halo','Crowd'):continue
            if layer=='district7':
                tables['r7'].plane(t,n,1.6)
                continue
            if n.startswith(('Zone','FacadeNorth','Shop','WestExit','Marquee')):
                tables['front'].plane(t,n,1.6)
                tables['upper'].plane(t,n,3.6)
                if n.startswith('Zone') and row['material']=='solid':
                    z=t[:,:,2]
                    sel=(z.min(axis=1)<0)&(z.max(axis=1)>2.9)
                    tables['shell'].plane(t[sel],n,1.6)
            if n.startswith('Pavement') or n=='Road046982301_asphalt':
                keys={
                    'slab':{(101,108,126),(115,120,135),(115,121,140),(105,117,130)},
                    'stripe':{(186,146,56),(233,178,71),(255,204,90),(195,151,49),(178,128,51)},
                    'junk_surface':{(71,78,96)}}
                q=t[(t[:,0,5]>.999)&(t[:,0,2]<.12)]
                rgb=np.rint(q[:,0,8:11]*255).astype(int)
                for key,cs in keys.items():
                    mask=np.any([np.all(rgb==c,axis=1) for c in cs],axis=0)
                    for tri,col in zip(q[mask],rgb[mask]):
                        label='connector' if tuple(col) in {(115,120,135),(233,178,71),(255,204,90)} else 'chuo'
                        tables[key].line(tri[[0,1,2,0],:2],label if key!='junk_surface' else 'junk')
    return {k:v.freeze() for k,v in tables.items()},d

def survey(folder):
    p=read(folder/'plateau/buildings.json')
    os=read(folder/'osm/footprints.json')
    rings={b['id']:sh.Polygon(b['ring']) for b in p}
    x={key:Segments() for key in ['plateau','used','osm']}
    for i,poly in rings.items():
        x['plateau'].line(poly.exterior.coords,i)
        if i not in SKIPPED:
            q=poly.intersection(CUT) if i==98 else poly
            x['used'].line(q.exterior.coords,i)
    for b in os:x['osm'].line(b['ring']+b['ring'][:1],b['id'])
    roads={e['id']:e for e in read(folder/'osm/roads.json')}
    for k,ways in WALK_IDS.items():
        for side,s in enumerate(ways):
            walk=Segments()
            for wid in s:
                # Stop just before the way bends into another street.
                n=WALK_ENDS.get(wid)
                walk.line(roads[wid]['line'][:n],wid)
            x[k+str(side)]=walk
    routes=read(folder/'osm/routes.json')
    for k in ('avenue_west_side','avenue_east_side'):
        x[k]=Segments();x[k].line(routes[k]['line'],k)
    # Only the east-west branch, bounded by x=22.99 and 120.23 m.
    north=routes['walk_north_exit']['line']
    i,j=north.index([120.23,33.87]),north.index([22.99,36.48])
    x['stationNorth']=Segments()
    x['stationNorth'].line(north[i:j+1],'walk_north_exit')
    for k,wid in [('connector',1310782522),('junk',46982301)]:
        x[k]=Segments();x[k].line(roads[wid]['line'],wid)
    return {k:v.freeze() for k,v in x.items()},rings

def row_of(k,v,survey,tables):
    ax=0 if k in EAST_STREETS else 1
    groups=['avenue_west_side','avenue_east_side'] if k in ('chuo','chuoNorth') else [k]
    controls=[survey[u].hit(ax,v)[0] for u in groups]
    assert all(len(x)==1 for x in controls),(k,v,controls)
    origin=float(np.mean(controls))
    row=dict(v=v,center=round(origin,4))
    for key in ('plateau','used','osm'):
        row[key]=survey[key].nearest(ax,v,origin)
    for key in ('front','upper','r7','shell','collision'):
        row[key]=tables[key].nearest(ax,v,origin)
    row['walk']=[]
    row['road']=[]
    for i,sign in enumerate((-1,1)):
        xs,tags=survey[k+str(i)].hit(ax,v)
        ids=np.where(((xs-origin)*sign>0)&(np.abs(xs-origin)<22))[0]
        hit=None
        if len(ids):
            ix=ids[np.argmin(np.abs(xs[ids]-origin))]
            hit=[round(float(xs[ix]),4),tags[ix]]
        row['walk'].append(hit)
        measured={}
        fields={'junk':('junk_surface',),'chuo':('slab','stripe'),'connector':('slab','stripe')}
        for key in fields.get(k,()):
            xs,tags=tables[key].hit(ax,v)
            dist=(xs-origin)*sign
            lo,hi={'chuo':(9,19),'connector':(3,9),'junk':(1,4)}[k]
            vals=xs[(dist>lo)&(dist<hi)&(tags==k)]
            if vals.size:
                measured[key]=[round(float(vals.min()),4),round(float(vals.max()),4)]
        row['road'].append(measured)
    for key in ('front8','upper8'):
        if key in tables:row[key]=tables[key].nearest(ax,v,origin)
    return row

def edge_key(a,b):
    return tuple(sorted((tuple(np.float32(a)),tuple(np.float32(b)))))

def wall_edges(d):
    return collections.Counter(edge_key(a,b) for p in d['walls'] for a,b in zip(p,p[1:]+p[:1])
                               if math.dist(a,b)>=.0001)

def check_rings(art,d,rings):
    """Compare 2D wall coverage with the source EXTERIORS; report intentional edits."""
    core=sh.box(-103,-65,149,119)
    north=sh.box(-95,108,52,300)
    collision=[sh.Polygon(p) for p in d['walls']]
    index=sh.STRtree(collision)
    matched={}
    cuts={}
    for i,w in rings.items():
        if i in SKIPPED or not (core.intersects(w) or north.intersects(w)):continue
        q=w.intersection(CUT) if i==98 else w
        possibilities=index.query(q,predicate='intersects')
        if len(possibilities)==0:raise ValueError('No wall ring near '+str(i))
        j=min(possibilities,key=lambda k:collision[k].symmetric_difference(q).area)
        if j in matched:raise ValueError('Ambiguous collision ring '+str(j))
        matched[j]=i
        delta=q.symmetric_difference(collision[j]).area
        if delta>1e-5:
            cuts[i]=dict(index=int(j),removedM2=round(q.difference(collision[j]).area,4),
                         addedM2=round(collision[j].difference(q).area,4))
    assert len(matched)==len(collision)
    venues={v['id'] for v in d['venues'] if v['id']!=0}
    assert set(cuts)==venues
    assert not any(e['addedM2']>.001 for e in cuts.values())
    hit=collections.Counter()
    raw=np.memmap(art/'city.bin',mode='r',dtype='u1')
    for row in d['meshes']:
        if not (row['name'].startswith('Zone') and row['material']=='solid'):continue
        t=mesh(raw,row)
        z=t[:,:,2]
        for tri in t[((z<0).sum(axis=1)==2)&(z.max(axis=1)>2.9)]:
            hit[edge_key(*tri[tri[:,2]<0,:2])]+=1
    expected=wall_edges(d)
    assert not (expected-hit),'Missing wall edges'
    return dict(referenceCount=len(rings),matched=len(matched),unchanged=len(matched)-len(cuts),
                reference98RemovedEastM2=round(rings[98].difference(CUT).area,4),
                unusedIDs=sorted(SKIPPED),retailCutouts=cuts,groundEdgesMatched=sum(expected.values()))

def load_unity_mesh(path):
    """Decode Unity serialized mesh files, no Editor process."""
    data=path.read_bytes()
    def field(k):
        i=data.index(k)+len(k)
        return data[i:data.index(b'\n',i)].strip()
    fmt=int(field(b'm_IndexFormat:'))
    ix=np.frombuffer(bytes.fromhex(field(b'm_IndexBuffer:').decode()),dtype='<u4' if fmt else '<u2')
    v=np.frombuffer(bytes.fromhex(field(b'_typelessdata:').decode()),dtype='<f4')
    return v.reshape(int(field(b'm_VertexCount:')),-1),ix.reshape(-1,3)

def check_unity(unity,art,d):
    book=read(unity/'Verification/assembly.json')
    assert book['stats']['sourceSHA256']==sha(art/'city.bin')
    assert book['stats']['cityJSONSHA256']==sha(art/'city.json')
    path=unity/'Assets/City/Meshes'
    verts,ix=load_unity_mesh(path/'WallCollision.asset')
    slab=verts.reshape(-1,4,3)
    assert np.all(slab[:,1:3,1]==5) and np.all(slab[:,[0,3],1]<0)
    walls=collections.Counter(edge_key(v[0,[0,2]],v[3,[0,2]]) for v in slab)
    assert walls==wall_edges(d)
    binary=np.memmap(art/'city.bin',mode='r',dtype='u1')
    total=0
    sources=[]
    for rec in book['groups']:
        ids=rec['sourceIndices']
        sources.extend(ids)
        expected=np.concatenate([mesh(binary,d['meshes'][i])[:,:,:3] for i in ids])
        v,indices=load_unity_mesh(path/(rec['name']+'.asset'))
        restored=v[indices[:,[0,2,1]],:3][:,:,[0,2,1]]
        assert np.array_equal(expected,restored),rec['name']
        total+=len(indices)
    assert sorted(sources)==list(range(len(d['meshes'])))
    return dict(renderMeshes=len(book['groups']),inputStreams=len(sources),triangles=total,
                collisionEdges=len(slab),collisionTriangles=len(ix),maxPositionErrorM=0.0)

def station_omission(folder,rings):
    # Horizontal rail overlap does not prove a building is open below a deck.
    roads=read(folder/'osm/roads.json')
    tracks=sh.union_all([sh.LineString(q['line']) for q in roads if q['kind']=='rail'])
    q=read(folder/'plateau/lod2.json')['27']
    cut=sh.LineString([(87,-1),(87,36)])
    levels={}
    for name in ('ground','roof'):
        slices=[]
        for face in q[name]:
            p=sh.Polygon([v[:2] for v in face])
            hit=p.intersection(cut)
            if hit.is_empty:continue
            z=[v[2] for v in face]
            slices.append(dict(northM=[round(hit.bounds[j],4) for j in (1,3)],localHeightM=[min(z),max(z)]))
        levels[name]=slices
    return dict(crossesAnyRailProjection={i:rings[i].intersects(tracks) for i in sorted(SKIPPED)},
                ring27CrossSectionX87=levels,ring27BaseM=q['base'])

def probe_paths(folder,d):
    # Centerline and 30 cm radius checks, limited to head-high box candidates.
    roads={r['id']:r['line'] for r in read(folder/'osm/roads.json')}
    obstacles={}
    for j,b in enumerate(d['boxes']):
        x,y,z=b['center']
        w,h,dz=b['size']
        if z-dz/2>1.68 or z+dz/2<.18:continue
        obstacles[j]=rotate(sh.box(x-w/2,y-h/2,x+w/2,y+h/2),b['angle'])
    walks={}
    for k,sides in WALK_IDS.items():
        for i,ids in enumerate(sides):
            if not ids:continue
            focus=sh.box(21,-30,114,0) if k=='connector' else sh.box(-25,-45,40,133)
            route=sh.union_all([sh.LineString(roads[wid][:WALK_ENDS.get(wid)]) for wid in ids]).intersection(focus)
            minimum=min(route.distance(sh.Polygon(p)) for p in d['walls'])
            contacts=[dict(box=j,center=d['boxes'][j]['center'],distanceM=round(route.distance(rect),4))
                      for j,rect in obstacles.items() if route.distance(rect)<.30]
            side=(('South','North') if k=='connector' else ('West','East'))[i]
            walks[k+side]=dict(wallClearanceM=round(minimum,4),boxContacts=contacts)
    return walks

def door_rect(v,halfwidth,near,far):
    x,y=v['entrance'][:2]
    a,b=v['inward']
    return affine_transform(sh.box(-halfwidth,-near,halfwidth,far),(b,a,-a,b,x,y))

def door_sections(d,t):
    doors=[v for v in d['venues'] if v['id']!=0]
    tree=sh.STRtree(sh.linestrings(t.q))
    contacts={}
    for v in doors:
        indices=tree.query(door_rect(v,.45,1.20,.38),predicate='intersects')
        if len(indices):contacts[v['id']]=np.unique(t.tags[indices]).tolist()
    return dict(streetDoors=len(doors),contactsAt1p6M=contacts)

def check_horizontal(art,aprons):
    # Test the complete static base against the paving, including retained trims.
    # Only nearly horizontal faces at matching heights enter this 2D test.
    q=np.concatenate(aprons)
    mask=np.ptp(q[:,:,2],axis=1)<=1e-6
    surfaces=sh.polygons(q[mask,:,:2])
    tree=sh.STRtree(surfaces)
    z=q[mask,0,2]
    a,b=tree.query(surfaces,predicate='intersects')
    ids=(a!=b)&(np.abs(z[a]-z[b])<=1e-5)
    areas=sh.area(sh.intersection(surfaces[a[ids]],surfaces[b[ids]]))
    overlaps={}
    if areas.sum()>.00001:overlaps['self']=float(areas.sum()/2)
    for layer in ('city','district7','front8'):
        binary=np.memmap(art/(layer+'.bin'),mode='r',dtype='u1')
        for row in read(art/(layer+'.json'))['meshes']:
            if row['name'].startswith('Apron8') or row['material']=='Crowd':continue
            t=mesh(binary,row)
            tm=(np.ptp(t[:,:,2],axis=1)<1e-6)&(t[:,0,2]>0)&(t[:,0,2]<.02)
            if not tm.any():continue
            p=t[tm]
            xy=sh.polygons(p[:,:,:2])
            a,b=tree.query(xy,predicate='intersects')
            ids=np.abs(z[b]-p[a,0,2])<=1e-5
            a,b=a[ids],b[ids]
            if len(a):
                area=sh.area(sh.intersection(surfaces[b],xy[a]))
                if area.sum()>1e-5:overlaps[row['name']]=float(area.sum())
    return overlaps

def check_facade_spans(info,binary):
    """Project all intersections with the z=1.60 plane onto each facade axis.

    Include display glass and opaque backing. Exclude glow cards, the existing
    full-width shop opening and the outer two cm of each return. A projected
    gap is a missing span at this height, not a walkability or opacity verdict.
    """
    lookup={r['name']:r for r in info['meshes']}
    counts=collections.Counter()
    largest=0.
    gaps=[]
    apertures=0
    total=0.
    for edge in info['streets']:
        table=Segments()
        for name,(start,end) in edge['spans'].items():
            row=lookup[name]
            assert start%3==end%3==0 and 0<=start<=end<=row['count']
            if row['material']=='halo':continue
            table.plane(mesh(binary,row)[start//3:end//3],name,1.60)
        table.freeze()
        tangent=np.array([math.cos(edge['angle']),math.sin(edge['angle'])])
        projected=(table.q-np.array(edge['center']))@tangent
        spans=np.sort(projected,axis=1).tolist()
        half=edge['width']*.5-.02
        total+=2*half
        if edge['portal']:
            a,b=edge['portal']
            spans.append([a,b])
            total-=b-a
            apertures+=1
        stop=-half
        for a,b in sorted(spans)+[[half,half]]:
            if b<=stop:continue
            delta=min(a,half)-stop
            largest=max(delta,largest)
            if delta>.002:
                gaps.append(dict(building=edge['building'],edge=edge['edge'],gapM=round(delta,6)))
            stop=max(stop,min(b,half))
            if stop>=half:break
        for r in edge['rows']:
            if r['status'] in ('preserved','display'):counts[r['level']]+=1
    return dict(faces=len(info['streets']),buildings=len({e['building'] for e in info['streets']}),
                unitCounts=dict(counts),preservedOpenings=apertures,testedLengthM=round(total,5),
                largestUncoveredM=round(largest,7),gapsOver2mm=gaps)

def edge_alignment(info,rings,tables):
    # Width, centroid and in-plane sampling on the actual angular facade.
    # A positive hit is toward the street. An open door can give no hit.
    beam=sh.STRtree(sh.linestrings(tables['front8'].q))
    samples={}
    width=0.
    for e in info['streets']:
        i=e['building']
        q=rings[i].intersection(CUT) if i==98 else rings[i]
        a,b=np.asarray(e['a']),np.asarray(e['b'])
        span=np.linalg.norm(b-a)
        assert abs(span-e['width'])<.0002 and math.dist(e['center'],(a+b)*.5)<.0002
        assert q.boundary.buffer(.0005).covers(sh.LineString([a,b])),(i,e['edge'])
        width+=span
        right=(b-a)/span
        outward=np.array([right[1],-right[0]])
        result=[]
        for t in (.25,.5,.75):
            p=a+(b-a)*t
            probe=sh.LineString([p+outward*1.2,p-outward*1.2])
            ids=beam.query(probe,predicate='intersects')
            if not len(ids):
                result.append(None)
                continue
            hits=sh.get_coordinates(sh.intersection(beam.geometries[ids],probe))
            result.append(round(float(max((hits-p)@outward)),5))
        samples[str(i)+'/'+str(e['edge'])]=result
    return dict(verified=len(samples),widthM=round(float(width),5),
                offsetMAtQuarterHalfThreeQuarters=samples)

def add_front8(art,tables,d,lines,rings):
    info=read(art/'front8.json')
    assert info['base']==sha(art/'city.bin')
    assert info['sha']==sha(art/'front8.bin')
    updated=Segments()
    high=Segments()
    aprons={}
    patches=[]
    for layer,rows in [('city',d['meshes']),('front8',info['meshes'])]:
        binary=np.memmap(art/(layer+'.bin'),mode='r',dtype='u1')
        for i,record in enumerate(rows):
            name=record['name']
            t=mesh(binary,record)
            if name.startswith('Apron8'):
                cross=np.cross(t[:,1,:3]-t[:,0,:3],t[:,2,:3]-t[:,0,:3])
                assert (cross[:,2]>0).all() and record['material']=='solid'
                patches.append(t)
                p=sh.polygons(t[:,:,:2])
                aprons[name]=dict(triangles=len(p),areaM2=round(sh.union_all(p).area,4))
                continue
            if record['material']=='halo' or not name.startswith(
                ('Zone','Shop','WestExit','Marquee','FacadeNorth','Street8')):continue
            if layer=='city' and str(i) in info['cuts']:
                keep=np.ones(len(t),dtype=bool)
                for a,b in info['cuts'][str(i)]:
                    assert a%3==b%3==0
                    keep[a//3:b//3]=False
                t=t[keep]
            updated.plane(t,name,1.6)
            high.plane(t,name,3.6)
    tables['front8']=updated.freeze()
    tables['upper8']=high.freeze()
    footprint=sh.union_all(sh.polygons(np.concatenate(patches)[:,:,:2]))
    covered=[]
    for v in range(65,89):
        x=lines['chuo0'].hit(1,v)[0]
        if len(x)==1 and footprint.covers(sh.Point(float(x[0]),v)):covered.append(v)
    max_overlap=max(footprint.intersection(door_rect(v,1.19,.59,.2)).area for v in d['venues'])
    return dict(sha=info['sha'],aprons=aprons,chuoWestCovered=covered,alignment=edge_alignment(info,rings,tables),
                spanTest=check_facade_spans(info,binary),
                maxThresholdOverlapM2=round(max_overlap,8),doors=door_sections(d,tables['front8']),
                potentialHorizontalConflicts=check_horizontal(art,patches))

def stats(values):
    if not values:return dict(n=0)
    v=np.abs(values)
    return dict(n=len(v),medianAbsM=round(float(np.median(v)),4),
                p90AbsM=round(float(np.percentile(v,90)),4),maxAbsM=round(float(np.max(v)),4))

def summarise(k,rows):
    summary={}
    sides=['south','north'] if k in EAST_STREETS else ['west','east']
    for i,side in enumerate(sides):
        out={}
        sign=i*2-1
        for first,last in [('plateau','osm'),('plateau','front'),('plateau','collision'),
                           ('plateau','front8'),('used','front8'),('front','front8')]:
            if last in rows[0]:
                seq=[(r[first][i][0]-r[last][i][0]) for r in rows if
                     r[first][i][0] is not None and r[last][i][0] is not None]
                out[first+'_'+last]=stats(seq)
        if k in ('chuo','connector'):
            slab=[]
            stripes=[]
            widths=[]
            for r in rows:
                p=r['walk'][i]
                bd=r['road'][i]
                if p and 'stripe' in bd:
                    stripes.append(p[0]-sum(bd['stripe'])/2)
                if 'slab' not in bd:continue
                low,high=bd['slab']
                widths.append(high-low)
                if not p:continue
                miss=sign*(p[0]-bd['slab'][i])
                if miss>.015:slab.append([r['v'],round(miss,4)])
            out['floorWidth']=stats(widths)
            out['walkToStripe']=stats(stripes)
            out['walkOutsideBackEdge']=slab
        summary[side]=out
    if k=='junk':
        widths=[r['road'][1]['junk_surface'][1]-r['road'][0]['junk_surface'][0] for r in rows
                if all('junk_surface' in p for p in r['road'])]
        summary['laneWidth']=stats(widths)
    return summary

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--geo',type=Path,default=ROOT/'geo')
    parser.add_argument('--art',type=Path,default=ROOT/'art')
    parser.add_argument('--unity',type=Path,help='Unmodified base Unity project with Verification/assembly.json')
    parser.add_argument('--front8',action='store_true',help='Read front8 cuts and added surfaces')
    parser.add_argument('--out',type=Path,help='Write optional JSON audit')
    args=parser.parse_args()
    tables,d=geometry(args.art)
    survey_lines,rings=survey(args.geo)
    hashes={f:sha(args.art/f) for f in ('city.json','city.bin','district7.json','district7.bin')}
    summary=dict(hashes=hashes,walls=check_rings(args.art,d,rings),paths=probe_paths(args.geo,d))
    summary['stationOmission']=station_omission(args.geo,rings)
    summary['doors']=door_sections(d,tables['front'])
    if args.unity:summary['unity']=check_unity(args.unity,args.art,d)
    if args.front8:summary['front8']=add_front8(args.art,tables,d,survey_lines,rings)
    result=dict(summary=summary,
       attribution={'osm':'© OpenStreetMap contributors, https://www.openstreetmap.org/copyright (ODbL 1.0)',
           'plateau':'東京都・国土交通省都市局 3D都市モデル（Project PLATEAU）千代田区（2025年度）を加工 https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025, https://creativecommons.org/licenses/by/4.0/'},
       units='local east, north, up metres. v is north on chuo/chuoNorth/junk, east on connector/stationNorth. Order west/east or south/north.',
       sections={})
    for k,(a,b) in SECTIONS.items():
        rows=[row_of(k,v,survey_lines,tables) for v in range(a,b+1)]
        summary[k]=summarise(k,rows)
        layers={'osm':('v','center','walk','osm'),'plateau':('v','plateau','used'),
                'model':('v','front','upper','r7','shell','collision','road','front8','upper8')}
        result['sections'][k]={name:[{key:r[key] for key in fields if key in r} for r in rows]
                               for name,fields in layers.items()}
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')

if __name__=='__main__':
    main()
