// Numerical checks run against the exact movement and mix functions imported by the viewer.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {collision,hop} from './motion.js';
import {railPose,walkerPose,buildingIndex,soundScene,programme,trackFor} from './district.js';
const read=p=>readFileSync(new URL(p,import.meta.url));
const bytes=read('../art/city.json'),city=JSON.parse(bytes),ground=collision(city),walls=buildingIndex(city.walls);
const sha=x=>createHash('sha256').update(x).digest('hex');
const out={inputSHA256:sha(bytes),functionSHA256:sha(read('district.js')),movementSHA256:sha(read('motion.js')),
 test:'Numerical WebGL motion, collision and sound mix targets, no runtime audio device or Unity test.'};
const pose=v=>({x:v.eye[0],y:v.eye[1],z:ground(...v.eye.slice(0,2),v.floor||0),yaw:0});
out.jump=city.views.map(v=>{
 const p=pose(v),room=ground.headroom(p.x,p.y,p.z);
 let peak=0,t=0;
 assert(Number.isFinite(p.z),v.name);
 do{
  hop(p,ground,1/120,!t);peak=Math.max(p.lift||0,peak);t++;
  assert((p.lift||0)<=room&&t<100,v.name);
 }while(p.lift>0);
 assert(peak>.18&&peak<.46,v.name);
 return {name:v.name,floor:p.z,peak,seconds:t/120};
});
const testWorld={boxes:[{center:[0,0,2.03],size:[4,4,.1]}],walls:[]};
const ceiling=collision(testWorld),low={x:0,y:0,z:0};let restricted=0;
for(let i=0;i<120;i++){hop(low,ceiling,1/120,!i);restricted=Math.max(restricted,low.lift)}
assert(restricted<=.220001&&restricted>.2199&&low.lift===0);
out.lowCeilingFixture={underside:1.98,jumpClearance:restricted,landed:low.lift===0};
let previous=railPose(0),acc=0,samples=0;
for(let i=1;i<=60*120;i++){
 const t=i/120,a=railPose(t),dt=1/120;
 if(t<60)assert(Math.abs(a.d-previous.d-(previous.speed+a.speed)*.5*dt)<1e-8);
 acc=Math.max(acc,Math.abs(a.speed-previous.speed)/dt);
 assert(Math.abs(a.dy+.103*a.d)<1e-8);
 if(t>=36&&t<=44){assert(a.d===392&&a.speed===0);samples++}
 if(t===60)assert(a.opacity===0&&a.d===0);
 previous=a;
}
out.train={maxAbsAccelerationX:acc,stationarySamples:samples,times:[0,18,20,26,32,36,40,44,50,54,60].map(railPose)};
assert(acc<.87501);
out.walkers=city.walkers.map(w=>{
 const parts=city.meshes.filter(m=>m.name.startsWith(w.name+'_'));
 assert.equal(parts.length,5,w.name);
 const half=w.travel+w.pause,phase=t=>walkerPose(w,t-w.phase);
 const initial=phase(0),stopped=phase(w.travel+w.pause*.5),end=phase(2*half);
 assert(Math.abs(stopped.theta-Math.PI*.5)<1e-6&&Math.abs(stopped.stride)<1e-7);
 assert(Math.hypot(stopped.x-w.end[0],stopped.y-w.end[1])<1e-6);
 assert(Math.hypot(initial.x-end.x,initial.y-end.y)<1e-6);
 const s=phase(.25*w.travel/w.steps);
 assert(Math.abs(s.stride-1)<1e-6);
 return {name:w.name,metres:Math.hypot(initial.x-stopped.x,initial.y-stopped.y),cycle:2*half,wait:w.pause,peakStride:s.stride};
});
out.stores=[];
for(const v of city.venues){
 const [x,y,h]=v.camera,p={x,y,z:h-1.6,yaw:0};
 const mix=soundScene(city,walls,p,railPose(18));
 const playing=Object.values(trackFor).filter(k=>mix.scene[k].gain>0);
 if(trackFor[v.genre]){
  assert.deepEqual(playing,[trackFor[v.genre]],v.name);assert.equal(mix.shop,v.id);
  assert(mix.scene.Night.gain<.04&&mix.scene[playing[0]].gain>.1);
  const [u,w]=v.inward,[a,b]=v.entrance;
  for(const point of [[a-u,b-w],[a+u*(v.depth+.1),b+w*(v.depth+.1)],[a+u*v.depth*.48+w*(v.width*.5+.1),b+w*v.depth*.48-u*(v.width*.5+.1)]]){
   assert.equal(programme([v],{x:point[0],y:point[1],z:0}),null);
  }
 }else assert.equal(playing.length,0);
 out.stores.push({id:v.id,genre:v.genre,active:playing,gain:playing.length?mix.scene[playing[0]].gain:0});
}
const hear=(i,t)=>soundScene(city,walls,pose(city.views[i]),railPose(t));
out.railSound=[{location:'bridge',t:18,i:2},{location:'platform',t:39,i:13},{location:'hall',t:39,i:10},{location:'shop',t:18,i:20}].map(({location,t,i})=>{
 const {scene,occlusion,distance}=hear(i,t);return {location,t,occlusion,distance,rail:scene.Rail,platform:scene.Platform};
});
assert(hear(2,18).scene.Rail.gain>.17&&hear(13,39).scene.Rail.gain>.2);
assert(hear(10,39).scene.Rail.gain<hear(13,39).scene.Rail.gain*.5);
out.pass=true;
writeFileSync(new URL('./checks/r6-numeric.json',import.meta.url),JSON.stringify(out,null,2)+'\n');
console.log(out.jump.length,'jump landings,',out.walkers.length,'patrols,',out.stores.length,'store checks,',samples,'stopped train positions.');
