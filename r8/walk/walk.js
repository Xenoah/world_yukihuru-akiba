import {loadFile,textureURL} from './packed.js';
import {district7} from './crowd7.js';
import * as T from './vendor/three.module.min.js';
import {railPose,walkerPose,buildingIndex,soundScene,trackFor} from './district.js';
import * as gl from './city.glsl.js';
import {collision,controls,guidedWalk} from './motion.js?fps=1';
const q=id=>document.querySelector(id),canvas=q('#street');
const search=new URLSearchParams(location.search),capture=search.has('still');
const U=value=>({value}),V=(x=0,y=0)=>new T.Vector2(x,y);
const base='../Unity/Assets/City/',texDir=base+'Textures/';
const progress=n=>q('progress').value=n;
// A single reusable ground shadow map. Feather footprints in metres, and
// pick up actual tyre contact points from the vehicle meshes, not their AABBs.
function contact(world,buf,x,y,W,H){
 const el=document.createElement('canvas');
 el.width=Math.min(2048,Math.ceil(W*8));el.height=Math.min(2048,Math.ceil(H*8));
 const ctx=el.getContext('2d'),sx=el.width/W,sy=el.height/H;
 ctx.fillStyle='black';ctx.fillRect(0,0,el.width,el.height);
 ctx.setTransform(sx,0,0,sy,-x*sx,-y*sy);ctx.fillStyle='white';
 for(const {center:[u,v,z],size:[w,d,h],angle} of world.boxes){
  if(z-h*.5>.32||z+h*.5<.34||Math.max(w,d)>15)continue;
  ctx.save();ctx.translate(u,v);ctx.rotate((angle||0)*Math.PI/180);
  const car=w>1.58&&w<2.1&&d>3.9&&d<5.5;
  const feather=car?.55:Math.min(.31,Math.max(.18,w*.34));
  ctx.globalAlpha=car?.185:.124;
  for(let i=0;i<10;i++){
   const k=(i*.13-.45)*feather;
   if(w+2*k>0&&d+2*k>0)ctx.fillRect(-w/2-k,-d/2-k,w+2*k,d+2*k);
  }
  ctx.restore();
 }
 const touched=new Set();
 for(const {name,material,offset,count} of world.meshes){
  if(!name.startsWith('Fleet_')||material!=='solid')continue;
  const verts=new Float32Array(buf,offset,count*12);
  for(let i=0;i<verts.length;i+=12){
   if(verts[i+2]>.016)continue;
   const u=verts[i],v=verts[i+1],key=Math.round(u*5)*65536+Math.round(v*5);
   if(touched.has(key))continue;
   touched.add(key);
   const g=ctx.createRadialGradient(u,v,.075,u,v,.38);
   g.addColorStop(0,'white');g.addColorStop(1,'rgba(255,255,255,0)');
   ctx.fillStyle=g;ctx.fillRect(u-.4,v-.4,.8,.8);
  }
 }
 const shade=new T.CanvasTexture(el);shade.flipY=false;shade.needsUpdate=true;
 return shade;
}
function irradiance(world,buf){
 const [x,y,bx,Y]=world.snowBounds||[-200,-200,260,300];
 // The raised platform continues east of the former street-level bounds.
 const X=world.station_walk?Math.max(bx,172):bx,W=X-x,H=Y-y;
 const w=Math.min(1536,Math.ceil(W*3)),h=Math.min(1536,Math.ceil(H*3)),sx=w/W,sy=h/H;
 const lower=new Float32Array(w*h*4),upper=new Float32Array(w*h*4);
 for(const {position:[u,v,z],rgb,power,radius:r} of world.lights){
  const platform=world.station_walk&&u>=102&&v<38&&v> -34&&z>8.2;
  const data=platform?upper:lower;
  const k=power*(platform?.91:.87)/(1.+Math.max(0,z-(platform?12:4))*.18);
  for(let i=Math.max(0,Math.floor((u-x-r)*sx));i<Math.min(w,(u-x+r)*sx);i++)
   for(let j=Math.max(0,Math.floor((v-y-r)*sy));j<Math.min(h,(v-y+r)*sy);j++){
    const d2=((i+.5)/sx+x-u)**2+((j+.5)/sy+y-v)**2;
    const f=Math.max(0,1-d2/(r*r))**2/(1+d2*.13)*k;
    const n=(j*w+i)*4;for(let c=0;c<3;c++)data[n+c]+=rgb[c]**1.7*f;
   }
 }
 const raster=data=>{
  const pixels=new Uint8Array(data.length);
  for(let i=0;i<data.length;i++)pixels[i]=Math.min(255,Math.round(data[i]*85));
  const tex=new T.DataTexture(pixels,w,h,T.RGBAFormat);
  tex.minFilter=tex.magFilter=T.LinearFilter;tex.needsUpdate=true;return tex;
 };
 const bounce=raster(lower),platformLight=raster(upper);
 const el=document.createElement('canvas');el.width=w;el.height=h;
 const ctx=el.getContext('2d');
 ctx.setTransform(sx,0,0,sy,-x*sx,-y*sy);
 // R blocks snow at street height. G blocks snow above the railway deck.
 // The tracks are open to the sky, unlike the covered boarding area.
 ctx.fillStyle='white';
 function path(points){
  ctx.beginPath();points.forEach(([a,b],i)=>i===0?ctx.moveTo(a,b):ctx.lineTo(a,b));
 }
 for(const poly of world.roofs||[]){path(poly);ctx.fill()}
 for(const poly of world.walls||[]){path(poly);ctx.fill()}
 if(world.bridge?.length){
  path(world.bridge);
  ctx.strokeStyle='white';ctx.lineWidth=10.7;ctx.stroke();
  ctx.strokeStyle='#ff0000';ctx.lineWidth=7.6;ctx.stroke();
 }
 const cover=new T.CanvasTexture(el);cover.flipY=false;cover.needsUpdate=true;
 return {bounce:U(bounce),platformLight:U(platformLight),bounceGain:U(3),shade:U(contact(world,buf,x,y,W,H)),cover:U(cover),rect:U(new T.Vector4(x,y,1/W,1/H))};
}
function startAudio(world,player,clock){
 const toggle=q('#audio'),walls=buildingIndex(world.walls||[]);
 const names=['Night','Street','Rail','Hum','Hall','Platform',...Object.values(trackFor)];
 const tracks=new Map(),files=new Map();
 let ctx,loading=false,enabled=false,anchor=0,master,meter;
 async function prepare(){
  if(!ctx){
   ctx=new AudioContext({latencyHint:'interactive',sampleRate:32000});
   master=ctx.createGain();master.gain.value=0;master.connect(ctx.destination);
   if(window.__tourQA){meter=ctx.createAnalyser();meter.fftSize=2048;master.connect(meter)}
  }
  await ctx.resume();
  await Promise.all(names.map(async name=>{
   if(tracks.has(name))return;
   if(!files.has(name))files.set(name,loadFile(base+'Audio/'+name+'.wav',true));
   const bytes=await files.get(name);
   const buffer=await ctx.decodeAudioData(bytes.slice(0));
   const filter=ctx.createBiquadFilter(),panner=ctx.createStereoPanner(),amp=ctx.createGain();
   filter.type='lowpass';filter.frequency.value=15000;filter.Q.value=-3;
   amp.gain.value=0;
   filter.connect(panner).connect(amp).connect(master);
   tracks.set(name,{buffer,filter,panner,amp});
   files.delete(name);
  }));
 }
 function align(all){
  const now=ctx.currentTime,time=clock(),at=now+.035;
  anchor=now-time;
  for(const [name,t] of tracks){
   if(!all&&!['Rail','Platform'].includes(name))continue;
   t.source?.stop(at);
   const s=ctx.createBufferSource();s.buffer=t.buffer;s.loop=true;
   t.start=at;t.offset=(time+.035)%s.buffer.duration;
   s.connect(t.filter);s.start(t.start,t.offset);
   t.source=s;
  }
 }
 function mix(reset=false,rail=railPose(clock())){
  if(!enabled)return;
  const now=ctx.currentTime;
  if(reset||Math.abs((now-anchor)-clock())>.25)align(false);
  const result=soundScene(world,walls,player,rail);
  for(const [name,t] of tracks){
   const {gain,pan,hz}=result.scene[name];
   t.amp.gain.setTargetAtTime(gain,now,.035);
   t.panner.pan.setTargetAtTime(pan,now,.055);
   t.filter.frequency.setTargetAtTime(hz,now,.07);
  }
  return result;
 }
 function status(){
  toggle.setAttribute('aria-pressed',String(enabled));
  const label=loading?'音を準備中':enabled?'音を消す':toggle.dataset.failed?'音を再試行':'音を入れる';
  toggle.querySelector('span').textContent=label;toggle.setAttribute('aria-label',label);
 }
 toggle.onclick=async()=>{
  if(loading)return;
  if(enabled){
   enabled=false;master.gain.setTargetAtTime(0,ctx.currentTime,.012);
   for(const t of tracks.values()){t.source?.stop(ctx.currentTime+.07);t.source=null}
   status();return;
  }
  toggle.title='音楽と街の音を切り替え';delete toggle.dataset.failed;
  loading=true;status();
  try{
   await prepare();align(true);enabled=true;mix();
   master.gain.setTargetAtTime(1,ctx.currentTime,.035);
  }catch(error){
   files.clear();console.error(error);enabled=false;
   toggle.title='音を読み込めません。もう一度押して再試行してください。';toggle.dataset.failed='1';
  }finally{loading=false;status()}
 };
 canvas.addEventListener('webglcontextlost',()=>{enabled=false;ctx?.suspend()});
 document.addEventListener('visibilitychange',async()=>{
  if(!ctx)return;
  if(document.hidden)await ctx.suspend();
  else if(enabled){await ctx.resume();align(false)}
 });
 function rms(){
  if(!meter)return 0;
  const x=new Float32Array(meter.fftSize);meter.getFloatTimeDomainData(x);
  return Math.sqrt(x.reduce((s,v)=>s+v*v,0)/x.length);
 }
 if(window.__tourQA)window.soundProof=()=>({
  rms:rms(),
  enabled,clock:ctx?.currentTime,anchor,worldSeconds:clock(),state:ctx?.state,
  ...soundScene(world,walls,player,railPose(clock())),
  tracks:[...tracks].map(([name,t])=>({name,playing:!!t.source,start:t.start,offset:t.offset,duration:t.buffer.duration,gain:t.amp.gain.value,
    pan:t.panner.pan.value,filter:t.filter.frequency.value,loop:!!t.source?.loop}))
 });
 return mix;
}
// Keep the full source mesh at close range. At distance, share the same
// vertex buffer with a smaller index list. Skip only tiny, unlit triangles
// on solid surfaces. Long thin railings, signs and luminous faces stay intact.
function distantShape(geo,limit,span){
 const v=geo.attributes.position.data.array,n=v.length/12;
 if(n<300||n>=65535)return geo;
 const keep=new Uint16Array(n);let count=0;
 for(let i=0;i<n;i+=3){
  const a=i*12,b=a+12,c=b+12;
  if(v[a+11]<.08&&v[b+11]<.08&&v[c+11]<.08){
   const ux=v[b]-v[a],uy=v[b+1]-v[a+1],uz=v[b+2]-v[a+2];
   const vx=v[c]-v[a],vy=v[c+1]-v[a+1],vz=v[c+2]-v[a+2];
   const x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx;
   if(x*x+y*y+z*z<4*limit*limit&&
      Math.max(ux*ux+uy*uy+uz*uz,vx*vx+vy*vy+vz*vz,(ux-vx)**2+(uy-vy)**2+(uz-vz)**2)<span*span)continue;
  }
  keep[count++]=i;keep[count++]=i+1;keep[count++]=i+2;
 }
 if(count>.88*n)return geo;
 const coarse=new T.BufferGeometry();
 coarse.attributes=geo.attributes;coarse.boundingSphere=geo.boundingSphere;
 coarse.setIndex(new T.BufferAttribute(keep.slice(0,count),1));
 return coarse;
}
// Reuse only bit-identical vertices. Keep 32-bit positions, UV seams, normals,
// emissive masks and face order. Each mesh fits WebGL's 16-bit index range.
// The LODs share attributes with the close mesh, so remap their indices too.
function compact(geo,medium,far){
 const buffer=geo.attributes.position.data,src=buffer.array,n=buffer.count;
 if(n>=65535){buffer.array=src.slice();return}
 const bits=new Uint32Array(src.buffer,src.byteOffset,src.length);
 const mask=(1<<Math.ceil(Math.log2(n*2)))-1;
 const slots=new Uint16Array(mask+1),indices=new Uint16Array(n);
 let size=0;
 for(let i=0;i<n;i++){
  const at=i*12;
  let h=2166136261;
  for(let j=0;j<12;j++)h=Math.imul(h^bits[at+j],16777619);
  h=(h^(h>>>16))&mask;
  while(slots[h]){
   const other=(slots[h]-1)*12;
   let j=0;
   while(j<12&&bits[at+j]===bits[other+j])j++;
   if(j===12)break;
   h=(h+1)&mask;
  }
  if(!slots[h]){
   bits.copyWithin(size*12,at,at+12);
   slots[h]=++size;
  }
  indices[i]=slots[h]-1;
 }
 for(const shape of [medium,far]){
  if(!shape||shape===geo)continue;
  const idx=shape.index.array;
  for(let i=0;i<idx.length;i++)idx[i]=indices[idx[i]];
 }
 buffer.array=src.slice(0,size*12);
 buffer.count=size;
 geo.setIndex(new T.BufferAttribute(indices,1));
}
// Spans are vertex offsets into the unchanged r6.1 triangle streams, checked at export.
function trimElevation(raw,ranges){
 if(!ranges)return raw;
 const n=raw.length/12;
 const out=new Float32Array(12*(n-ranges.reduce((m,[a,b])=>m+b-a,0)));
 let from=0,offset=0;
 for(const [a,b] of ranges){
  if(a<from||a>=b||b>n||a%3||b%3)throw new Error('街区の間口と建物の組合せが一致しません');
  out.set(raw.subarray(from*12,a*12),offset);
  offset+=(a-from)*12;from=b;
 }
 out.set(raw.subarray(from*12),offset);
 return out;
}
export async function main(){
 let lost=false;
 canvas.addEventListener('webglcontextlost',()=>lost=true);
 const renderer=new T.WebGLRenderer({canvas,alpha:false,antialias:false,powerPreference:'high-performance',preserveDrawingBuffer:capture});
 renderer.debug.onShaderError=(ctx,p,v,f)=>{throw new Error([ctx.getProgramInfoLog(p),ctx.getShaderInfoLog(v),ctx.getShaderInfoLog(f)].join(' / '))};
 const world=await loadFile('../art/city.json');progress(10);
 let [buf,print,board,asphalt]=await Promise.all([loadFile('../art/city.bin',true,f=>progress(10+38*f)),...['Print','Guide','Asphalt'].map(file=>new T.TextureLoader().loadAsync(textureURL(texDir+file+'.png')))]);
 if(world.meshes.reduce((end,m)=>Math.max(end,m.offset+m.count*48),0)!==buf.byteLength)throw new Error('街区データが一致しません。展開し直してからお試しください。');
 progress(48);
 const useFront=search.get('r7')!=='1'&&search.get('r6')!=='1';
 const art8Path='../Unity/Assets/Winter8/Textures/Front.png';
 let [r8,extra,front]=useFront?await Promise.all([loadFile('../art/front8.json'),loadFile('../art/front8.bin',true,f=>progress(48+22*f)),
   new T.TextureLoader().loadAsync(textureURL(art8Path))]):[{cuts:{},meshes:[]},null,null];
 if(useFront&&r8.meshes.reduce((pos,m)=>pos===m.offset?pos+m.count*48:-1,0)!==extra.byteLength)throw new Error('追加街区の再展開が必要です。');
 if(window.__tourQA)window.r8QA={enabled:useFront,stats:r8.stats};
 for(const tex of [print,board,asphalt,front].filter(Boolean)){tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy())}
 asphalt.wrapS=asphalt.wrapT=T.RepeatWrapping;
 progress(71);
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(62,1,.048,465),mirror=cam.clone();
 cam.up.set(0,0,1);mirror.up.set(0,0,-1);
 const hdr=renderer.extensions.has('EXT_color_buffer_float')||renderer.extensions.has('EXT_color_buffer_half_float');
 const rt=(depth=false)=>new T.WebGLRenderTarget(16,16,{depthBuffer:depth,stencilBuffer:false,type:hdr?T.HalfFloatType:T.UnsignedByteType});
 const image=rt(true),reflection=rt(true),smallX=rt(),smallY=rt(),broadX=rt(),broadY=rt();
 image.depthTexture=new T.DepthTexture(16,16,T.UnsignedIntType);
 const coarse=matchMedia('(pointer:coarse)').matches;
 function fit(){
  const w=window.innerWidth,h=window.innerHeight,pix=Math.min(coarse?1:devicePixelRatio,Math.sqrt((coarse?840000:2420000)/(w*h)));
  renderer.setSize(w,h,false);renderer.setPixelRatio(pix);
  const W=Math.floor(w*pix),H=Math.floor(h*pix);
  image.setSize(W,H);reflection.setSize(Math.max(1,W>>1),Math.max(1,H>>1));
  smallX.setSize(Math.max(1,W>>1),Math.max(1,H>>1));smallY.setSize(smallX.width,smallX.height);
  broadX.setSize(Math.max(1,W>>3),Math.max(1,H>>3));broadY.setSize(broadX.width,broadX.height);
  cam.aspect=w/h;cam.fov=w>h?60:70;cam.updateProjectionMatrix();mirror.copy(cam);mirror.up.set(0,0,-1);
 }
 fit();window.addEventListener('resize',fit);
 const shared={...irradiance(world,buf),trainVisibility:U(1),grainMap:U(asphalt),night:U(1.05),seconds:U(0),pscale:U(1),pixel:U(V()),mirrored:U(new T.Matrix4()),isMirror:U(false)};
 const actors=new Map();
 for(const w of world.walkers||[]){
  // Vertices arrive in world coordinates. Bind each limb about its model
  // joint, then transform the entire walker about the point between shoes.
  const root=new T.Group(),parts=[];
  root.name=w.name;
  scene.add(root);
  actors.set(w.name,{w,parts,root,lateral:new T.Vector3(-Math.sin(w.heading),Math.cos(w.heading),0)});
 }
 // A single instanced pass adds moving foot contact on the two levels.
 const contactMat=new T.ShaderMaterial({
  transparent:true,depthWrite:false,
  vertexShader:'varying vec2 loc; void main(){loc=uv*2.-1.;gl_Position=projectionMatrix*viewMatrix*instanceMatrix*vec4(position,1.);}',
  fragmentShader:'varying vec2 loc; void main(){float r=dot(loc,loc);gl_FragColor=vec4(.003,.003,.009,.55*max(0.,exp(-4.2*r)-.016));}'
 });
 const feet=new T.InstancedMesh(new T.PlaneGeometry(1.35,.89),contactMat,Math.max(1,actors.size));
 const footMatrix=new T.Matrix4();feet.frustumCulled=false;scene.add(feet);
 function walkCrowd(seconds,x,y){
  feet.count=0;
  for(const {w,root,parts,lateral} of actors.values()){
   const a=walkerPose(w,seconds);
   const r2=(a.x-x)**2+(a.y-y)**2;
   root.visible=r2<145*145&&r2>.235**2;
   if(!root.visible)continue;
   root.position.set(a.x,a.y,a.z-.8*(1-Math.cos(Math.max(0,Math.abs(.39*a.stride)-.14))));
   root.rotation.z=a.theta;
   if(r2<58**2)feet.setMatrixAt(feet.count++,footMatrix.makeRotationZ(a.theta+w.heading).setPosition(a.x,a.y,a.z+.017));
   for(const {joint,rad} of parts)joint.quaternion.setFromAxisAngle(lateral,rad*a.stride);
  }
  feet.instanceMatrix.needsUpdate=true;
 }
 const materials={},mats={print,board,asphalt,front},train=[],terrain=[],levels=[];
 function surface(id){
  if(materials[id])return materials[id];
  const flags={};if(mats[id]&&id!=='asphalt')flags.PRINT=1;flags[id.toUpperCase()]=1;
  const transparent=id==='glass'||id==='halo';
  return materials[id]=new T.ShaderMaterial({side:T.DoubleSide,transparent:transparent||id==='train',depthWrite:!transparent,forceSinglePass:true,
   blending:id==='halo'?T.AdditiveBlending:T.NormalBlending,
   defines:flags,vertexShader:gl.vertex,fragmentShader:gl.frag,
   uniforms:{...shared,ink:U(mats[id]||null),reflection:U(id==='asphalt'?reflection.texture:null)}
  });
 }
 for(const [index,{name,material:id,offset,count}] of [...world.meshes,...r8.meshes].entries()){
  if(!count)continue;
  const stream=index<world.meshes.length?buf:extra;
  const verts=trimElevation(new Float32Array(stream,offset,count*12),r8.cuts[index]);
  if(!verts.length)continue;
  const data=new T.InterleavedBuffer(verts,12),geo=new T.BufferGeometry();
  for(const [attr,len,start] of [['position',3,0],['normal',3,3],['uv',2,6],['tint',4,8]])geo.setAttribute(attr,new T.InterleavedBufferAttribute(data,len,start));
  geo.computeBoundingSphere();
  const obj=new T.Mesh(geo,surface(id));obj.name=name;
  if(id==='train'){obj.renderOrder=-1;train.push(obj)}
  if(id==='asphalt')terrain.push(obj);
  if(id==='halo')obj.renderOrder=3;
  const [key,piece]=name.split('_');
  if(actors.has(key)){
   compact(geo);
   const {root,w,parts}=actors.get(key);
   const leg=piece.startsWith('leg'),arm=piece.startsWith('arm');
   const pivot=leg?.80:arm?1.39:0;
   const joint=new T.Group();root.add(joint);joint.position.z=pivot;
   obj.position.fromArray(w.start).negate();obj.position.z-=pivot;
   joint.add(obj);
   if(leg||arm)parts.push({joint,rad:(leg?.39:-.31)*(piece.endsWith('L')?1:-1)});
   continue;
  }
  if(id==='solid'&&!name.startsWith('Marquee')&&!name.startsWith('GlowRun')){
   const medium=distantShape(geo,.023,.9),far=distantShape(geo,.16,2.1);
   compact(geo,medium,far);
   if(far!==geo)levels.push({obj,geo,medium,far,center:geo.boundingSphere.center,r:geo.boundingSphere.radius});
  }else compact(geo);
  scene.add(obj);
 }
 // The lighting and all mesh slices are independent of the source blobs.
 buf=extra=null;
 progress(85);
 const update7=await district7(scene,surface,loadFile,search.get('r6')==='1');
 let fullDetail=false;
 const lod=(x,y,mirror)=>{
  // The wet-road pass is half resolution and blurred again by the asphalt.
  const k=mirror?.53:1;
  for(const {obj,geo,medium,far,center,r} of levels){
   const d=(x-center.x)**2+(y-center.y)**2;
   obj.geometry=fullDetail?geo:d>(r+125*k)**2?far:d>(r+65*k)**2?medium:geo;
   obj.visible=obj.geometry.index?.count!==0;
  }
 };
 const sky=new T.Mesh(new T.BoxGeometry(2,2,2),new T.ShaderMaterial({uniforms:{seconds:shared.seconds},side:T.BackSide,vertexShader:gl.skyV,fragmentShader:gl.skyF,depthWrite:false}));
 sky.frustumCulled=false;sky.renderOrder=100;scene.add(sky);
 const points=coarse?5400:10200;
 const snowGeo=new T.BufferGeometry();
 let seed=149839;
 function rand(){seed=Math.imul(seed,1664525)+1013904223|0;return (seed>>>0)/4294967296}
 snowGeo.setAttribute('position',new T.BufferAttribute(Float32Array.from({length:3*points},(_,i)=>rand()*(i%3===2?17:48)),3));
 snowGeo.setAttribute('params',new T.BufferAttribute(Float32Array.from({length:4*points},rand),4));
 const snow=new T.Points(snowGeo,new T.ShaderMaterial({uniforms:shared,vertexShader:gl.snowV,fragmentShader:gl.snowF,transparent:true,depthWrite:false}));
 snow.renderOrder=7;snow.frustumCulled=false;scene.add(snow);
 const pass=new T.Scene(),screen=new T.OrthographicCamera(-1,1,1,-1,0,1);
 const blur=new T.ShaderMaterial({uniforms:{source:U(null),du:U(V()),first:U(true)},vertexShader:gl.quadV,fragmentShader:gl.blurF,depthWrite:false,depthTest:false});
 const compose=new T.ShaderMaterial({uniforms:{source:U(image.texture),bloom0:U(smallY.texture),bloom1:U(broadY.texture),exposure:U(.87),depthMap:U(image.depthTexture),eyeScale:U(V()),pixel:shared.pixel},vertexShader:gl.quadV,fragmentShader:gl.composeF,depthWrite:false,depthTest:false});
 const rect=new T.Mesh(new T.PlaneGeometry(2,2),blur);rect.frustumCulled=false;pass.add(rect);
 function convolute(input,target,dx,dy,first=false){
  blur.uniforms.first.value=first;blur.uniforms.source.value=input.texture;blur.uniforms.du.value.set(dx/target.width,dy/target.height);renderer.setRenderTarget(target);renderer.render(pass,screen);
 }
 const player={x:0,y:0,z:0,yaw:0,pitch:0},ground=collision(world),buttons=[];
 const views=world.views?.length?world.views:world.spawns.map(([x,y,z,a],i)=>({name:'地点 '+(i+1),eye:[x,y,1.6],target:[x+Math.sin(a*Math.PI/180),y+Math.cos(a*Math.PI/180),1.6]}));
 const nav=q('#stops'),cityTab=q('#city-tab'),terminalTab=q('#terminal-tab'),hint=q('#station-hint');
 const grouped=views.length>9,hintText=hint.textContent,junkTab=q('#junk-tab');
 const extended=views.length>15&&world.junk?.length>1;
 const tour=extended?guidedWalk(world.junk,player,ground,()=>go(15)):null;
 junkTab.hidden=q('#loop-help').hidden=!extended;
 const shopsTab=q('#shops-tab');
 shopsTab.hidden=views.length<=20;
 const tabs=[cityTab,terminalTab,junkTab,shopsTab];
 const category=i=>i<9?0:i<15?1:i<20?2:3;
 q('#areas').hidden=!grouped;
 nav.classList.toggle('grouped',grouped);
 const startTime=Number(search.get('time'));
 let area=0,eyeZ=0,elapsed=Number.isFinite(startTime)&&startTime>=0?startTime:0,syncAudio=false;
 function mark(n){
  area=n;
  tabs.forEach((tab,i)=>tab.setAttribute('aria-pressed',String(i===n)));
  tour?.show(n===2);
 }
 function pane(n){
  mark(n);
  nav.scrollLeft=n*(nav.clientWidth+5);
 }
 tabs.forEach((tab,i)=>tab.onclick=()=>pane(i));
 nav.onscroll=()=>{
  if(nav.clientWidth)mark(Math.round(nav.scrollLeft/(nav.clientWidth+5)));
 };
 window.addEventListener('resize',()=>pane(area));
 const go=i=>{
  tour?.cancel();
  const {name,eye:[x,y,z],target:[u,v,w],floor:level=0}=views[i],floor=ground(x,y,level);
  eyeZ=z;
  Object.assign(player,{x,y,lift:0,velocity:0,z:Number.isFinite(floor)?floor:level,overrideZ:z,yaw:Math.atan2(u-x,v-y),pitch:Math.atan2(w-z,Math.hypot(u-x,v-y))});
  // A platform preset begins during the approach. Walking there on foot
  // leaves the city's uninterrupted clock and its audio phase untouched.
  if(!capture&&level>=8&&world.train){elapsed=26;syncAudio=true}
  hint.textContent=hintText;hint.hidden=!name.includes('改札');
  q('#location').textContent=name;
  buttons.forEach((b,j)=>b.setAttribute('aria-current',i===j?'true':'false'));
  pane(category(i));
 };
 for(const [i,item] of views.entries()){
  const button=document.createElement('button'),n=document.createElement('span');n.textContent=String(i+1).padStart(2,'0');
  button.append(n,document.createTextNode(item.name));button.onclick=()=>go(i);buttons.push(button);nav.appendChild(button);
  const page=category(i),index=i-[0,9,15,20][page];
  const cols=page===2&&index>=3?3:2;
  button.dataset.area=['city','terminal','north','shops'][page];
  if(page===3)button.style.setProperty('--shop-row',1+2*index);
  button.style.setProperty('--col',1+index%3*cols+page*6);
  button.style.setProperty('--width',cols);
  button.style.setProperty('--row',1+Math.floor(index/3)*(page?3:2));
 }
 for(const line of world.credits||[]){const el=document.createElement('p');el.textContent=line;q('#sources').appendChild(el)}
 q('#hud').hidden=search.has('hide');if(search.has('hide'))document.body.classList.add('clean');
 go(Math.min(views.length-1,Math.max(0,parseInt(search.get('view')||'0',10)||0)));
 if(useFront){
  // Optional eye-level stops, independent of the 23 existing navigation indices.
  const corners=[
   ['駅前のアーケード',109,-18,84,-3.7,7.2],
   ['ホビー館の売場',73,-6.7,69.76,-24.19,9.9],
   ['高架と中央通り',5,-22,7.4,13.7,10.7],
   ['西のゲーム街',10,-6.4,-12.8,6.2,9.5],
   ['東のビル街',3,51,27.4,65.8,11.3],
   ['高架脇の角',16,42,-9.6,59,10.6],
   ['北の交差点',16,137,36,174,10.8],
   ['路地の食堂',-71.7,175.2,-78,183.4,3.65]
  ];
  let current=-1;
  const showCorner=index=>{
   const [name,x,y,u,v,w]=corners[index],floor=ground(x,y,0);
   if(!Number.isFinite(floor))throw new Error('街角の床を確認できません。');
   tour?.cancel();current=index;
   const entry='../?view='+(index+1);
   q('#back').href=entry;
   q('#recovery a').href=entry;
   eyeZ=floor+1.6;
   Object.assign(player,{x,y,z:floor,lift:0,velocity:0,overrideZ:eyeZ,yaw:Math.atan2(u-x,v-y),
                         pitch:Math.atan2(w-eyeZ,Math.hypot(u-x,v-y))});
   hint.hidden=true;
   q('#location').textContent=name;
   buttons.forEach(b=>b.removeAttribute('aria-current'));
   pane(index===7?2:0);
  };
  q('#street8').hidden=false;
  corners.forEach(([name],i)=>{
   const pick=document.createElement('button');
   pick.type='button';pick.textContent=(i+1)+'　'+name;
   pick.onclick=()=>{q('#about').close();showCorner(i)};
   q('#corners8').appendChild(pick);
  });
  const choice=search.get('corner');
  if(/^[1-8]$/.test(choice))showCorner(Number(choice)-1);
  window.addEventListener('keydown',e=>{
   if(e.code!=='KeyB'||q('#about').open||e.repeat||e.ctrlKey||e.metaKey||e.altKey)return;
   const n=corners.length,step=e.shiftKey?-1:1;
   showCorner(current<0?(step>0?0:n-1):(current+step+n)%n);
  });
 }
 const move=controls(canvas,world,player,ground,go,buttons),mix=startAudio(world,player,()=>elapsed);
 let last=performance.now(),first=true;
 document.addEventListener('visibilitychange',()=>{last=performance.now()});
 const draw=()=>{
  const now=performance.now(),wall=(now-last)/1000,dt=Math.min(.10,wall);last=now;
  if(!capture&&!first&&!syncAudio)elapsed+=wall;
  const time=elapsed;
  if(move(dt))tour?.cancel();
  tour?.update();
  const rail=railPose(time);
  walkCrowd(time,player.x,player.y);
  update7(time,player);
  shared.trainVisibility.value=rail.opacity;
  for(const car of train){car.position.set(rail.dx,rail.dy,0);car.visible=rail.opacity>0}
  mix(syncAudio,rail);syncAudio=false;
  const {x,y,z,yaw,pitch}=player;
  if(grouped&&player.overrideZ===undefined){
   const close=z<.55&&x>117&&x<130.2&&Math.abs(y-11.4)<4.75;
   if(hint.hidden===close)hint.hidden=!close;
   if(close){
    const label=Math.sin(yaw)<-.3?'振り返って、改札へ。'+hintText:hintText;
    if(hint.textContent!==label)hint.textContent=label;
   }
  }
  eyeZ=player.overrideZ??(capture?z+1.6:T.MathUtils.damp(eyeZ,z+1.6,18,dt));
  const Z=Math.min(eyeZ,z+1.60+ground.headroom(x,y,z)-player.lift)+player.lift;
  if(window.__tourQA)window.districtProof={player:{...player},eye:Z,rail,train:train[0]?.position.toArray(),
   walkers:[...actors].map(([key,{root,parts}])=>({key,xyz:root.position.toArray(),visible:root.visible,theta:root.rotation.z,joints:parts.map(a=>a.joint.quaternion.toArray())}))};
  const ax=x+Math.sin(yaw)*Math.cos(pitch),ay=y+Math.cos(yaw)*Math.cos(pitch),az=Z+Math.sin(pitch);
  compose.uniforms.eyeScale.value.set(cam.aspect,1).multiplyScalar(Math.tan(cam.fov*Math.PI/360));
  cam.position.set(x,y,Z);cam.lookAt(ax,ay,az);
  mirror.position.set(x,y,-Z);mirror.lookAt(ax,ay,-az);mirror.updateMatrixWorld(true);
  shared.mirrored.value.multiplyMatrices(mirror.projectionMatrix,mirror.matrixWorldInverse);
  shared.pscale.value=image.height*.5/Math.tan(cam.fov*Math.PI/360);shared.seconds.value=time;shared.pixel.value.set(1/image.width,1/image.height);
  terrain.forEach(o=>o.visible=false);snow.visible=false;shared.isMirror.value=true;
  lod(x,y,true);
  renderer.setRenderTarget(reflection);renderer.render(scene,mirror);
  const reflectionTriangles=renderer.info.render.triangles;
  terrain.forEach(o=>o.visible=true);snow.visible=true;shared.isMirror.value=false;
  lod(x,y,false);
  renderer.setRenderTarget(image);renderer.render(scene,cam);
  if(capture)window.frameInfo={sceneTriangles:renderer.info.render.triangles,reflectionTriangles,
   sceneDraws:renderer.info.render.calls};
  rect.material=blur;
  convolute(image,smallX,.95,0,true);convolute(smallX,smallY,0,.95);
  convolute(smallY,broadX,1.52,0);convolute(broadX,broadY,0,1.52);
  rect.material=compose;
  renderer.setRenderTarget(null);renderer.render(pass,screen);
  if(first&&!lost){q('#loading').hidden=true;document.body.classList.add('ready');first=false;pane(area)}
 };
 progress(94);
 if(capture){draw();window.frame=(i,t,full=false)=>{fullDetail=full;if(typeof i==='number')go(i);if(typeof t==='number')elapsed=t;draw()};window.setLocation=go;window.pose=player;window.check=ground}
 else{
  const run=()=>{if(lost)return;draw();requestAnimationFrame(run)};
  run();
 }
}
