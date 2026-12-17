"""Project settings, fixed SDK and deterministic local asset GUIDs."""
import hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PROJECT=ROOT/'Unity'
CITY=PROJECT/'Assets/City'
SETTINGS=PROJECT/'ProjectSettings'
SDK='3.10.7'
EDITOR='2022.3.22f1'
HEADER='%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'
def guid(p):
    path=Path(p)
    if path.is_absolute(): path=path.relative_to(PROJECT)
    return hashlib.sha256(('sc2026/'+path.as_posix()).encode()).hexdigest()[:32]
def ptr(p,fid):
    kind=2 if Path(p).suffix in ['.asset','.mat','.anim','.controller'] else 3
    return f'{{fileID: {fid}, guid: {guid(p)}, type: {kind}}}'
def output(path,text):
    path.parent.mkdir(exist_ok=True,parents=True)
    if not path.exists() or path.read_text('utf8')!=text:
        with path.open('w',encoding='utf8',newline='\n') as f:f.write(text)
def meta(path,kind='DefaultImporter',settings=''):
    d='folderAsset: yes\n' if path.is_dir() else ''
    output(Path(str(path)+'.meta'),f'fileFormatVersion: 2\nguid: {guid(path)}\n{d}{kind}:\n  externalObjects: {{}}\n{settings}  userData:\n  assetBundleName:\n  assetBundleVariant:\n')
def native_meta(path,fid):
    meta(path,'NativeFormatImporter',f'  mainObjectFileID: {fid}\n')
def texture(path):
    name=path.stem
    atlas=name in ['Print','Guide','Front']
    # Soft spill LUT alpha is procedural ambient occlusion, asphalt alpha stores smoothness.
    linear=name in ('Spill','Upper')
    custom_format=4 if name=='Guide' else 25  # RGBA32 or BC7 on Windows
    meta(path,'TextureImporter',f'''  serializedVersion: 12
  mipmaps:
    mipMapMode: 0
    enableMipMap: 1
    sRGBTexture: {int(not linear)}
    borderMipMap: 0
  isReadable: 0
  streamingMipmaps: 0
  textureFormat: 1
  maxTextureSize: 4096
  textureSettings:
    serializedVersion: 2
    filterMode: {2 if atlas or name=='Asphalt' else 1}
    aniso: {8 if name=='Guide' or name=='Asphalt' else 4}
    mipBias: 0
    wrapU: {int(name!='Asphalt')}
    wrapV: {int(name!='Asphalt')}
    wrapW: {int(name!='Asphalt')}
  nPOTScale: 0
  alphaSource: {int(not atlas)}
  alphaIsTransparency: 0
  textureType: 0
  textureShape: 1
  platformSettings:
  - serializedVersion: 3
    buildTarget: Standalone
    maxTextureSize: 4096
    textureFormat: {custom_format}
    textureCompression: {0 if name=='Guide' else 1}
    compressionQuality: 100
    crunchedCompression: 0
    overridden: 1
''')
def audio(path):
    streamed=path.stem=='Night'
    train=path.stem in ('Rail','Platform')
    meta(path,'AudioImporter',f'''  serializedVersion: 7
  defaultSettings:
    serializedVersion: 2
    loadType: {2 if streamed else 0 if train else 1}
    sampleRateSetting: 0
    sampleRateOverride: 44100
    compressionFormat: 1
    quality: 0.77
    conversionMode: 0
    preloadAudioData: {0 if streamed else 1}
  platformSettingOverrides: {{}}
  forceToMono: {0 if streamed else 1}
  normalize: 0
  preloadAudioData: {0 if streamed else 1}
  loadInBackground: {int(not train)}
  ambisonic: 0
  3D: {0 if streamed else 1}
''')
def project():
    modules='ai androidjni animation assetbundle audio cloth director imageconversion imgui jsonserialize particlesystem physics physics2d screencapture subsystems terrain terrainphysics tilemap ui uielements unityanalytics unitywebrequest unitywebrequestassetbundle unitywebrequestaudio unitywebrequesttexture unitywebrequestwww vehicles video vr wind xr'.split()
    packs=PROJECT/'Packages'
    upm={'com.unity.modules.'+key:'1.0.0' for key in modules}
    output(packs/'manifest.json',json.dumps(dict(dependencies=upm),indent=2)+'\n')
    base='com.vrchat.base';worlds='com.vrchat.worlds'
    output(packs/'vpm-manifest.json',json.dumps({'dependencies':{worlds:{'version':SDK}},'locked':{base:{'version':SDK,'dependencies':{}},worlds:{'version':SDK,'dependencies':{base:SDK}}}},indent=2)+'\n')
    output(SETTINGS/'ProjectVersion.txt',f'm_EditorVersion: {EDITOR}\nm_EditorVersionWithRevision: {EDITOR} (887be4894c44)\n')
    output(SETTINGS/'ProjectSettings.asset',HEADER+'''--- !u!129 &1
PlayerSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 26
  productGUID: c4a8cb35dbc84f298320d56f75433647
  companyName: Independent
  productName: 雪降る秋葉原・駅から北の電気街へ
  defaultScreenWidth: 1920
  defaultScreenHeight: 1080
  m_ActiveColorSpace: 1
  runInBackground: 1
  scriptingRuntimeVersion: 1
  activeInputHandler: 2
  apiCompatibilityLevelPerPlatform:
    Standalone: 6
''')
    # Built-In forward. No dependency on a scripted render pipeline.
    output(SETTINGS/'GraphicsSettings.asset',HEADER+'''--- !u!30 &1
GraphicsSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 15
  m_CustomRenderPipeline: {fileID: 0}
  m_TransparencySortMode: 0
  m_DefaultRenderingPath: 1
  m_DefaultMobileRenderingPath: 1
  m_LightsUseLinearIntensity: 1
  m_LightsUseColorTemperature: 1
  m_FogKeepLinear: 1
  m_FogKeepExp: 1
  m_FogKeepExp2: 1
''')
    layers=['Default','TransparentFX','Ignore Raycast','Item','Water','UI','reserved6','reserved7','Interactive','Player','PlayerLocal','Environment','UiMenu','Pickup','PickupNoEnvironment','StereoLeft','StereoRight','Walkthrough','MirrorReflection','InternalUI','HardwareObjects','reserved4']+['']*10
    output(SETTINGS/'TagManager.asset',HEADER+'''--- !u!78 &1
TagManager:
  serializedVersion: 2
  tags: []
  layers:
'''+''.join(f'  - {l}\n' if l else '  -\n' for l in layers)+'''  m_SortingLayers:
  - name: Default
    uniqueID: 0
    locked: 0
  m_RenderingLayers:
  - Default
''')
    output(SETTINGS/'EditorBuildSettings.asset',HEADER+'''--- !u!1045 &1
EditorBuildSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_Scenes:
  - enabled: 1
    path: Assets/City/Scenes/City.unity
    guid: '''+guid(CITY/'Scenes/City.unity')+'''
  m_configObjects: {}
''')
def assets():
    for p in sorted(CITY.rglob('*'))+[CITY]:
        if p.is_dir():meta(p)
        elif p.suffix=='.cs':meta(p,'MonoImporter','  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n')
        elif p.suffix=='.asmdef':meta(p,'AssemblyDefinitionImporter')
        elif p.suffix=='.json':meta(p,'TextScriptImporter')
        elif p.suffix=='.shader':meta(p,'ShaderImporter','  defaultTextures: []\n  nonModifiableTextures: []\n')
        elif p.suffix=='.png':texture(p)
        elif p.suffix=='.wav':audio(p)
        elif p.suffix not in ['.meta','.asset','.mat']:meta(p)
if __name__=='__main__':project()

