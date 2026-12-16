"""Render a real-time path in the same local WebGL viewer. No image substitutions."""
from pathlib import Path
import subprocess,json,argparse,base64,time,math,hashlib
from verify import local,launch,ready,sync_playwright,ROOT
p=argparse.ArgumentParser()
p.add_argument('--chromium');p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'Walk.mp4')
p.add_argument('--width',type=int,default=1280);p.add_argument('--height',type=int,default=720)
p.add_argument('--fps',type=int,default=24);p.add_argument('--duration',type=float,default=20.)
p.add_argument('--terminal',action='store_true',help='Visit the station, the rear workshop and the platform instead of the street tour')
p.add_argument('--cache',type=Path,help='Optional, reusable local frame cache for long encodes')
args=p.parse_args()
args.out.parent.mkdir(exist_ok=True,parents=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
inputs=[ROOT/'art'/f for f in ['city.json','city.bin']]
inputs+=[ROOT/'Unity/Assets/City/Textures'/(s+'.png') for s in ['Print','Guide','Asphalt']]
tracks=['Night','Hall','Platform'] if args.terminal else ['Night','Street','Rail']
inputs+=[ROOT/'Unity/Assets/City/Audio'/(s+'.wav') for s in tracks]
inputs+=[ROOT/'preview'/s for s in ['walk.js','motion.js','district.js','city.glsl.js','movie.py']]
fingerprints={f.relative_to(ROOT).as_posix():sha(f) for f in inputs}
world=json.loads((ROOT/'art/city.json').read_text())
names={v['name']:i for i,v in enumerate(world['views'])}
# Preset, fallback index, seconds at 20 s duration, push (m), pan and tilt (rad).
# The path uses the same circle/box and polygon footprint tests as the viewer.
take=[
 ('駅前',0,3.6,3.3,-.060,.046),
 ('自販機',7,2.5,.53,-.115,.038),
 ('部品売場',4,2.1,1.58,.08,-.058),
 ('裏路地',3,3.3,2.6,-.076,.023),
 ('高架下',2,2.6,1.45,.115,-.045),
 ('中央通り',1,5.9,1.42,-.063,.044),
]
if args.terminal:
 if len(world['views'])<15 or not world.get('station_walk'):p.error('Station geometry is required for --terminal')
 take=[
  ('店内奥',14,2.7,.57,.142,-.035),
  ('改札',9,3.0,2.65,.035,-.056),
  ('駅構内',10,2.9,2.24,-.135,.028),
  ('構内売店',11,2.8,1.9,-.131,-.035),
  ('階段',12,3.5,4.95,.014,.102),
  ('ホーム',13,5.1,1.11,.117,.025),
 ]
n=round(args.duration*args.fps)
if n<len(take):p.error('At least one frame per shot is required')
frames=0;shots=[];issues=[]
for name,backup,portion,push,pan,tilt in take:
 length=max(1,min(n-frames-(len(take)-len(shots)-1),round(portion*n/20))) if len(shots)<len(take)-1 else n-frames
 shots.append((names.get(name,backup),length,push,pan,tilt));frames+=length
total_audio=frames/args.fps;audio=ROOT/'Unity/Assets/City/Audio'
cmd=['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(args.fps),'-c:v','mjpeg','-i','pipe:0']
center=world['views'][shots[-1][0]].get('time',39 if args.terminal else 18.)
begin=center-total_audio+.5*shots[-1][1]/args.fps
for name in tracks:
 cmd+=['-stream_loop','-1']
 if name in ('Platform','Rail'):cmd+=['-ss',str(begin%world['train']['period'])]
 if args.terminal and name=='Night':cmd+=['-ss','21']
 cmd+=['-i',str(audio/(name+'.wav'))]
train_start=sum(x[1] for x in shots[:-1])/args.fps
mix=('[1:a]volume=.86[m];[2:a]volume=.50[s];[3:a]volume=.53,afade=t=in:st=%.4f:d=1.1[t];'
     '[m][s][t]amix=inputs=3:normalize=0,afade=t=in:st=0:d=0.35,afade=t=out:st=%.4f:d=0.85,alimiter=limit=.92[a]')%(train_start-.22,total_audio-.86)
if args.terminal:
 mix=('[1:a]volume=.72[m];[2:a]volume=.66,afade=t=in:st=%.4f:d=0.7,afade=t=out:st=%.4f:d=1[s];'
      '[3:a]volume=.61,afade=t=in:st=%.4f:d=1.06[t];'
      '[m][s][t]amix=inputs=3:normalize=0,afade=t=in:st=0:d=0.32,afade=t=out:st=%.4f:d=0.85,alimiter=limit=.92[a]')%(
      max(0,shots[0][1]/args.fps-.42),max(0,train_start-.95),max(0,train_start-.78),max(0,total_audio-.86))
cmd+=['-filter_complex',mix,'-map','0:v','-map','[a]','-t',str(total_audio),'-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','-c:a','aac','-b:a','192k',str(args.out)]
server,url=local();result={'engine':'WebGL browser preview','width':args.width,'height':args.height,'frame_rate':args.fps,'duration_s':total_audio,'inputs_SHA256':fingerprints,'shots':[],'errors':issues}
cached=None
if args.cache:
 # Regenerated data, renderer, path or encoding dimensions always start a fresh cache.
 key=hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
 cached=args.cache/key
 cached.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 b=launch(pw,args.chromium);page=b.new_page(viewport={'width':args.width,'height':args.height})
 page.on('pageerror',lambda e:issues.append(str(e)))
 page.on('console',lambda e:issues.append(e.text) if e.type=='error' else None)
 ready(page,url+'?still&hide')
 page.evaluate('''()=>{
  const scene=document.querySelector('#street'),capture=document.createElement('canvas');
  capture.width=scene.width;capture.height=scene.height;
  const context=capture.getContext('2d'),w=capture.width,h=capture.height;
  window.captureFrame=(name)=>{
   context.shadowBlur=0;
   context.drawImage(scene,0,0);
   const grad=context.createLinearGradient(0,h*.81,0,h);grad.addColorStop(0,'#00081200');grad.addColorStop(.69,'#000812d7');grad.addColorStop(1,'#000812f0');
   context.fillStyle=grad;context.fillRect(0,h*.81,w,h*.19);
   context.font='600 '+(w*.019)+'px sans-serif';
   const title='雪降る秋葉原  ／  '+name;
   const titleW=context.measureText(title).width;
   context.font=(w*.012)+'px sans-serif';
   const sub='AIとつくった冬の街　・　ブラウザ版';
   const boxW=Math.max(titleW,context.measureText(sub).width)+w*.024;
   context.fillStyle='#041625d6';context.beginPath();context.roundRect(w*.018,h*.028,boxW,h*.105,h*.011);context.fill();
   context.fillStyle='#f6fdff';context.font='600 '+(w*.019)+'px sans-serif';
   context.fillText(title,w*.030,h*.074);
   context.font=(w*.012)+'px sans-serif';
   context.fillStyle='#b7efff';context.fillText(sub,w*.030,h*.110);
   context.shadowColor='#000613';context.shadowBlur=3;
   context.fillStyle='#f6fdff';context.font=(w*.0118)+'px sans-serif';
   context.fillText('© OpenStreetMap contributors　openstreetmap.org/copyright　ODbL 1.0',w*.024,h*.937);
   context.fillText('3D都市モデル（Project PLATEAU）千代田区（2025年度）／ 東京都・国土交通省都市局　加工　CC BY 4.0　creativecommons.org/licenses/by/4.0/',w*.024,h*.969,w*.952);
   return capture.toDataURL('image/jpeg',.984).split(',')[1];
  };
 }''')
 t0=time.monotonic();proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  rendered=0
  for index,length,push,pan,tilt in shots:
   view=world['views'][index];print('Rendering',view['name'],length,flush=True)
   page.evaluate('i=>setLocation(i)',index);pose=page.evaluate('({...pose})')
   pos=[]
   for j in range(length):
    t=(j+.5)/length;t=t*.65+.35*t*t*(3.-2.*t)
    dx=math.sin(pose['yaw'])*t*push;dy=math.cos(pose['yaw'])*t*push
    point=[pose['x']+dx,pose['y']+dy,pose['yaw']+pan*(t-.5),pose['pitch']+tilt*(t-.5),begin+(rendered+j+.5)/args.fps]
    pos.append(point)
   assert pos[-1][4]>pos[0][4] or len(pos)==1
   # Step through the walkable surface, including consecutive stair treads.
   # Shorten a push if necessary instead of letting the camera clip scenery.
   for fraction in [1,.7,.45,.25,0]:
    path=[[pose['x']+(p[0]-pose['x'])*fraction,pose['y']+(p[1]-pose['y'])*fraction,*p[2:]] for p in pos]
    heights=page.evaluate('''pts=>{
     let {x,y,z}=pose;const levels=[];
     for (const [u,v] of pts) {
      const n=Math.max(1,Math.ceil(Math.hypot(u-x,v-y)/.045));
      for(let j=1;j<=n;j++){
       z=check(x+(u-x)*j/n,y+(v-y)*j/n,z);
       if(!Number.isFinite(z))return null;
      }
      x=u;y=v;levels.push(z);
     }
     return levels;
    }''',path)
    if heights:break
   assert heights,view['name']
   radius=max(1,round(args.fps*.14))
   pos=path
   for k,p in enumerate(pos):
    span=heights[max(0,k-radius):k+radius+1]
    p.append(pose['overrideZ']+sum(span)/len(span)-pose['z'])
   result['shots'].append({'name':view['name'],'frames':length,'start_xy_yaw_pitch_t':pos[0][:5],'end_xy_yaw_pitch_t':pos[-1][:5],'walking':fraction>0,'distance_m':push*fraction,'start_eye_m':pos[0][5],'end_eye_m':pos[-1][5]})
   for j,pt in enumerate(pos):
    path=cached/('%05d.jpg'%rendered) if cached else None
    if path and path.is_file():data=path.read_bytes()
    else:
     raw=page.evaluate('''([x,y,yaw,pitch,t,overrideZ,name])=>{
      Object.assign(pose,{x,y,yaw,pitch,overrideZ});frame(null,t);
      return captureFrame(name)
     }''',pt+[view['name']])
     data=base64.b64decode(raw)
     if path:
      tmp=path.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(path)
    proc.stdin.write(data);rendered+=1
    if rendered%10==0:print('%d/%d frames (%.1fs)'%(rendered,frames,time.monotonic()-t0),flush=True)
 finally:
  proc.stdin.close()
  if proc.wait()!=0:raise RuntimeError('Encoding failed')
 b.close()
server.shutdown()
check=subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,width,height,nb_frames,duration','-of','json',str(args.out)])
result['streams']=json.loads(check)['streams'];result['sha256']=hashlib.sha256(args.out.read_bytes()).hexdigest()
assert int(result['streams'][0]['nb_frames'])==frames and result['streams'][1]['codec_type']=='audio'
assert not issues,issues
args.out.with_suffix('.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(result,ensure_ascii=False))
