#!/usr/bin/env python3
"""Build and check the public r8 walk assets from the r8 project.

Run: python pack.py --src PATH_TO_R8 --out PATH_TO_SITE/r8/walk
Requires Python 3.10+, NumPy, Pillow with WebP and ffmpeg on PATH.
R8 source commit c427ba21f28d46b77abde3bc6479f0bc75e7c32e.
No external assets, network access, temporary files or path discovery.
"""
import argparse, gzip, hashlib, io, json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, features, __version__ as pil_version

SLAB = 49152  # rows of 12 uint32, i.e. 2.25 MiB per streamed block
MESHES = ('city', 'front8', 'district7')
AUDIO = ('Chime','Discount','Hall','Hum','Maid','Night','PC','Parts','Platform','Rail','Street')
TEX = ('Print', 'Guide', 'Asphalt', 'Front')
JS = """
// Three.js still reads the original interleaved buffers. The file suffix
// .dat avoids web servers treating our application-level gzip as HTTP coding.
const dataURL = file => new URL('./data/' + file, import.meta.url).href;
function fileName(path) {
  const name = path.split('/').pop();
  if (!Object.hasOwn(files, name)) throw new Error('未知のデータです。' + name);
  return name;
}
export function textureURL(legacyPath) {
  const file = files[fileName(legacyPath)];
  if (!file.small) throw new Error('テクスチャの形式が違います。');
  return dataURL(matchMedia('(pointer:coarse)').matches ? file.small : file.name);
}

async function unpack(response, bytes, onProgress) {
  if (!response.body || typeof DecompressionStream === 'undefined') {
    throw new Error('このブラウザでは3Dデータを展開できません。');
  }
  // Transpose in slabs. Retain a single full-size ArrayBuffer and one small
  // scratch slab; never allocate a second full-size geometry while decoding.
  const reader = response.body.pipeThrough(new DecompressionStream('gzip')).getReader();
  const output = new Uint32Array(bytes / 4);
  const slab = new Uint32Array(ROWS * 12), view = new Uint8Array(slab.buffer);
  let offset = 0, filled = 0;
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      for (let i = 0; i < value.length;) {
        const size = Math.min(view.length, bytes - offset * 4);
        if (size === 0) throw new Error('3Dデータの容量が一致しません。');
        const n = Math.min(size - filled, value.length - i);
        view.set(value.subarray(i, i + n), filled);
        filled += n;
        i += n;
        if (filled !== size) continue;
        const rows = size / 48;
        for (let row = 0; row < rows; row++) {
          for (let col = 0; col < 12; col++) output[offset++] = slab[row + col * rows];
        }
        filled = 0;
        onProgress?.(offset / output.length);
      }
    }
  } catch (error) {
    await reader.cancel().catch(() => {});
    throw error;
  }
  if (offset !== output.length || filled) throw new Error('3Dデータの読み込みが中断されました。');
  return output.buffer;
}

// Audio requests are made only by the sound control in walk.js.
export async function loadFile(legacyPath, binary = false, onProgress) {
  const file = files[fileName(legacyPath)];
  const response = await fetch(dataURL(file.name));
  if (!response.ok) throw new Error(file.name + ' (' + response.status + ')');
  if (!binary) return response.json();
  if (file.meshBytes) return unpack(response, file.meshBytes, onProgress);
  return response.arrayBuffer();
}
"""

def digest(data):
    return hashlib.sha256(data).hexdigest()

def geometry(src, dst):
    a = np.memmap(src, dtype='<u4', mode='r').reshape(-1,12)
    with dst.open('wb') as handle, gzip.GzipFile(filename='',fileobj=handle,mode='wb',compresslevel=7,mtime=0) as enc:
        for start in range(0,len(a),SLAB):
            enc.write(a[start:start+SLAB].T.tobytes())
    original, result = hashlib.sha256(), hashlib.sha256()
    with gzip.open(dst,'rb') as stream:
        for start in range(0,len(a),SLAB):
            block = a[start:start+SLAB]
            rec = np.frombuffer(stream.read(block.nbytes),dtype='<u4').reshape(12,-1).T
            original.update(block)
            result.update(rec.tobytes())
        assert not stream.read()
    assert original.digest() == result.digest()
    return {'raw_sha256':original.hexdigest(), 'raw_bytes':a.nbytes}

def texture(src, dst, small):
    image = Image.open(src)
    if small:
        image = image.resize(tuple(n//2 for n in image.size),Image.Resampling.LANCZOS)
    # Keep desktop atlases, attribution text and the wetness mask lossless.
    exact = not small or src.stem in ('Asphalt','Guide')
    image.save(dst,format='WEBP',lossless=exact,method=3,quality=65 if exact else 94,exact=True)
    out = Image.open(dst)
    assert image.size == out.size and image.mode == out.mode
    if exact:
        assert image.tobytes() == out.tobytes()
    return {'size':out.size,'lossless':exact,'mode':out.mode}

def sound(src,dst):
    common = ['ffmpeg','-nostdin','-loglevel','error','-y','-i']
    subprocess.run(common+[str(src),'-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact',
                          '-compression_level','8',str(dst)],check=True)
    with wave.open(str(src)) as track:
        frames,rate,channels = track.getnframes(),track.getframerate(),track.getnchannels()
        assert track.getsampwidth()==2
        pcm = track.readframes(frames)
    decoded = subprocess.check_output(common+[str(dst),'-f','s16le','pipe:1'])
    assert pcm==decoded
    return {'samples':frames,'rate':rate,'channels':channels,'pcm_sha256':digest(decoded)}

def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--src', required=True,type=Path)
    args.add_argument('--out', required=True,type=Path)
    args.add_argument('--report',type=Path,help='Also write the verification JSON outside the site')
    options = args.parse_args()
    root = options.src
    city = root/'Unity/Assets/City'
    out = options.out
    data = out/'data'
    data.mkdir(parents=True, exist_ok=True)
    files, report = {}, {}
    def log(dst, info):
        payload=dst.read_bytes()
        report[dst.name] = dict(bytes=len(payload),sha256=digest(payload),**info)
        print(dst.name,len(payload),flush=True)
    for stem in MESHES:
        src, dst = root/'art'/(stem+'.json'),data/(stem+'.json')
        value=src.read_bytes()
        json.loads(value)
        dst.write_bytes(value)
        files[src.name]={'name':dst.name}
        log(dst, {})
        src, dst = root/'art'/(stem+'.bin'),data/(stem+'.dat')
        info=geometry(src, dst)
        files[src.name]={'name':dst.name,'meshBytes':info['raw_bytes']}
        log(dst,info)
    for stem in AUDIO:
        src, dst = city/'Audio'/(stem+'.wav'),data/(stem+'.flac')
        log(dst,sound(src,dst))
        files[src.name]={'name':dst.name}
    for stem in TEX:
        folder = city if stem!='Front' else root/'Unity/Assets/Winter8'
        src = folder/'Textures'/(stem+'.png')
        dst, small = data/(stem+'.webp'),data/(stem+'-s.webp')
        files[src.name]={'name':dst.name,'small':small.name}
        log(small,texture(src,small,True))
        log(dst,texture(src,dst,False))
    text = '// Generated by pack.py from the r8 source.\n' + f'const ROWS = {SLAB};\n'
    text += 'const files = ' + json.dumps(files,indent=2) + ';\n' + JS
    loader = out/'packed.js'
    loader.write_text(text,encoding='utf-8')
    log(loader,{})
    groups = {
        'shared': [n for n in report if n.endswith(('.json','.dat','.js'))],
        'desktop':[n for n in report if n.endswith('.webp') and not n.endswith('-s.webp')],
        'touch':[n for n in report if n.endswith('-s.webp')],
        'audio':[n for n in report if n.endswith('.flac')],
        'total':list(report)
    }
    counts={k:sum(report[n]['bytes'] for n in v) for k,v in groups.items()}
    print(counts)
    print('largest file',max(item['bytes'] for item in report.values()))
    if options.report:
        versions = {'pillow':pil_version, 'numpy': np.__version__, 'webp':features.version('webp'),
                    'ffmpeg':subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]}
        options.report.write_text(json.dumps(dict(files=report,totals=counts,versions=versions),indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    main()
