import {frame,point,box,quad,sign,rod,arc,solid,action,glow,group,rand,pick,PI,tau,meshes} from './mesh.js'
import {logo,label,cans,ad} from './art.js'
import {pool,dark,snow,steel} from './city.js'
let machines=[]
function vending(x,z,r,i){
 frame(x,z,r);group('machine'+i)
 let color=['c91319','cbcdcf','164fa9'][i%3],key='drink'+i
 box(0,1.015,0,1.08,1.79,.73,color)
 for(let x of [-.39,.39]){
  box(x,.141,0,.2,.13,.86,'363338')
  box(x,.195,.39,.175,.035,.051,steel)
 }
 box(0,1.947,0,1.1,.08,.76,snow)
 for(let side of [-1,1]){
  box(side*.505,1.392,.38,.021,.961,.05,'bbb8ad',-1)
  box(side*.533,1.006,.364,.014,1.78,.026,color,-4)
 }
 box(0,1.875,.377,1.034,.036,.068,color,-4)
 box(0,1.852,.402,.964,.011,.034,'fffdef',1.45)
 box(0,1.412,.376,.99,.907,.037,'30313c',-1)
 sign(0,1.427,.397,.943,.841,cans(),1.058)
 sign(0,1.422,.401,.957,.85,undefined,-2,"bbd8df")
 for(let j=0;j<3;j++){
  let y=1.002+j*.279
  box(0,y,.419,.97,.047,.045,dark)
  for(let k=0;k<10;k++){
   let x=(k-4.5)*.092
   sign(x,y,.443,.075,.038,undefined,-1,'acaaaa')
   sign(x,y,.444,.069,.033,undefined,0,'273146')
   box(x,y,.448,.056,.021,.013,j<2?'73bfff':'ff7732',1.12)
   sign(x,y+.005,.456,.041,.003,undefined,1.53,'fffef6')
  }
 }
 sign(-.171,.785,.37,.634,.226,label('おいしい毎日','AKIBA   BEVERAGE','d7191a'),.95)
 box(.348,.402,.382,.281,.264,.028,'575964',-1)
 for(let k=0;k<7;k++)sign(.349,.374-.013*k,.398,.24,.006,undefined,0,'161c22')
 box(.347,.449,.404,.221,.106,.036,'141b24')
 box(.347,.449,.426,.185,.023,.011,steel,-1)
 sign(.347,.459,.434,.144,.006,undefined,1.17,'85fbad')
 box(.258,.667,.443,.103,.081,.041,dark,-1)
 sign(.258,.671,.465,.075,.014,undefined,0,'192131')
 box(.395,.666,.47,.052,.011,.024,'bd5a13')
 box(0,.251,.371,.63,.018,.019,'393c47',-1)
 box(0,.412,.39,.673,.242,.053,dark)
 box(0,.302,.433,.654,.019,.074,'727477',-1)
 box(0,.45,.42,.605,.114,.07,'0c0d19')
 sign(0,.526,.46,.335,.061,label('商品取出口','','191d27','ffffff',1),.8)
 box(.336,.765,.394,.315,.335,.061,'222431')
 sign(.33,.868,.426,.263,.09,label('販売中','','132128','64ffaa',1),1)
 box(.329,.758,.448,.24,.055,.036,'8c939c',-1)
 box(.329,.765,.471,.172,.014,.012,'1a1b22')
 rod([.393,.666,.424],[.393,.666,.461],.041,'e0913a',-1,16,.041,true)
 for(let a of [-1,1])for(let y of [.21,.572,.974,1.854])
  rod([.519*a,y,.363],[.519*a,y,.371],.008,steel,-1,7,.008,true)
 solid(0,.026,1.11,.866,1.97)
 pool(0,.58,2.42,2.69,'c6e3ff',.44);glow(0,1.75,.43,'d3eaff',1.51,.17)
 group(key)
 rod([0,.333,.472],[0,.46,.472],.038,'ef8426',0,18,.038,true)
 for(let a of [.337,.456])rod([0,a,.472],[0,a+.009,.472],.039,'efefef',-1,16,.039,true)
 sign(0,.401,.512,.058,.079,label('茶','','e54b0c','ffffff',1),1)
 machines.push(key)
 let labelText=()=>meshes[key].visible?'お茶を取り出す':'温かいお茶を買う'
 action(0,1.08,.475,labelText,()=>{
  let m=meshes[key];m.visible=!m.visible
  return m.visible?'ゴトン　・　取出口にお茶が届きました':'温かいお茶を受け取りました'
 },2.7)
}
function sandwich(x,z,r,i){
 frame(x,z,r);group('stand'+i)
 solid(0,0,.68,.57,1.24)
 for(let a of [-1,1]){
  for(let s of [-1,1])rod([s*.33,.1,a*.282],[s*.33,1.307,0],.022,'5f6165',-1)
  let z=.252*a
  quad([-.315,.23,z],[.315,.23,z],[.315,1.30,.014*a],[-.315,1.30,.014*a],'ffffff',.89,ad(i%5),[0,.2,a])
 }
 box(0,1.3,0,.73,.054,.08,steel)
 box(0,1.34,0,.75,.035,.095,snow)
}
export function equipment(){
 for(let [i,z] of [-9.2,-25,12.2,27,54,-53].entries()){
  for(let s of [-1,1]){
   vending(11.78*s,z+(s<0?-.9:0),-s*PI/2,i*2+(s>0?1:0))
   sandwich(11.37*s,z+(s<0?-3:3.6),-s*PI/2+.34,i*2+(s>0?1:0))
  }
 }
 frame()
}
export function initMachines(){for(let k of machines)meshes[k].visible=false}
