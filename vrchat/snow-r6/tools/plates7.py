"""Lay out paired WebGL captures as five phone-sized Japanese comparison plates."""
from base64 import b64encode
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse,shutil

VIEWS=[
 ('Exit','電気街口','軒下の雪の結晶と、改札から歩き出す人たち。'),
 ('Boulevard','駅前の歩道','マフラーや手提げの色を変え、歩く人と待つ人を分けました。'),
 ('Crosswalk','中央通り','両側の歩道を行き交い、時間をずらして横断歩道へ。'),
 ('Junk','ジャンク通り','低い袖看板の下で棚をのぞく人。その脇を抜ける人。'),
 ('Fade','すれ違う距離','カメラと時刻を固定し、足元の距離だけを変えました。')]
STYLE="""
*{box-sizing:border-box;margin:0}
body{background:#0b1728;color:#eff5ff;width:1360px;padding:35px 40px 30px;
font:500 27px/1.55 'Noto Sans CJK JP',sans-serif;letter-spacing:.02em}
header,aside,label{display:flex;align-items:center;justify-content:space-between}
header{border-bottom:1px solid #516374;padding-bottom:17px;color:#b9d1df;
font-size:25px;font-weight:600;letter-spacing:.11em}
header b{color:#ffd795;font:700 27px 'DejaVu Sans',sans-serif;letter-spacing:.14em}
aside{height:107px}
h1{font:700 49px 'Noto Serif CJK JP',serif;letter-spacing:.035em}
aside p{color:#e0eaf4;font-size:26px}
figure{position:relative;margin-bottom:20px;background:#112238}
figure img{width:1280px;height:720px;display:block}
figcaption{position:absolute;left:0;top:0;background:#0a1728f5;border-left:7px solid #a1bfd7;
font:600 26px 'Noto Sans CJK JP';padding:10px 22px 11px;letter-spacing:.035em}
.new{color:#ffdba5;border-left-color:#ffc16c}
section{display:grid;grid-template-columns:1fr 1fr;column-gap:16px}
section img{width:632px;height:646px;object-fit:cover}
label{font-size:26px;padding:12px 20px;font-weight:600;background:#132a40}
label b{color:#ffda9a;font-size:29px}
address{font:500 25px 'Noto Sans CJK JP';margin-bottom:15px;color:#fff1db}
footer{font:400 21px/1.55 'Noto Sans CJK JP';color:#b6cbd9;letter-spacing:.03em}
"""
def make(src,out,chrome):
    out.mkdir(exist_ok=True,parents=True)
    def pic(key):
        f=src/(key+'.png')
        if not f.is_file():f=src/'wide'/f.name
        return '<img src="data:image/png;base64,'+b64encode(f.read_bytes()).decode()+'">'
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=chrome,args=['--disable-dev-shm-usage'])
        page=b.new_page(viewport={'width':1360,'height':800},device_scale_factor=1)
        for i,(key,title,desc) in enumerate(VIEWS,1):
            top=f"""<!doctype html><html lang="ja"><meta charset="UTF-8"><style>{STYLE}</style>
            <header>雪降る秋葉原　／　AIとつくった冬の夜<b>R7　·　0{i} / 05</b></header>
            <aside><h1>{title}</h1><p>{desc}</p></aside>"""
            if key=='Fade':
                body='<section>'
                for d,cap in [('265','通常表示'),('200','近づく'),('170','半分ほど残る'),('100','完全に消える')]:
                    body+=f'<figure>{pic("Fade-"+d)}<label><b>{int(d)/100:.2f} m</b>{cap}</label></figure>'
                body+='</section><address>離れて 1.70 m、2.65 m に戻ると、近づいたときと同じ画像に復帰しました。</address>'
                note='WebGL 実画面の中央部を同じ範囲で表示。足元は検査用の模擬位置です。'
            else:
                body=f'<figure>{pic(key+"-r61")}<figcaption>r6.1</figcaption></figure>'
                body+=f'<figure>{pic(key+"-r7")}<figcaption class="new">r7</figcaption></figure>'
                note='同じ視点・同じ時刻で比較した WebGL 実画面。店舗・人物・駅の意匠は創作です。'
            end=f"""<footer>{note}<br>
            道路・線路　© OpenStreetMap contributors　openstreetmap.org/copyright　ODbL 1.0<br>
            建物　3D都市モデル（Project PLATEAU）千代田区（2025年度）／ 東京都・国土交通省都市局　加工　CC BY 4.0</footer></html>"""
            page.set_content(top+body+end)
            page.evaluate('async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))}')
            assert page.evaluate("document.body.scrollWidth===1360 && [...document.images].every(i=>i.naturalWidth>=1600)")
            path=out/('Akihabara-r7-'+key+'.png')
            page.screenshot(path=str(path),full_page=True)
            print(path.name,path.stat().st_size,flush=True)
        b.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--chromium',default=shutil.which('chromium'))
    args=p.parse_args()
    make(args.src,args.out,args.chromium)
