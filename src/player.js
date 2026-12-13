import {V,solids,actions} from './mesh.js'
import {grade} from './winter.js'
import {camera,resize,renderer,high,quality} from './render.js'
import {audio,chime,soundscape,stepSound} from './sound.js'
export const keys=new Set(),stick={x:0,y:0}
const clamp=(x,a,b)=>Math.min(b,Math.max(x,a))
export const player={x:0,z:0,y:0,yaw:0,pitch:0,vx:0,vz:0,vy:0,height:1.62,step:0,grounded:true,torch:false}
const p=player,dir=V(),aim=V(),radius=.225,cells=new Map()
let useTarget,toastTimer,spring=0,bob=0,foot=0
const el=id=>document.getElementById(id)
const cell=(x,z)=>Math.floor(x/4)*1000+Math.floor(z/4)
function index(){
 for(let b of solids){
  let [x,z,w,d]=b
  for(let i=Math.floor((x-w-.6)/4);i<=Math.floor((x+w+.6)/4);i++)
  for(let j=Math.floor((z-d-.6)/4);j<=Math.floor((z+d+.6)/4);j++){
   const k=i*1000+j;if(!cells.has(k))cells.set(k,[])
   cells.get(k).push(b)
  }
 }
}
export function reset(){
 Object.assign(p,{x:-6.47,y:0,z:9.16,yaw:-.56,pitch:.239,vx:0,vz:0,vy:0,height:1.62,grounded:true,step:0,torch:false})
 bob=0;spring=0;foot=0;keys.clear();stick.x=stick.y=0
}
function move(dt){
 let xx=Number(keys.has('KeyD'))-Number(keys.has('KeyA'))+stick.x
 let zz=Number(keys.has('KeyS'))-Number(keys.has('KeyW'))+stick.y
 let squat=keys.has('ControlLeft')||keys.has('ControlRight')
 let speed=squat?1.3:keys.has('ShiftLeft')||keys.has('ShiftRight')?5.55:2.74
 let k=speed/Math.max(1,Math.hypot(xx,zz)),sn=Math.sin(p.yaw),cs=Math.cos(p.yaw)
 let a=1-Math.exp(-dt*(p.grounded?13:3))
 p.vx+=a*(k*(xx*cs+zz*sn)-p.vx);p.vz+=a*(k*(zz*cs-xx*sn)-p.vz)
 p.height+=((squat?1.01:1.62)-p.height)*(1-Math.exp(-dt*14))
 p.x=clamp(p.x+dt*p.vx,-55.08,55.08);p.z=clamp(p.z+dt*p.vz,-65.1,65.1)
 let near=cells.get(cell(p.x,p.z))||[]
 let floor=grade(p.x,p.z)
 for(let pass=0;pass<2;pass++)for(let [x,z,w,d,top,base] of near){
  let dx=p.x-clamp(p.x,x-w,x+w),dz=p.z-clamp(p.z,z-d,z+d)
  let len=dx*dx+dz*dz
  if(len>=radius*radius||p.y+p.height+.09<base)continue
  if(top<=p.y+.14){
   floor=Math.max(floor,top);continue
  }
  let n=Math.sqrt(len)||.001
  dx/=n;dz/=n
  p.x+=(radius-n)*dx;p.z+=(radius-n)*dz
  let v=Math.min(0,p.vx*dx+p.vz*dz)
  p.vx-=v*dx;p.vz-=v*dz
 }
 p.vy-=dt*9.81
 let old=p.y;p.y+=dt*p.vy
 if(p.y<=floor || p.grounded&&p.vy<=0&&p.y-floor<.14){
  if(!p.grounded&&p.vy<-2){spring=-.052;stepSound(.54)}
  else spring+=old-floor
  p.y=floor;p.vy=0;p.grounded=true
 }else p.grounded=false
 spring*=Math.exp(-dt*18)
 let v=Math.hypot(p.vx,p.vz)
 p.step+=dt*v*3.66
 bob+=(Math.min(1,v/2.7)*Number(p.grounded)-bob)*(1-Math.exp(-10*dt))
 if(p.step>foot+Math.PI){foot=p.step;if(p.grounded)stepSound(.22+.05*v)}
}
function target(){
 camera.getWorldDirection(dir)
 let best=.73;useTarget=null
 for(let a of actions){
  aim.copy(a.p).sub(camera.position)
  let d=aim.length()
  if(d>a.r)continue
  let dot=dir.dot(aim.normalize())
  if(dot>best){best=dot;useTarget=a}
 }
 el('interact').hidden=!useTarget
 if(useTarget)el('verb').textContent=useTarget.label()
}
export function update(dt){
 for(let i=0;i<dt;i+=1/120)move(Math.min(dt-i,1/120))
 camera.position.set(p.x,p.y+p.height+spring+Math.sin(p.step*2)*.019*bob,p.z)
 camera.rotation.set(p.pitch,p.yaw,Math.sin(p.step)*.004*bob)
 target()
}
function use(){if(useTarget){message(useTarget.run());chime();target()}}
export function message(str){
 el('toast').textContent=str;el('toast').hidden=false;clearTimeout(toastTimer)
 toastTimer=setTimeout(()=>el('toast').hidden=true,2700)
}
function look(dx,dy){
 p.yaw-=dx*.00231;p.pitch=clamp(p.pitch-dy*.00231,-1.47,1.47)
}
function press(key){
 if(key==='Space'&&p.grounded){p.vy=4.52;p.grounded=false}
 if(key==='KeyF'){p.torch=!p.torch;el('torch').classList.toggle('active',p.torch)}
 if(key==='KeyE')use()
 if(key==='KeyR'){reset();el('crouch').classList.remove('active');el('torch').classList.remove('active');message('交差点に戻りました')}
 if(key==='KeyH')document.body.classList.toggle('clean')
 keys.add(key)
}
export function controls(){
 index();reset()
 const canvas=renderer.domElement,help=el('help'),hud=el('hud')
 function start(){document.body.classList.add('started');audio()}
 let lastX=0,lastY=0,drag=null,lock=()=>document.pointerLockElement===canvas
 canvas.addEventListener('pointerdown',e=>{
  help.hidden=true;start();drag=e.pointerId;lastX=e.clientX;lastY=e.clientY
  if(e.pointerType==='mouse'&&!lock()&&canvas.requestPointerLock){
   try{canvas.requestPointerLock()?.catch(()=>{})}catch{}
  }
  if(e.pointerType!=='mouse'&&!lock())canvas.setPointerCapture(e.pointerId)
 })
 canvas.onpointermove=e=>{if(!lock()&&e.pointerId===drag){look((e.clientX-lastX)*1.42,(e.clientY-lastY)*1.42);lastX=e.clientX;lastY=e.clientY}}
 canvas.onpointerup=canvas.onpointercancel=()=>drag=null
 document.addEventListener('mousemove',e=>{if(lock())look(e.movementX,e.movementY)})
 document.onpointerlockchange=()=>{
  document.body.classList.toggle('locked',lock())
  if(!lock()){keys.clear();drag=null}
 }
 document.onkeydown=e=>{
  if(e.code==='Escape'){help.hidden=true;keys.clear();return}
  if(!/^(Key[WASDFERH]|Control(Left|Right)|Space|Shift(Left|Right))$/.test(e.code)||e.metaKey||e.altKey)return
  e.preventDefault();if(e.repeat)return
  help.hidden=true;start();press(e.code)
 }
 document.onkeyup=e=>keys.delete(e.code)
 window.onblur=()=>{keys.clear();drag=null;releaseStick()}
 el('hint').onclick=()=>{help.hidden=!help.hidden}
 el('guide').onclick=()=>{help.hidden=!help.hidden}
 el('close').onclick=()=>help.hidden=true
 el('reset').onclick=()=>{help.hidden=true;press('KeyR')}
 el('quality').onclick=()=>{quality(!high);el('quality').textContent=high?'最高画質':'軽量'}
 el('audio').onclick=()=>{const v=audio(true);el('audio').classList.toggle('active',v);el('audio').setAttribute('aria-pressed',v)}
 el('interact').onclick=use
 el('jump').onpointerdown=()=>{start();press('Space')}
 el('torch').onclick=()=>press('KeyF')
 el('crouch').onclick=()=>{if(keys.has('ControlLeft'))keys.delete('ControlLeft');else keys.add('ControlLeft');el('crouch').classList.toggle('active',keys.has('ControlLeft'))}
 const pad=el('pad'),knob=el('knob')
 let finger
 function slide(e){
  if(e.pointerId!==finger)return
  let b=pad.getBoundingClientRect(),x=e.clientX-b.x-b.width/2,y=e.clientY-b.y-b.height/2
  let len=Math.hypot(x,y),d=Math.max(44,len)
  stick.x=x/d;stick.y=y/d
  if(len>56)keys.add('ShiftLeft');else keys.delete('ShiftLeft')
  knob.style.transform='translate('+stick.x*39+'px,'+stick.y*39+'px)'
 }
 function releaseStick(){finger=null;stick.x=stick.y=0;keys.delete('ShiftLeft');knob.style.transform=''}
 pad.onpointerdown=e=>{start();finger=e.pointerId;pad.setPointerCapture(finger);slide(e)}
 pad.onpointermove=slide;pad.onlostpointercapture=releaseStick
 update(0);el('quality').textContent=high?'最高画質':'軽量'
}
