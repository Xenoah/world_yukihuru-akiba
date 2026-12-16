"""External semantic C# check against actual SDK and Editor assemblies, not an Editor or shader build."""
import subprocess, tempfile, argparse, json, hashlib
from pathlib import Path
from sys import platform
parser=argparse.ArgumentParser()
parser.add_argument('--editor-data',required=True,type=Path)
parser.add_argument('--sdk',required=True,type=Path,help='Directory containing unpacked com.vrchat.base and com.vrchat.worlds SDK folders')
args=parser.parse_args()
u=args.editor_data
root=Path(__file__).resolve().parents[1]
mono=u/'MonoBleedingEdge'
bin_dir=u/'Managed/UnityEngine'
refs=[mono/'lib/mono/4.8-api/Facades/netstandard.dll']
for dll in ['UnityEngine.CoreModule','UnityEngine.PhysicsModule','UnityEngine.AudioModule','UnityEngine.ImageConversionModule','UnityEngine.JSONSerializeModule','UnityEditor.CoreModule','UnityEngine','UnityEditor']:
    refs.append(bin_dir/(dll+'.dll'))
engine_only=refs.copy()
for name in ('VRCSDK3.dll','VRCSDKBase.dll','VRC.Core.dll'):
    candidates=list(args.sdk.rglob(name))
    if not candidates and name=='VRC.Core.dll':continue
    refs.append(candidates[0])
with tempfile.TemporaryDirectory(prefix='winter-compile-') as folder:
    dll=Path(folder)/'Winter.Editor.dll'
    src=list((root/'Unity/Assets/City/Editor').glob('*.cs'))
    compiler=[str(mono/'bin'/('mono.exe' if platform=='win32' else 'mono')),str(mono/'lib/mono/4.5/csc.exe'),'-langversion:8','-nologo','-target:library']
    subprocess.run([*compiler,'-out:'+str(Path(folder)/'BeforeSdk.dll'),*['-r:'+str(f) for f in engine_only],*map(str,src)],check=True)
    subprocess.run([*compiler,'-define:WINTER_WORLDS,WINTER_BASE','-out:'+str(dll),*['-r:'+str(f) for f in refs],*map(str,src)],check=True)
    report=dict(compiler='External Mono Roslyn csc, Editor C# 8 and SDK + runtime C# 9 semantic compilation',editor='2022.3.22f1',worlds='3.10.7',editorImport=False,shaderCompilation=False,buildAndTest=False,files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in src},references=[r.name for r in refs],success=dll.exists())
    report['beforeSDKFallbackAlsoCompiled']=(Path(folder)/'BeforeSdk.dll').exists()
    dest=root/'Unity/Verification/compile.json'
    dest.parent.mkdir(parents=True,exist_ok=True)

    # Compile the actual SDK source assemblies in a disposable folder, then the
    # scripts against the resulting public runtime. No mock assemblies or SDK
    # binaries are distributed. No Udon bytecode is produced by this test.
    import sys
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(root/'tools/unity'))
    from externs import externs
    world=args.sdk/'com.vrchat.worlds'
    report['udonAPI']=externs(world)
    checker=[*compiler[:2],'-target:library','-nologo','-langversion:9.0','-warn:0','-nostdlib','-noconfig','-unsafe','-define:UNITY_2022_3_OR_NEWER,UNITY_STANDALONE_WIN,UNITY_2018_1_OR_NEWER,UNITY_5_3_OR_NEWER,UNITY_2017_1_OR_NEWER']
    libs=[u/'NetStandard/ref/2.1.0/netstandard.dll',*(u/'NetStandard/compat/2.1.0/shims/netstandard').glob('*.dll'),*bin_dir.glob('UnityEngine*.dll')]
    for package in ['com.vrchat.base','com.vrchat.worlds']:
        for path in sorted((args.sdk/package).rglob('*.dll')):
            if path.name.startswith(('VRC','Collections.Pooled','System.Runtime.CompilerServices.Unsafe','System.Collections.Immutable')) and 'Editor' not in path.name:libs.append(path)
    phases={}
    for name,directory in [('VRC.Udon.Serialization.OdinSerializer',world/'Runtime/Udon/Serialization/OdinSerializer'),
                           ('VRC.Udon',world/'Runtime/Udon'),('UdonSharp.Runtime',world/'Integrations/UdonSharp/Runtime'),
                           ('Winter.UdonSource',root/'Unity/Assets/City/Runtime')]:
        compiled=Path(folder)/(name+'.dll')
        scripts=[f for f in sorted(directory.rglob('*.cs')) if not (name=='VRC.Udon' and 'OdinSerializer' in f.parts)]
        assert scripts
        rsp=Path(folder)/'check.rsp'
        rsp.write_text('\n'.join([f'-out:"{compiled}"',*[f'-r:"{f}"' for f in libs],*[f'"{f}"' for f in scripts]]),encoding='utf8')
        subprocess.run([*checker,'@'+str(rsp)],check=True)
        assert compiled.is_file()
        libs.append(compiled)
        phases[name]=len(scripts)
    report['runtimeAssembliesSourcesCompiled']=phases
    report['udonBytecodeCompiled']=False
    report['files'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in scripts})
    dest.write_text(json.dumps(report,indent=2)+'\n')
    print('Roslyn runtime checks',phases,'SDK externs',report['udonAPI']['found'])
