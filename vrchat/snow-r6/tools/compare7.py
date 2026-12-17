"""r7 WebGL comparisons and keyboard/button tests using the packaged preview server.

Requires Pillow, Playwright and Chromium. From the project root run
    python -B tools/compare7.py --out /path/to/empty-folder
Optional --chromium PATH selects an installed Chromium. Output PNGs are the
unaltered browser canvas. ENU coordinates in metres. The fade sequence fixes
the camera and time, moving only the simulated local player's feet. This is
a browser check, not a measurement in Unity, VRChat or a headset.
"""
import argparse
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.parse import urlsplit

from PIL import Image, ImageChops, ImageStat

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'preview'))
from verify import ROOT, launch, local, pixels, press, ready, start_entry, sync_playwright


# Position on ground, look-at in ENU, simulation time. Junction also matches
# the original r6.1 fixed camera reference at 1920 x 1080.
VIEWS = {
    'Station': ((112, -7.8), (72, -13, 5), 18),
    'Junction': ((15, 32), (-13, 42.6, 9.3), 12),
    'Junk': ((-73.94, 177.3), (-73.8, 193.7, 3.61), 18),
    'Avenue': ((12, -16), (4, 22, 9), 18),
    'Exit': ((113, -14.5), (122, -5.7, 4.31), 12),
    'Spawn': ((126, 11.4), (97, 5, 2.7), 18),
    'Crosswalk': ((15, 35), (-12, 46, 5.8), 19.8),
    'Stock': ((-74.3, 172.8), (-74.75, 188.6, 2.65), 18),
    'Door': ((119, -8), (122, 7, 2.3), 16),
    'Boulevard': ((113.76, -7.25), (72, -13, 5), 18),
    'Posters': ((105, -5), (96, -21, 9.3), 12),
    'Crossing': ((15, 32), (-6, 20, 5.1), 18),
    'Southbound': ((-73.8, 192), (-74, 171, 3.4), 14),
    'Kanda': ((-57.42, 148.34), (-60, 169.8, 4.4), 18),
}

DRAW = """([[x,y],[u,v,w],seconds,feet,enabled])=>{
    const floor=check(x,y,0);
    if(!Number.isFinite(floor))throw Error('Camera outside walkable area: '+[x,y]);
    const z=floor+1.6;
    Object.assign(pose,{x,y,z:floor,lift:0,velocity:0,overrideZ:z,
      yaw:Math.atan2(u-x,v-y),pitch:Math.atan2(w-z,Math.hypot(u-x,v-y))});
    if(window.r7Test){r7Test.enabled=enabled;r7Test.feet=feet;}
    frame(null,seconds);
    return {pose:districtProof.player,eye:districtProof.eye,draw:frameInfo,
      rail:districtProof.rail,old:districtProof.walkers,actors:window.r7Test?.actors||[]};
}"""

# Choose a front-facing actor with a clear path to the observer. Rank by
# clearance to other people to avoid attributing a neighbour's fade to them.
PICK = """name=>{
    const list=r7Test.actors, choices=[], L=2.95;
    for(const a of list){
      if(name && name!==a.name)continue;
      if(a.z>.4 || a.z<-.2)continue;
      for(const angle of [0,-.3,.3,-.6,.6,-.9,.9]){
        const cos=Math.cos(a.heading+angle),sin=Math.sin(a.heading+angle);
        const point=d=>[a.x+cos*d,a.y+sin*d];
        const heights=Array.from({length:31},(_,k)=>check(...point(k*L/30),0));
        if(!heights.every(Number.isFinite))continue;
        let gap=Infinity;
        for(const other of [...list,...districtProof.walkers.map(w=>({x:w.xyz[0],y:w.xyz[1]}))]){
          if(other===a)continue;
          const x=other.x-a.x,y=other.y-a.y,t=Math.max(0,Math.min(L,x*cos+y*sin));
          gap=Math.min(gap,Math.hypot(x-cos*t,y-sin*t));
        }
        const score=Math.min(gap,3)-Math.abs(angle)*.5-Math.abs(a.z-heights[30])
          +((a.x>90&&a.x<127)||a.y>170 ? .55 : 0);
        choices.push({score,actor:a,angle,cos,sin,gap,position:point(L),
          target:[a.x,a.y,a.z+.98],floor_range:[Math.min(...heights),Math.max(...heights)]});
      }
    }
    if(!choices.length)throw Error('No clear street actor');
    return choices.sort((a,b)=>b.score-a.score)[0];
}"""


def attach(page, url, report):
    page.add_init_script('window.__tourQA=true')
    page.on('pageerror', lambda e: report['errors'].append(str(e)))
    page.on('console', lambda e: report['errors'].append(e.text) if e.type == 'error' else None)
    page.on('response', lambda r: report['errors'].append(f'{r.status} {r.url}') if r.status >= 400 else None)
    page.on('requestfailed', lambda r: report['errors'].append(f'{r.failure} {r.url}'))
    page.on('request', lambda r: report['external'].append(r.url)
            if r.url.startswith(('http:', 'https:')) and urlsplit(r.url).netloc != urlsplit(url).netloc else None)


def render(page, view, feet=None, enabled=True):
    state = page.evaluate(DRAW, [*view, feet, enabled])
    p = state['pose']
    assert [p['x'], p['y']] == list(view[0])
    assert math.isclose(state['eye'] - p['z'], 1.6)
    assert len(state['old']) == 11
    assert state['draw']['sceneTriangles'] > 0
    return state


def capture(page, out, name, state, report, save=True):
    data = pixels(page)
    image = Image.open(io.BytesIO(data)).convert('RGB')
    assert image.size == (page.viewport_size['width'], page.viewport_size['height'])
    assert sum(ImageStat.Stat(image).stddev) > 6
    digest = sha256(data).hexdigest()
    detail = dict(sha256=digest, size=image.size, bytes=len(data), drawing=state['draw'])
    if save:
        file = out / f'{name}.png'
        file.write_bytes(data)
        assert sha256(file.read_bytes()).hexdigest() == digest
        detail['file'] = file.name
        report['images'][name] = detail
        print(file.name, len(data), digest, flush=True)
    return image, detail


def changed(a, b):
    # Brightness difference above 10/255, suppressing faint bloom and quantisation.
    return sum(ImageChops.difference(a, b).convert('L').histogram()[11:])


def check_views(page, url, out, report, args, write):
    rows = report['views'] = {}
    for name in args.views:
        view = VIEWS[name]
        row = rows[name] = dict(target=view[1], seconds=view[2])
        before = render(page, view, enabled=False)
        old, ref = capture(page, out, name + '-r61', before, report)
        after = render(page, view)
        new, _ = capture(page, out, name + '-r7', after, report)
        for key in ('pose', 'eye', 'rail', 'old'):
            assert before[key] == after[key], (name, key)
        row.update(pose=after['pose'], eye=after['eye'], original_walkers=len(after['old']),
                   changed_pixels=changed(old, new), active_alpha=sum(a['alpha'] > 0 for a in after['actors']))
        assert row['changed_pixels'] > 100, row
        if name == 'Junction' and args.junction_reference:
            source = args.junction_reference.read_bytes()
            row['reference_sha256'] = sha256(source).hexdigest()
            row['reference_byte_identical'] = row['reference_sha256'] == ref['sha256']
            row['reference_pixels_changed'] = changed(old, Image.open(io.BytesIO(source)).convert('RGB'))
        write()

    # Exercise the documented baseline URL independently of the live switch.
    if 'Junction' in args.views:
        ready(page, url + '?still&hide&time=12&r6=1')
        baseline = render(page, VIEWS['Junction'], enabled=False)
        _, reference = capture(page, out, 'query', baseline, report, save=False)
        same = reference['sha256'] == report['images']['Junction-r61']['sha256']
        report['baseline_url'] = dict(same_as_switch=same, sha256=reference['sha256'])
        assert same


def smoothstep(a, b, v):
    x = max(0., min(1., (v - a) / (b - a)))
    return x * x * (3 - 2*x)


def check_fade(page, out, report, args, write):
    selection = page.evaluate(PICK, args.actor)
    a = selection['actor']
    view = (selection['position'], selection['target'], 12)
    print('Fade subject', a, 'gap', selection['gap'], flush=True)
    trace = report['fade'] = dict(selection=selection, samples=[], seconds=view[2])
    crops = {}
    for label, distance in [('265', 2.65), ('200', 2.), ('170', 1.7), ('100', 1.),
                            ('170-return', 1.7), ('265-return', 2.65)]:
        feet = [a['x'] + selection['cos'] * distance, a['y'] + selection['sin'] * distance, a['z']]
        state = render(page, view, feet)
        actor = next(t for t in state['actors'] if t['name'] == a['name'])
        expected = smoothstep(1.06, 2.36, distance)
        assert abs(actor['dist'] - distance) < .001 and abs(actor['alpha'] - expected) < .002, actor
        for key in ('x', 'y', 'z', 'heading'):
            assert a[key] == actor[key]
        assert trace.setdefault('pose', state['pose']) == state['pose']
        frame, info = capture(page, out, 'Fade-' + label, state, report, save=label != '170-return')
        w, h = frame.size
        box = (int(w*.42), int(h*.29), int(w*.58), int(h*.71))
        trace['roi_pixels'] = box
        crops[label] = frame.crop(box)
        sample = dict(label=label, feet=feet, distance=actor['dist'], alpha=actor['alpha'],
                      expected=expected, sha256=info['sha256'])
        if label.endswith('-return'):
            sample['same_as_outbound'] = info['sha256'] == report['images']['Fade-' + label[:3]]['sha256']
            assert sample['same_as_outbound'], sample
        trace['samples'].append(sample)
        write()
    counts = [changed(p, crops['100']) for p in crops.values()]
    trace['roi_pixels_changed_vs_1m'] = counts
    assert counts[0] > counts[1] > counts[2] > counts[3] == 0, counts
    # The following telemetry does not need a full-size canvas.
    viewport = page.viewport_size
    page.set_viewport_size({'width': 640, 'height': 360})
    trace['additional'] = []
    for d, z in [(.9, 0), (0, 8.28), (48, 0), (56.5, 0), (65, 0)]:
        state = render(page, view, [a['x'] + d, a['y'], a['z'] + z])
        actor = next(t for t in state['actors'] if t['name'] == a['name'])
        r = math.hypot(d, z)
        expected = smoothstep(1.06, 2.36, r)*(1-smoothstep(48, 65, r))
        trace['additional'].append(dict(horizontal=d, vertical=z, alpha=actor['alpha'], expected=expected))
        assert abs(actor['alpha'] - expected) < .002, actor
    # No observer override here. The renderer must track the actual camera's
    # grounded position on approach and retreat, not the 1.6 m eye point.
    trace['normal_feet'] = []
    for d in [2.65, 2., 1., .9, 1.7, 2.65]:
        observer = [a['x'] + selection['cos'] * d, a['y'] + selection['sin'] * d]
        state = render(page, [observer, *view[1:]])
        actor = next(t for t in state['actors'] if t['name'] == a['name'])
        r = math.hypot(d, a['z'] - state['pose']['z'])
        expected = smoothstep(1.06, 2.36, r)
        trace['normal_feet'].append(dict(feet=[*observer, state['pose']['z']], distance=actor['dist'],
                                         alpha=actor['alpha'], expected=expected))
        assert abs(actor['dist'] - r) < .001 and abs(actor['alpha'] - expected) < .002, actor
    page.set_viewport_size(viewport)
    page.wait_for_function('document.getElementById("street").width===innerWidth')
    write()


def check_controls(browser, url, report, write):
    page = browser.new_page(viewport={'width': 1366, 'height': 768}, device_scale_factor=.5)
    attach(page, url, report)
    start_entry(page, url, True)
    assert page.url == url

    def tick():
        page.clock.fast_forward(100)
        return page.evaluate("""()=>({density:r7Test.density, label:document.querySelector('#density').innerText,
             active:r7Test.actors.filter(a=>a.alpha>0).length, walkers:districtProof.walkers.length,
             player:districtProof.player, eye:districtProof.eye, location:document.querySelector('#location').innerText})""")

    data = report['controls'] = dict(density=[tick()])
    for action in ('button', 'keyboard', 'button'):
        if action == 'keyboard':
            page.keyboard.press('c')
        else:
            press(page, page.locator('#density'))
        data['density'].append(tick())
    states = data['density']
    assert [s['density'] for s in states] == [1, .5, 0, 1], states
    assert all(s['walkers'] == 11 for s in states)
    assert states[0]['active'] > states[1]['active'] > states[2]['active'] == 0 and states[3]['active'] > 0
    write()
    page.keyboard.press('Space')
    frames = [tick() for _ in range(8)]
    rise = data['jump_100ms_m'] = [round(s['eye'] - states[0]['eye'], 5) for s in frames]
    assert .44 < max(rise) < .48 and abs(rise[-1]) < .01 and frames[-1]['player']['lift'] == 0, rise
    page.keyboard.down('w')
    walk = [tick()['player'] for _ in range(5)]
    page.keyboard.up('w')
    data['walk_m'] = math.dist([states[0]['player'][k] for k in 'xy'], [walk[-1][k] for k in 'xy'])
    assert data['walk_m'] > .5
    data['locations'] = []
    for key in ('0', 'j', 'r'):
        page.keyboard.press(key)
        data['locations'].append(tick()['location'])
    assert len(set(data['locations'])) == 3
    press(page, page.locator('#help'))
    assert page.locator('#about').is_visible()
    source = data['sources'] = page.locator('#sources').inner_text()
    assert 'PLATEAU' in source and 'OpenStreetMap' in page.locator('#about').inner_text()
    page.keyboard.press('Escape')
    page.close()
    write()


def check_mobile(browser, url, out, report):
    page = browser.new_page(viewport={'width': 375, 'height': 812}, is_mobile=True, has_touch=True)
    attach(page, url, report)
    start_entry(page, url, True)
    page.clock.fast_forward(100)
    data = report['touch'] = dict(css_px=[375, 812], density=[], rectangles={})
    file = out / 'Mobile.png'
    page.screenshot(path=file, timeout=180000)
    data['file'] = file.name
    data['sha256'] = sha256(file.read_bytes()).hexdigest()
    for i in range(4):
        if i:
            press(page, page.locator('#density'), True)
        data['density'].append(page.evaluate('r7Test.density'))
    assert data['density'] == [1, .5, 0, 1]
    # #stops is one horizontal scroller. Check the currently selected page
    # after each tap, including all 23 stops over the four pages.
    for category in ('city', 'terminal', 'junk', 'shops'):
        press(page, page.locator('#'+category+'-tab'), True)
        rects = page.evaluate("""area=>[...document.querySelectorAll(
          '#identity,#controls button,#areas button,#stops button,#pad,#jump'
        )].filter(el=>el.getClientRects().length&&(!el.dataset.area||el.dataset.area===area)).map(el=>{
          const r=el.getBoundingClientRect(),mid=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
          return {name:el.id||el.textContent,left:r.left,right:r.right,top:r.top,bottom:r.bottom,
            fits:r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight&&el.scrollWidth<=el.clientWidth,
            clickable:el.id==='identity'||el.contains(mid)};
        })""", 'north' if category == 'junk' else category)
        data['rectangles'][category] = rects
    assert sum(r['name'][0].isdigit() for rows in data['rectangles'].values() for r in rows) == 23
    problems = data['problems'] = [r for rects in data['rectangles'].values() for r in rects
                                    if not r['fits'] or not r['clickable']]
    page.close()
    assert not problems, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--chromium', default=shutil.which('chromium'))
    parser.add_argument('--mode', choices=['all', 'fade', 'views', 'controls', 'mobile'], default='all')
    parser.add_argument('--views', choices=list(VIEWS), nargs='+', default=list(VIEWS)[:9])
    parser.add_argument('--width', type=int, choices=[960, 1600, 1920], default=1920)
    parser.add_argument('--actor', help='Select a named crowd actor instead of ranking by clearance')
    parser.add_argument('--junction-reference', type=Path, help='Optional r6.1 Junction.png from the same renderer')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = dict(scope='Local WebGL preview, no headset or Unity measurements.', images={}, errors=[],
                  external=[], status='INCOMPLETE')
    dest = out / f'qa-{args.mode}.json'

    def write():
        dest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    server, url = local()
    try:
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            os.environ.update(TMPDIR=tmp, XDG_CACHE_HOME=tmp)
            with sync_playwright() as pw:
                browser = launch(pw, args.chromium)
                report['chromium'] = browser.version
                if args.mode not in ('controls', 'mobile'):
                    page = browser.new_page(viewport={'width': args.width, 'height': args.width * 9 // 16})
                    attach(page, url, report)
                    ready(page, url + '?still&hide&time=12&r7=1')
                    report['walkable_spawn_floors'] = page.evaluate(
                        'points=>points.map(([x,y,z])=>check(x,y,z))', json.loads((ROOT/'art/city.json').read_bytes())['spawns'])
                    assert len(report['walkable_spawn_floors']) >= 4 and None not in report['walkable_spawn_floors']
                    if args.mode in ('all', 'fade'):
                        check_fade(page, out, report, args, write)
                    if args.mode in ('all', 'views'):
                        check_views(page, url, out, report, args, write)
                    page.close()
                if args.mode in ('all', 'controls'):
                    check_controls(browser, url, report, write)
                if args.mode in ('all', 'mobile'):
                    check_mobile(browser, url, out, report)
                browser.close()
        assert not report['errors'] and not report['external'], (report['errors'], report['external'])
        report['status'] = 'PASS'
    finally:
        server.shutdown()
        server.server_close()
        write()
    print(report['status'], dest, flush=True)


if __name__ == '__main__':
    main()
