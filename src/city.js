import {plot} from './visibility.js'
import {frame,point,box,quad,sign,rod,arc,solid,action,glow,group,rand,pick,PI,tau,rgb,meshes} from './mesh.js'
import {shops,logo,ad,label,pane,racks,cans,display,arcadeWall,partsStore} from './art.js'
export const lights=[],dark='202737',steel='566075',snow='e6f2ff',warm='ffe6aa'
export function pool(x,z,w,d,col,intensity=.6){
 let [X,,Z]=point(x,0,z),[u,,v]=point(x+w,0,z+d)
 lights.push([X,Z,Math.abs(X-u),Math.abs(Z-v),col,intensity])
}
function billboard(x,y,z,w,h,map,brightness=1.15){
 box(x,y,z-.085,w+.14,h+.14,.16,'31394c',-1)
 sign(x,y,z+.004,w,h,map,brightness)
 box(x,y+h/2+.09,z-.08,w+.22,.065,.24,snow)
}
function fixture(x,y,z,k=1){
 rod([x,y,.07],[x,y,z],.036,'383848',-1)
 rod([x,y-.42,.097],[x,y,z-.36],.023,'343445',-1)
 box(x,y,z,.387,.164,.321,'414354',-1)
 box(x,y-.098,z-.057,.317,.047,.22,'fff5b4',1.9)
 box(x,y+.105,z,.382,.039,.29,snow)
 glow(x,y-.16,z,'fff9dc',k*2.84,.65)
}
function storefront(i,w,flank=false){
 let a=shops[i],brand=a[2],light=i%2?'ffdeb2':'cbf7ff'
 sign(0,1.88,-2.35,w,3.76,undefined,0,dark)
 box(0,3.5,-1,w,.16,2.6,'727987')
 box(0,.083,-1,w,.193,2.4,'777985')
 let kind=i===1||i===12?0:[6,8,10].includes(i)?2:[4,5,11,13].includes(i)?4:6
 const food=kind===2,arcade=kind===0,frameColor=food?'583326':'35333e'
 if(food)light='ffbf74'
 let n=Math.max(3,Math.round(w/2.6)),bw=(w-.3)/n
 for(let j=0;j<n;j++){
  let x=bw*(j+.5-n*.5)
  const door=j===Math.floor(n/2),type=kind+((i+j)%2)
  racks((i+j)%6)
  let depth=door?-2.19:food?-1.04:arcade?-.64:-.41
  sign(x,1.59,depth,bw-.025,2.833,display(type),food?.88:arcade?1.09:.965)
  box(x,2.81,depth+.073,bw,.09,.183,frameColor,-1)
  if(!food)box(x,2.742,depth+.092,bw*.936,.034,.142,light,1.5)
  let edge=x+bw/2
  if(door||j===Math.floor(n/2)-1)
   quad([edge,.14,0],[edge,.14,-2.25],[edge,3.46,-2.25],[edge,3.46,0],frameColor,-1)
  box(edge,1.773,.028,.086,3.28,.119,frameColor,-1)
  sign(edge,1.791,.092,.023,3.28,undefined,0,'c7c9c3')
  if(door){
   for(let a of [-1,1]){
    box(x+a*.029,1.533,.025,.05,2.56,.083,frameColor,-1)
    rod([x+a*.146,.927,.109],[x+a*.146,1.459,.109],.022,'c0b9ad',-1,8,.022,true)
    for(let y of [.943,1.433])box(x+a*.146,y,.072,.038,.042,.094,steel,-1)
   }
   box(x,2.702,.071,.317,.076,.096,dark)
   sign(x+.51,1.57,.095,.493,.237,label('営業中','OPEN','b11612','ffffff',1),.92)
   sign(x-.346,1.4,.076,.195,.127,label('自動','AUTO','243143','fafaff',1),.85)
   for(let a of [-1,1])sign(x+a*.62,1.126,.033,1.077,.041,undefined,.854,brand)
  }else{
   racks((i+j+2)%6)
   if(rand()<.63 && !food && !arcade && j%2===0)billboard(x+(rand()-.5)*bw*.35,1.47,.104,.668,.954,ad((i+j)%5),.91)
   else if(food){
    for(let a=-2;a<=2;a++)box(x+a*bw*.185,1.58,.04,.048,2.58,.087,'553126')
   }else if(!arcade){
    for(let y of [.718,1.281,1.844,2.403])box(x,y,depth+.104,bw-.01,.039,.207,'767476',-1)
    if(j%2)sign(x-.275,2.31,.022,.465,.254,label('免税','TAX FREE','bd1416','ffffff',1),.92)
   }else for(let a of [-1,1]){
    box(x+a*.48*bw,1.62,depth+.22,.042,2.6,.068,j%2?'ff3b68':'51c7ff',1.6)
   }
  }
  box(x,2.84,0,bw,.085,.09,steel,-1)
  box(x,.285,0,bw,.225,.13,frameColor,-1)
  if(arcade)sign(x,3.105,-.012,bw,.43,j===0?logo(i):label(j%2?'クレーンゲーム':'プリクラ',j%2?'PRIZE  1F':'PHOTO  2F','841722','fff7e1'),.986)
  else sign(x,3.105,-.012,bw,.43,logo(i),.82)
  sign(x,1.624,.006,bw-.042,2.44,undefined,-2,'26374a')
 }
 for(let l of [-1,1]){
  box(l*(w/2-.16),1.83,-1,.36,3.51,2.5,'494655')
  box(l*(w/2-.16),1.88,.3,.087,3.27,.048,light,1.93)
 }
 box(0,.181,.043,w-.12,.039,.024,'a3a4b0',-1)
 box(0,3.58,.53,w,.19,1.6,brand)
 box(0,3.72,.64,w,.104,1.47,snow)
 for(let j=-1;j<=1;j++)glow(w*.32*j,3.41,1.22,light,2.1,.254)
 box(0,3.465,1.17,w*.92,.03,.055,light,2.5)
 billboard(0,4.52,.37,w-.2,1.48,flank&&i===1?label("クレーンゲーム　プリクラ","G I G A    PRIZE   •   PHOTO   •   ARCADE","bd0d1d"):logo(i),1.1)
 pool(0,1.2,w*.7,6,brand,.41)
 pool(0,.4,w*.7,4,light,.39)
}
function building(x,z,r,w,fl,i,id,style=0){
 frame(x,z,r);group('block'+id)
 let h=5.45+fl*3.28,base=pick(['9f968f','7d8593','657082','9f9a94','606776','999b9e'])
 if(style===1)base=shops[i][2]
 solid(0,-7.8,w,16.14)
 const [cx,,cz]=point(0,0,-9)
 const along=Math.abs(x)<14
 plot(cx,cz,along?6:w*.5-.05,along?w*.5-.05:6,h-.07)
 box(0,(h+3.6)/2,-7.99,w,h-3.6,15.98,base)
 box(0,1.8,-9.15,w-(Math.abs(z)<15&&Math.abs(x)<14?4.92:0),3.6,13.27,base)
 storefront(i,w)
 let bays=Math.max(3,Math.round((w-1)/2.1)),bw=(w-.86)/bays
 let full=style===2||style===1
 for(let f=0;f<fl;f++){
  let y=5.55+f*3.28,wh=full?3.04:1.73
  box(0,y,.075,w,.16,.24,full?'485164':'80808a',-1)
  box(0,y+.097,.128,w,.038,.15,snow)
  if(!full)box(0,y+.56,.08,w-.65,.155,.28,'38333b')
  for(let j=0;j<bays;j++){
   let x=bw*(j+.5-bays/2)
   sign(x,y+1.54,.033,bw-.08,wh,pane(Math.floor(rand()*12)),rand()<.38?.76:.29)
   box(x+bw*.5,y+1.53,.1,.068,wh,.2,full?'c7d0df':'343544',-1)
  }
  box(0,y+2.1,.063,w-.77,.061,.115,'323844')
 }
 for(let j of [-1,1]){
  box(j*(w/2-.145),h/2+2.6,.114,.295,h-4.85,.42,base)
  rod([j*(w/2-.14),.12,.38],[j*(w/2-.14),h+.04,.38],.069,steel,-1)
 }
 box(0,h+.24,-7.9,w+.23,.49,16.37,'515568')
 box(0,h+.54,-7.9,w+.29,.125,16.43,snow)
 if(i%3)box(-w*.2,h+2,-7,w*.46,4,6,'6e7984')
 for(let j=0;j<3;j++){
  let x=(rand()-.5)*w,y=rand()*6+1
  rod([x,h,-2],[x,h+y,-2],.045,dark)
  for(let a=0;a<4;a++)box(x,h+y-a*.26,-2,.89,.038,.06,steel)
 }
 if(id%3!==0||style===1)billboard(0,h-2.3,.59,w-.4,5.68,logo(i,2),1.09)
 if(id%4!==3&&fl>3){
  let ah=Math.min(fl*3.28-6,style===1?12.3:9.8),aw=Math.min(w*.74,ah*.74)
  billboard((id%2?.08:-.08)*w,5.98+ah*.5,.66,aw,ah,id===1?partsStore():ad(id%5),id===1?1.17:.932)
 }else for(let j=1;j<fl-2;j+=2)billboard(0,5.95+j*3.28,.39,w*.8,1.12,logo((i+j)%16))
 if(id===1){
  for(let a of [-1,1]){
   let x=a*(w*.5-.165)
   box(x,13.46,.587,.318,16.37,.611,'edae15',.88)
   for(let y=5.86;y<21.57;y+=.332){
    sign(x,y,.902,.169,.137,undefined,1.61,'fff19a')
    if(y%1<.343)glow(x,y,.946,'ffba38',1.38,.52)
   }
  }
 }
 if(id%5!==3){
  let l=id%2?1:-1,x=l*(w*.5-.65)
  billboard(x,10.2,.9,1.14,8.64,logo(i,1),1.36)
  for(let z of [1.19,1.91])box(x,10.2,z,.145,8.67,.15,'363849')
  box(x,10.2,1.44,.14,8.75,1.38,dark)
  for(let k of [-1,1]){
   let a=x+k*.08
   let u=k>0?2.09:.87,v=k>0?.87:2.09
   quad([a,5.95,u],[a,5.95,v],[a,14.45,v],[a,14.45,u],'ffffff',1.25,logo((i+3)%16,1),[k,0,0])
  }
 }
 // Distance mesh keeps the street elevation but omits projecting fixtures.
 if(Math.abs(z)<38){
  for(let j of [-1,0,1]){
   fixture(w*.366*j,h+.76,1.45)
   fixture(w*.327*j,5.56,1.04,.58)
  }
  for(let y=6.41;y<h-.4;y+=2.88){
   for(let a of [-1,1])box(a*(w*.5-.23),y,.294,.29,.108,.324,steel,-1)
  }
 }
 group('simple'+id)
 box(0,h*.5,-8.05,w,h,15.96,base)
 sign(0,1.82,.012,w-.32,3.25,racks(i%6),.64)
 sign(0,4.52,.37,w-.18,1.48,logo(i),1.12)
 box(0,3.61,.53,w,.22,1.66,'686977')
 for(let j=0;j<fl;j++){
  sign(0,7+j*3.28,.044,w-.72,2.174,pane((i+j)%12),.54)
 }
 if(id%3!==0||style===1)sign(0,h-2.3,.59,w-.4,5.68,logo(i,2),1.09)
 if(id%4!==3&&fl>3){
  let ah=Math.min(fl*3.28-6,style===1?12.3:9.8)
  sign((id%2?.08:-.08)*w,5.98+ah*.5,.66,Math.min(w*.74,ah*.74),ah,id===1?partsStore():ad(id%5),id===1?1.17:.932)
 }
 if(id%5!==3)sign((id%2?1:-1)*(w*.5-.65),10.2,.9,1.14,8.64,logo(i,1),1.36)
 if(Math.abs(z)<15 && Math.abs(x)<14)returns(Math.sign(x),Math.sign(z),Math.abs(z)-w/2-.06,h,i,id)
}
export function city(){
 let id=0
 for(let side of [1,-1])for(let dir of [-1,1]){
  let edge=7
  for(let j=0;j<6;j++){
   let w=[12.4,8.6,10,11,9,11][j]+(side===1&&dir<0?0:rand()*1.9-1)
   let i=side===1?(dir<0?[1,2,9,3,4,10]:[15,8,13,5,9,12]):(dir<0?[0,11,4,6,7,10]:[3,14,5,8,0,7])
   if(dir<0&&j===3){edge=50.17;id++;continue}
   if(dir<0&&j===2)w=38.54-edge
   building(side*(12.6+rand()*.48),dir*(edge+w*.5),-side*PI/2,w,[6,7,5,9,6,5][j]+Math.floor(rand()*2),i[j],id++,[1,1,0,2,0,0][j])
   edge+=w+.28
  }
  for(let j=0;j<3;j++)building(side*(34.5+j*10.45),dir*7.35,dir<0?0:PI,10.2,3+Math.floor(rand()*5),(id+6)%16,id++)
 }
 frame();group('far')
 for(let j=0;j<120;j++){
  let a=rand()*tau,r=72+rand()*65,h=13+rand()*53,w=8+rand()*16
  let x=Math.cos(a)*r,z=Math.sin(a)*r
  if(Math.abs(x)<18||Math.abs(z)<14||Math.abs(x)<40&&Math.abs(z)<80)continue
  group("skyline"+Math.floor((a/Math.PI)*4))
  frame(x,z,Math.abs(x)>Math.abs(z)?-Math.sign(x)*PI/2:z>0?PI:0)
  box(0,h/2,-7,w,h,14,'4e5462')
  for(let y=4;y<h-2;y+=3.45){
   for(let k=-w/2+1.2;k<w/2;k+=2.32)sign(k,y,.021,2,1.66,pane(Math.floor(rand()*10)),rand()>.65?.72:.18)
  }
  if(j%3)box(0,h+.34,0,.21,.16,.14,'ff2636',2.6)
 }
 frame()
}
function returns(side,dir,edge,h,i,id){
 group('return'+id)
 frame(side*20.76,dir*edge,dir<0?0:PI)
 let w=15.58
 for(let k of [-1,1]){
  let x=k*5.36
  box(x,h-5.54,.46,.091,10.85,.62,'3d4050',-1)
  for(let u=0;u<12;u++)box(x,h-.68-u*.901,.37,.46,.041,.65,steel)
 }
 box(0,1.83,-5.61,w-4.65,3.65,6.02,dark)
 storefront(i,w,true)
 solid(0,-2,w,4.38)
 for(let j=-3;j<=3;j++){
  let x=j*2.42
  box(x,5.54,.13,2.41,.16,.45,steel)
  for(let y=7;y<h-1;y+=3.28){
   if(i===1){
    sign(x,y,.141,2.414,3.29,undefined,.31,'c72733')
    box(x+1.17,y,.202,.066,3.29,.082,'e09c86',.87)
    box(x,y+1.21,.207,2.42,.049,.079,'eab893',.998)
   }else box(x,y,.06,2.39,2.45,.19,dark)
   sign(x,y,.166,2.18,2.23,pane(Math.floor(rand()*12)),i===1?.69:.62,i===1?'ff7077':'ffffff')
   box(x,y,.178,.082,2.33,.051,'969ead',-1)
   box(x,y+1.24,.125,2.42,.12,.35,snow)
  }
 }
 for(let j of [-2,-1,0,1,2])fixture(j*2.4,h+.32,1.36)
 let map=i===1?arcadeWall():ad((id+2)%5)
 billboard(0,h-5.54,.68,10,10.56,map,1.064)
 for(let a of [-1,1]){
  let x=a*7.32
  billboard(x,10.51,.69,.96,9.73,logo((i+4)%16,1),1.22)
  for(let k=0;k<2;k++){
   let r=x+a*(.61+k*.16)
   rod([r,3.62,.36],[r,h+.3,.36],.055,steel,-1)
   for(let y=4;y<h;y+=1.2)box(r,y,.28,.15,.041,.33,dark)
  }
 }
 if(i===1){
  billboard(0,7.01,.51,8.3,2.51,label('ゲーム　フロア','2F     3F     4F     5F','cf111b'),1.128)
  for(let k of [-1,1])billboard(k*3.1,10.4,.57,5.91,2.02,logo(k<0?9:10),1.012)
 }else for(let j=0;j<3;j++)billboard(0,6.68+j*2.43,.51,7,2.14,logo((i+j+7)%16),1.1)
}
