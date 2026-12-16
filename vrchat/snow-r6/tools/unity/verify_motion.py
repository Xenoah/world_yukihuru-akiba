"""Read-only checks of the imported-source chain, movement and acoustic sectors."""
import re,math
from collections import Counter
def validate_motion(d,lookup,objects,guids,docs,city):
    from mobility import travel
    for name in ('WinterJump','WinterSound'):
        udon,proxy=lookup[name]['MonoBehaviour']
        assert udon['m_Script']['guid']=='45115577ef41a5b4ca741ed302693907' and udon['m_Enabled']
        assert objects[proxy['_udonSharpBackingUdonBehaviour']['fileID']]['MonoBehaviour']==udon
        assert udon['_syncMethod']==1 and udon['programSource']['fileID']==11400000
        source=guids[udon['programSource']['guid']]
        assert source==city/'Runtime'/(name+'.asset')
        desc=docs(source)[11400000]['MonoBehaviour']
        assert desc['m_Script']['guid']=='c333ccfdd0cbdbc4ca30cef2dd6e6b9b'
        assert desc['sourceCsScript']==proxy['m_Script'] and proxy['m_Enabled']
        assert desc['scriptVersion']==2 and desc['behaviourSyncMode']==1
        assert guids[proxy['m_Script']['guid']]==city/'Runtime'/(name+'.cs')
    jump=(city/'Runtime/WinterJump.cs').read_text()
    assert 'local.SetJumpImpulse(3f)' in jump and 'Networking.LocalPlayer' in jump
    assert 'OnPlayerRespawn' in jump and jump.count('player.isLocal')==2
    code=(city/'Runtime/WinterSound.cs').read_text()
    shader=(city/'Shaders/City.shader').read_text()
    assert 'rail.timeSamples / (float)rail.clip.frequency' in code and 'SetFloat("_InspectionTime", time)' in code
    assert 'eastAt(fmod(stamp,_Travel.w))/504.0' in shader
    for node in re.findall(r'GameObject.Find\("([a-zA-Z0-9]+)"\)',code):assert node in lookup
    for name in ('RailResonance','PlatformResonance'):
        a=lookup[name]['AudioSource'][0]
        assert a['Priority']<64 and a['DopplerLevel']==0
        p=guids[a['m_audioClip']['guid']].with_suffix('.wav.meta')
        assert 'loadType: 0' in p.read_text() and 'loadInBackground: 0' in p.read_text()
    shops={v['id']:v for v in d['venues']}
    rooms=[]
    clips=Counter()
    for index,identity,values in re.findall(r'Link\((\d+), "CounterMusic(\d+)", (.*?)\);',code):
        x,z,dx,dz,w,length=(float(v.strip().rstrip('f')) for v in values.split(','))
        assert int(index)==len(rooms)
        venue=shops[int(identity)]
        assert math.dist((x,z,dx,dz,w,length),(*venue['entrance'][:2],*venue['inward'],venue['width'],venue['depth']))<1.e-5
        go=lookup['CounterMusic'+identity]
        a=go['AudioSource'][0]
        assert a['m_Volume']==0 and a['MaxDistance']<=8.5 and a['MinDistance']==1.5
        expected={'maid':'Maid','pc':'PC','discount':'Discount','parts':'Parts'}[venue['genre']]
        assert expected==guids[a['m_audioClip']['guid']].stem
        clips[expected]+=1
        pos=go['Transform'][0]['m_LocalPosition']
        assert math.dist([pos[k] for k in 'xzy'],venue['speaker'])<1.e-4
        assert math.dist(venue['camera'],venue['speaker'])<a['MaxDistance']
        rooms.append((venue,x,z,dx,dz,w,length))
    def in_shop(p):
        output=[]
        for venue,x,z,dx,dz,w,depth in rooms:
            a=p[0]-x;b=p[1]-z;u=a*dz-b*dx;v=a*dx+b*dz
            if 0.08<=v<=depth and abs(u)<=w*.5 and -.5<=p[2]<=4.35:
                if venue['id']==12 and v>4.1 and u< -3.7:continue
                output.append(venue['id'])
        return output
    for venue,x,z,dx,dz,w,length in rooms:
        for p in (venue['speaker'],venue['camera'],venue['walk']):assert in_shop(p)==[venue['id']],(p,venue)
        assert not in_shop([x-dx*.5,z-dz*.5,1.7])
    assert len(rooms)==12 and min(clips.values())>=3 and len(clips)==4
    assert len(d['walkers'])==sum(k.startswith('Commuter_') for k in lookup)
    assert len(lookup['NightTrain']['MeshFilter'])==1
    assert d['train']['period']==60 and d['train']['vector']==[504,-51.912,0]
    assert all(travel(t/60)==392. for t in range(36*60,44*60+1))
    assert all(0<=travel((i+1)/60)-travel(i/60)<=14./60+1.e-6 for i in range(3599))
    return dict(udonSourceAndProxyPairs=2,udonBytecode='Compiled on SDK import only',jumpImpulse=3.,
                trainFramesAt60Hz=3600,doorwaySamples=4*len(rooms),musicSpeakersByTrack=dict(clips),
                nonBlockingWalkers=len(d['walkers']),renderersPerWalker=1)
