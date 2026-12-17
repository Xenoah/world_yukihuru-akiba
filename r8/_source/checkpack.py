#!/usr/bin/env python3
"""Run: python checkpack.py /path/to/r8/walk /path/to/packed-report.json"""
import contextlib, json, sys, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
manifest=json.loads(Path(sys.argv[2]).read_text())['files']
prefix='/world_yukihuru-akiba/r8/walk/'

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def translate_path(self,path):
        rel=urlsplit(path).path
        if not rel.startswith(prefix): return str(root/'missing')
        f=(root/rel.removeprefix(prefix)).resolve()
        return str(f) if f.is_relative_to(root) else str(root/'missing')

with ThreadingHTTPServer(('127.0.0.1',0), Handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base='http://127.0.0.1:'+str(server.server_port)+prefix
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--disable-dev-shm-usage'])
    page=browser.new_page()
    print(browser.version)
    page.goto(base+'packed.js')
    for stem in ('city','district7','front8'):
        checked=page.evaluate("""async stem => {
            const {loadFile}=await import('./packed.js');
            const t=performance.now(), seq=[];
            const [data,meta]=await Promise.all([loadFile('../art/'+stem+'.bin',true,p=>seq.push(p)),loadFile('../art/'+stem+'.json')]);
            if (!seq.every((v,i)=>v>0 && (!i||v>seq[i-1])) || seq.at(-1)!==1) throw Error('progress');
            const ms=performance.now()-t;
            const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),v=>v.toString(16).padStart(2,'0')).join('');
            const last=meta.meshes.at(-1);
            if(last.offset+last.count*(last.stride||12)*4!==data.byteLength)throw Error('metadata');
            return {ms,sha,size:data.byteLength,slabs:seq.length}
        }""",stem)
        print(stem,checked,flush=True)
        f=manifest[stem+'.dat']
        assert checked['sha']==f['raw_sha256'] and checked['size']==f['raw_bytes']
    names=[s.split('.')[0] for s in manifest if s.endswith('.flac')]
    results=page.evaluate("""async names=>{
        const {loadFile}=await import('./packed.js');
        const ctx=new AudioContext({sampleRate:32000});
        const sizes=[];
        for(const stem of names){
            const data=await loadFile('../Unity/Assets/City/Audio/'+stem+'.wav',true);
            const audio=await ctx.decodeAudioData(data);
            sizes.push([audio.sampleRate,audio.numberOfChannels,audio.length]);
        }
        await ctx.close();
        return sizes;
    }""",names)
    print(dict(zip(names,results)))
    for stem,res in zip(names,results):
        f=manifest[stem+'.flac']
        assert [f['rate'],f['channels'],f['samples']]==res
    for touch in (False,True):
        p=browser.new_page(is_mobile=touch,has_touch=touch)
        p.goto(base+'packed.js')
        images=p.evaluate("""async ()=>{
            const {textureURL}=await import('./packed.js');
            const result={};
            for (const stem of ['Print','Front','Guide','Asphalt']) {
                const img=new Image();
                img.src=textureURL('../Unity/Assets/'+(stem==='Front'?'Winter8':'City')+'/Textures/'+stem+'.png');
                await img.decode();
                result[img.src.split('/').pop()]=[img.naturalWidth,img.naturalHeight];
            }
            return result;
        }""")
        print('touch',touch,images)
        for name,dims in images.items():
            assert touch==name.endswith('-s.webp') and dims==manifest[name]['size']
        p.close()
    for reason in ('404','truncated','gzipcrc'):
        def onroute(route):
            if reason=='404': route.fulfill(status=404)
            else:
                data=(root/'data/district7.dat').read_bytes()
                route.fulfill(body=(data[:-63] if reason=='truncated' else data[:-8]+bytes(8)),content_type='application/octet-stream')
        page.route('**/data/district7.dat',onroute)
        status=page.evaluate("""async()=>{const {loadFile}=await import('./packed.js');try{await loadFile('../art/district7.bin',true);return 'success'}catch(e){return String(e)}}""")
        page.unroute('**/data/district7.dat',onroute)
        print(reason,status)
        assert status!='success'
    browser.close()
    server.shutdown()
print('PASS')
