"""Read the generated scene and buffers. No Unity runtime or native SDK invocation."""
import argparse, json, hashlib, math, re, struct, wave
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
import yaml
ROOT=Path(__file__).resolve().parents[1]
CITY=ROOT/'Unity/Assets/City'
REPORT=ROOT/'Unity/Verification'
def parse(text):
    return yaml.load(text,Loader=getattr(yaml,'CSafeLoader',yaml.SafeLoader))
def docs(path):
    data=path.read_text('utf8')
    # Unity uses shorthand tags on subsequent YAML documents. Remove only the tag line.
    ids=re.split(r'^--- !u!\d+ &(-?\d+)\n',data,flags=re.M)[1:]
    result={}
    for i in range(0,len(ids),2):
        assert int(ids[i]) not in result
        result[int(ids[i])]=parse(ids[i+1])
    return result
def read_mesh(path):
    text=path.read_text()
    indices=bytes.fromhex(re.search(r'm_IndexBuffer: (\w+)',text)[1])
    buf=bytes.fromhex(re.search(r'_typelessdata: (\w+)',text)[1])
    count=int(re.search(r'm_VertexCount: (\d+)',text)[1])
    fmt=int(re.search(r'm_IndexFormat: (\d+)',text)[1])
    channels=re.findall(r'- stream: (\d+)\s+offset: (\d+)\s+format: (\d+)\s+dimension: (\d+)',text)
    assert len(channels)==14
    byte=0
    for stream,offset,form,dim in channels:
        assert stream=='0' and form=='0'
        if int(dim):assert int(offset)==byte
        byte+=4*int(dim)
    assert len(buf)==int(re.search(r'm_DataSize: (\d+)',text)[1])==count*byte
    ix=np.frombuffer(indices,dtype='<u4' if fmt else '<u2').reshape(-1,3)
    assert ix.max()<count and int(re.search(r'indexCount: (\d+)',text)[1])==ix.size
    verts=np.frombuffer(buf,dtype='<f4').reshape(count,byte//4)
    assert np.isfinite(verts).all()
    return verts,ix
def v(v):
    return np.array([v[k] for k in 'xyz'],dtype='f8')
def xyz(point):return np.asarray([point[0],point[2],point[1]])
def metadata(p):
    return re.search(r'^guid: ([a-f0-9]{32})',p.read_text('utf8',errors='replace'),re.M)[1]
def main(sdk):
    source=ROOT/'art/city.json';d=json.loads(source.read_text('utf8'))
    b=(ROOT/'art/city.bin').read_bytes()
    book=json.loads((REPORT/'assembly.json').read_text())
    assert hashlib.sha256(b).hexdigest()==book['stats']['sourceSHA256']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==book['stats']['cityJSONSHA256']
    target=CITY/'Scenes/City.unity';objects=docs(target)
    lookup={};counts=Counter()
    for k,block in objects.items():
        category=next(iter(block))
        counts[category]+=1
        if category=='GameObject':
            go=block[category];name=go['m_Name']
            assert name not in lookup
            components={}
            for ref in go['m_Component']:
                comp=objects[ref['component']['fileID']]
                for typ,item in comp.items():
                    assert item['m_GameObject']['fileID']==k
                    components.setdefault(typ,[]).append(item)
            lookup[name]=components
    guids={}
    for p in (ROOT/'Unity/Assets').rglob('*.meta'):
        key=metadata(p)
        assert key not in guids and p.with_suffix('').exists(),str(p)
        guids[key]=p.with_suffix('')
    for p in (ROOT/'Unity/Assets').rglob('*'):
        if p.suffix!='.meta':assert Path(str(p)+'.meta').is_file(),p
    required=set()
    for p in [target,*list((CITY/'Materials').glob('*.mat'))]:
        required.update(re.findall(r'guid: ([a-z0-9]+)',p.read_text()))
    for prog in (CITY/'Runtime').glob('*.asset'):
        required.update(re.findall(r'guid: ([a-z0-9]+)',prog.read_text()))
    sdk_refs=required-set(guids)
    assert sdk_refs=={'4ecd63eff847044b68db9453ce219299','661092b4961be7145bfbe56e1e62337b','45115577ef41a5b4ca741ed302693907','c333ccfdd0cbdbc4ca30cef2dd6e6b9b'},sdk_refs
    if sdk:
        resolved={}
        for p in sdk.rglob('*.dll.meta'):
            key=metadata(p)
            if key in sdk_refs:resolved[key]=p.name
        for name in ('UdonBehaviour.cs.meta','UdonSharpProgramAsset.cs.meta'):
            for p in sdk.rglob(name):resolved[metadata(p)]=name
        assert set(resolved)==sdk_refs
    local=set(int(k) for k in re.findall(r'\{fileID: (\d+)\}',target.read_text()))-{0}
    assert local<=objects.keys()
    desc=lookup['World']['MonoBehaviour']
    assert len(desc)==2 and desc[0]['m_Script']['fileID']==-17141911 and desc[1]['m_Script']['fileID']==-1427037861
    assert not desc[1]['blueprintId'] and desc[0]['spawnRadius']==0 and len(desc[0]['spawns'])==4
    assert objects[desc[0]['ReferenceCamera']['fileID']]['GameObject']['m_Name']=='ReferenceCamera'
    assert lookup['ReferenceCamera']['Camera'][0]['m_Enabled']==0
    motion=None
    for mode,key in enumerate(['solid','print','asphalt','train','snowbank','board']):
        mat=docs(CITY/'Materials'/(key+'.mat'))[2100000]['Material']
        props=mat['m_SavedProperties']
        values={k:value for pair in props['m_Floats'] for k,value in pair.items()}
        textures={k:guids[record['m_Texture']['guid']].name for pair in props['m_TexEnvs'] for k,record in pair.items()}
        assert textures['_Field']=='Spill.png' and textures['_UpperField']=='Upper.png'
        assert values['_Mode']==mode and values['_InspectionTime']==-1
        if key=='train':
            travel=next(item['_Travel'] for item in props['m_Colors'] if '_Travel' in item)
            motion=np.array([travel[k] for k in 'rgba'])
            assert np.allclose(motion[:3],xyz(d['train']['vector']),atol=.00001,rtol=0) and motion[3]==d['train']['period']
    assert motion is not None
    for i,sp in enumerate(d['spawns']):
        tr=objects[desc[0]['spawns'][i]['fileID']]['Transform']
        assert objects[tr['m_GameObject']['fileID']]['GameObject']['m_Name']=='Spawn%02d'%i
        assert np.allclose(v(tr['m_LocalPosition']),xyz(sp),atol=1e-6,rtol=0)
        a=math.radians(sp[3])/2;q=tr['m_LocalRotation']
        assert abs(q['y']-math.sin(a))<1e-6 and abs(q['w']-math.cos(a))<1e-6
    glowcount=0;glowphases=set()
    mesh_tri=0;normals=0;area0=0;guide=None;covered=[]
    for info in book['groups']:
        go=lookup['NightTrain' if info.get('material')=='train' else info['name']]
        t=go['Transform'][0]
        assert np.array_equal(v(t['m_LocalPosition']),np.zeros(3))
        assert np.array_equal(v(t['m_LocalScale']),np.ones(3))
        assert t['m_LocalRotation']==dict(x=0,y=0,z=0,w=1)
        file=guids[go['MeshFilter'][0]['m_Mesh']['guid']]
        rows,ix=read_mesh(file)
        mat=guids[go['MeshRenderer'][0]['m_Materials'][0]['guid']]
        sources=info.get('sourceIndices',[info['index']])
        covered+=sources
        refs=[d['meshes'][j] for j in sources]
        if mat.stem.startswith('Stroll'):
            assert mat.stem==info['material'] and len(refs)==5
            assert set(go)=={'Transform','MeshFilter','MeshRenderer'}
            assert all(r['material']=='solid' and r['name'].startswith(mat.stem+'_') for r in refs)
            keys={'body':(0,0),'legL':(.8,.39),'legR':(.8,-.39),'armL':(1.39,-.31),'armR':(1.39,.31)}
            joints=np.concatenate([np.tile(keys[r['name'].split('_')[1]],(r['count'],1)) for r in refs])
            assert np.allclose(rows[ix][:,:,12:14].reshape(-1,2),joints)
            spec=next(w for w in d['walkers'] if w['name']==mat.stem)
            m=docs(mat)[2100000]['Material']['m_SavedProperties']
            vectors={k:np.array([item[c] for c in 'rgba']) for pair in m['m_Colors'] for k,item in pair.items()}
            assert np.allclose(vectors['_Pivot'],[*xyz(spec['start']),spec['heading']])
            assert np.allclose(vectors['_Travel'],[*(xyz(spec['end'])-xyz(spec['start'])),spec['travel']])
            assert np.allclose(vectors['_Gait'],[spec['pause'],spec['phase'],spec['steps'],0])
            bounds=parse('m_LocalAABB:'+file.read_text().split('  m_LocalAABB:',1)[1].split('  m_MeshUsageFlags:',1)[0])['m_LocalAABB']
            for p in (spec['start'],spec['end']):
                assert np.all(np.abs(xyz(p)-v(bounds['m_Center']))<=v(bounds['m_Extent'])+.0001)
        else:
            assert all(mat.stem==ref['material']==info['material'] for ref in refs)
        expected=np.concatenate([np.frombuffer(b,dtype='<f4',offset=ref['offset'],count=ref['count']*12).reshape(-1,3,12) for ref in refs])
        if mat.stem=='solid':
            for record in refs:
                raw=np.frombuffer(b,dtype='<f4',offset=record['offset'],count=record['count']*12).reshape(-1,12)
                bulbs=(raw[:,6]<=-5)&(raw[:,6]>=-6)&(raw[:,7]==1)
                assert bool(bulbs.any())==(record['name']=='GlowRun_solid'),record['name']
                if bulbs.any():
                    glowcount+=int(bulbs.sum())
                    glowphases.update(raw[bulbs,6])
                    assert np.all(raw[bulbs,11]>0)
        actual=rows[ix]
        # Undo both handedness changes, preserving the order of every corner.
        restored=actual[:,[0,2,1],:][:,:,[0,2,1,3,5,4,6,7,8,9,10,11]]
        assert np.array_equal(restored,expected),file
        if mat.stem=='train':
            # Do not let the engine cull the train using only the initial position.
            bounds=parse('m_LocalAABB:'+file.read_text().split('  m_LocalAABB:',1)[1].split('  m_MeshUsageFlags:',1)[0])['m_LocalAABB']
            center=v(bounds['m_Center']);ext=v(bounds['m_Extent'])
            for offset in [np.zeros(3),motion[:3]]:
                assert np.all(np.abs(rows[:,:3]+offset-center)<=ext+.0001)
        mesh_tri+=len(ix)
        cross=np.cross(actual[:,1,:3]-actual[:,0,:3],actual[:,2,:3]-actual[:,0,:3])
        dot=(cross*actual[:,0,3:6]).sum(axis=1)
        normals+=int((dot<0).sum());area0+=int((dot==0).sum())
        if mat.stem=='board':
            guide=dict(visibleTriangles=len(ix),centerUnity=actual[:,:,:3].mean((0,1)).tolist(),unitNormal=actual[0,0,3:6].tolist())
    assert sorted(covered)==[idx for idx,item in enumerate(d['meshes']) if item['count']]
    assert guide and mesh_tri==sum(item['count']//3 for item in d['meshes'])
    projected=lookup[book['reflection']['name']]
    panelMesh,projectedIndex=read_mesh(guids[projected['MeshFilter'][0]['m_Mesh']['guid']])
    assert len(projectedIndex)==book['stats']['reflectionTriangles']
    assert np.all((panelMesh[:,6:8]>=panelMesh[:,12:14])&(panelMesh[:,6:8]<=panelMesh[:,14:16]))
    assert np.all((panelMesh[:,14:16]-panelMesh[:,12:14])>.012)
    snow=0;seeds=[]
    for info in book['flurries']:
        go=lookup['NightTrain' if info.get('material')=='train' else info['name']]
        f=guids[go['MeshFilter'][0]['m_Mesh']['guid']]
        rows,ix=read_mesh(f)
        assert len(rows)%4==0 and len(ix)==len(rows)//2
        flakes=rows.reshape(-1,4,9)
        for j in (0,2,5,6,7,8):assert np.all(flakes[:,:,j]==flakes[:,0:1,j])
        assert np.all((flakes[:,:,5:]>=0)&(flakes[:,:,5:]<=1))
        seeds.append(flakes[:,0,:][:,[0,2]])
        snow+=len(flakes)
    assert snow==book['stats']['flurryCount']
    x0,y0,x1,y1=d['walk_bounds']
    floor=lookup['StreetFloor']
    floor_top=v(floor['Transform'][0]['m_LocalPosition'])[1]+v(floor['BoxCollider'][0]['m_Size'])[1]/2
    assert floor_top==0
    expectedFloors={'StreetFloor':(x0,y0,x1,min(108,y1))}
    if y1>108:expectedFloors['StreetFloorNorth']=(x0,108,52,y1)
    for name,rectangle in expectedFloors.items():
        go=lookup[name]
        x,y,z=v(go['Transform'][0]['m_LocalPosition'])
        hw,hh,hd=v(go['BoxCollider'][0]['m_Size'])/2
        assert y+hh==0 and np.allclose([x-hw,z-hd,x+hw,z+hd],rectangle,rtol=0,atol=1e-6)
    assert len(expectedFloors)==book['stats']['floor']
    max_box_error=0
    for i,original in enumerate(d['boxes']):
        go=lookup['Solid_%05d'%i];c=go['BoxCollider'][0];t=go['Transform'][0]
        center=v(t['m_LocalPosition'])
        size=v(c['m_Size'])
        delta=max(np.abs(center-xyz(original['center'])).max(),np.abs(size-xyz(original['size'])).max())
        max_box_error=max(max_box_error,delta)
        assert delta<.00001 and c['m_Enabled'] and not c['m_IsTrigger']
        angle=math.radians(original.get('angle',0))
        q=t['m_LocalRotation']
        assert abs(q['y']+math.sin(angle/2))<1e-6 and abs(q['w']-math.cos(angle/2))<1e-6
    wall=lookup['WallCollision']['MeshCollider'][0]
    assert wall['m_Enabled'] and not wall['m_Convex'] and not wall['m_IsTrigger']
    rows,ix=read_mesh(guids[wall['m_Mesh']['guid']])
    assert len(ix)==len(rows)//2
    edges=rows.reshape(-1,4,3)
    assert np.all(edges[:,1:3,1]==5) and np.all(edges[:,[0,3],1]<0)
    src=[]
    for ring in d['walls']:
        for p,q in zip(ring,ring[1:]+ring[:1]):
            if math.dist(p,q)>=.0001:
                src.append(sorted([tuple(np.float32(p)),tuple(np.float32(q))]))
    actual=[sorted([tuple(e[0,[0,2]]),tuple(e[3,[0,2]])]) for e in edges]
    assert sorted(src)==sorted(actual),'Facade edge mismatch'
    import sys
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).parent/'unity'))
    from sweep import sweep
    from snowcheck import measure
    snowReport=measure(np.concatenate(seeds),d)
    waypoints=json.loads((CITY/'Editor/Waypoints.json').read_text())
    collision_report,walkDetails=sweep(lookup,edges,waypoints)
    assert len(waypoints['views'])==len(d['views'])
    for camera,sourceCamera in zip(waypoints['views'],d['views']):
        assert camera['name']==sourceCamera['name']
        assert camera['seconds']==sourceCamera.get('time',18)
        assert camera['floor']==sourceCamera.get('floor',0)
        assert np.allclose(v(camera['eye']),xyz(sourceCamera['eye']))
        assert np.allclose(v(camera['target']),xyz(sourceCamera['target']))
    if d.get('station_walk'):
        assert 'station' in collision_report['sections']
        assert collision_report['sections']['retail']['legs']==len(d['retail_walks'])
    if d.get('cafe_walk'):assert collision_report['sections']['cafe']['legs']==1
    if d.get('junk'):
        assert collision_report['sections']['junk']['legs']>0
        entered=[p['z'] for leg in waypoints['legs'] if leg['kind']=='junk' for p in leg['points']]
        assert max(entered)>108 and min(entered)<=108
        collision_report['northernExtentM']=[min(entered),max(entered)]
        if d.get('cut'):assert collision_report['sections']['cut']['legs']>0
        if d.get('walk_ring'):
            p=np.array(d['walk_ring'],dtype='f8')
            area=.5*abs((p[:,0]*np.roll(p[:,1],1)-p[:,1]*np.roll(p[:,0],1)).sum())
            assert abs(area-sum((x1-x0)*(y1-y0) for x0,y0,x1,y1 in expectedFloors.values()))<1e-6
            collision_report['areaM2']=area
    (REPORT/'clearance.json').write_text(json.dumps(walkDetails,indent=2)+'\n')

    durations={}
    for name,go in lookup.items():
        if 'AudioSource' not in go:continue
        a=go['AudioSource'][0]
        clip=guids[a['m_audioClip']['guid']]
        with wave.open(str(clip),'rb') as w:
            assert w.getnframes()>0
            durations[clip.stem]=round(w.getnframes()/w.getframerate(),4)
            if clip.stem in ('Rail','Platform'):assert durations[clip.stem]==d['train']['period']
        assert a['Loop'] and a['m_PlayOnAwake'] and a['DopplerLevel']==0
        assert go['MonoBehaviour'][0]['EnableSpatialization']==int(clip.stem in ['Hum','Rail','Platform','Hall','Maid','PC','Discount','Parts'])
    if d.get('station_walk'):assert {'Platform','Hall'}<=set(durations)
    for tex in (CITY/'Textures').glob('*.png'):
        with Image.open(tex) as im:im.verify()
    walk=ROOT/'checks/walk.json'
    walk_status=None
    if walk.exists():
        p=json.loads(walk.read_text())
        if p['city_sha256']==hashlib.sha256(source.read_bytes()).hexdigest():
            walk_status=dict(passed=p['passed'],radius=p['player_radius_m'],dataSHA256=p['city_sha256'],summary=p['summary'])
    from verify_motion import validate_motion
    dynamics=validate_motion(d,lookup,objects,guids,docs,CITY)
    if glowcount:
        assert counts['Light']==17 and len(glowphases)>1
        dynamics.update(marqueeCorners=glowcount,marqueePhases=len(glowphases))
    out=dict(motionChecks=dynamics,scope='Decoded serialized project, no Editor import or runtime',unity=False,
       sceneSHA256=hashlib.sha256(target.read_bytes()).hexdigest(),sceneObjects=len(lookup),components=dict(counts),
       sourceMeshes=len(covered),cityMeshBatches=len(book['groups']),sourceTriangles=mesh_tri,exactTriangleCornerAttributes=mesh_tri*3,opposedVertexNormals=normals,degenerateNormals=area0,
       referencedGUIDs=len(required),sdkReferencesVerifiedWithOfficialAssemblies=bool(sdk),spawns=4,
       floorTopM=float(floor_top),verifiedGroundCells=expectedFloors,wallEdgesVerified=len(edges),boxTransformsVerified=len(d['boxes']),
       snowCoverage=snowReport,
       maxBoxErrorM=float(max_box_error),resolvedAudio=counts['AudioSource'],clipDurations=durations,snowSprites=snow,guide=guide,
       movementProjection=walk_status,nativeCollisionCoverage=collision_report,reflectionTriangles=len(projectedIndex),
       trainMovement=dict(unityVectorM=motion[:3].tolist(),periodSeconds=motion[3],boundsCoverEndpoints=True),
       upperViews=[c['name'] for c in waypoints['views'] if c['floor']>1])
    (REPORT/'decoded-scene.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--sdk',type=Path,help='Unpacked SDK folder, e.g. Unity/Packages after restore')
    main(parser.parse_args().sdk)

