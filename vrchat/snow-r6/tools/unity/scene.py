"""Finite Built-in world, serialized without opening an account or writing an existing scene."""
import math
from defaults import CITY,HEADER,ptr,output,native_meta,EDITOR
from geometry import vec,v3,xyz,PLATFORM,district_cells

def material(name,shader,tex,props,colors):
    textures=[]
    for symbol,path in tex.items():
        textures.append(f'''    - {symbol}:
        m_Texture: {ptr(CITY/path,2800000)}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}''')
    def block(items):return '\n'+'\n'.join(items) if items else ' []'
    floats=[f'    - {k}: {v:.9g}' for k,v in props.items()]
    vectors=['    - '+k+': {r: %.9g, g: %.9g, b: %.9g, a: %.9g}'%tuple(v) for k,v in colors.items()]
    asset=CITY/'Materials'/(name+'.mat')
    output(asset,HEADER+f'''--- !u!21 &2100000
Material:
  serializedVersion: 8
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {name}
  m_Shader: {ptr(CITY/'Shaders'/(shader+'.shader'),4800000)}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords: []
  m_InvalidKeywords: []
  m_LightmapFlags: 2
  m_EnableInstancingVariants: 1
  m_DoubleSidedGI: 1
  m_CustomRenderQueue: {-1 if name!='halo' else 3006}
  stringTagMap: {{}}
  disabledShaderPasses: []
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:{block(textures)}
    m_Ints: []
    m_Floats:{block(floats)}
    m_Colors:{block(vectors)}
  m_BuildTextureStacks: []
''')
    native_meta(asset,2100000)
def materials(data):
    (x,y,X,Y)=data['snowBounds'];rect=(x,y,1/(X-x),1/(Y-y))
    x,y,X,Y=PLATFORM;upper=(x,y,1/(X-x),1/(Y-y))
    travel=(*xyz(data['train']['vector']),data['train']['period'])
    images={'print':'Print','asphalt':'Asphalt','board':'Guide','solid':'Asphalt'}
    for mode,n in enumerate(['solid','print','asphalt','train','snowbank','board']):
        tex={'_Field':'Lighting/Spill.png','_UpperField':'Lighting/Upper.png'}
        if n in images:tex['_MainTex']='Textures/'+images[n]+'.png'
        material(n,'City',tex,{'_Mode':mode,'_InspectionTime':-1},{'_District':rect,'_Travel':travel,'_Platform':upper})
    for walker in data['walkers']:
        travel=tuple(b-a for a,b in zip(walker['start'],walker['end']))
        material(walker['name'],'City',{'_Field':'Lighting/Spill.png','_UpperField':'Lighting/Upper.png','_MainTex':'Textures/Asphalt.png'},
                 {'_Mode':6,'_InspectionTime':-1},
                 {'_District':rect,'_Platform':upper,'_Travel':(*xyz(travel),walker['travel']),
                  '_Pivot':(*xyz(walker['start']),walker['heading']),'_Gait':(walker['pause'],walker['phase'],walker['steps'],0)})
    for n,op,blend in [('glass',0,10),('halo',1,1)]:
        material(n,'Filter',{}, {'_Mode':op,'_DstBlend':blend},{})
    material('flurry','Flurry',{},{},{})
    material('overcast','Overcast',{},{},{})
    material('reflection','WetPrint',{'_MainTex':'Textures/Print.png','_Grain':'Textures/Asphalt.png'},{'_Strength':.58},{})

def mono(fid,guid,body):
    return (114,'MonoBehaviour',f'''  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: {fid}, guid: {guid}, type: 3}}
  m_Name:
  m_EditorClassIdentifier:
'''+body)
def curve(name,val):
    return f'''  {name}:
    serializedVersion: 2
    m_Curve:
    - serializedVersion: 3
      time: 0
      value: {val}
      inSlope: 0
      outSlope: 0
      tangentMode: 0
      weightedMode: 0
      inWeight: 0.33333334
      outWeight: 0.33333334
    m_PreInfinity: 2
    m_PostInfinity: 2
    m_RotationOrder: 4
'''
SDK3='661092b4961be7145bfbe56e1e62337b'
def sound(filename,vol,near=0,far=0):
    spatial=int(far>0)
    source=(82,'AudioSource',f'''  m_Enabled: 1
  serializedVersion: 4
  OutputAudioMixerGroup: {{fileID: 0}}
  m_audioClip: {ptr(CITY/'Audio'/(filename+'.wav'),8300000)}
  m_PlayOnAwake: 1
  m_Volume: {vol}
  m_Pitch: 1
  Loop: 1
  Mute: 0
  Spatialize: {spatial}
  SpatializePostEffects: 0
  Priority: {24 if filename in ('Rail','Platform') else 128}
  DopplerLevel: 0
  MinDistance: {near or 1}
  MaxDistance: {far or 500}
  Pan2D: 0
  rolloffMode: 1
  BypassEffects: 0
  BypassListenerEffects: 0
  BypassReverbZones: 0
'''+curve('panLevelCustomCurve',spatial)+curve('spreadCustomCurve',0)+curve('reverbZoneMixCustomCurve',0))
    vrc=mono(-617992517,SDK3,f'''  Gain: 0
  Far: {far or 40}
  Near: {near}
  VolumetricRadius: {2 if filename=='Rail' else 0}
  EnableSpatialization: {spatial}
  UseAudioSourceVolumeCurve: 1
''')
    return [source,vrc]
def box(size):
    return (65,'BoxCollider',f'''  m_Material: {{fileID: 0}}
  m_IncludeLayers: {{serializedVersion: 2, m_Bits: 0}}
  m_ExcludeLayers: {{serializedVersion: 2, m_Bits: 0}}
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {vec(size)}
  m_Center: {{x: 0, y: 0, z: 0}}
''')
def mesh_collider(name):
    return (64,'MeshCollider',f'''  m_Material: {{fileID: 0}}
  m_IncludeLayers: {{serializedVersion: 2, m_Bits: 0}}
  m_ExcludeLayers: {{serializedVersion: 2, m_Bits: 0}}
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 5
  m_Convex: 0
  m_CookingOptions: 30
  m_Mesh: {ptr(CITY/'Meshes'/(name+'.asset'),4300000)}
''')
def render(name,material):
    return [(33,'MeshFilter',f"  m_Mesh: {ptr(CITY/'Meshes'/(name+'.asset'),4300000)}\n"),
            (23,'MeshRenderer',f'''  m_Enabled: 1
  m_CastShadows: 0
  m_ReceiveShadows: 0
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 0
  m_LightProbeUsage: 0
  m_ReflectionProbeUsage: 0
  m_RenderingLayerMask: 1
  m_Materials:
  - {ptr(CITY/'Materials'/(material+'.mat'),2100000)}
  m_StaticBatchInfo: {{firstSubMesh: 0, subMeshCount: 0}}
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 0
  m_ReceiveGI: 1
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
''')]
camera=(20,'Camera','''  m_Enabled: 0
  serializedVersion: 2
  m_ClearFlags: 1
  m_BackGroundColor: {r: 0.065, g: 0.087, b: 0.139, a: 1}
  m_projectionMatrixMode: 1
  m_GateFitMode: 2
  m_FOVAxisMode: 0
  m_NormalizedViewPortRect: {serializedVersion: 2, x: 0, y: 0, width: 1, height: 1}
  near clip plane: 0.045
  far clip plane: 390
  field of view: 70
  orthographic: 0
  orthographic size: 5
  m_Depth: -1
  m_CullingMask: {serializedVersion: 2, m_Bits: 4294967295}
  m_RenderingPath: -1
  m_TargetTexture: {fileID: 0}
  m_TargetDisplay: 0
  m_TargetEye: 3
  m_HDR: 1
  m_AllowMSAA: 1
  m_AllowDynamicResolution: 0
  m_ForceIntoRT: 0
  m_OcclusionCulling: 1
  m_StereoConvergence: 10
  m_StereoSeparation: 0.022
''')
def point(light):
    r,g,b=light['rgb']
    return (108,'Light',f'''  m_Enabled: 1
  serializedVersion: 11
  m_Type: 2
  m_Color: {{r: {r}, g: {g}, b: {b}, a: 1}}
  m_Intensity: {min(1.1,light['power']*.55)}
  m_Range: {min(10,light['radius'])}
  m_SpotAngle: 30
  m_InnerSpotAngle: 21.8
  m_Shadows:
    m_Type: 0
  m_CullingMask: {{serializedVersion: 2, m_Bits: 4294967295}}
  m_RenderingLayerMask: 1
  m_RenderMode: 0
  m_Lightmapping: 4
  m_BounceIntensity: 0
  m_UseColorTemperature: 0
  m_UseBoundingSphereOverride: 0
''')
ENVIRONMENT='''--- !u!104 &2
RenderSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 9
  m_Fog: 1
  m_FogColor: {r: 0.27, g: 0.345, b: 0.454, a: 1}
  m_FogMode: 3
  m_FogDensity: 0.006
  m_LinearFogStart: 0
  m_LinearFogEnd: 300
  m_AmbientSkyColor: {r: 0.43, g: 0.51, b: 0.68, a: 1}
  m_AmbientEquatorColor: {r: 0.32, g: 0.34, b: 0.45, a: 1}
  m_AmbientGroundColor: {r: 0.20, g: 0.19, b: 0.26, a: 1}
  m_AmbientIntensity: 0.9
  m_AmbientMode: 1
  m_SkyboxMaterial: {fileID: 0}
  m_DefaultReflectionMode: 0
  m_DefaultReflectionResolution: 128
  m_ReflectionBounces: 1
  m_ReflectionIntensity: 0.5
  m_CustomReflection: {fileID: 0}
  m_Sun: {fileID: 0}
'''
class Scene:
    def __init__(self):
        self.next=100
        self.parts=[HEADER,ENVIRONMENT.replace('m_SkyboxMaterial: {fileID: 0}', 'm_SkyboxMaterial: '+ptr(CITY/'Materials/overcast.mat',2100000))]
        self.names=set()
        self.order=0
    def emit(self,kind,index,typ,body,go=0):
        info=f'  m_GameObject: {{fileID: {go}}}\n' if go else ''
        self.parts.append(f'''--- !u!{kind} &{index}
{typ}:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
'''+info+body)
    def add(self,name,components=(),pos=(0,0,0),yaw=0):
        assert name not in self.names,name
        self.names.add(name);go=self.next;self.next+=len(components)+2
        links=''.join('  - component: {fileID: %d}\n'%i for i in range(go+1,self.next))
        self.emit(1,go,'GameObject',f'''  serializedVersion: 6
  m_Component:
{links}  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
''')
        half=math.radians(yaw)*.5
        self.emit(4,go+1,'Transform',f'''  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: {math.sin(half)}, z: 0, w: {math.cos(half)}}}
  m_LocalPosition: {vec(pos)}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 0}}
  m_RootOrder: {self.order}
  m_LocalEulerAnglesHint: {{x: 0, y: {yaw}, z: 0}}
''',go)
        self.order+=1
        for i,(k,t,b) in enumerate(components):self.emit(k,go+2+i,t,b,go)
        return go
    def world(self,data,groups,snow,wall):
        spawn_ids=[]
        for i,(x,y,z,angle) in enumerate(data['spawns']):
            spawn_ids.append(self.add('Spawn%02d'%i,pos=(x,y,z),yaw=angle)+1)
        assert len(spawn_ids)==4
        x,y,z,a=data['spawns'][0]
        cam=self.add('ReferenceCamera',[camera],(x,y,z+1.6),a)
        refs=''.join('  - {fileID: %d}\n'%i for i in spawn_ids)
        descriptor=mono(-17141911,SDK3,f'''  spawns:
{refs}  spawnRadius: 0
  spawnOrder: 1
  spawnOrientation: 1
  ReferenceCamera: {{fileID: {cam}}}
  RespawnHeightY: -6
  ObjectBehaviourAtRespawnHeight: 0
  ForbidUserPortals: 0
  interactThruLayers: 0
  autoSpatializeAudioSources: 0
  gravity: {{x: 0, y: -9.81, z: 0}}
  releasePublic: 0
  unityVersion: {EDITOR}
  udonProducts: []
  DynamicPrefabs: []
  DynamicMaterials: []
''')
        pipeline=mono(-1427037861,'4ecd63eff847044b68db9453ce219299','''  launchedFromSDKPipeline: 0
  completedSDKPipeline: 0
  blueprintId:
  contentType: 1
  assetBundleUnityVersion:
  fallbackStatus: 0
''')
        self.add('World',[descriptor,pipeline])
        for m in groups+snow:self.add('NightTrain' if m.get('material')=='train' else m['name'],render(m['name'],m.get('material','flurry')))
        cells=district_cells(data.get('walk_bounds',data['snowBounds']))
        for name,(x0,y0,x1,y1) in zip(('StreetFloor','StreetFloorNorth'),cells):
            self.add(name,[box((x1-x0,y1-y0,.50))],((x0+x1)*.5,(y0+y1)*.5,-.25))
        if wall:self.add(wall['name'],[mesh_collider(wall['name'])])
        for i,b in enumerate(data['boxes']):
            assert min(b['size'])>0
            self.add('Solid_%05d'%i,[box(b['size'])],b['center'],-b.get('angle',0))
        self.add('Score',sound('Night',.16))
        self.add('Air',sound('Street',.12))
        from runtime import local
        stores=local(self,data)
        self.add('RailResonance',sound('Rail',.32,4.5,66),(*data['train']['start'][:2],8.12))
        station=bool(data.get('station_walk'))
        if station:
            # Roof reflections are anchored to the platform, clocked by the rail emitter.
            a=-math.atan(.103);u=131.;v=-3.96
            platform=(4+math.cos(a)*u-math.sin(a)*v,24.02+math.sin(a)*u+math.cos(a)*v,9.70)
            self.add('PlatformResonance',sound('Platform',.18,3,24),platform)
            self.add('HallRoomTone',sound('Hall',.20,4,19),(138,11,3.5))
        for i,p in enumerate(data.get('vending',[])):
            self.add('WarmHum%02d'%i,sound('Hum',.13,1,5),p)
        chosen=[]
        # Prefer actual emitters near each of the visitable views and spawns.
        # Only avatars that respond to forward lights receive these shadow-free fills.
        if station:
            for eye in (platform,(148,2.4,9.7),(138,11,3.5)):
                candidates=[l for l in data['lights'] if math.dist(l['position'],eye)<10 and abs(l['position'][2]-eye[2])<3]
                if not candidates:continue
                light=max(candidates,key=lambda l:l['power']/(1+math.dist(l['position'],eye)))
                self.add('StationFill%02d'%len(chosen),[point(light)],light['position'])
                chosen.append(light['position'])
        anchors=[data['spawns'][0][:3]]+[v['eye'] for v in data['views'] if v.get('floor',0)<.16]
        for eye in anchors:
            if len(chosen)>=(13 if station else 10):break
            candidates=[l for l in data['lights'] if l['position'][2]<6.5 and all(math.dist(l['position'],q)>=9 for q in chosen)]
            if not candidates:break
            light=max(candidates,key=lambda l:l['power']/(1+math.dist(l['position'],eye)))
            p=light['position']
            self.add('LocalFill%02d'%len(chosen),[point(light)],p)
            chosen.append(p)
        if len(cells)>1:
            # Four distant fixtures give avatars a local key at the extensions
            # without adding overlapping light sources near the main station.
            for eye in [v['eye'] for v in data['views'] if v['eye'][1]>108][:4]:
                candidates=[l for l in data['lights'] if l['position'][2]<7 and l['position'][1]>108
                            and math.dist(eye,l['position'])<34 and all(math.dist(l['position'],q)>18 for q in chosen)]
                if candidates:
                    light=max(candidates,key=lambda l:l['power']/(1+math.dist(l['position'],eye)))
                    self.add('LocalFill%02d'%len(chosen),[point(light)],light['position'])
                    chosen.append(light['position'])
        output(CITY/'Scenes/City.unity',''.join(self.parts))
        return dict(renderers=len(groups)+len(snow),floor=len(cells),floorCells=cells,wallMesh=int(bool(wall)),boxes=len(data['boxes']),spawns=len(spawn_ids),lights=len(chosen),storeSpeakers=stores,walkers=len(data["walkers"]),audioSources=stores+3+2*int(station)+len(data.get('vending',[])))

