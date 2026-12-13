import {group,frame,solid,box,rod,sign,glow,action,arc,PI,tau,rand,cable,meshes} from './mesh.js'
import {dark,steel,snow,pool} from './city.js'
import {label} from './art.js'
const copper='333243',cement='77737a'
function post(x,z,i){
 group('post'+i)
 frame(x,z)
 rod([0,.105,0],[0,10.82,0],.161,cement,0,12,.096,true)
 solid(0,0,.33,.331)
 for(let y of [.52,.73,.94,1.16,1.38,1.61])rod([0,y,0],[0,y+.101,0],.166,'edac28',.65,10,.166,true)
 for(let a of [-1,1]){
  box(0,8.22,a*.366,.09,.116,.838,steel)
  for(let j of [.31,.56,.74]){
   rod([0,8.23,a*j],[0,8.44,a*j],.041,'c9ccd5',-1,7,.049,true)
   for(let k of [8.3,8.375])box(0,k,a*j,.126,.03,.12,'bdbbb6')
  }
 }
 box(0,6.85,.31,.596,.729,.463,steel,-1)
 box(0,7.27,.31,.61,.104,.469,snow)
 for(let k=0;k<8;k++)box(-.23+.061*k,6.82,.55,.025,.51,.057,dark)
 for(let y of [3.2,5.78,7.73,9.85])rod([0,y,0],[0,y+.073,0],.138,steel,-1,8,.138,true)
 cable([[0,5.8,.03],[0,5.905,-.56],[0,5.934,-1.58]],.039,dark)
 box(0,5.89,-1.49,.644,.109,.262,steel)
 box(0,5.802,-1.49,.54,.048,.238,'fff0c3',1.88)
 glow(0,5.739,-1.49,'ffe6af',4.01,.69)
 pool(0,-1.49,5,5,'ffd092',.32)
 box(0,3.04,0,.472,.853,.364,dark)
 sign(0,3.03,.19,.433,.755,label('注意','徐行','fff6d4','ab101d',1),.84)
}
function condenser(x,z,r,i){
 frame(x,z,r);group('hvac'+i)
 box(0,.546,0,.996,.751,.418,'aaabb6',-1)
 box(0,.944,0,1.021,.068,.446,snow)
 box(0,.145,0,.932,.163,.433,dark)
 solid(0,0,1.028,.45,.986)
 rod([-.108,.549,.207],[-.108,.549,.228],.311,dark,0,24,.312,true)
 for(let j=0;j<6;j++){
  let a=j*PI/3
  rod([-.108,.549,.232],[-.108+.213*Math.cos(a),.549+.21*Math.sin(a),.237],.062,steel,0,4,.038)
 }
 for(let j=0;j<21;j++)box(-.428+j*.032,.54,.254,.008,.669,.017,'bdc3c4',-1)
 for(let j=0;j<8;j++)box(-.108,.24+j*.085,.256,.644,.008,.016,'bdc3c4',-1)
 sign(.342,.801,.222,.21,.065,label('冷暖房','','0e427d','ffffff',1),.86)
 cable([[.39,.576,0],[.689,.587,0],[.712,.571,-.277]],.032,dark)
}
export function utilities(){
 let id=0
 for(let s of [-1,1])for(let d of [-1,1]){
  // Service bays close the gap behind the corner facade.
  frame(s*29,d*7.64,d<0?0:PI);group('shutters')
  box(0,5.42,-.6,1.68,10.82,1.24,'444752')
  for(let j=0;j<30;j++)box(0,.18+j*.103,.038,1.66,.083,.063,'77787c',-1)
  box(0,3.32,.152,1.79,.391,.383,steel)
  sign(0,1.51,.08,.74,.326,label('搬入口','駐車禁止','f5e5bc','b51511',1),.79)
  solid(0,-.54,1.71,1.276)
  // Occupied lots beyond the facades.
  frame()
  solid(35.25*s,38*d,42,58)
 }
 for(let d of [-1,1]){
  for(let t of [-1,1]){
   for(let k=0;k<3;k++){
    let x=d*(16.47+k*15.17),z=t*5.48
    post(x,z,id++)
    frame()
    if(k<2)for(let j of [-1,1]){
     for(let l of [.31,.56,.74])arc([x,8.44,z+l*j],[x+15.17*d,8.44,z+l*j],.42+rand()*.18,.016,copper)
     arc([x,7.77,z+.098*j],[x+15.17*d,7.77,z+.098*j],.756,.033,dark)
    }
    arc([x,7.31,z],[x+d*2.29,5.72,z+t*2.14],.37,.019,copper)
    if(t===1&&k!==0)arc([x,8.47,z],[x,8.47,-z],.7,.017,copper)
   }
   for(let j=0;j<3;j++)condenser(d*(27.11+j*9.81),t*(j===0?6.49:6.718),t>0?PI:0,id++)
  }
 }
 frame()
}
