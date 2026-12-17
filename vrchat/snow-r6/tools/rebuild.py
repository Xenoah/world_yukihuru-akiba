"""Rebuild an editable copy. Run this on an extracted copy to keep your own edits."""
from pathlib import Path
import argparse,sys,subprocess,os,shutil,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
env=dict(os.environ,PWD=str(ROOT),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1')
def execute(*cmd):
 print('>',*cmd,flush=True);subprocess.run(cmd,cwd=ROOT,env=env,check=True)
def python(file,*args):
 execute(sys.executable,'-B',file,*args)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--media',action='store_true',help='Regenerate the artwork and music too. Requires the specified Japanese fonts.')
 p.add_argument('--sdk',type=Path,help='Optional extracted SDK folder for matching assembly identities')
 p.add_argument('--blender',default=None,help='Path to Blender 4.3.2 for project generation and round trip tests')
 p.add_argument('--no-map',action='store_true',help='Suppress the optional QA diagram if no CJK fonts are installed')
 p.add_argument('--verify-only',action='store_true',help='Keep all production assets. Only update test files.')
 opts=p.parse_args()
 if opts.media and opts.verify_only:p.error('Choose between media regeneration and verification')
 for folder in ['checks','art','Unity/Verification','Unity/Assets/City/Audio','Unity/Assets/City/Textures']:
  (ROOT/folder).mkdir(exist_ok=True,parents=True)
 python('geo/osm/verify.py')
 python('geo/osm/extension.py')
 if opts.media:
  for program in ['paint_print','paint_guide','waymark','pavement','soundscape','terminal_sound','six_sound']:python('tools/'+program+'.py')
 if not opts.verify_only:python('tools/district.py')
 python('tools/verify_north.py')
 python('tools/paint_audit.py')
 python('tools/soundscape.py','--verify')
 python('tools/terminal_sound.py','--verify')
 python('tools/six_sound.py','--verify')
 python('tools/checkwalk.py',*(['--no-map'] if opts.no_map else []))
 python('tools/verify_strollers.py')
 python('tools/verify_r6.py')
 python('tools/verify_street.py')
 python('tools/check_access.py')
 python('tools/station_verify.py',*(['--no-map'] if opts.no_map else []))
 if not opts.no_map:python('tools/junk_map.py')
 if not opts.verify_only:python('tools/unity_build.py')
 if not opts.verify_only:python("tools/district7.py")
 python("tools/verify7.py")
 python("tools/verify_flows.py","--out","checks/flows.json")
 python("tools/verify_shop_scene.py")
 if not opts.verify_only:
  if opts.media or not (ROOT/'Unity/Assets/Winter8/Textures/Front.png').exists():python("tools/signage8.py")
  python("tools/district8.py")
 python('tools/unity_verify.py',*(['--sdk',str(opts.sdk.resolve())] if opts.sdk else []))
 python("tools/verify_assets8.py","--output","checks/front-streams.json")
 python("tools/verify_routes8.py")
 python("tools/audit8.py","--front8","--unity","Unity","--out","checks/geometry8.json")
 python("tools/mix8.py","--check")
 if not opts.no_map:python("tools/map8.py","--out","checks/Map8.png")
 if opts.blender:
  if not opts.verify_only:execute(opts.blender,'-b','-t','4','--python-exit-code','1','--python',str(ROOT/'tools/studio.py'))
  for script in ['studio_verify','weather_verify']:
   execute(opts.blender,'-b',str(ROOT/'art/Akihabara.blend'),'-t','4','--python-exit-code','1','--python',str(ROOT/'tools'/(script+'.py')))
 print('All requested checks passed.')
if __name__=='__main__':main()

