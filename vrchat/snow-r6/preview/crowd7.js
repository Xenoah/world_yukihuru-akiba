import * as T from './vendor/three.module.min.js';
import {motion} from './pose7.js';

// Both WebGL passes and the Unity shader use the same pose and cutout functions.
function crowdMaterial(){
 return new T.ShaderMaterial({
  uniforms:{stamp:{value:0},feet:{value:new T.Vector4()},density:{value:1}},
  vertexShader:motion+`
    attribute vec4 dye, origin, delta, gait;
    attribute vec2 joint;
    uniform vec4 feet;
    uniform float density, stamp;
    varying vec4 paint;
    varying vec3 textile;
    void main(){
      vec3 root=rootAt(origin,delta,gait,stamp);
      float alpha=visibility(root,feet,dye.w,density);
      if(alpha<=0.0){gl_Position=vec4(2.,2.,2.,1.);return;}
      vec3 w=pose(position,origin,delta,gait,joint,stamp,root);
      gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);
      textile=position;
      vec3 light=winterLight(normal,dye,position);
      float fog=1.-exp(-max(0.,distance(w,cameraPosition)-6.)*.0043);
      paint=vec4(mix(light,vec3(.045,.085,.169),fog),alpha);
    }`,
  fragmentShader:motion+`
    varying vec4 paint;
    varying vec3 textile;
    void main(){
      if(paint.a<.9999 && paint.a<threshold(textile))discard;
      gl_FragColor=vec4(paint.rgb,1.);
    }`
 });
}

const smooth=(a,b,x)=>T.MathUtils.smoothstep(x,a,b);
// Separate CPU trace for reproducible screenshots. No per-person JS in normal play.
function observe(a,t,feet,density){
 const h=a.travel+a.pause, tick=(t+a.phase)%(2*h), back=Number(tick>=h), s=tick-back*h;
 let u=Math.min(1,s/a.travel);if(back)u=1-u;
 const [x,y,z]=a.start.map((v,i)=>v+(a.end[i]-v)*u);
 const dist=Math.hypot(x-feet.x,y-feet.y,z-feet.z);
 const alpha=a.rank<density?smooth(1.06,2.36,dist)*(1-smooth(48,65,dist)):0;
 const heading=a.heading+(a.steps?Math.PI*(back+smooth(a.travel,h,s)):0);
 return {name:a.name,zone:a.zone,kind:a.kind,x,y,z,heading,rank:a.rank,dist,alpha};
}

export async function district7(scene,surface,loadFile,baseline){
 const [info,bin]=await Promise.all([loadFile('../art/district7.json'),loadFile('../art/district7.bin',true)]);
 const mat=crowdMaterial(), all=[], feet=mat.uniforms.feet.value;
 let end=0;
 for(const m of info.meshes){
  const person=m.material==='Crowd';
  if(m.offset!==end||m.stride!==(person?24:12))throw new Error('街路データの配置が一致しません');
  end+=m.count*m.stride*4;
  const geo=new T.BufferGeometry(),data=new T.InterleavedBuffer(new Float32Array(bin,m.offset,m.count*m.stride),m.stride);
  const payload=person?[['dye',4,6],['origin',4,10],['delta',4,14],['gait',4,18],['joint',2,22]]:[['uv',2,6],['tint',4,8]];
  for(const [attr,size,off] of [['position',3,0],['normal',3,3],...payload])
   geo.setAttribute(attr,new T.InterleavedBufferAttribute(data,size,off));
  geo.boundingBox=new T.Box3(new T.Vector3(...m.low),new T.Vector3(...m.high));
  geo.boundingSphere=geo.boundingBox.getBoundingSphere(new T.Sphere());
  const obj=new T.Mesh(geo,person?mat:surface(m.material));
  obj.name=m.name;scene.add(obj);all.push({obj,person,box:geo.boundingBox});
 }
 if(end!==bin.byteLength)throw new Error('街路データのサイズが一致しません');
 const state={enabled:!baseline,feet:null,density:1,actors:[]};
 if(window.__tourQA)window.r7Test=state;
 const button=document.querySelector('#density');
 button.hidden=baseline;
 function cycle(){
  state.density=state.density===1?.5:state.density===.5?0:1;
  button.textContent='群衆 '+(state.density===1?'多':state.density?'少':'切');
 }
 button.addEventListener('click',cycle);
 window.addEventListener('keydown',e=>{
  if(!baseline&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&e.code==='KeyC')cycle();
 });
 const observer=new T.Vector3();
 return (time,p)=>{
  if(state.feet)observer.fromArray(state.feet);else observer.set(p.x,p.y,p.z+(p.lift||0));
  feet.set(observer.x,observer.y,observer.z,1);
  mat.uniforms.density.value=state.density;
  mat.uniforms.stamp.value=time;
  for(const {obj,person,box} of all)
   obj.visible=state.enabled&&(!person||(state.density>0&&box.distanceToPoint(observer)<65));
  if(window.__tourQA)state.actors=info.actors.map(a=>observe(a,time,feet,state.enabled?state.density:0));
 };
}
