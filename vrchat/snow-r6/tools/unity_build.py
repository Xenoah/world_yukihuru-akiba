"""Assemble Unity project from the editable map model and shared source textures."""
import argparse,sys,os,re,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent/'unity'))
from defaults import project,assets,CITY,ROOT,PROJECT,output
from geometry import commuter_mesh,unpack,render_mesh,xyz,spill,walls,flurries,reflections
from scene import Scene,materials
import numpy as np

def build():
    project()
    for folder in ['Lighting','Meshes','Materials','Scenes']:
        (CITY/folder).mkdir(exist_ok=True,parents=True)
    d=json.loads((ROOT/'art/city.json').read_text('utf8'))
    binary=(ROOT/'art/city.bin').read_bytes()
    if d.get('station_walk'):
        for name in ('Platform','Hall'):
            clip=CITY/'Audio'/(name+'.wav')
            if not clip.exists():raise FileNotFoundError(clip)
    for file in (['Textures/Print.png','Audio/Night.wav','Audio/Street.wav','Audio/Hum.wav','Audio/Rail.wav']+
                 ([] if '--geometry-pass' in sys.argv else ['Textures/Asphalt.png','Textures/Guide.png'])):
        if not (CITY/file).is_file(): raise FileNotFoundError(file)
    if not d.get('bridge') or len(d['bridge'])<2:raise ValueError('Provide an actual railway centreline')
    walkers={w['name']:w for w in d['walkers']}
    groups=[];count=0;batches={}
    for i,m in enumerate(d['meshes']):
        if not m['count']:continue
        raw=unpack(binary,m)
        mat=m['material']
        if mat not in ('solid','print','glass','asphalt','train','board','halo','snowbank'):
            raise ValueError(f'Unknown material {mat}')
        # Coalesce small static pieces within the same sector. Keep major landmarks
        # and large geometry separately cullable. Glass stays in its own sort group.
        key=(mat,i)
        if mat in ('halo','print','snowbank','solid') and len(raw)<=3*720:
            tile=56 if mat=='solid' else 76
            center=.5*(raw[:,:2].min(0)+raw[:,:2].max(0))
            sector=np.floor(center/tile+.5).astype(int)
            key=(mat,int(sector[0]),int(sector[1]))
        if m['name'].split('_')[0] in walkers:
            key=('commuter',m['name'].split('_')[0])
        batches.setdefault(key,[]).append(i)
    for key,indices in batches.items():
        mat=key[0];i=indices[0]
        raw=np.concatenate([unpack(binary,d['meshes'][k]) for k in indices])
        travel=xyz(d['train']['vector']) if mat=='train' else None
        # For stable identity the serial key does not depend on brand names or source tags.
        if mat=='commuter':
            mat=key[1]
            records=[d['meshes'][k] for k in indices]
            entry=commuter_mesh('Commuter_'+mat,[(item['name'].split('_')[1],unpack(binary,item)) for item in records],walkers[mat])
        else:
            entry=render_mesh('District_%04d_%s'%(i,mat),raw,travel)
        entry.update({'material':mat,'index':i,'sourceIndices':indices})
        groups.append(entry);count+=len(raw)
    assert count*48==len(binary)
    print('City triangles',count//3,'in',len(groups),'groups',flush=True)
    wall=walls(d['walls'])
    lights=spill(d,binary)
    lights['platform']=spill(d,binary,upper=True)
    flakes=flurries(d)
    reflection=reflections(d,binary)
    materials(d)
    stats=Scene().world(d,groups+[reflection],flakes,wall)
    keep={m['name'] for m in groups+flakes+([wall] if wall else [])}
    for p in (CITY/'Meshes').glob('*.asset'):
        if re.fullmatch(r'(District_\d+_[a-z]+|WallCollision|Commuter_Stroll\d+|Flurry_\d+)',p.stem) and p.stem not in keep:
            # Only obsolete artifacts written by this generator, matching both filename and our GUID.
            from defaults import guid
            meta=Path(str(p)+'.meta')
            if meta.exists() and ('guid: '+guid(p)) in meta.read_text():
                p.unlink();meta.unlink()
    assets()
    stats.update(cityTriangles=count//3,cityVertices=sum(m['vertices'] for m in groups),
                 cityJSONSHA256=hashlib.sha256((ROOT/'art/city.json').read_bytes()).hexdigest(),
                 collisionTriangles=wall['triangles'] if wall else 0,flurryCount=sum(m['vertices'] for m in flakes)//4,
                 reflectionTriangles=reflection['triangles'],
                 renderedMeshBufferBytes=sum(m['bytes'] for m in groups+flakes+[reflection]),illumination=lights,
                 sourceSHA256=hashlib.sha256(binary).hexdigest(),sourceMeshCount=sum(len(g['sourceIndices']) for g in groups),
                 cityMeshCount=len(groups),flurryMeshes=len(flakes))
    print(json.dumps(stats,ensure_ascii=False,indent=2))
    output(PROJECT/'Verification/assembly.json',json.dumps(dict(stats=stats,groups=groups,flurries=flakes,wall=wall,reflection=reflection),indent=2)+'\n')
    def point(p):return dict(x=p[0],y=p[2] if len(p)>2 else 0,z=p[1])
    waypoints={'route':[point(p) for p in d['route']], 'shops':[point(p) for p in d.get('shops',[]) if isinstance(p,list)], 'legs':[],
               'views':[dict(name=cam['name'],eye=point(cam['eye']),target=point(cam['target']),fov=cam.get('fov',64),
                             seconds=cam.get('time',18),floor=cam.get('floor',0)) for cam in d['views']]}
    walk=ROOT/'checks/walk.json'
    if walk.exists():
        pathReport=json.loads(walk.read_text())
        if pathReport['city_sha256']==hashlib.sha256((ROOT/'art/city.json').read_bytes()).hexdigest() and pathReport['passed']:
            for kind,section in pathReport['paths'].items():
                if kind not in ('route','spawns','shops','retail','cafe','junk','cut'):continue
                for segment in section:
                    waypoints['legs'].append(dict(kind=kind,points=[point(p) for p in segment['path']]))
    if not waypoints['legs']:
        waypoints['legs']=[dict(kind='route',points=waypoints['route'])]
    if d.get('station_walk'):
        station=[point(p) for p in d['station_walk']]
        waypoints['legs']+=[dict(kind='station',points=station),dict(kind='return',points=station[::-1])]
    if d.get('cafe_walk') and not any(leg['kind']=='cafe' for leg in waypoints['legs']):
        waypoints['legs'].append(dict(kind='cafe',points=[point(p) for p in d['cafe_walk']]))
    if d.get('junk') and not any(leg['kind']=='junk' for leg in waypoints['legs']):
        route=d['junk']
        if isinstance(route,dict):route=route.get('loop',route.get('path',route.get('line')))
        if not route or len(route)<2:raise ValueError('Northern walk requires two or more points')
        waypoints['legs'].append(dict(kind='junk',points=[point(p) for p in route]))
    if d.get('cut') and not any(leg['kind']=='cut' for leg in waypoints['legs']):
        waypoints['legs'].append(dict(kind='cut',points=[point(p) for p in d['cut']]))
    if not any(leg['kind']=='retail' for leg in waypoints['legs']):
        for path in d.get('retail_walks',[]):
            if isinstance(path,dict):
                path=path.get('path',path.get('line',path.get('points')))
            if len(path)<2:raise ValueError('Retail walk requires at least two positions')
            waypoints['legs'].append(dict(kind='retail',points=[point(p) for p in path]))
    output(CITY/'Editor/Waypoints.json',json.dumps(waypoints,indent=2)+'\n')
    assets()
if __name__=='__main__':build()

