"""Paired WebGL comparisons of the street facades at the ordinary preview URL.

Run python -B tools/compare8.py --out shots --sheet for a quick look.
For full size, omit --sheet. Requires Playwright, Chromium and Pillow.
Both versions use the same simulation time, 60 degree vertical field of view,
1.6 m eye height above the walkable surface, crowd and snow. ENU metres.
"""
import argparse
import base64
import contextlib
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from urllib.parse import urlsplit

from PIL import Image, ImageChops, ImageStat

sys.dont_write_bytecode = True
from compare7 import VIEWS as PREVIOUS, attach, render
from verify import ROOT, launch, local, pixels, ready, sync_playwright


# Each entry is (position on ground, absolute look-at, scene time in seconds).
# Inherited views below can also be checked against independently archived PNGs.
VIEWS = {
    'North': ((5, -22), (7.4, 13.7, 10.7), 18),
    'Arcade': ((10, -6.4), (-12.8, 6.2, 9.5), 12),
    'East': ((3, 51), (27.4, 65.8, 11.3), 12),
    'Hobby': ((73, -6.7), (69.76, -24.19, 9.9), 12),
    'Towers': ((16, 42), (-9.6, 59, 10.6), 13),
    'Station': ((112, -7.8), (80, -1.1, 8.4), 18),
    'Gate': ((109, -18), (84, -3.7, 7.2), 13),
    'Entry': ((-73.5, 171.1), (-72.6, 184.6, 4.4), 11),
    'ArcadeNear': ((-3, -1), (-13.1, 9.3, 5.8), 14),
    'Structure': ((6, -7), (-12.8, 9.7, 12.8), 15),
    'EastNear': ((16, 54), (27, 62.8, 6.2), 12),
    'West': ((19, 54), (-9, 48, 10.9), 12),
    'EastGate': ((-1, -4), (24.2, 6.2, 9.3), 15),
    'High': ((59, -7), (70, -24, 15), 12),
    'South': ((9.6, 25.5), (2, -15.4, 11.8), 18),
    'Food': ((-71.7, 175.2), (-78, 183.4, 3.65), 14),
    'Showcase': ((-75.3, 176.2), (-69.1, 179.6, 3.1), 13),
    'Underpass': ((3.5, 35.4), (20, 21, 7.9), 18),
    'GameTower': ((9, -20.4), (-14.8, -11.3, 12.1), 14),
    'Depot': ((10, 68.8), (29.3, 87.8, 12.6), 12),
    'Lane': ((-73, 169.4), (-73.3, 187, 4.8), 18),
    'Workshop': ((78, -11), (66.7, -24.1, 5.45), 12),
    'Canopy': ((61, -8), (37.4, -2.3, 6.1), 13),
    'Red': ((-3.8, -6.5), (-12, 2.6, 3.7), 15),
    'Approach': ((16, 137), (36, 174, 10.8), 15),
    'ApproachWide': ((14.4, 137.2), (27.2, 173.8, 9.6), 15),
    'NorthCorner': ((16.9, 146), (35, 174.2, 10.8), 14),
    'NorthEast': ((23.2, 144.7), (34.6, 173.6, 8.6), 12),
    'NorthWest': ((13.4, 144.7), (3.5, 173.6, 8.6), 12),
    'Gantry': ((4.8, -27.9), (-1.2, -67.6, 5.8), 13),
    'StationNorth': ((104, 25.6), (81, 41, 5.6), 12),
    'Passage': ((78, 24), (65, 42.4, 7.8), 15),
    'Kiosk': ((71, 25), (94, 38.6, 6.7), 18),
    'Market': ((97.8, -16.1), (86.8, -3.3, 9.2), 17),
    'Escalator': ((20.4, 145.5), (38.3, 160.8, 10.5), 12),
    'Showroom': ((23, 150), (47.4, 157.9, 11.4), 15),
}
INHERITED = ['Junction', 'Crosswalk', 'Boulevard', 'Junk', 'Stock', 'Avenue']
VIEWS.update({name: PREVIOUS[name] for name in INHERITED})
DEFAULT = ['North', 'Arcade', 'East', 'Crosswalk', 'Approach', 'NorthWest',
           'Gate', 'StationNorth', 'Hobby', 'Lane', 'Entry', 'Junk']
TITLES = {
    'North': '中央通りから高架を望む', 'Arcade': '西側のゲーム街', 'East': '東側のビル群',
    'Hobby': '駅前のホビー売場', 'Towers': '中央通り西側', 'Station': '電気街口から',
    'Gate': '駅前の店舗', 'Entry': 'ジャンク通り入口', 'Junction': '高架脇の交差点',
    'Crosswalk': '横断歩道', 'Boulevard': '自販機のある歩道', 'Junk': 'ジャンク通り',
    'Stock': '店頭のワゴン', 'Avenue': '高架の南側', 'Food': '路地裏の食堂',
    'Showcase': '趣味の売場', 'ArcadeNear': '軒先の奥行き', 'EastNear': '東側の歩道',
    'Structure': '高架と壁面', 'West': '西側のビル群', 'EastGate': '東側の交差点',
    'GameTower': '交差点のゲームビル', 'Depot': '北側の電気店', 'Lane': '裏通りの軒先',
    'Workshop': 'ホビー売場の入口', 'Canopy': '駅前のアーケード', 'Red': 'ゲーム街の店頭',
    'High': '駅前の大判広告', 'South': '高架から南へ', 'Underpass': '高架下',
    'Approach': '中央通り北の交差点へ', 'ApproachWide': '中央通りを北へ',
    'NorthCorner': '北の交差点', 'NorthEast': '北側の交差点の東角',
    'NorthWest': '北側の交差点の西角', 'Gantry': '南側の道路標識',
    'StationNorth': '駅北側の店舗', 'Passage': '駅北側の通路',
    'Kiosk': '高架沿いの軒先', 'Market': '駅前の売場案内',
    'Escalator': '角のエスカレーター', 'Showroom': '電器店のショーウィンドウ',
}


def arguments(parser):
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--chromium', default=shutil.which('chromium'))
    parser.add_argument('--mesa', action='store_true',
                        help='Linux headless ANGLE with Mesa llvmpipe if installed')
    return parser


def fingerprint():
    files = ['preview/' + name for name in ('walk.js', 'city.glsl.js', 'district.js',
             'motion.js', 'crowd7.js', 'pose7.js', 'index.html', 'night.css',
             'vendor/three.module.min.js', 'vendor/three.core.min.js')]
    files += ['art/' + name + ext for name in ('city', 'district7', 'front8') for ext in ('.json', '.bin')]
    files += ['Unity/Assets/City/Textures/' + name + '.png' for name in ('Print', 'Asphalt', 'Guide')]
    files.append('Unity/Assets/Winter8/Textures/Front.png')
    return {name: sha256((ROOT/name).read_bytes()).hexdigest() for name in files}


def write(report, out):
    tmp = out.with_suffix('.tmp')
    tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    tmp.replace(out)


@contextlib.contextmanager
def session(args, report, report_path):
    args.out.mkdir(parents=True, exist_ok=True)
    report.update(status='INCOMPLETE', errors=[], external=[], renderer={}, inputs=fingerprint(),
                  scope='Browser preview via local preview/serve.py. No Unity or headset timing.')
    server, url = local()
    try:
        with tempfile.TemporaryDirectory(dir=args.out.resolve()) as scratch:
            os.environ.update(TMPDIR=scratch, XDG_CACHE_HOME=scratch)
            with sync_playwright() as pw:
                if args.mesa:
                    browser = pw.chromium.launch(
                        executable_path=args.chromium,
                        args=['--use-gl=angle', '--use-angle=gl-egl', '--enable-webgl',
                              '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--disable-vulkan'],
                        env=dict(os.environ, EGL_PLATFORM='surfaceless', LIBGL_ALWAYS_SOFTWARE='1',
                                 LP_NUM_THREADS='4'))
                else:
                    browser = launch(pw, args.chromium)
                report['chromium'] = browser.version
                try:
                    yield browser, url
                finally:
                    browser.close()
        assert not report['errors'] and not report['external'], (report['errors'], report['external'])
        assert report['inputs'] == fingerprint(), 'Renderer inputs changed during capture'
        report['status'] = 'PASS'
    finally:
        server.shutdown()
        server.server_close()
        write(report, report_path)


def open_world(browser, url, width, version, report):
    page = browser.new_page(viewport={'width': width, 'height': width*9//16})
    attach(page, url, report)
    requested = set()
    page.on('request', lambda req: requested.add(urlsplit(req.url).path))
    suffix = '?still&hide&time=12' + ('&r7=1' if version == 'r7' else '')
    ready(page, url + suffix)
    assert page.url == url + suffix
    info = page.evaluate("""()=>{
        const gl=document.querySelector('#street').getContext('webgl2');
        const ext=gl.getExtension('WEBGL_debug_renderer_info');
        return {renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'WebGL2',
          enabled:r8QA.enabled,stats:r8QA.stats,street:r7Test.enabled,density:r7Test.density,
          people:r7Test.actors.length,prior:districtProof.walkers.length};
    }""")
    info['query'] = suffix
    assert info['enabled'] == (version == 'r8') and info['density'] == 1 and info['street']
    assert info['people'] == len(json.loads((ROOT/'art/district7.json').read_bytes())['actors'])
    assert info['people'] > 0 and info['prior'] == 11
    for path in ['/art/front8.json', '/art/front8.bin', '/Unity/Assets/Winter8/Textures/Front.png']:
        assert (path in requested) == (version == 'r8'), (path, requested)
    report['renderer'][version] = info
    print(version, info['renderer'], flush=True)
    return page


def scene_state(state):
    # Compare every actor, train motion, pose and eye height between the two tabs.
    row = {key: state[key] for key in ('pose', 'eye', 'rail', 'old', 'actors')}
    return sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


def near_people(state):
    p = state['pose']
    near = []
    for a in state['actors']:
        if a['dist'] >= 2.36 or a['alpha'] == 0:
            continue
        yaw = math.atan2(a['x']-p['x'], a['y']-p['y'])
        if abs(math.remainder(yaw-p['yaw'], 2*math.pi)) < 1.:
            near.append([a['name'], round(a['dist'], 3)])
    return near


def read_frame(page, use_jpeg):
    if not use_jpeg:
        return pixels(page)
    data = page.evaluate('document.querySelector("#street").toDataURL("image/jpeg",.965).split(",")[1]')
    return base64.b64decode(data)


# Contact sheet only. No compositing in individual comparisons or movie frames.
LAYOUT = """async ([data,w])=>{
    const h=w*9/16, scale=w/640, gap=8*scale, top=58*scale;
    const c=document.createElement('canvas'), m=22*scale, row=h+45*scale;
    c.width=2*w+gap+2*m;c.height=top+data.length*row+69*scale;
    const g=c.getContext('2d');g.fillStyle='#101621';g.fillRect(0,0,c.width,c.height);
    function text(label,x,y,size,color='#edf2fd'){
        g.fillStyle=color;g.font=(size*scale)+'px "Noto Sans CJK JP", sans-serif';
        g.fillText(label,x,y);
    }
    text('r7',m,38*scale,28);text('r8',m+w+gap,38*scale,28,'#ffd8a5');
    for(const [i,[name,a,b]] of data.entries()){
        const dy=top+row*i;
        for(const [k,j] of [a,b].entries()){
            const img=new Image();img.src='data:image/jpeg;base64,'+j;await img.decode();
            g.drawImage(img,m+k*(w+gap),dy,w,h);
        }
        text(name,m,dy+h+28*scale,19);
    }
    const y=top+row*data.length;
    text('© OpenStreetMap contributors   ·   openstreetmap.org/copyright   ·   ODbL 1.0',m,y+21*scale,15,'#b1c4d8');
    text('3D都市モデル（Project PLATEAU）千代田区（2025年度） ／ 東京都・国土交通省都市局　建築物モデルを加工　CC BY 4.0',m,y+46*scale,15,'#b1c4d8');
    return c.toDataURL('image/jpeg',.94).split(',')[1];
}"""


def stills(args):
    t0 = time.monotonic()
    out = args.out
    report_path = out/'comparison.json'
    report = dict(views={}, sheets={}, width=args.width, eye_height_m=1.6, vfov_deg=60)
    with session(args, report, report_path) as (browser, url):
        pages = {v: open_world(browser, url, args.width, v, report) for v in ('r7', 'r8')}
        assert report['renderer']['r7']['renderer'] == report['renderer']['r8']['renderer']
        if args.sheet:
            sheet = browser.new_page()
            rows = []
        for index, name in enumerate(args.views):
            view = VIEWS[name]
            row = dict(target=view[1], seconds=view[2])
            frames = []
            cells = []
            for version, page in pages.items():
                state = render(page, view)
                key = scene_state(state)
                assert row.setdefault('scene_sha256', key) == key, name
                row.update(pose=state['pose'], eye=state['eye'], nearby=near_people(state))
                raw = read_frame(page, args.sheet)
                picture = Image.open(io.BytesIO(raw)).convert('RGB')
                assert picture.size == (args.width, args.width * 9 // 16)
                assert sum(ImageStat.Stat(picture).stddev) > 20
                frames.append(picture)
                dest = out/(name+'-'+version+('.jpg' if args.sheet else '.png'))
                dest.write_bytes(raw)
                digest = sha256(raw).hexdigest()
                assert digest == sha256(dest.read_bytes()).hexdigest()
                row[version] = dict(drawing=state['draw'], sha256=digest,
                                    bytes=len(raw), file=dest.name)
                if args.sheet:
                    cells.append(base64.b64encode(raw).decode('ascii'))
                if args.previous and version == 'r7' and name in INHERITED:
                    prior = args.previous/dest.name
                    if not prior.is_file():
                        prior = args.previous/'wide'/dest.name
                    if prior.is_file():
                        reference = sha256(prior.read_bytes()).hexdigest()
                        row['archive'] = dict(sha256=reference, byte_identical=reference == digest)
            delta = ImageChops.difference(*frames).convert('L').histogram()
            row['changed_over_10'] = sum(delta[11:])
            report['views'][name] = row
            print(round(time.monotonic()-t0,1), name, row['changed_over_10'], row['nearby'], flush=True)
            if args.sheet:
                rows.append([TITLES[name], *cells])
                if len(rows) == 3 or index+1 == len(args.views):
                    dest = out/f'Pair-{index//3+1:02}.jpg'
                    data = base64.b64decode(sheet.evaluate(LAYOUT, [rows, args.width]))
                    dest.write_bytes(data)
                    report['sheets'][dest.name] = dict(sha256=sha256(data).hexdigest(),
                                                       views=args.views[index//3*3:index+1])
                    rows = []
                    print(dest.name, flush=True)
            write(report, report_path)
        for page in pages.values():
            page.close()
        assert any(s['changed_over_10'] > 100 for s in report['views'].values())
    print('PASS', report_path, flush=True)


if __name__ == '__main__':
    parser = arguments(argparse.ArgumentParser(description=__doc__))
    parser.add_argument('--views', nargs='+', default=DEFAULT, choices=list(VIEWS))
    parser.add_argument('--width', type=int, choices=[480, 640, 800, 960, 1280, 1600, 1920])
    parser.add_argument('--sheet', action='store_true', help='Fast paired JPEG review, three views per page')
    parser.add_argument('--previous', type=Path, help='Optional directory of r7 reference captures')
    options = parser.parse_args()
    options.width = options.width or (640 if options.sheet else 1920)
    stills(options)
