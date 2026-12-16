"""Independent HLSL translation to SPIR-V using Unity's supplied CGIncludes (not ShaderLab import)."""
from pathlib import Path
import argparse, tempfile, subprocess, json, hashlib, re
parser=argparse.ArgumentParser()
parser.add_argument('--compiler',default='glslangValidator')
parser.add_argument('--editor-data',type=Path,required=True)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
out={'tool':'glslangValidator','target':'SPIR-V, external HLSL compile only','includes':'Unity 2022.3.22f1 CGIncludes','unity_shader_import':False,'variants':[]}
with tempfile.TemporaryDirectory(prefix='winter-hlsl-') as tmp:
    for shader in sorted((root/'Unity/Assets/City/Shaders').glob('*.shader')):
        src=shader.read_text().split("CGPROGRAM",1)[1].split("ENDCG",1)[0]
        for stage in ('vert','frag'):
            for stereo in (False,True):
                inp=Path(tmp)/'test.hlsl';dst=Path(tmp)/'test.spv'
                defines=['SHADER_API_D3D11','SHADER_STAGE_'+('VERTEX' if stage=='vert' else 'FRAGMENT'),'FOG_EXP2','UNITY_PASS_FORWARDBASE']
                if stereo:defines.extend(['STEREO_INSTANCING_ON','INSTANCING_ON'])
                code='#define SHADER_TARGET 35\n#define UNITY_VERSION 2022322\n'+''.join('#define '+d+' 1\n' for d in defines)
                code+='#include "HLSLSupport.cginc"\n#include "UnityShaderVariables.cginc"\n'+src
                inp.write_text(code)
                cmd=[args.compiler,'-D','-V','--auto-map-bindings','--auto-map-locations','--hlsl-dx9-compatible','-S',stage,'-e',stage,'-I'+str(args.editor_data/'CGIncludes'),'-o',str(dst),str(inp)]
                proc=subprocess.run(cmd,text=True,capture_output=True)
                if proc.returncode:
                    print(shader,stage,stereo,proc.stdout[:2000],proc.stderr[:1000])
                    raise SystemExit(proc.returncode)
                out['variants'].append(dict(shader=shader.name,stage=stage,stereo=stereo,spirvBytes=dst.stat().st_size,sourceHash=hashlib.sha256(shader.read_bytes()).hexdigest()))
dest=root/'Unity/Verification/external-hlsl.json'
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(json.dumps(out,indent=2)+'\n')
print('Passed',len(out['variants']),'external HLSL compiler invocations')

