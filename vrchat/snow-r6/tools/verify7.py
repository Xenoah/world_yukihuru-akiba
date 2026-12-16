"""Decode the independent Unity and WebGL buffers and compare them to the sources."""
import argparse
from collections import Counter
from pathlib import Path
import json,re,hashlib
import numpy as np
import district7 as gen
from unity_verify import read_mesh,metadata
from defaults import guid

ADD=gen.ADD
ROOT=gen.ROOT


def verify(base):
    info=json.loads((gen.ART/'district7.json').read_text())
    src=(gen.ART/'district7.bin').read_bytes()
    assert gen.shared()==(ROOT/'preview/pose7.js').read_text()
    assert {p.stem for p in (ADD/'Meshes').glob('*.asset')}=={m['name'] for m in info['meshes']}
    assert (ADD/'Materials/Crowd.mat').read_text().count(guid(ADD/'Shaders/Crowd.shader'))==1
    prog=(ADD/'Runtime/CrowdObserver.asset').read_text()
    assert guid(ADD/'Runtime/CrowdObserver.cs') in prog and 'c333ccfdd0cbdbc4ca30cef2dd6e6b9b' in prog
    assert not list(ADD.rglob('*.unity'))
    observer=(ADD/'Runtime/CrowdObserver.cs').read_text()
    installer=(ADD/'Editor/InstallDistrict.cs').read_text()
    for word in ('SaveScene(', 'PipelineManager','blueprintId','Instantiate(', 'AddComponent<Animator>', 'UdonSynced'):
        assert word not in observer+installer
    for word in ('Networking.LocalPlayer','player.GetPosition()', 'PostLateUpdate()', 'BehaviourSyncMode.None', 'SetVector("_LocalFeet"', 'SetFloat("_Density"'):
        assert word in observer
    known=set()
    for p in [ADD,*ADD.rglob('*')]:
        if p.suffix=='.meta':continue
        m=Path(str(p)+'.meta')
        g=metadata(m)
        assert g==guid(p) and g not in known
        known.add(g)
    city=base/'Unity/Assets/City'
    for p in city.rglob('*.meta'):
        assert metadata(p) not in known
    for path in ('solid','print'):
        assert (city/('Materials/'+path+'.mat')).is_file()
    cityfile=city/'Scenes/City.unity'
    original=cityfile.read_text()
    for name in ('WinterSound','WinterJump','NightTrain'):
        assert original.count('  m_Name: '+name+'\n')==1
    assert re.search(r'  spawns:\n(  - \{fileID: [1-9][0-9]*\}\n){4}',original)
    assert '[Winter R7]' not in original
    expected=gen.flows.build()
    actors=info['actors']
    assert len(actors)==len(expected)==95 and sum(a['rank']<.5 for a in actors)==48
    for a,e in zip(actors,expected):
        assert {k:a[k] for k in e}==e and 0<a['rank']<1 and a['travel']>0 and a['pause']>0
        if a['steps']:
            delta=np.subtract(a['end'],a['start'])[:2]
            assert np.allclose(delta/np.linalg.norm(delta),[np.cos(a['heading']),np.sin(a['heading'])])
    used=[]; offset=0
    total=Counter()
    for row in info['meshes']:
        people='actors' in row
        label=row['name']
        path=ADD/'Meshes'/(label+'.asset')
        vertices,ix=read_mesh(path)
        assert len(vertices)==row['vertices'] and ix.size==row['count']==row['triangles']*3
        assert vertices.nbytes+ix.nbytes==row['bytes'] and len(vertices)<65536
        n=row['stride']
        assert n==(24 if people else 12) and row['offset']==offset
        web=np.frombuffer(src,dtype='<f4',offset=offset,count=n*ix.size).reshape(-1,n)
        offset+=web.nbytes
        restored=vertices[ix[:,[0,2,1]].reshape(-1)][:,[0,2,1,3,5,4,*range(6,n)]]
        assert restored.tobytes()==web.tobytes()
        text=path.read_text()
        dims=list(map(int,re.findall(r'dimension: (\d+)',text)))
        assert dims==([3,3,0,0,4,4,4,4,2]+[0]*5 if people else [3,3,0,0,2,4]+[0]*8)
        # Read both submesh and full mesh culling volumes, with Unity Y up.
        for desc,sign in (('m_Center',1),('m_Extent',-1)):
            matches=re.findall(desc+r': \{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',text)
            assert len(matches)==2 and matches[0]==matches[1]
            got=np.array(matches[0],float)[[0,2,1]]
            target=(np.array(row['high'])+sign*np.array(row['low']))/2
            if sign<0: target=np.maximum(.005,target)
            np.testing.assert_allclose(got,target,rtol=1e-5,atol=2e-5)
        if people:
            ids=row['actors']; used.extend(ids)
            raw=np.concatenate([gen.body(i,actors[i]) for i in ids])
            assert np.array_equal(web,raw)
            assert np.allclose(np.linalg.norm(vertices[:,3:6],axis=1),1)
            assert np.all((vertices[:,6:10]>=0)&(vertices[:,6:10]<=1))
            for i in ids:
                actor=actors[i]
                for key in ('start','end'):
                    assert np.all(np.subtract(actor[key],[.53,.53,.1])>=row['low'])
                    assert np.all(np.add(actor[key],[.53,.53,2.])<=row['high'])
        total[row['material']]+=len(ix)
    assert offset==len(src) and sorted(used)==list(range(len(actors)))
    assert len(info['meshes'])==20 and total['Crowd']==28397 and total['solid']+total['print']==7104
    return dict(passed=True,method='Decoded serialized meshes and web streams. No Unity execution.',
                unity_asset_guids=len(known),triangles=total,web_bytes=len(src),**info['stats'],
                overlay_sha256=hashlib.sha256(src).hexdigest(),scene_base=hashlib.sha256(cityfile.read_bytes()).hexdigest())


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--base',type=Path,default=ROOT,help='Pristine generated r6.1 or rebuilt source folder containing Unity/')
    args=cli.parse_args()
    print(json.dumps(verify(args.base),indent=2))
