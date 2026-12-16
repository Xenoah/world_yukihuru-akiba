// Run the browser's own collision function along each segment of the independent
// walkability solver's paths, including shop entrances and all four spawns.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {collision,itinerary} from './motion.js';
const file=path=>new URL(path,import.meta.url);
const cityData=readFileSync(file('../art/city.json'));
const world=JSON.parse(cityData);
const reference=JSON.parse(readFileSync(file('../checks/walk.json')));
const ground=collision(world);
const report={citySHA256:createHash('sha256').update(cityData).digest('hex'),method:'Browser collision function applied at intervals of at most 60 mm along independently routed paths. No Unity physics.',groups:{},unwalkable:[],unrouted:[]};
for(const [kind,legs] of Object.entries(reference.paths)){
 let count=0,length=0,top=0;
 for(const [which,leg] of legs.entries()){
  if(!leg.path){report.unrouted.push([kind,which]);continue}
  let level=0;
  for(let i=1;i<leg.path.length;i++){
   const [x,y]=leg.path[i-1],[X,Y]=leg.path[i];
   const d=Math.hypot(X-x,Y-y);length+=d;const n=Math.max(1,Math.ceil(d/.06));
   for(let k=0;k<=n;k++){
    const u=x+(X-x)*k/n,v=y+(Y-y)*k/n,h=ground(u,v,level);
    if(!Number.isFinite(h)){report.unwalkable.push([kind,which,u,v]);break}
    level=h;top=Math.max(h,top);count++;
   }
  }
 }
 report.groups[kind]={segments:legs.length,points:count,metres:Number(length.toFixed(2)),maximum_step_surface:top};
}
function stationLeg(label,path){
 let level=path[0][2],distance=0,steps=0,points=0,rise=0,drop=0,highest=level;
 for(let i=1;i<path.length;i++){
  const [x,y]=path[i-1],[X,Y]=path[i],d=Math.hypot(X-x,Y-y);
  distance+=d;
  const samples=Math.max(1,Math.ceil(d/.055));
  for(let k=0;k<=samples;k++){
   const u=x+(X-x)*k/samples,v=y+(Y-y)*k/samples;
   const h=ground(u,v,level);
   if(!Number.isFinite(h)){
    report.unwalkable.push([label,i,u,v,level]);return;
   }
   highest=Math.max(highest,h);
   rise=Math.max(rise,h-level);drop=Math.max(drop,level-h);
   if(Math.abs(h-level)>.05)steps++;
   level=h;points++;
  }
 }
 report.groups[label]={points,segments:path.length-1,levelChanges:steps,horizontal_m:+distance.toFixed(3),
  maxRise_m:+rise.toFixed(4),maxDrop_m:+drop.toFixed(4),highest_m:+highest.toFixed(4),
  startFloor_m:path[0][2],endFloor_m:+level.toFixed(4)};
 if(highest<8||Math.abs(level-path.at(-1)[2])>.27||rise>.265||drop>.31)report.unwalkable.push([label,'unexpected floor',level]);
}
if(world.station_walk?.length){
 stationLeg('stationAscent',world.station_walk);
 stationLeg('stationDescent',[...world.station_walk].reverse());
 report.stationCameras=[];
 for(const v of world.views.slice(9,15)){
  const [x,y,z]=v.eye,h=ground(x,y,v.floor||0);
  report.stationCameras.push({name:v.name,eye_m:v.eye,floor_m:h,walkable:Number.isFinite(h)});
  if(!Number.isFinite(h)||Math.abs(z-h-1.6)>.27)report.unwalkable.push([v.name,'view',x,y,z,h]);
 }
}
if(world.junk?.length){
 const route=itinerary(world.junk);
 const p={x:world.junk[0][0],y:world.junk[0][1],z:0};
 let n=0,highest=0;
 const result=route.advance(0,route.length,p,ground,()=>{n++;highest=Math.max(highest,p.z)});
 const closure=Math.hypot(p.x-world.junk[0][0],p.y-world.junk[0][1]);
 if(result.blocked||closure>.001||Math.abs(result.m-route.length)>.001)report.unwalkable.push(['junk',result.m,p.x,p.y]);
 report.groups.junkLoop={points:n,segments:route.list.length-1,metres:route.length,walked:result.m,highest,closure};
 report.northCameras=[];
 for(const v of world.views.slice(15,20)){
  const [x,y,z]=v.eye,h=ground(x,y,v.floor||0);
  report.northCameras.push({name:v.name,eye_m:v.eye,floor_m:h,walkable:Number.isFinite(h)});
  if(!Number.isFinite(h)||Math.abs(z-h-1.6)>.27)report.unwalkable.push([v.name,'view',x,y,z,h]);
 }
}
writeFileSync(file('./checks/path-report.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report).slice(0,1000));
if(report.unwalkable.length||report.unrouted.length){console.error(JSON.stringify(report.unwalkable));process.exitCode=1}
