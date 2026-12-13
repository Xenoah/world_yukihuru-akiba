import {capture} from './probes.js'
import {compact} from './visibility.js'
import * as T from 'three'
export const PI=Math.PI, tau=PI*2
let state=98541
export function rand(){state=Math.imul(state,1664525)+1013904223>>>0;return state/4294967296}
export function pick(a){return a[Math.floor(rand()*a.length)]}
export const world=new T.Scene(), solids=[], actions=[], glows=[]
export const V=(...a)=>new T.Vector3(...a)
export function rgb(s){return typeof s==='string'?[0,2,4].map(i=>parseInt(s.slice(i,i+2),16)/255):s}
const data=new Map()
let current,G,ox=0,oz=0,s=0,c=1
export function group(id='all'){
 if(!data.has(id))data.set(id,{micro:[],faces:[],volumes:[],pos:[],norm:[],tint:[],uv:[],indices:[]})
 G=data.get(id);current=id
}
group()
// Record optional sub-pixel details in the same vertex streams as the shell.
export function detail(on){
 if(on)G.begin=G.indices.length
 else G.micro.push([G.begin,G.indices.length])
}
export function frame(x=0,z=0,r=0){ox=x;oz=z;s=Math.sin(r);c=Math.cos(r)}
export function point(x,y,z){return [ox+x*c+z*s,y,oz+z*c-x*s]}
export function solid(x,z,w,d,top=100,bottom=0){
 let [u,,v]=point(x,0,z)
 solids.push([u,v,(Math.abs(c*w)+Math.abs(s*d))*.5,(Math.abs(c*d)+Math.abs(s*w))*.5,top,bottom])
}
export function action(x,y,z,label,run,r=2.5){actions.push({p:V(...point(x,y,z)),label,run,r})}
export function glow(x,y,z,color,r=1,power=.5){glows.push([...point(x,y,z),...rgb(color),r,power])}
function vertex(p,n,t,u,v,k){
 G.pos.push(ox+p[0]*c+p[2]*s,p[1],oz+p[2]*c-p[0]*s)
 G.norm.push(n[0]*c+n[2]*s,n[1],n[2]*c-n[0]*s)
 G.tint.push(...t,k); G.uv.push(u,v)
}
const blank=[-1,0,-1,0]
// Winding is bottom left to top left when viewed from the emitting side.
export function quad(a,b,d,e,col,k=0,uv=blank,n){
 if(!n)n=V(...b).sub(V(...a)).cross(V(...e).sub(V(...a))).normalize().toArray()
 let j=G.pos.length/3,t=rgb(col)
 vertex(a,n,t,uv[0],uv[1],k); vertex(b,n,t,uv[2],uv[1],k)
 vertex(d,n,t,uv[2],uv[3],k); vertex(e,n,t,uv[0],uv[3],k)
 G.indices.push(j,j+1,j+2,j,j+2,j+3)
}
export function sign(x,y,z,w,h,uv,k=1,col='ffffff'){
 if(uv && /^(block|return|overpass)/.test(current))capture(...point(x,y,z),s,c,w,h,uv,k)
 const last=current;if(k===-2)group("glass")
 quad([x-w/2,y-h/2,z],[x+w/2,y-h/2,z],[x+w/2,y+h/2,z],[x-w/2,y+h/2,z],col,k,uv,[0,0,1])
 if(k===-2)group(last)
}
export function box(x,y,z,w,h,d,t,k=0){
 let l=x-w*.5,r=x+w*.5,b=y-h*.5,a=y+h*.5,f=z+d*.5,v=z-d*.5
 const idx=G.indices.length,owner=G.volumes.length
 G.volumes.push([l,r,b,a,v,f,ox,oz,s,c])
 G.faces.push([idx,3,l,r,b,a,f,f,owner],[idx+6,-3,l,r,b,a,v,v,owner],[idx+12,1,r,r,b,a,v,f,owner],[idx+18,-1,l,l,b,a,v,f,owner],[idx+24,2,l,r,a,a,v,f,owner],[idx+30,-2,l,r,b,b,v,f,owner])
 let A=[l,b,f],B=[r,b,f],C=[r,a,f],D=[l,a,f],E=[l,b,v],F=[r,b,v],H=[r,a,v],I=[l,a,v]
 quad(A,B,C,D,t,k,blank,[0,0,1]);quad(F,E,I,H,t,k,blank,[0,0,-1])
 quad(B,F,H,C,t,k,blank,[1,0,0]);quad(E,A,D,I,t,k,blank,[-1,0,0])
 quad(D,C,H,I,t,k,blank,[0,1,0]);quad(E,F,B,A,t,k,blank,[0,-1,0])
}
export function rod(a,b,r,col,k=0,m=7,r2=r,caps=false){
 let A=V(...a),B=V(...b),axis=B.clone().sub(A).normalize()
 let u=V(0,1,0);if(Math.abs(axis.y)>.95)u.set(1,0,0)
 u.cross(axis).normalize();let v=axis.clone().cross(u)
 let t=rgb(col),o=G.pos.length/3
 for(let j=0;j<m;j++){
  let q=j*tau/m,n=u.clone().multiplyScalar(Math.cos(q)).addScaledVector(v,Math.sin(q)),N=n.toArray()
  vertex(A.clone().addScaledVector(n,r).toArray(),N,t,-1,0,k)
  vertex(B.clone().addScaledVector(n,r2).toArray(),N,t,-1,0,k)
  let i=o+j*2,l=o+(j+1)%m*2
  G.indices.push(i,l,l+1,i,l+1,i+1)
  if(caps&&j>0&&j<m-1)G.indices.push(o,i+2,i,o+1,i+1,i+3)
 }
}
export function cable(pts,r,col,k=0,m=5){
 for(let i=1;i<pts.length;i++)rod(pts[i-1],pts[i],r,col,k,m)
}
export function arc(a,b,dip,r,col){
 let pts=[]
 for(let i=0;i<=12;i++){let t=i/12;pts.push(a.map((x,j)=>x+(b[j]-x)*t-(j===1?dip*t*(1-t)*4:0)))}
 cable(pts,r,col,0,4)
}
export const meshes={}
export function finish(mat){
 for(let [id,d] of data){
  let g=new T.BufferGeometry()
  d=compact(d,/^(block|simple|return|end|far|skyline|machine|barrier|overpass)/.test(id))
  data.delete(id)
  for(let [k,key,size] of [['position','pos',3],['normal','norm',3],['tint','tint',4],['uv','uv',2]])
   g.setAttribute(k,new T.BufferAttribute(d[key],size,key==="norm"||key==="uv"))
  g.setIndex(d.indices);g.computeBoundingSphere()
  if(d.far){
   // One full vertex buffer, two index lists. No duplicate vertex upload.
   const light=new T.BufferGeometry()
   for(let [key,val] of Object.entries(g.attributes))light.setAttribute(key,val)
   light.setIndex(d.far);light.boundingSphere=g.boundingSphere
   const alias=new T.Mesh(light,mat)
   meshes['reduced'+id]=alias;world.add(alias)
  }
  const mesh=new T.Mesh(g,mat)
  if(/^(waiting|tree|bicycle|post|stand|machine|van|hvac|lamp|rails|drift|return|light)/.test(id)){
   let r=g.boundingSphere.radius
   mesh.userData.maxDistance=/^(bicycle|stand|hvac)/.test(id)?36:/^(waiting|tree|machine|post|rails|drift)/.test(id)?53:82
   mesh.userData.center=g.boundingSphere.center
   mesh.userData.radius=r
  }
  meshes[id]=mesh;world.add(mesh)
 }
 data.clear()
}

// Loft smooth or hard-edged profiles with shared vertices. Each horizontal
// ring starts at the right side and turns toward +Z. No hidden end caps.
export function loft(rings,col,k=0){
 const m=rings[0].length,t=rgb(col)
 for(let j=0;j<rings.length;j++){
  let row=rings[j],next=rings[Math.min(j+1,rings.length-1)],prev=rings[Math.max(j-1,0)]
  const start=G.pos.length/3
  for(let a=0;a<m;a++){
   let b=(a+1)%m,l=(a+m-1)%m
   let e=V(...next[a]).sub(V(...prev[a]))
   let tangent=V(...row[b]).sub(V(...row[l]))
   let n=e.cross(tangent).normalize()
   vertex(row[a],n.toArray(),t,-1,0,k)
   if(j){
    let o=start-m
    G.indices.push(o+a,start+a,start+b,o+a,start+b,o+b)
   }
  }
 }
}
export function oval(rows,col,k=0,N=10){
 loft(rows.map(([x,y,z,w,d])=>Array.from({length:N},(_,j)=>{
  let a=tau*j/N
  return [x+w*Math.cos(a),y,z+d*Math.sin(a)]
 })),col,k)
}
