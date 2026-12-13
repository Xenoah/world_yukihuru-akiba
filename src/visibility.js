import {Frustum,Matrix4} from 'three'

// Opaque volumes inside each occupied lot. A group is hidden only if one convex
// volume occludes all eight corners. Never use traffic, canopies or glass as blockers.
const blockers=[]
export function plot(x,z,w,d,h){blockers.push([x-w,x+w,z-d,z+d,h])}
const frustum=new Frustum(),vp=new Matrix4()
function blocked(camera,box){
 const {x:X,z:Z,y:Y}=camera.position,{min:a,max:b}=box
 next:for(const [left,right,near,far,height] of blockers){
  if(!(b.x<left || a.x>right || b.z<near || a.z>far))continue
  if(Math.max(X,b.x)<left||Math.min(X,a.x)>right||Math.max(Z,b.z)<near||Math.min(Z,a.z)>far)continue
  for(let i=0;i<4;i++){
   let dx=((i&1)?a.x:b.x)-X,dz=((i&2)?a.z:b.z)-Z
   let ix=1/(dx||1e-7),iz=1/(dz||1e-7)
   let l=(left-X)*ix,r=(right-X)*ix,n=(near-Z)*iz,f=(far-Z)*iz
   let t=Math.max(.00001,Math.min(l,r),Math.min(n,f))
   if(t>=Math.min(.9999,Math.max(l,r),Math.max(n,f))||Y+t*(b.y-Y)>height)continue next
  }
  return true
 }
 return false
}
let groups
export function cull(meshes,camera,reflected){
 if(!groups)groups=Object.entries(meshes).filter(([k])=>!/^(chuo|stop|walk|drink|glass|all)/.test(k)).map(([,m])=>{
  m.geometry.computeBoundingBox()
  return m
 })
 camera.updateMatrixWorld()
 frustum.setFromProjectionMatrix(vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
 for(let m of groups){
  if(!reflected)m.visible=m.userData.saved
  else m.userData.saved=m.visible
  if(!m.visible||!m.layers.test(camera.layers))continue
  const box=m.geometry.boundingBox
  if(!frustum.intersectsBox(box)||blocked(camera,box))m.visible=false
 }
}
export function restore(){for(let m of groups)m.visible=m.userData.saved}

// Strip fully enclosed faces before allocating GPU buffers. A solid can only
// occlude a face in the same batch, so LOD changes never expose a cutout.
export const geometryReport={source:0,removed:0,bytes:0}
export function compact(d,frontToBack){
 const {pos,norm,tint,uv,indices,faces,volumes}=d
 geometryReport.source+=indices.length/3
 const removed=new Set()
 for(let [index,axis,x1,x2,y1,y2,z1,z2,owner] of faces){
  if(axis===2&&y1>4.7){removed.add(index);continue}
  for(let i=0;i<volumes.length;i++){
   if(i===owner)continue
   if(volumes[i][6]!==volumes[owner][6]||volumes[i][7]!==volumes[owner][7]||volumes[i][8]!==volumes[owner][8]||volumes[i][9]!==volumes[owner][9])continue
   let [a,b,c,e,f,g]=volumes[i]
   if(x1<a||x2>b||y1<c||y2>e||z1<f||z2>g)continue
   if((axis===1&&b>x2)||(axis===-1&&a<x1)||(axis===2&&e>y2)||(axis===-2&&c<y1)||(axis===3&&g>z2)||(axis===-3&&f<z1)){
    removed.add(index);break
   }
  }
 }
 const remap=new Int32Array(pos.length/3).fill(-1)
 const far=d.micro.length?[]:null
 let next=0,ptr=0,range=0
 for(let i=0;i<indices.length;){
  if(removed.has(i)){i+=6;continue}
  while(range<d.micro.length&&d.micro[range][1]<=i)range++
  const micro=range<d.micro.length&&d.micro[range][0]<=i
  let j=indices[i++]
  if(remap[j]<0)remap[j]=next++
  if(far&&!micro)far.push(remap[j])
  indices[ptr++]=remap[j]
 }
 indices.length=ptr
 // Facades are authored from the back wall outwards. Emit the last
 // (street-facing) details first, letting early depth discard the wall.
 if(frontToBack){
  for(let i=0,j=ptr-3;i<j;i+=3,j-=3)for(let k=0;k<3;k++){
   const tmp=indices[i+k]
   indices[i+k]=indices[j+k];indices[j+k]=tmp
  }
 }
 geometryReport.removed+=removed.size*2
 // Indices for rods wrap. Repack from the source, never in-place.
 const packed={indices,far}
 for(let [name,arr,stride] of [['pos',pos,3],['norm',norm,3],['tint',tint,4],['uv',uv,2]]){
  const out=name==='norm'?new Int8Array(next*stride):name==='uv'?new Int16Array(next*stride):new Float32Array(next*stride)
  const scale=name==='norm'?127:name==='uv'?32767:1
  for(let j=0;j<remap.length;j++)if(remap[j]>=0){
   for(let k=0;k<stride;k++)out[remap[j]*stride+k]=scale===1?arr[j*stride+k]:Math.round(arr[j*stride+k]*scale)
  }
  geometryReport.bytes+=out.byteLength
  packed[name]=out
 }
 geometryReport.bytes+=(ptr+(far?.length||0))*(next<=65535?2:4)
 return packed
}
