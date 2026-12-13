import {frame,point,box,quad,sign,rod,arc,solid,glow,group,rand,pick,PI,tau,meshes} from './mesh.js'
import {logo,label,pane,carriage} from './art.js'
import {pool,steel,dark,snow} from './city.js'
const green='34695b',rim='488877',metal='a4a8a9',yellow='ffc929'
export const railZ=-44.34
export function railway(){
 group('overpass');frame(0,railZ)
 box(0,6.42,0,63,1.2,7.83,'334244')
 for(let x=-30;x<=30;x+=1.62)box(x,5.747,0,.23,.294,7.88,'21383d')
 for(let a of [-1,1]){
  frame(0,railZ)
  let x=8.99*a
  box(x,2.96,0,.868,5.91,6.74,'777277')
  solid(x,0,.872,6.74)
  box(x,5.57,0,1.59,.695,7.47,'60666a')
  for(let z of [-3.09,3.09]){
   box(x,2.76,z,1.18,5.55,.88,'697375')
   box(x,.327,z,1.36,.53,1,'373e43')
   for(let y of [.83,1.13,1.43])box(x,y,z,1.197,.134,.889,'f9aa10')
   solid(x,z,1.26,.94)
   box(x,4.7,z,1.23,.334,.924,'ffeeb3',1.5)
   pool(x,z,3.79,3.4,'ffcc8e',.4)
  }
  for(let z of [-2,2]){
   box(a*4.2,5.526,z,2,.076,.18,'ffdda3',1.96)
   pool(a*4.2,z,4.6,3.68,'ebc589',.37)
  }
  frame(0,railZ,a===1?0:PI)
  box(0,6.56,4,63,1.91,.26,green)
  for(let y of [5.6,7.49]){
   box(0,y,4,63,.15,.48,rim);box(0,y+.098,4.14,63,.061,.25,snow)
  }
  for(let x=-29;x<=29;x+=1.45){
   box(x,6.54,4.15,.116,1.95,.225,rim)
   for(let j=0;j<6;j++)sign(x,5.76+j*.308,4.269,.049,.048,undefined,-1,'a9b0ae')
   box(x,7.819,4.03,.048,.691,.073,green)
  }
  for(let y of [6.03,7.02])box(0,y,4.15,62,.045,.078,'30554a')
  box(0,8.16,4,62,.07,.08,rim)
  sign(0,6.536,4.29,7.33,1.28,label('秋葉原駅　電気街口','Akihabara Station   Electric Town Gate','194036'),.97)
  for(let x of [-8.36,8.36]){
   box(x,6.52,4.29,1,1,.131,'f1ecd2')
   sign(x,6.51,4.36,.85,.712,label('4.5 m','','ffffff','c12029',1),.9)
  }
  for(let x of [-24,-11,11,24]){
   rod([x,6.8,3],[x,13.4,3],.109,'3e434e',-1)
   box(x,13,0,.131,.13,6.39,steel)
   rod([x,12.11,3],[x,13,1],.044,steel,-1)
   if(x!==24){
    let dx=x===-11?22:13
    arc([x,12.88,1.77],[x+dx,12.88,1.77],.73,.019,dark)
    box(x+dx*.5,11.88,1.77,dx,.037,.037,dark)
    for(let i=0;i<4;i++){
     let t=.125+i*.25,r=1.-2.92*t*(1.-t)
     box(x+t*dx,11.88+r*.5,1.77,.018,r,.018,dark)
    }
   }
  }
  for(let x of [-17,-8,-3,3,8,17]){
   box(x,7.59,4.55,.1,.091,1,steel)
   box(x,7.67,4.95,.37,.22,.27,dark)
   glow(x,7.55,4.84,'ffeace',1.71,.43)
  }
 }
 frame(0,railZ)
 for(let s of [-1,1]){
  frame(12.04*s,railZ,-s*PI/2)
  box(0,2.9,-10,11.37,5.81,20,'4b5664')
  solid(0,-10,11.38,20)
  for(let a of [-1,1])box(a*4.89,2.94,.1,.533,5.88,.8,'d3ccb4')
  box(0,4.71,.34,10.09,1.4,.73,'203632')
  sign(0,4.7,.72,9.8,1.29,logo(16),1.04)
  for(let j=-3;j<=3;j++){
   sign(j*1.28,1.78,.028,1.19,3.28,pane(1+j+3),1)
   box(j*1.28,1.325,.07,1.26,.117,.11,green,1.2)
  }
  pool(0,1.51,6,3.42,'b8fff3',.6)
 }
 // A moving three-car set on the elevated track.
 group('chuo');frame(0,railZ+1.84)
 for(let c=-1;c<=1;c++){
  frame(0,railZ+1.84)
  let x=c*19.7
  box(x,8.992,0,19.47,2.944,2.825,metal)
  box(x,8.12,0,19.49,.251,2.872,yellow,.82)
  box(x,10.474,0,19.24,.193,2.624,'d5d4d5')
  box(x,10.81,0,8.9,.466,2.13,steel)
  box(x,10.355,0,19.47,.115,2.856,yellow,.84)
  for(let side of [-1,1]){
   frame(x,railZ+1.84,side>0?0:PI)
   box(0,10.411,1.459,19.44,.044,.066,'646a75')
   box(0,8.379,1.445,19.43,.083,.045,'4b4c55')
   for(let j=-3;j<=3;j++){
    let u=j*2.432
    if(j%2===0){
     for(let k of [-1,1]){
      let q=u+.58*k
      box(q,9.244,1.439,1.17,1.279,.081,dark)
      sign(q,9.25,1.486,1.069,1.16,carriage((j+c+k+8)%4),1.053)
     }
    }else{
     box(u,8.939,1.423,1.64,2.789,.101,steel)
     for(let k of [-1,1]){
      box(u+k*.405,8.95,1.476,.785,2.71,.04,metal)
      sign(u+k*.405,9.355,1.51,.549,1.12,carriage((c+j+k+8)%4),1.016)
     }
    }
   }
   for(let k of [-1,1])sign(k*9.056,9.28,1.44,1.175,1.16,carriage((k+c+8)%4),1.08)
  }
 }
 frame()
}
export function moveTrain(time){
 const x=((time*8.4+76)%212)-106
 meshes.chuo.position.x=x
 meshes.chuo.visible=Math.abs(x)<57
 return Math.abs(x)
}
