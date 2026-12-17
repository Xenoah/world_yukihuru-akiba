"""Build the PC offline tour from unmodified city data and viewer sources.

Run python tools/offline.py from the project directory. Python 3.10+, stdlib only.
No JS package install, network access or web server is needed to build or play.
Use --out DIRECTORY to choose another location for Walk.html and build metadata.
"""
from pathlib import Path
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import argparse, gzip, html, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'OfflineTour'
PAGE = 'Walk.html'
CITY = 'Unity/Assets/City/'
GUIDE = """雪降る秋葉原 ／ 電気街口から
AIとつくった冬の街　｜　PCブラウザ用オフライン版 r8
B キーで、駅前から中央通りの東西、北の交差点、路地の食堂まで8か所を順に巡れます。
Shift と B で一つ戻ります。タッチ操作では「案内」で街角を選んでください。
新しい飾り窓や階段は外から見る展示です。元からの17店は中まで歩けます。

ジャンク通りは J キーで入口へ。「入口から一周」で北の街区を自動散策できます。
駅の改札を通り抜けたら、右へ。点字ブロックに沿って左へ曲がり、
階段を上るとホームです。約1分に一本、電車が8秒停まってから発車します。
駅ナカの売店や電気街の部品売場にも入れます。棚のいちばん奥までのぞいてみてください。

はじめに
　ZIPをすべて展開し、Walk.html をダブルクリックします。
　WebGL 2 と DecompressionStream に対応する新しい Chromium 系ブラウザ用です。
　街の形状、画像、音源はすべて Walk.html に収めました。追加のアプリやサーバーは不要です。
　ローカル HTML を直接開けない環境では Python 3 を使う起動補助もあります。
　Windows では隣の Start.cmd、ほかの環境では python3 serve_tour.py --open を使います。
　端末内の 127.0.0.1 から Walk.html だけを読み込みます。終了は起動した端末で Ctrl+C です。
　最初の読み込みには少し時間がかかります。音は右上の「音を入れる」で始まります。
　この版はひとりで歩くブラウザ版です。

歩き方
　W A S D または矢印で移動。Shift で早足、Space でジャンプします。
　C または「群衆」で新しい通行人を「多 → 少 → 切」の順に切り替えます。
　近づくと姿が薄くなり、離れると戻ります。従来の歩行者は「切」でも残ります。
　ドラッグで見回し。ダブルクリックでマウスを固定し、Esc で解除します。
　下の「街を歩く」「駅と店内」「ジャンク通り」「お店巡り」で一覧を切り替え、23か所の見どころから行きたい場所を選びます。
　自動散策中は「一時停止」で休憩、W A S D またはスティックの操作で自由歩行に戻ります。
　数字 1〜9 は街、0 は改札前へ移動。6 は街区案内板の前です。
　ホームを一覧から選ぶと、まもなく列車が通ります。歩いて上ると列車は自然に巡回します。
　店内で音を入れると、お店ごとの音楽を聴けます。ホームでは車輪の音や発車のモーター音が左右に流れます。
　R は駅前へ。H は画面表示の切り替え。I または「案内」で出典も読めます。

データと原典
　秋葉原駅西側、2026年12月16日取得。駅、店舗、看板、車両は創作です。
　道路・線路の抽出と加工　© OpenStreetMap contributors　ODbL 1.0
　https://www.openstreetmap.org/copyright
　建物形状と高さの抽出・座標変換　3D都市モデル（Project PLATEAU）千代田区（2025年度）
　東京都・国土交通省都市局　CC BY 4.0
　https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025
　https://creativecommons.org/licenses/by/4.0/
　「案内」から各地理データと加工手順を個別に保存できます。描画ライブラリと書体の利用条件も掲載しています。
　散策とデータの保存には通信不要です。外部の出典サイトを開くときだけ通信が発生します。
　街の中の案内は作品用です。現地の移動や測量にはお使いいただけません。

動作確認の範囲
　制作環境での検査記録は制作データの preview/checks にあります。Windows 実機での直接起動は未検証です。
　端末の管理設定によってはローカル HTML の起動が制限されることがあります。
"""

def write_guide(out):
    (out/'README.txt').write_text(GUIDE,encoding='utf-8-sig',newline='\r\n')

def digest(data):
    return sha256(data).hexdigest()

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Viewer changed, check offline loader for '+old[:65])
    return source.replace(old,new)

def local_main(script):
    # Keep the WebGL renderer, shaders, controls, and audio mixer unchanged.
    # Resolve their input paths to memory, without monkey-patching fetch or URLs.
    start=script.index('async function loadFile(')
    end=script.index('\n}',start)+2
    script=script[:start]+"""const resources=globalThis.__streetBundle;
delete globalThis.__streetBundle;
async function loadFile(path,binary=false){
 const bytes=resources.take(path);
 if(binary){if(!path.endsWith('.wav'))progress(70);return bytes.buffer}
 return JSON.parse(new TextDecoder().decode(bytes));
}"""+script[end:]
    script=replace_once(script, "loadAsync(texDir+file+'.png')",
                        "loadAsync(resources.url(texDir+file+'.png'))")
    script=replace_once(script,"location.protocol==='file:'?'フォルダを展開して、付属の起動スクリプトから開いてください。':","")
    script=replace_once(script,"const progress=n=>q('progress').value=n;",
                        "const progress=n=>q('progress').value=Math.max(n,q('progress').value);")
    script=replace_once(script, "loadAsync(art8Path)", "loadAsync(resources.url(art8Path))")
    # Numeric camera telemetry is used only by the local QA script, on request.
    script=replace_once(script,"const move=controls(canvas,world,player,ground,go,buttons),",
        "if(window.__tourQA){window.tourPosition=()=>({...player});window.tourGround=ground;}\n const move=controls(canvas,world,player,ground,go,buttons),")
    if 'fetch(' in script or 'XMLHttpRequest' in script:
        raise ValueError('Unexpected network operation in offline entry')
    return script

BOOT = r"""
(async()=>{
 'use strict';
 const q=s=>document.querySelector(s);
 const fail=e=>{
  q('progress').hidden=true;
  q('#loading span').textContent='読み込みに失敗しました。WebGL 2 対応の新しいブラウザで、展開した Walk.html を開いてください。 '+String(e.message||e).slice(0,200);
  console.error(e);
 };
 try{
  const manifest=JSON.parse(q('#contents').textContent);
  const files=new Map(),objects=new Map();
  const take=path=>{
   if(!files.has(path))throw new Error('同梱データがありません。 '+path);
   const data=files.get(path);files.delete(path);return data;
  };
  function url(path){
   if(!objects.has(path)){
    const type=manifest[path].mime;
    objects.set(path,URL.createObjectURL(new Blob([take(path)],{type})));
   }
   return objects.get(path);
  }
  async function read(id,meta){
   const el=q('#'+meta.node);
   const text=el.textContent;el.remove();
   // The archive is ASCII-only and split into 96 KiB decode windows.
   const coded=new Uint8Array(meta.stored);
   for(let i=0;i<text.length;i+=131072){
    const span=text.slice(i,i+131072);
    if(typeof Uint8Array.fromBase64==='function')coded.set(Uint8Array.fromBase64(span),i*3/4);
    else{
     const raw=atob(span);
     for(let j=0;j<raw.length;j++)coded[i*3/4+j]=raw.charCodeAt(j);
    }
   }
   if(!meta.gzip){files.set(id,coded);return;}
   const src=new Blob([coded]).stream().pipeThrough(new DecompressionStream('gzip')).getReader();
   const out=new Uint8Array(meta.length);
   let count=0;
   for(;;){
    const {done,value}=await src.read();
    if(done)break;
    out.set(value,count);count+=value.length;
   }
   if(count!==meta.length)throw new Error('ファイルの長さが一致しません。 '+id);
   files.set(id,out);
  }
  let loaded=0;
  const total=Object.values(manifest).reduce((n,v)=>n+v.length,0);
  for(const [path,meta] of Object.entries(manifest)){
   await read(path,meta);
   loaded+=meta.length;
   q('progress').value=5+58*loaded/total;
  }
  for(const a of document.querySelectorAll('a[data-local]'))a.href=url(a.dataset.local);
  q('#loading span').textContent='電気街の灯りを準備しています';
  const core=url('./vendor/three.core.min.js');
  function bind(id,dependencies){
   let code=new TextDecoder().decode(take(id));
   for(const [name,alias] of Object.entries(dependencies)){
    if(!code.includes(name))throw new Error('描画データの参照が見つかりません。 '+name);
    code=code.split(name).join(alias);
   }
   return URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
  }
  const engine=bind('./vendor/three.module.min.js',{'./three.core.min.js':core});
  const crowd=bind('./crowd7.js',{'./vendor/three.module.min.js':engine,'./pose7.js':url('./pose7.js')});
  const entry=bind('./walk.js',{'./vendor/three.module.min.js':engine,'./crowd7.js':crowd,
      './motion.js':url('./motion.js'),'./district.js':url('./district.js'),'./city.glsl.js':url('./city.glsl.js')});
  globalThis.__streetBundle={take,url};
  await import(entry);
 }catch(e){fail(e)}
})();
"""

def make(out=DEFAULT):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    inputs={};resources={}
    def read(rel):
        data=(ROOT/rel).read_bytes()
        inputs[rel]=digest(data)
        return data
    def text(rel):
        return read(rel).decode('utf-8')
    def archive(kind):
        # Keep both legal layers separate even in this single-file edition.
        buf=BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for path in sorted((ROOT/'geo'/kind).glob('*')):
                if path.is_file() and path.suffix in ('.md','.json','.py','.txt'):
                    entry=zipfile.ZipInfo(kind+'/'+path.name)
                    entry.compress_type=zipfile.ZIP_DEFLATED
                    z.writestr(entry,read(path.relative_to(ROOT).as_posix()))
        return buf.getvalue()
    launcher=read('preview/serve_tour.py')
    index=text('preview/index.html')
    css=text('preview/night.css')
    licence=text('preview/vendor/LICENSE')
    font=text('docs/PRINT-FONT.txt')
    world=read('art/city.json')
    city=read('art/city.bin')
    data=json.loads(world)
    if max(m['offset']+m['count']*48 for m in data['meshes'])!=len(city):
        raise ValueError('Mixed export versions. Finish the city export first.')
    resources['../art/city.json']=(world,'application/json')
    resources['../art/city.bin']=(city,'application/octet-stream')
    district=read('art/district7.json')
    extra_meshes=read('art/district7.bin')
    end=0
    for mesh in json.loads(district)['meshes']:
        stride=24 if mesh['material']=='Crowd' else 12
        if mesh['offset']!=end or mesh['stride']!=stride:
            raise ValueError('Unexpected district mesh layout: '+mesh['name'])
        end+=mesh['count']*stride*4
    if not end or end!=len(extra_meshes):
        raise ValueError('Finish the district export before packaging the tour.')
    resources['../art/district7.json']=(district,'application/json')
    resources['../art/district7.bin']=(extra_meshes,'application/octet-stream')
    for rel,kind in (('art/front8.json','application/json'),('art/front8.bin','application/octet-stream'),
                     ('Unity/Assets/Winter8/Textures/Front.png','image/png')):
        resources['../'+rel]=(read(rel),kind)
    if digest(resources['../art/front8.bin'][0])!=json.loads(resources['../art/front8.json'][0])['sha']:
        raise ValueError('Rebuild the frontage layer before packaging.')
    for name in ('vendor/three.core.min.js','vendor/three.module.min.js','motion.js','district.js',
                 'city.glsl.js','pose7.js','crowd7.js','walk.js'):
        blob=read('preview/'+name)
        if name=='walk.js':
            blob=local_main(blob.decode('utf-8')).encode('utf-8')
        resources['./'+name]=(blob,'text/javascript')
    tracks=('Night','Street','Rail','Hum','Maid','PC','Discount','Parts')+(('Hall','Platform') if data.get('station_walk') else ())
    for kind,ext,names,mime in [('Textures','png',('Print','Guide','Asphalt'),'image/png'),
                                 ('Audio','wav',tracks,'audio/wav')]:
        for name in names:
            rel=CITY+kind+'/'+name+'.'+ext
            resources['../'+rel]=(read(rel),mime)
    for kind in ('osm','plateau'):
        resources[kind+'.zip']=(archive(kind),'application/zip')
    policy="""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' blob:; style-src 'unsafe-inline'; img-src blob: data:; media-src blob:; connect-src 'none'; object-src 'none'; base-uri 'none'">
<meta name="referrer" content="no-referrer">
<meta http-equiv="x-dns-prefetch-control" content="off">"""
    index=replace_once(index,'<meta charset="utf-8">','<meta charset="utf-8">\n'+policy)
    css+='\n#about details{margin-top:1.25rem}#about summary{cursor:pointer;color:#a9f5ff}#about pre{white-space:pre-wrap;font-size:11px;line-height:1.55}#loading span{max-width:90vw;overflow-wrap:anywhere}'
    index=replace_once(index,'<link rel="stylesheet" href="./night.css">','<style>'+css+'</style>')
    index=replace_once(index,'街区を読み込んでいます','街区を読み込んでいます　／　オフライン版')
    extra="""<h3>地理データを保存</h3>
<p>散策中の通信はありません。原典サイトへのリンクを開くときだけ、インターネット接続が必要です。</p>
<p><a id="osm-database" data-local="osm.zip" download="osm.zip">道路・線路の抽出と加工手順を保存（ODbL 1.0）</a></p>
<p><a id="buildings-database" data-local="plateau.zip" download="plateau.zip">建物データと加工手順を保存（CC BY 4.0）</a></p>
<details><summary>描画ライブラリと書体の利用条件</summary><pre>"""+html.escape(licence)+'\n'+html.escape(font)+"""</pre></details>
"""
    index=replace_once(index,'</dialog>',extra+'</dialog>')
    # The served preview intentionally displays a file-scheme warning. Here all
    # files are in memory, so omit that warning and its external module tag.
    tail=index[index.index('<script>'):]
    if "location.protocol==='file:'" not in tail or '<script type="module" src="./walk.js"></script>' not in tail:
        raise ValueError('Check preview boot tags before repacking')
    index=index[:index.index('<script>')]
    packed={};manifest={}
    for i,(name,(blob,mime)) in enumerate(resources.items()):
        gc=mime not in ('image/png','application/zip')
        payload=gzip.compress(blob,compresslevel=5,mtime=0) if gc else blob
        node='asset-'+str(i)
        packed[node]=b64encode(payload)
        manifest[name]=dict(node=node,mime=mime,length=len(blob),stored=len(payload),gzip=gc,sha256=digest(blob))
    # Only final-write the document when all bytes have been assembled.
    temp=out/(PAGE+'.part')
    with temp.open('wb') as fp:
        fp.write(index.encode('utf-8'))
        fp.write(b'<script id="contents" type="application/json">')
        fp.write(json.dumps(manifest,separators=(',',':')).encode('ascii'))
        fp.write(b'</script>\n')
        for node,encoded in packed.items():
            fp.write(f'<script id="{node}" type="application/octet-stream">'.encode('ascii'))
            fp.write(encoded)
            fp.write(b'</script>\n')
        fp.write(b'<script>');fp.write(BOOT.encode('utf-8'));fp.write(b'</script></body></html>\n')
    for rel,sha in inputs.items():
        if digest((ROOT/rel).read_bytes())!=sha:
            raise RuntimeError('Input changed while packing: '+rel)
    temp.replace(out/PAGE)
    result={'file':PAGE,'bytes':(out/PAGE).stat().st_size,'sha256':digest((out/PAGE).read_bytes()),
            'viewpoints':[view['name'] for view in data['views']],'inputs':inputs,'embedded':manifest}
    (out/'build.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    write_guide(out)
    (out/'serve_tour.py').write_bytes(launcher)
    (out/'Start.cmd').write_text("""@echo off
setlocal
pushd "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python serve_tour.py --open
) else (
  py -3 serve_tour.py --open
)
if errorlevel 1 pause
popd
""",encoding='ascii',newline='\r\n')
    print(PAGE,result['bytes'],result['sha256'],flush=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    make(p.parse_args().out)
