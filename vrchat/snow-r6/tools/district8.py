"""Export the r8 streets as a reversible Unity mesh substitution and a compact WebGL layer."""
from pathlib import Path
import hashlib,json,sys,argparse
import numpy as np
from PIL import Image
import edges8,mesh
from mesh import ROOT
sys.path.insert(0,str(ROOT/'tools/unity'))
import defaults,geometry,scene
from defaults import output,meta,guid
ADD=ROOT/'Unity/Assets/Winter8'
ART=ROOT/'art'


def digest(b):
    return hashlib.sha256(b).hexdigest()


def export_materials(city):
    """Share the r6 lighting fields, surface and wet-road shaders, with a separate sRGB atlas."""
    tex=ADD/'Textures/Front.png'
    with Image.open(tex) as im:
        assert im.size==(4096,4096)
        im.verify()
    defaults.texture(tex)
    scene.CITY=ADD
    x,y,X,Y=city['snowBounds']
    a,b,A,B=geometry.PLATFORM
    scene.material('Front','City',{'_Field':'Lighting/Spill.png','_UpperField':'Lighting/Upper.png',
                                   '_MainTex':'Textures/Front.png'},
                   {'_Mode':1,'_InspectionTime':-1},{'_District':(x,y,1/(X-x),1/(Y-y)),
                       '_Travel':(*geometry.xyz(city['train']['vector']),city['train']['period']),
                       '_Platform':(a,b,1/(A-a),1/(B-b))})
    scene.material('FrontWet','WetPrint',{'_MainTex':'Textures/Front.png','_Grain':'Textures/Asphalt.png'},
                   {'_Strength':.51},{})
    for mat in (ADD/'Materials').glob('*.mat'):
        text=mat.read_text()
        for name in ('Shaders/City.shader','Shaders/WetPrint.shader','Lighting/Spill.png',
                     'Lighting/Upper.png','Textures/Asphalt.png'):
            text=text.replace(guid(ADD/name),guid(defaults.CITY/name))
        output(mat,text)
    meta(ADD)
    for p in sorted(ADD.rglob('*')):
        if p.is_dir():meta(p)
        elif p.suffix=='.cs':meta(p,'MonoImporter','  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n')
        elif p.suffix=='.json':meta(p,'TextScriptImporter')


def export_unity(data,retained,additions,info):
    geometry.CITY=ADD
    book=json.loads((ROOT/'Unity/Verification/assembly.json').read_bytes())
    assert book['stats']['sourceSHA256']==info['base']
    plan=dict(requiresR7=True,replace=[],add=[])
    assets=[]
    def bind(row,material,old=None):
        assets.append(row)
        path='Assets/Winter8/Meshes/'+row['name']+'.asset'
        if old:
            plan['replace'].append(dict(original='Assets/City/Meshes/'+old+'.asset',mesh=path))
        else:
            mat=('Winter8/Materials/'+material if material in ('Front','FrontWet') else 'City/Materials/'+material)
            plan['add'].append(dict(mesh=path,material='Assets/'+mat+'.mat'))
    # Reuse r6 group boundaries. Each replacement contains every untouched triangle.
    oldtri=0
    pending=dict(additions)
    groups=[g for g in book['groups'] if set(g['sourceIndices']).intersection(info['cuts'])]
    # Merge by original material and district cell. Reserve exact hits for their
    # own cell first, then service a completely vacated renderer from its nearest peer.
    matches={g['name']:[] for g in groups}
    target={'Street8'+data['meshes'][i]['name']:g['name'] for g in groups for i in g['sourceIndices']}
    for key in list(pending):
        hit=target.get('_'.join(key))
        if hit:
            matches[hit].append(key)
            del pending[key]
    # Small glazed returns, ledges and halos sometimes occur in a cell that
    # had no original batch of that material. Attach only to a nearby cell.
    centers={}
    for g in groups:
        points=np.vstack([retained[i][:,:3] for i in g['sourceIndices']]+
                         [additions[key][:,:3] for key in matches[g['name']]])
        if not len(points):continue
        centers[g['name']]=(points.min(axis=0)+points.max(axis=0))*.5
    for key in list(pending):
        if key[1] not in ('glass','snowbank','halo'):continue
        center=pending[key][:,:3].mean(axis=0)
        choices=[(np.linalg.norm(center[:2]-centers[g['name']][:2]),g['name'])
                 for g in groups if g['material']==key[1] and g['name'] in centers]
        if choices and min(choices)[0]<53:
            matches[min(choices)[1]].append(key)
            del pending[key]
    for group in groups:
        idx=group['sourceIndices']
        mat=group['material']
        assert mat in ('solid','glass','print','halo','snowbank')
        oldtri+=group['triangles']
        parts=[retained[i] for i in idx]
        keys=matches[group['name']]
        if not keys and not any(map(len,parts)):
            candidates=[k for k in pending if k[1]==mat]
            if not candidates:raise RuntimeError('Empty group '+group['name'])
            source=np.fromfile(ART/'city.bin',dtype='<f4',count=data['meshes'][idx[0]]['count']*12,
                               offset=data['meshes'][idx[0]]['offset'])
            center=source.reshape(-1,12)[:,:3].mean(axis=0)
            key=min(candidates,key=lambda k:np.linalg.norm(pending[k][:,:3].mean(axis=0)-center))
            keys.append(key)
            del pending[key]
        if keys:
            info['relocated'][group['name']]=['_'.join(key) for key in keys]
            parts.extend(additions[k] for k in keys)
        raw=np.concatenate(parts,axis=0)
        row=geometry.render_mesh('Keep8_'+group['name'],raw)
        bind(row,mat,group['name'])
    for (group,mat),raw in pending.items():
        row=geometry.render_mesh(group+'_'+mat,raw)
        bind(row,'Front' if mat=='front' else mat)
    # The r6.1 print reflection is a separate pre-batched mesh. Refit its art too.
    for mat in ('print','front'):
        parts=[p for (k,m),p in additions.items() if m==mat]
        if mat=='print':
            # The projected wet pass does not depth-test against the original
            # fascia. Remove the six older large rectangles hidden under new artwork.
            info['coveredWet']={810:[[144,150]],883:[[0,6],[12,24]],886:[[48,54]],892:[[0,6]]}
            assert info['stats']['fittings']['marquee']==5
            assert not set(info['coveredWet']).intersection(info['cuts'])
            seen=np.concatenate([retained[i][a:b].reshape(-1,6,12) for i,spans in info['coveredWet'].items()
                                 for a,b in spans])
            # Six independent proofs: a parallel replacement in front of each
            # surface at 9 mm, aligned at face centre and covering every corner.
            ink=np.concatenate([p for (k,m),p in additions.items() if m=='front']).reshape(-1,6,12)
            mid=ink[:,:,:3].mean(axis=1)
            for face in seen:
                delta=face[0,3:6]*.009
                hit=np.where(np.linalg.norm(mid-face[:,:3].mean(axis=0)-delta,axis=1)<.0001)[0]
                assert len(hit)==1
                replacement=ink[hit[0]]
                assert np.allclose(replacement[:,3:6],face[:,3:6],atol=.0001)
                assert np.max(np.abs(replacement[:,:3]-face[:,:3]-delta))<.0021
            parts=[edges8.trimmed(p,info['coveredWet'].get(i,[])) for i,(p,m) in
                   enumerate(zip(retained,data['meshes'])) if m['material']=='print' and len(p)]+parts
        raw=np.concatenate(parts,axis=0)
        wet='ReflectedPrint' if mat=='print' else 'FrontWet8'
        row=geometry.reflections({'meshes':[dict(material='print',offset=0,count=len(raw))]},raw.tobytes(),label=wet)
        bind(row,'FrontWet','ReflectedPrint' if mat=='print' else None)
    assert len({a['name'] for a in assets})==len(assets)
    stray={f.stem for f in (ADD/'Meshes').glob('*.asset')}-{a['name'] for a in assets}
    if stray:raise RuntimeError('Regenerate into a clean Winter8/Meshes directory. Extra assets: '+str(stray))
    assert sum(m['triangles'] for m in assets[:-2])-oldtri==info['stats']['delta']
    output(ADD/'plan.json',json.dumps(plan,indent=2)+'\n')
    export_materials(data)
    info['unity']=dict(assets=assets,add=len(plan['add']),replace=len(plan['replace']),
                       oldReflectionTriangles=book['stats']['reflectionTriangles'],
                       wetDelta=sum(a['triangles'] for a in assets[-2:])-book['stats']['reflectionTriangles'])
    print('Unity additive meshes',len(plan['add']),'substitutions',len(plan['replace']),'wet delta',info['unity']['wetDelta'])


def build(preview=False):
    import frontage8,apron8
    data=json.loads((ART/'city.json').read_bytes())
    raw=(ART/'city.bin').read_bytes()
    expected=dict(line.split('  ',1)[::-1] for line in (ROOT/'MODEL.sha256').read_text().splitlines())
    assert digest(raw)==expected['art/city.bin']
    assert digest((ART/'city.json').read_bytes())==expected['art/city.json']
    edges=edges8.inventory()
    cuts=edges8.locate(edges,frontage8.PLAN,data,memoryview(raw))
    mesh.streams.clear()
    collision=(len(mesh.D['walls']),len(mesh.D['boxes']),len(mesh.D['lights']))
    entries=frontage8.rebuild(edges,data)
    import inserts8
    fittings=inserts8.build(entries)
    apron8.build()
    assert collision==(len(mesh.D['walls']),len(mesh.D['boxes']),len(mesh.D['lights']))
    keep=[edges8.trimmed(geometry.unpack(raw,m),cuts.get(i,[])) for i,m in enumerate(data['meshes'])]
    added={}
    payload=bytearray()
    rows=[]
    for (name,mat),stream in sorted(mesh.streams.items()):
        a=np.frombuffer(stream,dtype='<f4').reshape(-1,12)
        assert np.isfinite(a).all() and mat in ('solid','front','glass','print','halo','snowbank')
        assert name.startswith(('Street8','Apron8'))
        added[(name,mat)]=a
        rows.append(dict(name=name+'_'+mat,material=mat,offset=len(payload),count=len(a)))
        payload.extend(a.tobytes())
    plus=len(payload)//144
    minus=sum(b-a for s in cuts.values() for a,b in s)//3
    info=dict(base=digest(raw),version=8,cuts=cuts,meshes=rows,relocated={},streets=entries,sha=digest(payload),
              stats=dict(fittings=fittings,faces=len(entries),removed=minus,added=plus,delta=plus-minus,oldTris=len(raw)//144,
                         changedStreams=len(cuts),additionalStreams=len(rows)))
    print(info['stats'])
    if not preview:
        export_unity(data,keep,added,info)
    (ART/'front8.bin').write_bytes(payload)
    output(ART/'front8.json',json.dumps(info,ensure_ascii=False,indent=1)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--preview',action='store_true',help='Do not write the Unity add-on')
    build(cli.parse_args().preview)
