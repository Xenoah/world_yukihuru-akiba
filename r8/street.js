'use strict';
const $ = s => document.querySelector(s);
const all = s => [...document.querySelectorAll(s)];
const scenes = all('.thumb');
const names = scenes.map(el => el.querySelector('em').textContent);
const details = [
 '駅前は二階の窓まで見上げると、部品の売場とホビーの売場が続く様子が見えます。',
 '大きな館の上階では、階ごとに売場の幅が変わります。カード売場の隣の細い区画にもご注目ください。',
 '高架の左右を見比べてみてください。西の遊技フロアと、東の電気店のショーウィンドウが向かい合います。',
 '西側で目を引くのは、角を回り込むゲームフロア。狭い間口の階段入口も探してみてください。',
 '東側は電気店が中心です。歩道に面した商品の列と、その上の窓の明かりを見比べてください。',
 '高架のそばから角を見上げると、地上の売場と上階の案内が別々の高さに重なります。',
 '横断歩道の向こう側まで続く、窓の並びとビルの角の変化が見どころです。',
 'ジャンク通りの入口は、軒の近さと店先の明かりに注目。中央通りに比べて看板の位置もぐっと下がります。'
];
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const readView = () => {
 const v = Number(new URLSearchParams(location.search).get('view'));
 return Number.isInteger(v) && v>=1 && v<=8 ? v : 3;
};
let active=3;
const dialog=$('#cinema'),screenBox=$('#screen');
let comparing=false;
function compare(n) {
 $('#spot').value=n;
 $('#detail').textContent=details[n-1];
 if(!comparing) return;
 for (const [key,edition,path] of [['#now','r8',''],['#then','r7','-old']]) {
  const el=$(key),src='./media/'+n+path+'.webp';
  if(el.getAttribute('src')!==src) el.src=src;
  el.alt=edition+'の'+names[n-1];
 }
}
function choose(n,scroll=true) {
 const old=active;
 active=(n+7)%8+1;
 const link=scenes[active-1], name=names[active-1];
 if(active!==old) {
  const img=$('#view');
  img.removeAttribute('srcset');
  img.src=active===3?'./media/hero.webp':link.href;
  img.alt=name+'の夜景';
 }
 $('#place').textContent=name;
 $('#count').textContent='0'+active;
 all('.start').forEach(a=>a.href='./walk/?corner='+active);
 scenes.forEach(s=>s.setAttribute('aria-current',String(s===link)));
 const rail=$('.rail');
 if(rail.scrollWidth>rail.clientWidth){
  rail.scrollTo({left:link.offsetLeft+link.offsetWidth/2-rail.clientWidth/2,behavior:scroll&&!reduced.matches?'smooth':'instant'});
 }
 if(scroll) {
  const url=new URL(location.href);
  url.searchParams.set('view',active); url.hash='';
  history.replaceState(null,'',url);
  if(!dialog.open && window.scrollY>12) window.scrollTo({top:0,behavior:reduced.matches?'instant':'smooth'});
 }
 if(dialog.open) showPhoto();
 compare(active);
}
scenes.forEach(link=>link.addEventListener('click',e=>{
 if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey) return;
 e.preventDefault();
 choose(Number(link.dataset.n));
}));
all('[data-step]').forEach(button=>button.onclick=()=>choose(active+Number(button.dataset.step)));
$('#scrub').oninput=e=>$('.reveal').style.setProperty('--split',e.target.value+'%');
$('#spot').onchange=e=>compare(Number(e.target.value));
function openScreen(title,isMovie) {
 $('.tools span').textContent=title;
 $('.steps').hidden=isMovie;
 if(!dialog.open) dialog.showModal();
}
function showPhoto() {
 const image=new Image();
 image.src=scenes[active-1].href;
 image.alt=names[active-1]+'　r8';
 screenBox.replaceChildren(image);
 openScreen('0'+active+'　'+names[active-1],false);
}
$('#large').onclick=showPhoto;
function showFilm(e){
 if(!dialog.showModal) return;
 e.preventDefault();
 const video=document.createElement('video');
 video.controls=true;video.playsInline=true;video.muted=true;
 video.onerror=()=>{
  if(!dialog.open||!screenBox.contains(video))return;
  const p=document.createElement('p'),link=document.createElement('a');
  link.href='./media/walk.mp4';link.textContent='映像を直接開く';
  p.append('映像を再生できません。',link);screenBox.replaceChildren(p);
 };
 video.src='./media/walk.mp4';
 screenBox.replaceChildren(video);
 openScreen('冬の電気街を歩く　/　無音',true);
 video.play().catch(()=>{ /* Native controls remain available when autoplay is disabled. */ });
}
all('#movie,.film-link').forEach(link=>link.onclick=showFilm);
$('#dismiss').onclick=()=>dialog.close();
dialog.onclick=e=>{ if(e.target===dialog) dialog.close(); };
dialog.onclose=()=>screenBox.replaceChildren();
function menu(open){
 $('#menu').setAttribute('aria-expanded',String(open));
 $('#nav').classList.toggle('open',open);
}
$('#menu').onclick=()=>menu(!$('#nav').classList.contains('open'));
document.addEventListener('click',e=>{if(!e.target.closest('#menu')) menu(false);});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape') menu(false);
 if(e.ctrlKey||e.altKey||e.metaKey||!['ArrowLeft','ArrowRight'].includes(e.key))return;
 if(dialog.open ? $('.steps').hidden : !e.target.closest('.hero,.rail'))return;
 e.preventDefault();
 const focused=e.target.closest('.thumb');
 choose(active+(e.key==='ArrowLeft'?-1:1));
 if(focused)scenes[active-1].focus({preventScroll:true});
});
for(const el of [$('.hero'),screenBox]){
 let origin;
 el.addEventListener('touchstart',e=>{
  origin=e.touches.length===1&&!e.target.closest('video,button,a')?e.touches[0]:null;
 },{passive:true});
 el.addEventListener('touchend',e=>{
  if(!origin||e.touches.length||e.target.closest('video'))return;
  const dx=e.changedTouches[0].clientX-origin.clientX;
  const dy=e.changedTouches[0].clientY-origin.clientY;
  if(Math.abs(dx)>Math.max(60,1.7*Math.abs(dy)))choose(active+(dx>0?-1:1));
  origin=null;
 },{passive:true});
}
if(!reduced.matches) {
 for(let i=1;i<=60;i++){
  const flake=document.createElement('i');
  const size=1+i%4*0.7;
  Object.assign(flake.style,{left:(i*71.37%108)+'%',width:size+'px',height:size+'px',opacity:(i%6+1)/10,animationDuration:9+(i*5%13)+'s',animationDelay:-i*3.72+'s'});
  $('.flakes').append(flake);
 }
}
function whenNear(el,fn){
 if(!('IntersectionObserver' in window)){fn();return;}
 const lazy=new IntersectionObserver(entries=>{
  if(entries.some(row=>row.isIntersecting)){lazy.disconnect();fn();}
 },{rootMargin:'80px'});
 lazy.observe(el);
}
choose(readView(),false);
whenNear($('.reveal'),()=>{comparing=true;compare(Number($('#spot').value));});
whenNear($('.mapimage'),()=>{const img=$('.mapimage img');img.src=img.dataset.src;});
window.addEventListener('popstate',()=>{if(readView()!==active)choose(readView(),false);});
