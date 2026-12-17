// Spatial bins support circular footprint checks without modifying the navigation surfaces.
export function collision(data){
 const bins=new Map(),size=7,player=.235;
 function insert(x0,y0,x1,y1,t){
  for(let i=Math.floor((x0-player)/size);i<=Math.floor((x1+player)/size);i++)for(let j=Math.floor((y0-player)/size);j<=Math.floor((y1+player)/size);j++){
   const k=i*65536+j;if(!bins.has(k)) bins.set(k,[]);bins.get(k).push(t);
  }
 }
 for(const {center:[x,y,z],size:[w,d,h],angle=0} of data.boxes){
  const a=angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a),r=Math.hypot(w,d)*.5;
  // Keep upper floors in the spatial bins. Vertical occupancy is evaluated
  // relative to the avatar on every step, including under the platform.
  if(z+h/2<-.1)continue;
  insert(x-r,y-r,x+r,y+r,{check:(u,v)=>{
   const X=(u-x)*c+(v-y)*s,Y=-(u-x)*s+(v-y)*c;
   return Math.hypot(Math.max(0,Math.abs(X)-w/2),Math.max(0,Math.abs(Y)-d/2))<player;
  },top:z+h/2,bottom:z-h/2});
 }
 for(const wall of data.walls||[]){
  const xs=wall.map(p=>p[0]),ys=wall.map(p=>p[1]);
  insert(Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys),{check:(u,v)=>{
   let inside=false;
   for(let i=0,j=wall.length-1;i<wall.length;j=i++){
    const [x,y]=wall[i],[xx,yy]=wall[j],dx=xx-x,dy=yy-y;
    const t=Math.min(1,Math.max(0,((u-x)*dx+(v-y)*dy)/(dx*dx+dy*dy||1)));
    if((u-x-t*dx)**2+(v-y-t*dy)**2<player*player)return true;
    if((y>v)!=(yy>v)&&u<(xx-x)*(v-y)/(yy-y)+x)inside=!inside;
   }
   return inside;
  },top:5,bottom:0});
 }
 const floor=(x,y,feet=0)=>{
  let z=0;const key=Math.floor(x/size)*65536+Math.floor(y/size);
  for(const b of bins.get(key)||[]){
   if(b.bottom>feet+1.74||b.top<feet-.31||!b.check(x,y)) continue;
   if(b.top>feet+.265)return NaN;
   z=Math.max(z,b.top);
  }
  // Never snap from a stair or a platform straight to the ground.
  return feet-z>.31?NaN:z;
 };
 floor.headroom=(x,y,z)=>{
  let space=Infinity;
  const key=Math.floor(x/size)*65536+Math.floor(y/size);
  for(const b of bins.get(key)||[]){
   if(b.bottom<=z+.265||!b.check(x,y))continue;
   space=Math.min(space,b.bottom-z-1.76);
  }
  return Math.max(0,space);
 };
 return floor;
}
// The horizontal solver always follows the walkable floor. A jump cannot
// disable walls, clear the outer fence, or switch from platform to street.
export function hop(p,ground,dt,start){
 let y=p.lift||0,v=p.velocity||0;
 const ceiling=ground.headroom(p.x,p.y,p.z);
 if(start&&y<=0&&v<=0&&ceiling>.012)v=3;
 if(v<=0&&y<=0)return;
 const h=Math.min(dt,.1);
 y+=h*v-4.905*h*h;v-=9.81*h;
 if(y>=ceiling){y=ceiling;v=Math.min(0,v)}
 if(y<=0){y=0;v=0}
 p.lift=y;p.velocity=v;
}
export function controls(canvas,world,player,ground,go,buttons){
 const q=id=>document.querySelector(id),stick=q('#pad'),cursor=q('#cursor'),dialog=q('#about');
 const keys=new Set(),note=q('#look-note');
 let drag=null,pad=null,padX=0,padY=0,jump=false;
 let touchMode=matchMedia('(pointer:coarse)').matches;
 let pending=false,locked=false,denied=typeof canvas.requestPointerLock!=='function';
 function feedback(){
  document.body.classList.toggle('touch-input',touchMode);
  const mode=touchMode?'touch':locked?'locked':pending?'waiting':denied?'drag':'ready';
  canvas.dataset.look=mode;
  note.textContent={
   touch:'左の丸で移動 ／ ドラッグで見回す',
   ready:'景色をクリックしてマウスで見回す',
   waiting:'マウス操作を開始中…',
   locked:'マウスで見回す ／ Esc で解除',
   drag:'マウスを固定できません。ドラッグで見回せます'
  }[mode];
 }
 feedback();
 function resetStick(){pad=null;padX=padY=0;cursor.style.transform=''}
 function clear(){
  jump=false;keys.clear();
  if(drag&&canvas.hasPointerCapture(drag.id))canvas.releasePointerCapture(drag.id);
  if(pad!==null&&stick.hasPointerCapture(pad))stick.releasePointerCapture(pad);
  drag=null;resetStick();
 }
 // Never auto-recapture on focus. A request that resolves after blur is stale.
 function release(){
  clear();pending=locked=false;
  if(document.pointerLockElement===canvas)document.exitPointerLock();
  feedback();
 }
 const ui=hidden=>{q('#hud').hidden=hidden;document.body.classList.toggle('clean',hidden);q('#show').hidden=!hidden};
 q('#hide').onclick=()=>ui(true);q('#show').onclick=()=>ui(false);
 function showHelp(){release();dialog.showModal()}
 q('#help').onclick=showHelp;q('#credits').onclick=showHelp;
 dialog.addEventListener('click',e=>{if(e.target===dialog&&e.offsetX<0)dialog.close()});
 const orient=(dx,dy,s)=>{player.yaw+=dx*s;player.pitch=Math.max(-1.46,Math.min(1.46,player.pitch-dy*s))};
 function rejected(){
  if(!pending)return;
  pending=false;denied=true;feedback();
 }
 function captureMouse(){
  if(pending||locked||dialog.open||!canvas.requestPointerLock)return;
  canvas.focus({preventScroll:true});
  pending=true;feedback();
  // Older engines return void and only dispatch pointerlockerror.
  try{canvas.requestPointerLock()?.catch(rejected)}catch{rejected()}
 }
 document.addEventListener('pointerlockerror',rejected);
 document.addEventListener('pointerlockchange',()=>{
  if(document.pointerLockElement!==canvas){release();return}
  if(!pending||document.hidden||!document.hasFocus()||dialog.open){release();return}
  pending=denied=false;locked=true;drag=null;feedback();
 });
 document.addEventListener('mousemove',e=>{
  if(locked&&document.pointerLockElement===canvas)orient(e.movementX,e.movementY,.0018);
 });
 // Use the current physical input, even on laptops with touch screens.
 document.addEventListener('pointerdown',e=>{
  const touch=e.pointerType!=='mouse';
  if(touch===touchMode)return;
  touchMode=touch;release();
 },true);
 canvas.onpointerdown=e=>{
  if(locked||pending||e.button!==0||drag)return;
  if(!touchMode&&!denied){captureMouse();return}
  canvas.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,distance:0};
 };
 canvas.onpointermove=e=>{
  if(drag?.id!==e.pointerId||locked)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  drag.distance+=Math.abs(dx)+Math.abs(dy);
  orient(dx,dy,e.pointerType==='touch'?.0052:.0037);
  drag.x=e.clientX;drag.y=e.clientY;
 };
 canvas.onpointerup=e=>{
  if(drag?.id!==e.pointerId)return;
  // A deliberate click retries after a denial or the browser's Esc cooldown.
  const retry=e.pointerType==='mouse'&&drag.distance<4;
  drag=null;
  if(retry)captureMouse();
 };
 canvas.onpointercancel=canvas.onlostpointercapture=e=>{if(drag?.id===e.pointerId)drag=null};
 function touch(e){
  let b=stick.getBoundingClientRect(),dx=(e.clientX-b.left-b.width/2)*2/b.width,dy=(e.clientY-b.top-b.height/2)*2/b.height;
  const fac=Math.max(1,Math.hypot(dx,dy));padX=dx/fac;padY=dy/fac;
  cursor.style.transform='translate('+padX*b.width*.32+'px,'+padY*b.height*.32+'px)';
 }
 stick.onpointerdown=e=>{if(pad!==null)return;pad=e.pointerId;stick.setPointerCapture(pad);touch(e)};
 stick.onpointermove=e=>{if(pad===e.pointerId)touch(e)};
 stick.onpointerup=stick.onpointercancel=stick.onlostpointercapture=e=>{if(pad===e.pointerId)resetStick()};
 q('#jump').onclick=()=>{jump=true};
 window.addEventListener('keydown',e=>{
  if(dialog.open)return;
  if(e.code==='Escape'||e.code==='Tab'){release();return}
  if(e.metaKey||e.ctrlKey||e.altKey)return;
  if(e.code==='Space'){
   // Preserve space-to-activate for keyboard users tabbing through controls.
   if(e.target instanceof HTMLButtonElement&&e.target.matches(':focus-visible')&&e.target.dataset.keyboard==='1')return;
   e.preventDefault();if(!e.repeat)jump=true;return;
  }
  if(e.repeat)return;
  keys.add(e.code);
  if(e.code==='KeyR')go(0);
  if(e.code==='KeyJ'&&buttons[15])go(15);
  if(e.code==='KeyH')ui(!q('#hud').hidden);
  if(e.code==='KeyI')showHelp();
  if(e.code.startsWith('Digit')){
   const index=(Number(e.code.at(-1))||10)-1;
   if(buttons[index])go(index);
  }
  if(e.code==='BracketLeft'||e.code==='BracketRight'){
   const index=buttons.findIndex(b=>b.getAttribute('aria-current')==='true');
   go((Math.max(0,index)+(e.code==='BracketLeft'?-1:1)+buttons.length)%buttons.length);
  }
 });
 window.addEventListener('keyup',e=>{keys.delete(e.code);if(e.code==='Tab'&&e.target instanceof HTMLButtonElement)e.target.dataset.keyboard='1'});
 document.addEventListener('pointerdown',()=>{for(const el of document.querySelectorAll('[data-keyboard]'))delete el.dataset.keyboard},true);
 window.addEventListener('blur',release);
 window.addEventListener('pagehide',release);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)release()});
 canvas.addEventListener('webglcontextlost',release);
 const held=(...names)=>Number(names.some(name=>keys.has(name)));
 return dt=>{
  const X=held('KeyD','ArrowRight')-held('KeyA','ArrowLeft')+padX,Y=held('KeyW','ArrowUp')-held('KeyS','ArrowDown')-padY;
  const rising=jump;jump=false;
  if(rising)delete player.overrideZ;
  hop(player,ground,dt,rising);
  if(!X&&!Y)return rising;
  const speed=held('ShiftLeft','ShiftRight')?3.8:1.85,l=Math.max(1,Math.hypot(X,Y)),r=dt*speed/l;
  const dx=(X*Math.cos(player.yaw)+Y*Math.sin(player.yaw))*r;
  const dy=(Y*Math.cos(player.yaw)-X*Math.sin(player.yaw))*r;
  const count=Math.ceil(Math.hypot(dx,dy)/.08);
  for(let k=0;k<count;k++){
   const x=player.x+dx/count,y=player.y+dy/count;
   if(step(player,ground,x,y))continue;
   step(player,ground,x,player.y);
   step(player,ground,player.x,y);
  }
  if(player.overrideZ!==undefined)delete player.overrideZ;
  buttons.forEach(b=>b.removeAttribute('aria-current'));q('#location').textContent='散策中';
  if(player.z>.6)q('#station-hint').hidden=true;
  return true;
 };
}

// The itinerary and direct movement share the same 8 cm maximum stride and
// collision test. The guide stops at an obstruction instead of sliding past it.
function step(p,ground,x,y){
 const z=ground(x,y,p.z);
 if(!Number.isFinite(z)||(p.lift>0&&ground.headroom(x,y,z)<p.lift))return false;
 p.x=x;p.y=y;p.z=z;return true;
}
export function itinerary(points){
 const list=[{x:points[0][0],y:points[0][1],m:0}];
 for(const [x,y] of points.slice(1)){
  const a=list.at(-1),d=Math.hypot(x-a.x,y-a.y);
  if(d>1e-6)list.push({x,y,m:a.m+d});
 }
 const length=list.at(-1).m;
 function at(m){
  let i=1;
  while(i<list.length-1&&list[i].m<m)i++;
  const a=list[i-1],b=list[i],f=Math.max(0,Math.min(1,(m-a.m)/(b.m-a.m)));
  return {x:a.x+f*(b.x-a.x),y:a.y+f*(b.y-a.y),i};
 }
 function bearing(m){
  const a=at(m-1.45),b=at(m+3.45);
  return Math.atan2(b.x-a.x,b.y-a.y);
 }
 function advance(m,d,p,ground,record){
  const end=Math.min(length,m+d);
  while(end-m>1e-7){
   const next=at(m+1e-7),goal=Math.min(m+.08,list[next.i].m,end);
   if(goal<=m)break;
   const {x,y,i}=at(goal);
   if(!step(p,ground,x,y))return {m,blocked:true};
   m=goal;
   record(m,i);
  }
  return {m,blocked:false};
 }
 return {list,length,bearing,advance};
}
export function guidedWalk(points,p,ground,toStart){
 const q=id=>document.querySelector(id),box=q('#journey'),run=q('#loop-go');
 const title=q('#route-title'),meter=q('#odometer'),marker=q('#marker'),trail=q('#trail');
 const {list,length,bearing,advance}=itinerary(points);
 const xs=list.map(v=>v.x),ys=list.map(v=>v.y);
 const l=Math.min(...xs),b=Math.min(...ys),r=Math.max(...xs),t=Math.max(...ys);
 const scale=Math.min(58/(r-l),88/(t-b));
 const X=x=>47+(x-(l+r)*.5)*scale,Y=y=>54-(y-(t+b)*.5)*scale;
 const path=list.map(({x,y},i)=>(i?'L':'M')+X(x)+' '+Y(y)).join('');
 trail.setAttribute('d',path);q('#course').setAttribute('d',path);
 q('#origin').setAttribute('cx',X(list[0].x));q('#origin').setAttribute('cy',Y(list[0].y));
 let selected=false,state='idle',m=0,heading=0,last=0,timer;
 const visible=()=>{box.hidden=!selected&&state==='idle'};
 function update(){
  if(box.hidden)return;
  const x=X(p.x),y=Y(p.y),on=x>1&&x<81&&y>0&&y<108;
  marker.setAttribute('visibility',on?'visible':'hidden');
  if(on)marker.setAttribute('transform','translate('+x+' '+y+') rotate('+(p.yaw*180/Math.PI)+')');
  const label=state==='idle'?'一周 約'+Math.round(length)+' m':Math.round(m)+' / '+Math.round(length)+' m';
  if(label!==meter.textContent)meter.textContent=label;
  trail.setAttribute('stroke-dashoffset',1-m/length);
 }
 function transition(s){
  state=s;box.dataset.state=s;
  const words={
   idle:['ジャンク通り','入口から一周'],walking:['自動散策中','一時停止'],
   paused:['休憩中','続ける'],done:['一周しました','もう一周'],blocked:['通路に障害物','入口から一周']
  };
  [title.textContent,run.textContent]=words[s];
  if(s!=='walking'){clearInterval(timer);timer=undefined}
  visible();update();
 }
 function record(distance,segment){
  box.dispatchEvent(new CustomEvent('walkstep',{detail:{distance,segment,x:p.x,y:p.y,z:p.z}}));
 }
 function tick(){
  const now=performance.now(),dt=Math.min(2,Math.max(0,(now-last)/1000));last=now;
  if(document.hidden||q('#about').open||state!=='walking')return;
  const result=advance(m,1.85*dt,p,ground,record);
  m=result.m;
  const delta=bearing(m)-heading;
  const turn=Math.atan2(Math.sin(delta),Math.cos(delta))*(1-Math.exp(-dt*3));
  heading+=turn;p.yaw+=turn;
  if(result.blocked){transition('blocked');q('#location').textContent='停止中'}
  else if(length-m<1e-6){transition('done');q('#location').textContent='一周完了'}
 }
 run.onclick=()=>{
  if(state==='walking'){transition('paused');return}
  if(state!=='paused'){
   toStart();
   if(Math.hypot(p.x-list[0].x,p.y-list[0].y)>.001||!Number.isFinite(ground(p.x,p.y,p.z))){transition('blocked');return}
   delete p.overrideZ;heading=p.yaw;
   q('#stops button[aria-current=true]')?.removeAttribute('aria-current');
   record(0,0);
  }
  q('#location').textContent='周回中';
  transition('walking');last=performance.now();
  // Keep movement independent of reflection and post-processing cost.
  timer=setInterval(tick,1000/60);
 };
 document.addEventListener('visibilitychange',()=>last=performance.now());
 return {
  show(active){selected=active;visible();update()},
  cancel(){if(state==='idle')return;m=0;transition('idle')},
  update
 };
}
