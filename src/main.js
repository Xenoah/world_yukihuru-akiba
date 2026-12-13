import {commuters} from './commuters.js'
import {utilities} from './utilities.js'
import {vehicles} from './vehicles.js'
import {player,controls,update,keys,reset} from './player.js'
import {soundscape} from './sound.js'
import {quality,adaptive} from './render.js'
import {horizon} from './horizon.js'
import {railway,moveTrain} from './rail.js'
import {winter} from './winter.js'
import {equipment,initMachines} from './equipment.js'
import {roads,signal} from './road.js'
import {city} from './city.js'
import {camera,renderer,draw,setup,resize} from './render.js'
const views={opening:[-6.72,1.28,7.38,-.592,.303],tower:[-7.9,1.374,-9.07,-1.298,.376],bokeh:[-10.5,1.712,-26.42,-.88,.043],approach:[-4.44,1.39,-14.01,-.33,.107],square:[-7.08,1.58,8.65,-.583,.266],westward:[-14.27,1.68,-.17,-1.22,.216],lights:[-5.3,1.38,-11.11,-.95,.204],people:[6.8,1.59,-7.1,-1.145,-.101],wait:[4.9,1.52,-6.3,-1.22,-.063],train:[-1,1.64,-32.7,.06,.507],facade:[-5,1.67,-10,-1.48,.432],counter:[10.02,1.7,-12.6,-1.28,.056],lamp:[3,1.64,-7.6,-.79,.02],low:[-3.82,1.04,10.4,-.345,.063],photo:[-6.8,1.56,8.6,-.585,.247],alley:[-17.5,1.7,-2.99,-1.39,.22],bridge:[-2.2,1.55,-24,-.12,.19],city:[-5.95,1.66,12.67,-.475,.179],slush:[4.54,1.04,-9.71,.098,-.75],walk:[-7.06,1.66,-4.75,.744,-.077],reverse:[-10.52,1.73,15,3.26,.14],vehicle:[3.22,1.43,-14.12,-.648,-.09],side:[-2,1.63,1.54,1.49,.045],path:[10.06,1.72,-11,-.09,.04],can:[9.65,1.56,-9.55,-1.765,-.238],home:[-6.47,1.62,9.16,-.56,.239],corner:[3,1.64,4,-.96,.39],shop:[9.4,1.76,-12,-1.57,.03],street:[1,1.63,23,.02,.095],west:[-2,1.68,0,1.57,.09],north:[0,1.64,-28,-.23,.17],south:[-3,1.65,-16,2.82,.19],ground:[5,1.61,-11,-1.1,-.48]}
async function start(){
 await document.fonts.load('900 40px AK')
 city();roads();equipment();winter();railway();horizon();vehicles();utilities();commuters();setup();initMachines();signal(0);quality(!(matchMedia('(pointer:coarse)').matches||navigator.maxTouchPoints>0));controls()
 const hud=document.querySelector('#hud')
 function shot(name){
  let [x,y,z,yaw,pitch]=views[name]||views.home
  hud.hidden=!name.startsWith('ui')
  camera.position.set(x,y,z);camera.rotation.set(pitch,yaw,0)
  moveTrain(2);let stats=draw(2,0)
  return {name,...stats}
 }
 window.onresize=resize;window.shot=shot
 document.querySelector('#load').remove();window.ready=true
 if(location.search.includes('test')){
  window.test={player,update,reset,keys,quality,draw,moveTrain}
  return
 }
 hud.hidden=false
 let prev=performance.now(),time=2
 renderer.setAnimationLoop(now=>{
  const dt=Math.max(0,(now-prev)*.001);prev=now
  if(document.hidden)return
  time+=Math.min(.24,dt)
  signal(dt);update(Math.min(.128,dt))
  soundscape(Math.abs(player.z+44.34),moveTrain(time))
  draw(time,Number(player.torch))
  if(dt>0)adaptive(dt)
 })
}
start().catch(e=>{console.error(e);document.querySelector('#load').textContent='WebGL 2 を使用できません。ブラウザの設定をご確認ください。 '+e})
