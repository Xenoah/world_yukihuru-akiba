// All motion uses the same east / north / up metres and seconds as the city.
const clamp=(n,a=0,b=1)=>Math.min(b,Math.max(a,n));
const turn=f=>f*f*(3-2*f);
const tau=2*Math.PI;
export function railPose(time){
 const t=(time%60+60)%60;
 const d=t<20?14*t:t<36?392-.4375*(36-t)**2:t<44?392:392+.4375*(t-44)**2;
 const speed=t<20?14:t<36?.875*(36-t):t<44?0:.875*(t-44);
 return {t,d,speed,dx:d,dy:-.103*d,x:-246.211+d,y:47.721-.103*d,z:8.1,opacity:turn(clamp((Math.min(t,60-t)-.07)/1.78))};
}
export function walkerPose(w,time){
 const span=w.travel+w.pause,period=2*span;
 const t=((time+w.phase)%period+period)%period,back=t>=span,s=t%span;
 const u=clamp(s/w.travel),r=back?1-u:u,wait=clamp((s-w.travel)/w.pause);
 const theta=(back?Math.PI:0)+Math.PI*turn(wait);
 const stride=s<w.travel?Math.sin(tau*w.steps*u):0;
 const [a,b,c]=w.start,[x,y,z]=w.end;
 return {x:a+r*(x-a),y:b+r*(y-b),z:c+r*(z-c),theta,stride};
}
// Cast the sound ray through the solid facade contours. Vertical occlusion
// from deck to concourse is handled separately from these 5 m high walls.
export function buildingIndex(walls){
 return walls.map(p=>{
  const xs=p.map(q=>q[0]),ys=p.map(q=>q[1]);
  return {p,x1:Math.min(...xs),x2:Math.max(...xs),y1:Math.min(...ys),y2:Math.max(...ys)};
 });
}
function blocked(walls,x,y,z,tx,ty,tz){
 if(z>=5)return false;
 const f=clamp((5-z)/(tz-z)),u=(tx-x)*f,v=(ty-y)*f;
 const ax=Math.min(x,x+u),bx=Math.max(x,x+u),ay=Math.min(y,y+v),by=Math.max(y,y+v);
 for(const {p,x1,x2,y1,y2} of walls){
  if(bx<x1||x2<ax||by<y1||y2<ay)continue;
  for(let i=0,j=p.length-1;i<p.length;j=i++){
   const [a,b]=p[j],du=p[i][0]-a,dv=p[i][1]-b;
   const cross=u*dv-v*du;
   if(Math.abs(cross)<1e-7)continue;
   const t=((a-x)*dv-(b-y)*du)/cross,s=((a-x)*v-(b-y)*u)/cross;
   if(t>0&&t<1&&s>=0&&s<=1)return true;
  }
 }
 return false;
}
export const trackFor={maid:'Maid',pc:'PC',discount:'Discount',parts:'Parts'};
export function programme(venues,p){
 const ear=p.z+1.6+(p.lift||0);
 if(ear>3.8)return null;
 let best=null;
 for(const v of venues){
  if(!trackFor[v.genre])continue;
  const [u,w]=v.inward,dx=p.x-v.entrance[0],dy=p.y-v.entrance[1];
  const x=dx*w-dy*u,y=dx*u+dy*w;
  if(y<-.65||y>v.depth||Math.abs(x)>v.width*.5||v.id===12&&x< -3.7&&y>4.1)continue;
  const [sx,sy,sz]=v.speaker,d=Math.hypot(sx-p.x,sy-p.y,sz-ear);
  const doorway=turn(clamp((y+.65)/1.5));
  const radius=Math.min(8.5,v.depth*.5+2.5);
  const level=.239*(1-turn(clamp((d-1.5)/(radius-1.5))))*doorway;
  if(level>0&&(!best||level>best.level))best={id:v.id,name:v.name,track:trackFor[v.genre],level,sx,sy,sz,doorway};
 }
 return best;
}
function pan(p,x,y){
 const u=x-p.x,v=y-p.y;
 return clamp((u*Math.cos(p.yaw)-v*Math.sin(p.yaw))/Math.max(1.4,Math.hypot(u,v)),-1,1)*.86;
}
// All outputs below are gain ratios. Distance is applied once, independent
// of browser panner defaults. No phantom source stays fixed at the station.
export function soundScene(world,walls,p,rail){
 const {x,y,z}=p,ear=z+1.6+(p.lift||0);
 const scene={},put=(name,gain,pan=0,hz=15500)=>scene[name]={gain,pan,hz};
 const show=programme(world.venues||[],p);
 for(const name of Object.values(trackFor))put(name,0);
 if(show)put(show.track,show.level,pan(p,show.sx,show.sy),2500+13000*show.doorway);
 const tune=show?clamp(show.level/.075):0;
 const upper=turn(clamp((z-2)/6));
 const hall=(1-turn(clamp((Math.hypot(x-138,y-11)-4)/15)))*(1-upper);
 const deck=(1-turn(clamp((Math.hypot(x-133.905,y-6.659)-3)/21)))*upper;
 const inside=Math.max(hall,deck);
 put('Hall',.20*hall);
 put('Platform',.18*deck);
 put('Street',.40*(1-.84*inside)*(1-.82*tune),0,15500-13600*Math.max(hall,tune));
 put('Night',.36*(1-.75*inside)*(1-.94*tune));
 const near=Math.min(...(world.vending||[]).map(c=>Math.hypot(c[0]-x,c[1]-y,(c[2]||0)-z)));
 put('Hum',.18*clamp(1-near/5)**2);
 // Closest bogie along the three-car line gives a broad source at the platform.
 const l=clamp(((x-rail.x)-.103*(y-rail.y))/1.010609,-26,26);
 const sx=rail.x+l,sy=rail.y-.103*l,d=Math.hypot(sx-x,sy-y,rail.z-ear);
 const cover=clamp(Math.max(hall,tune,d<68&&blocked(walls,x,y,ear,sx,sy,rail.z)?.85:0));
 const volume=.32*rail.opacity*clamp(1-(d-4.5)/63.5)**2*(1-.81*cover);
 put('Rail',volume,pan(p,sx,sy),14900-13800*cover);
 return {scene,shop:show?.id??null,occlusion:cover,distance:d};
}
