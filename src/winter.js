import * as T from 'three'
import {detail,frame,point,box,quad,rod,solid,glow,group,rand,pick,PI,tau} from './mesh.js'
import {pool,steel,dark,snow} from './city.js'

const clamp=t=>Math.min(1,Math.max(t,0))
export function grade(X,Z){
 let x=Math.abs(X)-8,z=Math.abs(Z)-5,edge=Math.min(x,z)
 if(edge<=0)return 0
 let ramp=.18+.82*clamp(Math.max(x*.8,z*.39)-.81)
 return .105*ramp*clamp(edge*24)
}
export function pavement(){
 let points=[],faces=[]
 // Narrow strips along the curb keep the bevel intact at grazing angles.
 function sample(q){
  let a=[.0,q,q+.042,q+.3,q+.71,q+1.02,q+1.23,q+1.45,q+1.77,q+2,q+2.8,q+3.9,q+4.65,q+5.8,180]
  return a.slice(1).reverse().map(x=>-x).concat(a)
 }
 let xs=sample(8),zs=sample(5)
 zs.forEach((z,j)=>xs.forEach((x,i)=>{
  points.push(x,grade(x,z),z)
  let b=i+j*xs.length
  if(i*j>0)faces.push(b-1,b,b-xs.length,b-xs.length,b-1-xs.length,b-1)
 }))
 let g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(points,3));g.setIndex(faces);return g
}
function drift(a,b,w,delta){
 let p=[]
 let seed=rand()*12
 for(let i=0;i<=Math.ceil((b-a)*6);i++){
  let x=Math.min(a+i/6,b),q=seed+x*3.29,h=(.082+delta*(.46+.27*Math.sin(q)+.25*rand()))*clamp((x-a)*1.5)*clamp((b-x)*1.5)
  let row=[]
  for(let j=-5;j<=5;j++){
   let z=j/5*(w*(1+Math.sin(q*.25)*.31+rand()*.18))
   let y=(.073+.061*Math.min(z,0)+h)*Math.pow(1-Math.pow(j*.2,2),1.42)+.026*rand()-.019
   y*=Math.min(1,(x-a)*3,(b-x)*3)
   if(Math.abs(point(x,0,0)[2]+44.34)<4.8){
    y*=clamp((Math.abs(point(x,0,0)[2]+44.34)-3.76)/1.04)
   }
   row.push([x,y,z])
   if(j>-5&&i>0&&Math.max(p[j+4][1],p[j+5][1],row[j+5][1],row[j+4][1])>0)quad(p[j+4],p[j+5],row[j+5],row[j+4],snow,-3)
  }
  p=row
 }
}
function tree(s,z,id){
 group('tree'+id)
 frame(9.15*s,z,-s*PI/2)
 solid(0,0,.4,.46)
 let bark='403337'
 box(0,.134,0,1.21,.064,1.13,'383138')
 for(let k=-5;k<=5;k++){
  detail(true)
  box(k*.105,.169,0,.043,.037,1.12,'625761',-1)
  detail(false)
 }
 let root=[0,.15,0]
 function grow(a,dir,h,r,depth){
  let spread=.77+rand()*.24
  let b=[a[0]+Math.sin(dir)*h*spread,a[1]+h,a[2]+Math.cos(dir)*h*spread*.56]
  if(depth===4)b=[rand()*.16,2.73+rand()*.6,rand()*.15]
  if(depth===0)detail(true)
  rod(a,b,r,bark,0,depth<2?4:7,r*.66)
  if(depth<=3&&rand()>.41)rod([a[0],a[1]+r*.71,a[2]],[b[0],b[1]+r*.8,b[2]],r*.69,snow,0,4,r*.33)
  if(depth===0)detail(false)
  if(depth>0){
   for(let j=0;j<(depth===4?5:depth===3?3:2);j++){
    let t=depth===4?.65+.35*j/4:1
    grow(a.map((x,i)=>x+(b[i]-x)*t),dir+j*2.24+rand()*1.2-.61,h*(.57+rand()*.24),r*(.44+rand()*.26),depth-1)
   }
  }
 }
 grow(root,rand()*tau,2.55,.157,4)
 for(let i=0;i<42;i++){
  let a=i*.83,x=Math.cos(a)*.155,y=.54+.046*i,z=Math.sin(a)*.155
  const dx=.018*Math.sin(a),dz=-.018*Math.cos(a)
  quad([x-dx,y-.014,z-dz],[x+dx,y-.014,z+dz],[x+dx,y+.014,z+dz],[x-dx,y+.014,z-dz],'ffe2a3',1.8)
  if(i%3===0)glow(x,y,z,'ffb642',.44,.37)
 }
 pool(0,0,1.87,1.42,'ffba54',.31)
}
export function winter(){
 let id=0
 for(let s of [-1,1]){
  for(let d of [-1,1]){
   frame(8*s,0,-s*PI/2)
   group('drift'+id)
   for(let j=0;j<7;j++){
    let a=d*s*(10.58+j*8.31),b=a+d*s*(4.2+rand()*4.1)
    drift(Math.min(a,b),Math.max(a,b),.57,.19)
   }
   for(let k of [18,29,51,59])tree(s,d*(k+rand()*1.45),id++)
  }
 }
 frame()
}
