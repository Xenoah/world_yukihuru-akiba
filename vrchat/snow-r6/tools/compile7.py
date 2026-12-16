"""Translate Crowd.shader stages to SPIR-V with glslang and local Unity CGIncludes.

This exercises HLSL variants independently of ShaderLab, D3D and the VR runtime.
Nothing is installed or copied into the Unity project.
"""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', default='glslangValidator')
    parser.add_argument('--editor-data', type=Path, required=True, help='Unity Editor/Data')
    parser.add_argument('--output', type=Path, help='Optional JSON report')
    args = parser.parse_args()
    include = args.editor_data.resolve() / 'CGIncludes'
    if not (include / 'UnityCG.cginc').is_file():
        parser.error('expected UnityCG.cginc in Editor/Data/CGIncludes')
    root = Path(__file__).resolve().parents[1]
    shader = root / 'Unity/Assets/Winter7/Shaders/Crowd.shader'
    raw = shader.read_bytes()
    programs = re.findall(r'\bCGPROGRAM\b(.*?)\bENDCG\b', raw.decode('utf-8'), re.S)
    if len(programs) != 1:
        raise SystemExit('Expected one CGPROGRAM')
    program = programs[0]
    for pragma in ('target 3.5', 'vertex vert', 'fragment frag', 'multi_compile_fog',
                   'multi_compile_instancing'):
        if '#pragma ' + pragma not in program:
            raise SystemExit('Check variant coverage for pragma ' + pragma)
    version = subprocess.check_output([args.compiler, '--version'], text=True).splitlines()[0]
    results = {
        'tool': version,
        'shader': shader.name,
        'sourceHash': sha256(raw).hexdigest(),
        'unityCGHash': sha256((include / 'UnityCG.cginc').read_bytes()).hexdigest(),
        'target': 'External HLSL to SPIR-V using D3D11 preprocessor macros',
        'unity_shader_import': False,
        'variants': []
    }
    with TemporaryDirectory(prefix='winter7-') as temp:
        src = Path(temp) / 'stage.hlsl'
        dst = Path(temp) / 'stage.spv'
        flags = (False, True)
        for stage, stereo, instanced, gamma, fog in product(
                ('vert', 'frag'), flags, flags, flags, ('OFF', 'LINEAR', 'EXP', 'EXP2')):
            macros = ['SHADER_API_D3D11', 'SHADER_STAGE_VERTEX' if stage == 'vert'
                      else 'SHADER_STAGE_FRAGMENT']
            if stereo:
                macros.append('STEREO_INSTANCING_ON')
            if instanced:
                macros.append('INSTANCING_ON')
            if gamma:
                macros.append('UNITY_COLORSPACE_GAMMA')
            if fog != 'OFF':
                macros.append('FOG_' + fog)
            code = '#define SHADER_TARGET 35\n#define UNITY_VERSION 2022322\n'
            code += ''.join('#define ' + key + ' 1\n' for key in macros)
            code += '#include "HLSLSupport.cginc"\n#include "UnityShaderVariables.cginc"\n'
            code += program + '\n'
            # Fail if platform guards bypass a requested macro path.
            for expected, symbol in ((stereo, 'UNITY_STEREO_INSTANCING_ENABLED'),
                                     (instanced, 'UNITY_INSTANCING_ENABLED')):
                code += ('#ifndef ' if expected else '#ifdef ') + symbol + '\n'
                code += '#error Unexpected ' + symbol + ' state\n#endif\n'
            src.write_text(code, encoding='utf-8')
            cmd = [args.compiler, '-D', '-V', '--auto-map-bindings', '--auto-map-locations',
                   '--hlsl-dx9-compatible', '-S', stage, '-e', stage, '-I' + str(include),
                   '-o', str(dst), str(src)]
            proc = subprocess.run(cmd, text=True, capture_output=True)
            if proc.returncode:
                raise SystemExit(' '.join(macros) + '\n' + proc.stdout + proc.stderr)
            output = dst.read_bytes()
            if len(output) < 20 or output[:4] != bytes.fromhex('03022307'):
                raise SystemExit('Invalid SPIR-V header')
            results['variants'].append(dict(stage=stage, stereo=stereo, instanced=instanced,
                                            gamma=gamma, fog=fog, spirvBytes=len(output),
                                            spirvHash=sha256(output).hexdigest()))
    if args.output:
        args.output.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    print('Passed', len(results['variants']), 'external HLSL builds.', shader.name,
          results['sourceHash'])


if __name__ == '__main__':
    main()
