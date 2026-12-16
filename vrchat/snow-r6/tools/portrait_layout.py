"""Output coordinates in the existing 4096px atlas. No new material pass."""
from pathlib import Path
import os,subprocess,tempfile,shutil,hashlib,re
from xml.etree import ElementTree
from PIL import Image,ImageOps
ROOT=Path(__file__).resolve().parent/'posters'
ART=['winter','cafe','parts','music','photo']
REGIONS=[(3392,1024,704,416),(3072,1024,320,512),(3072,1536,320,512),
         (3392,1440,352,352),(3744,1440,352,352),(3392,1792,704,256)]
def draw(svg,size):
    raw=svg.read_bytes()
    assert b'<!DOCTYPE' not in raw and b'<!ENTITY' not in raw
    for element in ElementTree.fromstring(raw).iter():
        assert element.tag.split('}')[-1] not in ['script','text','foreignObject','image','a','style']
        for k,v in element.attrib.items():
            if k.split('}')[-1]=='href':assert v.startswith('#')
            if 'url(' in v:assert not re.search(r'url\((?!#)',v)
    ink=os.getenv('INKSCAPE') or shutil.which('inkscape')
    if not ink:raise RuntimeError('Inkscape 1.4 required for --media. Set INKSCAPE to the executable.')
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td)/'panel.png'
        env=dict(os.environ,INKSCAPE_PROFILE_DIR=td,XDG_CACHE_HOME=td)
        subprocess.run([ink,str(svg),'--export-area-page','--export-background=#222038','--export-background-opacity=1',
                        '--export-width='+str(size[0]*3),'--export-filename='+str(dest)],check=True,env=env)
        with Image.open(dest) as im:
            return ImageOps.fit(im.convert('RGB'),size,Image.Resampling.LANCZOS)
def paste(sheet,manifest):
    # Preserve the full vertical sampling and 8px independent edge bleed on each blade.
    # Only the 16 narrow projecting blades change horizontal sampling (256 to 192px).
    src=sheet.crop((0,1024,4096,2048))
    def border(im):
        w,h=im.size
        im.paste(im.crop((0,0,1,h)).resize((8,h)),(0,0))
        im.paste(im.crop((w-1,0,w,h)).resize((8,h)),(w-8,0))
    for i in range(16):
        im=src.crop((i*256,0,(i+1)*256,1024)).resize((192,1024),Image.Resampling.LANCZOS)
        border(im)
        sheet.paste(im,(i*192,1024))
        manifest['V'+str(i)].update(x=i*192,w=192)
    for i,name in enumerate(ART):
        x,y,w,h=REGIONS[i]
        file=ROOT/(name+'.svg')
        im=draw(file,(w-16,h-16))
        block=ImageOps.expand(im,8)
        block.paste(im.crop((0,0,w-16,1)).resize((w-16,8)),(8,0))
        block.paste(im.crop((0,h-17,w-16,h-16)).resize((w-16,8)),(8,h-8))
        for c,p in [(8,0),(w-9,w-8)]:
            block.paste(block.crop((c,0,c+1,h)).resize((8,h)),(p,0))
        sheet.paste(block,(x,y))
        manifest['A'+str(i)]=dict(x=x,y=y,w=w,h=h,strings=[],art=name,svg_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
