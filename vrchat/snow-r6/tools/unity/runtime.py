"""Emit SDK-source and proxy pairs. SDK compiles bytecode on first import."""
import math,re
from defaults import CITY,HEADER,ptr,output,guid,native_meta
from scene import mono,sound
# GUIDs from the official 3.10.7 package's two MonoScript .meta files.
UDON='45115577ef41a5b4ca741ed302693907'
USHARP='c333ccfdd0cbdbc4ca30cef2dd6e6b9b'
AUDIO={'maid':'Maid','pc':'PC','discount':'Discount','parts':'Parts'}
def program(scene,name):
    source=CITY/'Runtime'/(name+'.cs')
    target=source.with_suffix('.asset')
    assert source.exists()
    base=HEADER+'''--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  m_GameObject: {fileID: 0}
'''
    descriptor=mono(11500000,USHARP,f'''  serializedUdonProgramAsset: {{fileID: 0}}
  udonAssembly:
  assemblyError:
  sourceCsScript: {ptr(source,11500000)}
  scriptVersion: 2
  compiledVersion: 0
  behaviourSyncMode: 1
  hasInteractEvent: 0
  scriptID: 0
''')[2].replace('  m_Name:\n','  m_Name: '+name+'\n')
    empty='''  serializationData:
    SerializedFormat: 2
    SerializedBytes:
    ReferencedUnityObjects: []
    SerializedBytesString:
    Prefab: {fileID: 0}
    PrefabModificationsReferencedUnityObjects: []
    PrefabModifications: []
    SerializationNodes: []
'''
    output(target,base+descriptor+empty)
    native_meta(target,11400000)
    backing=mono(11500000,UDON,f'''  SynchronizePosition: 0
  AllowCollisionOwnershipTransfer: 0
  Reliable: 0
  _syncMethod: 1
  serializedProgramAsset: {{fileID: 0}}
  programSource: {ptr(target,11400000)}
  serializedPublicVariablesBytesString:
  publicVariablesUnityEngineObjects: []
  publicVariablesSerializationDataFormat: 0
''')
    proxy=mono(11500000,guid(source),empty+f'  _udonSharpBackingUdonBehaviour: {{fileID: {scene.next+2}}}\n')
    scene.add(name,[backing,proxy])
def local(scene,data):
    venues=[v for v in data['venues'] if v['genre'] in AUDIO]
    assert venues[0]['id']==12 and len(venues)==12
    lines=[f'music = new AudioSource[{len(venues)}];',f'rooms = new Vector4[{len(venues)}];',f'sizes = new Vector2[{len(venues)}];']
    for index,v in enumerate(venues):
        cue=AUDIO[v['genre']]
        assert (CITY/'Audio'/(cue+'.wav')).is_file()
        node='CounterMusic%03d'%v['id']
        scene.add(node,sound(cue,0,1.50,round(min(8.50,v['depth']*.5+2.5),3)),v['speaker'])
        fields=(*v['entrance'][:2],*v['inward'],v['width'],v['depth'])
        lines.append(f'Link({index}, "{node}", '+', '.join(f'{k:.10g}f' for k in fields)+');')
    path=CITY/'Runtime/WinterSound.cs'
    body=path.read_text('utf8')
    text,count=re.subn(r'// GENERATED:ROOMS.*?// END:ROOMS','// GENERATED:ROOMS\n            '+'\n            '.join(lines)+'\n            // END:ROOMS',body,flags=re.S)
    assert count==1
    output(path,text)
    for name in ('WinterJump','WinterSound'):program(scene,name)
    return len(venues)
