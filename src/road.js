import {frame,point,box,quad,sign,rod,arc,solid,action,glow,group,rand,pick,PI,tau,meshes} from './mesh.js'
import {logo,label} from './art.js'
import {pool,steel,dark,warm,snow} from './city.js'
let countdown=0
export function signal(dt){
 countdown=Math.max(0,countdown-dt)
 for(let i=0;i<4;i++){
  meshes['walk'+i].visible=countdown>0
  meshes['stop'+i].visible=countdown===0
 }
}
const zinc='7f8381',iron='29303b'
function mast(x,z,h){
 rod([x,.07,z],[x,h,z],.121,iron,-1,12,.075,true)
 for(let [y,l,r] of [[.25,.39,.17],[.49,.084,.152],[.95,.048,.145],[1.3,.16,.13],[h-.1,.2,.103]])
  rod([x,y-l/2,z],[x,y+l/2,z],r,y===1.3?'ecb222':zinc,-1,10,r,true)
 for(let a of [-1,1])for(let b of [-1,1])box(x+a*.15,.133,z+.15*b,.048,.045,.048,zinc)
 box(x,.096,z,.413,.087,.415,dark)
 solid(x,z,.31,.31)
}
function traffic(s,t,index){
 let x=8.46*s,z=6.25*t
 frame(x,z,t<0?0:PI);group('light'+index)
 let d=s*t,h=5.74,c=d*4.45
 mast(0,0,6.89)
 for(let a of [0,.38]){
  rod([0,h+a,0],[c+d*.43,h+a,0],.053,iron,-1)
  box(0,h+a,0,.247,.16,.25,zinc)
 }
 rod([0,6.76,0],[c*.87,h+.38,0],.032,iron)
 box(c,h,.19,1.25,.44,.26,iron)
 box(c,h+.246,.183,1.27,.052,.33,snow)
 for(let j=-1;j<=1;j++){
  let X=c+.399*j
  rod([X,h,.31],[X,h,.39],.176,iron,0,14,.17,true)
  rod([X,h,.394],[X,h,.401],.139,j===1?'ff2116':'121621',j===1?2.76:0,16,.139,true)
  if(j===1){glow(X,h,.46,'ff3722',2.9,.67);pool(X,.65,1.7,3.8,'ff1407',.19)}
  box(X,h+.162,.41,.325,.04,.26,steel)
 }
 let X=d*1.86
 box(X,h+.08,.157,2.42,.736,.12,'e2e2df')
 sign(X,h+.08,.222,2.33,.68,label('外神田三丁目','Sotokanda 3','f6faed','173477'),.89)
 box(X,h+.477,.15,2.53,.076,.19,snow)
 box(0,2.98,.189,.411,.81,.22,iron)
 box(0,3.398,.21,.46,.061,.32,snow)
 for(let a of [0,1]){
  box(0,2.79+a*.384,.303,.319,.327,.021,'091019')
  if(a){
   group('stop'+index)
   rod([0,3.23,.32],[0,3.267,.32],.034,'ff2211',2.15,9,.034,true)
   box(0,3.152,.32,.081,.104,.021,'ff2716',1.83)
   for(let k of [-1,1])rod([k*.019,3.109,.32],[k*.018,3.061,.32],.019,'ff2616',2.03)
   group('light'+index)
  }else{
   group('walk'+index)
   rod([-.03,2.84,.32],[-.03,2.885,.32],.029,'17ffb6',1.9,6,.029,true)
   box(0,2.795,.32,.047,.107,.02,'13ffb5',1.9)
   for(let k of [-1,1])rod([0,2.765,.32],[k*.057,2.677,.32],.018,'17ffb6',1.85)
   group('light'+index)
  }
 }
 box(0,1.71,.16,.27,.41,.21,'d2c24e')
 box(0,1.926,.169,.272,.036,.235,snow)
 for(let a of [-1,1])for(let y of [1.539,1.877])rod([a*.107,y,.251],[a*.107,y,.28],.008,steel,-1,8,.008,true)
 rod([0,1.634,.27],[0,1.634,.29],.075,'393330',-1,16,.072,true)
 sign(0,1.775,.274,.23,.112,label('押ボタン','','ffe55e','17192a',1),.58)
 rod([0,1.634,.27],[0,1.634,.316],.061,'b12c21',0,12,.061,true)
 action(0,1.64,.32,()=>countdown?'横断時間を延長':'横断ボタンを押す',()=>{
  countdown=18;signal(0);return '歩行者用信号が青になりました'
 },2.18)
 if(index===0){
  let X=1.45
  rod([0,4.04,0],[X,4.04,0],.045,zinc,-1)
  box(X,4.04,.06,2.56,.914,.14,steel)
  sign(X,4.04,.14,2.5,.86,label('↑ 秋葉原駅','Akihabara Sta.  40 m'),.96)
 }
}
function railing(start,end){
 for(let k=0;k<Math.floor((end-start)/2);k++){
  let x=start+k*2
  rod([x,.085,0],[x,.958,0],.052,iron,-1,8,.052,true)
  rod([x,.957,0],[x,.998,0],.063,snow,0,8,.039,true)
  box(x,.855,0,.124,.049,.115,'f7b414',.85)
  solid(x,0,.13,.14,.97)
  if(k===0)continue
  for(let y of [.36,.788])rod([x-2,y,0],[x,y,0],.034,iron,-1)
  rod([x-2,.821,0],[x,.821,0],.0196,snow)
  for(let j of [-1,1])rod([x-1.9,.572+.211*j,0],[x-.1,.572-.211*j,0],.019,iron)
  solid(x-1,0,2,.081,.82)
 }
}
function lantern(x,z,s,i){
 frame(x,z,-s*PI/2);group('lamp'+i)
 mast(0,0,7.51)
 for(let j of [-1,1]){
  rod([0,6.68,0],[0,7.46,j*1.37],.046,iron,-1)
  rod([0,7.45,0],[0,7.45,j*1.9],.066,iron,-1)
  let k=j*1.83
  box(0,7.41,k,.48,.15,.97,iron)
  box(0,7.524,k,.485,.077,1.01,snow)
  box(0,7.305,k,.421,.079,.841,'fff4d8',2.1)
  glow(0,7.24,k,'ffefd2',4.44,.66)
  pool(0,k,5.6,5.5,'ffdc99',.286)
 }
 box(0,5.9,-.5,.041,.039,1,iron)
}
export function roads(){
 let j=0,intersection=0
 for(let s of [-1,1]){
  for(let t of [-1,1]){
   traffic(s,t,intersection++)
   frame(s*8.44,0,-s*PI/2);group('rails'+j)
   let n=s*t
   railing(n>0?11:-68,n>0?68:-11)
   for(let z of [14.6,32.7,48.7,64.2])lantern(s*8.84,z*t,s,j++)
  }
 }
 frame()
}
