import * as T from 'three'
import {canvas} from './art.js'

// 6.4 m aggregate sample. R = chips, G = a tar repair or a fissure,
// B = worn grit. Two rotated projections break up visible repetition.
export function asphalt(){
 let g=canvas(1024),seed=106
 const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 let p=g.createImageData(1024,1024)
 for(let i=0;i<p.data.length;i+=4){
  let chip=rng()-.5
  p.data[i]=121+chip*172
  p.data[i+1]=255
  p.data[i+2]=rng()*255
  p.data[i+3]=255
 }
 g.putImageData(p,0,0)
 for(let i=0;i<24000;i++){
  g.fillStyle=rng()<.7?'#0bff187f':'#ffffec96'
  g.fillRect(rng()*1024,rng()*1024,.5+rng()*2,1+rng()*2)
 }
 function split(x,y,a,n,w,fork){
  g.beginPath();g.moveTo(x,y)
  let branches=[]
  for(let i=0;i<n;i++){
   let q=a+(rng()-.5)*1.75,d=2+rng()*6
   x+=Math.cos(q)*d;y+=Math.sin(q)*d
   if(Math.min(x,1024-x,y,1024-y)<6)break
   a+=(rng()-.5)*.38
   g.lineTo(x,y)
   if(fork&&rng()<.09)branches.push([x,y,a+(rng()<.5?-.88:.88)])
  }
  g.strokeStyle='#7c627b69';g.lineWidth=w*3;g.stroke()
  g.strokeStyle='#320444dc';g.lineWidth=w;g.stroke()
  for(let b of branches)split(...b,5+25*rng(),w*.45,false)
 }
 for(let j=0;j<7;j++)split(86+rng()*843,86+rng()*823,rng()*6.28,58+rng()*96,1.25+rng()*2,true)
 let map=new T.CanvasTexture(g.canvas)
 map.wrapS=map.wrapT=T.RepeatWrapping;map.anisotropy=4
 return map
}
