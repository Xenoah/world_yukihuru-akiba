"""Restore the two official SDK packages in an unpacked project. Does not open Unity or sign in."""
import argparse, hashlib, json, os, tempfile, shutil, urllib.request, zipfile
from pathlib import Path

SDK='3.10.7'
SHA256={'com.vrchat.base':'da629dd08857007ad8f1dcb26938a17a9d673a74b6a3f664f384f3e17f352171',
        'com.vrchat.worlds':'be95c256bd98693cd64e3d5735dbe528f82cdd7f25308e07199350c788417aff'}
def restore(project,cache=None):
    packages=Path(project)/'Packages'
    if not (packages/'vpm-manifest.json').is_file(): raise ValueError('Select the unpacked Snow Circuit Unity project')
    for key,digest in SHA256.items():
        dest=packages/key
        if dest.exists():
            state=json.loads((dest/'package.json').read_text())
            if state['name']!=key or state['version']!=SDK:
                raise RuntimeError(f'An existing package {dest} differs from {SDK}. Use VCC to resolve.')
            print('Already installed', key,SDK)
            continue
        with tempfile.TemporaryDirectory(dir=packages) as work:
            zip_path=Path(work)/'package.zip'
            if cache: shutil.copyfile(Path(cache)/(key+'.zip'),zip_path)
            else:
                url=f'https://github.com/vrchat/packages/releases/download/{SDK}/{key}-{SDK}.zip'
                print('Downloading',url)
                with urllib.request.urlopen(url,timeout=180) as stream, open(zip_path,'wb') as f:
                    shutil.copyfileobj(stream,f)
            if hashlib.sha256(zip_path.read_bytes()).hexdigest()!=digest: raise ValueError('SDK checksum mismatch')
            tmp=Path(work)/'payload'
            with zipfile.ZipFile(zip_path) as z:
                for n in z.namelist():
                    if Path(n).is_absolute() or '..' in Path(n).parts or '\\' in n: raise ValueError('Unsafe SDK zip path')
                z.extractall(tmp)
            state=json.loads((tmp/'package.json').read_text())
            if state['name']!=key or state['version']!=SDK: raise ValueError('SDK package manifest mismatch')
            os.rename(tmp,dest)
        print('Restored',key,SDK)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1]/'Unity')
    parser.add_argument('--cache',type=Path,help='Optional folder with com.vrchat.base.zip and com.vrchat.worlds.zip')
    args=parser.parse_args()
    restore(args.project,args.cache)

