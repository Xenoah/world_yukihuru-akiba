// Run with node tools/walk_boundary.mjs.
// Reuses the exact collision code of the browser. No scene writes.
import {collision} from '../preview/motion.js';
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const path=f=>new URL('../'+f,import.meta.url);
const sha=f=>createHash('sha256').update(readFileSync(path(f))).digest('hex');
const data=JSON.parse(readFileSync(path('art/city.json')));
const ground=collision(data);
const report={model:sha('art/city.json'),motion:sha('preview/motion.js'),boundary:[],connections:[],stalls:[],cut:[],radius_m:.235};
const length=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1]);
const along=(a,b,t)=>[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])];
for(const [i,a] of data.walk_ring.entries()){
 const b=data.walk_ring[(i+1)%data.walk_ring.length];
 const n=Math.ceil(length(a,b)/.10);
 for(let j=0;j<=n;j++)assert(Number.isNaN(ground(...along(a,b,j/n))));
 report.boundary.push({edge:i,positions:n+1,blocked:true});
}
function sweep(a,b,interval=.03){
 let h=0,top=0;const n=Math.ceil(length(a,b)/interval);
 for(let i=0;i<=n;i++){
  let [x,y]=along(a,b,i/n);let v=ground(x,y,h);
  assert(Number.isFinite(v)&&Math.abs(v-h)<=.16,JSON.stringify({x,y,v,h}));
  top=Math.max(top,v);h=v;
 }
 return {m:length(a,b),positions:n+1,max_floor_m:top};
}
for(let i=1;i<data.junk.length;i++){
 const a=data.junk[i-1],b=data.junk[i];
 if((a[1]-108)*(b[1]-108)<0){
  const [x]=along(a,b,(108-a[1])/(b[1]-a[1]));
  report.connections.push({x,forward:sweep(a,b),reverse:sweep(b,a)});
 }
}
assert.equal(report.connections.length,2);
report.cut=[sweep(...data.cut),sweep(...[...data.cut].reverse())];
const c=data.boxes.filter(({size:[w,d,h],center:[x,y]})=>x>-85&&x< -60&&y>170&&y<285&&((d===.636&&h===2.04)||(d===.833&&h===2.258)));
assert.equal(c.length,15);
for(const b of c){
 const [x,y]=b.center,[w,d]=b.size,a=b.angle*Math.PI/180;
 const loc=(u,v)=>[x+u*Math.cos(a)-v*Math.sin(a),y+u*Math.sin(a)+v*Math.cos(a)];
 const stop=loc(0,-d/2-.72);let blocked=0;
 for(const u of [-.4,0,.4])for(const v of [-.4,0,.4]){
  assert(Number.isNaN(ground(...loc(u*w,v*d))));blocked++;
 }
 let gap=999,start;
 for(let i=12;i<=18;i++){
  const A=data.junk[i-1],B=data.junk[i],p=along(A,B,Math.max(0,Math.min(1,((stop[0]-A[0])*(B[0]-A[0])+(stop[1]-A[1])*(B[1]-A[1]))/length(A,B)**2)));
  if(length(p,stop)<gap){gap=length(p,stop);start=p;}
 }
 report.stalls.push({north:y,blocked,access:sweep(start,stop),return:sweep(stop,start)});
}
report.passed=true;
writeFileSync(path('checks/boundary.json'),JSON.stringify(report,null,2)+'\n');
console.log('Verified boundary points',report.boundary.reduce((n,b)=>n+b.positions,0),'crossings',report.connections.length,'stalls',c.length);
