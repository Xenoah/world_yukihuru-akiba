"""Exercise tabs and check the interactive rectangles at touch screen sizes."""
from pathlib import Path
import argparse,hashlib,json
from verify import local,launch,start_entry,press,sync_playwright,ROOT

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--chromium')
parser.add_argument('--out',type=Path,default=ROOT/'preview/checks')
args=parser.parse_args()
report={'test':'Chromium touch emulation. CSS coordinates with browser time stepped. No physical device test.',
 'inputs':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['art/city.json','preview/night.css','preview/index.html','preview/walk.js']},'touch_layouts':[]}
args.out.mkdir(parents=True,exist_ok=True)
server,url=local()
with sync_playwright() as pw:
 b=launch(pw,args.chromium)
 p=b.new_page(viewport={'width':390,'height':820},device_scale_factor=.25,is_mobile=True,has_touch=True)
 start_entry(p,url,True)
 for w,h in [(320,568),(355,568),(390,820),(480,320),(640,360),(660,388),(680,330),(681,340),(720,410),(850,490),(940,536),(1024,750),(1280,720)]:
  p.set_viewport_size({'width':w,'height':h})
  p.clock.fast_forward(80)
  row={'css_px':[w,h],'tested_stops':0}
  for area,idx in enumerate([[0,9],[9,15],[15,20],[20,23]]):
   press(p,p.locator('#areas button').nth(area),True)
   result=p.evaluate("""([a,b])=>{
    const st=Array.from(document.querySelectorAll('#stops button')).slice(a,b);
    const fail=st.filter(btn=>{const r=btn.getBoundingClientRect();return !btn.contains(document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2))||btn.scrollWidth>btn.clientWidth});
    const pad=document.getElementById('pad').getBoundingClientRect(),footer=document.querySelector('footer').getBoundingClientRect(),mp=document.querySelector('#journey').getBoundingClientRect();
    return {failed:fail.map(b=>b.textContent),spacing:footer.top-pad.bottom,
     clear:mp.bottom<footer.top&&document.documentElement.scrollWidth<=innerWidth,count:st.length};
   }""",idx)
   assert result['clear'] and result['spacing']>0 and not result['failed'],(w,h,area,result)
   row['tested_stops']+=result['count']
   row['pad_clearance_css_px']=round(result['spacing'],2)
  assert row['tested_stops']==23
  report['touch_layouts'].append(row)
 p.close()
 p=b.new_page(viewport={'width':390,'height':820},has_touch=True,is_mobile=True)
 start_entry(p,url,True)
 press(p,p.locator('#junk-tab'),True)
 press(p,p.locator('#stops button').nth(15),True)
 p.clock.fast_forward(80)
 assert p.locator('#location').inner_text()=='旧終点'
 p.mouse.move(246,365);p.mouse.down();p.mouse.move(146,365);p.mouse.up()
 p.clock.fast_forward(80)
 file=args.out/'mobile-sign.png'
 p.screenshot(path=str(file),timeout=190000)
 report['narrow_sign_view']={'css_px':[390,820],'input':'Pointer drag 100 CSS px left from the north start after touch selection',
                             'file':file.name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
 b.close()
server.shutdown()
report['status']='PASS'
(args.out/'layout-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(report['status'],len(report['touch_layouts']),'layouts')
