import {frame,box,sign,rod,group,PI,pick,rand,glow,solid} from './mesh.js'
import {label,logo,pane} from './art.js'
import {dark,steel,snow} from './city.js'
function backdrop(x,z,r,w){
 frame(x,z,r)
 let n=4+Math.floor(rand()*9)
 box(0,n*1.675,-6,w,3.35*n,12,pick(['939691','726668','838997','605158']))
 for(let f=0;f<n;f++){
  for(let j=-2;j<=2;j++){
   sign(j*(w*.192),1.64+3.35*f,.045,w*.179,f===0?3:1.92,pane(Math.floor(rand()*11)),rand()>.62?1.02:.36)
  }
  box(0,3.14+3.35*f,0,w,.15,.35,steel)
 }
 sign(0,3.36,.21,w,.92,logo(Math.floor(rand()*16)),1.23)
 if(n>4)sign(w*.31,8.5,.23,1.62,8.77,logo(Math.floor(rand()*16),1),1.1)
}
function barrier(w){
 for(let i=-w;i<w;i+=2){
  box(i+.98,.69,0,1.966,.41,.074,'cbced2')
  box(i+.98,.922,0,1.966,.063,.095,snow)
  for(let j=0;j<5;j++){
   sign(i+.156+j*.384,.716,.039,.173,.341,undefined,.86,'e55226')
  }
  for(let y of [i+.13,i+1.83]){
   box(y,.337,0,.046,.688,.044,dark);box(y,.047,0,.128,.082,.663,dark)
  }
  solid(i+1,0,2,.46)
 }
 box(0,1.51,0,2.22,1.01,.067,'383f43')
 sign(0,1.51,.046,2.11,.934,label('通行止','ROAD CLOSED','bb2412'),.95)
 for(let i of [-1,1]){box(.887*i,1.3,0,.037,1.23,.113,steel);glow(.87*i,1.96,.071,'ff4013',1.7,.5)}
}
export function horizon(){
 group('distance')
 for(let s of [-1,1]){
  for(let j=0;j<5;j++)for(let d of [-1,1]){
   group("farZ"+s+d);backdrop(12.76*d,(74.7+j*11.38)*s,-d*PI/2,11.02)
   group("farX"+s+d);backdrop((65.4+j*11.32)*s,7.69*d,d>0?PI:0,10.85)
  }
  for(let j=-1;j<=1;j++){
   group("endZ"+s);backdrop(j*12,123*s,s<0?0:PI,11.96)
   group("endX"+s);backdrop(117*s,j*11,-s*PI/2,10.98)
  }
  group('barrierZ'+s)
  frame(0,65.7*s,s>0?PI:0);barrier(12.4)
  group("barrierX"+s);frame(55.6*s,0,-s*PI/2);barrier(7.5)
 }
 frame()
}
