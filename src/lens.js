import {shoes} from './commuters.js'
import * as T from 'three'
import {world,glows,solids} from './mesh.js'
import {canvas} from './art.js'
export function occlusion(){
 const g=canvas(2048)
 g.fillStyle='#fff';g.fillRect(0,0,2048,2048)
 for(let [x,z,w,d,h] of solids){
  if(w>15&&d>15)continue
  if(w>3&&d>3){w-=.15;d-=.15}
  g.save();g.translate(1024+x*12.8,1024-z*12.8)
  let k=w>.36&&w<.63&&d>.35&&d<.64&&h>1.9&&h<2.4?.132:Math.min(.82,.32+h*.12)
  for(let i=0;i<11;i++){
   g.fillStyle='rgba(0,0,0,'+(k*.198)+')'
   let a=w*12.8+i*i*.09,b=d*12.8+i*i*.09
   g.beginPath();g.roundRect(-a,-b,a*2,b*2,i*.43);g.fill()
  }
  g.restore()
 }
 for(let [x,,z] of shoes){
  const u=1024+x*12.8,v=1024-z*12.8
  let gradient=g.createRadialGradient(u,v,.85,u,v,5.5)
  gradient.addColorStop(0,'#080310de');gradient.addColorStop(1,'#08031000')
  g.fillStyle=gradient;g.fillRect(u-6,v-6,12,12)
 }
 return new T.CanvasTexture(g.canvas)
}
export function halos(u){
 let g=new T.BufferGeometry(),p=[],c=[],s=[]
 for(let [x,y,z,r,v,b,w,k] of glows){p.push(x,y,z);c.push(r,v,b);s.push(w,k)}
 g.setAttribute('position',new T.Float32BufferAttribute(p,3))
 g.setAttribute('lum',new T.Float32BufferAttribute(c,3))
 g.setAttribute('power',new T.Float32BufferAttribute(s,2))
 let m=new T.Points(g,new T.ShaderMaterial({
  transparent:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:u,
  vertexShader:`attribute vec3 lum;attribute vec2 power;uniform vec2 res;varying vec3 flux;
  void main(){
   vec4 cp=viewMatrix*vec4(position,1.);
   float dist=-cp.z;
   gl_PointSize=clamp(res.y*power.x/dist,4.,320.);
   flux=lum*power.y*(1.-smoothstep(40.,105.,dist));
   cp.z+=.085;
   gl_Position=projectionMatrix*cp;
  }`,
  fragmentShader:`varying vec3 flux;
  void main(){
   vec2 uv=gl_PointCoord-.5;
   float r=length(uv)*2.;
   float a=.68*exp(-5.5*r)+2.3*exp(-32.*r)+.131*exp(-abs(uv.y)*160.-abs(uv.x)*7.);
   gl_FragColor=vec4(flux*a,1.);
  }`
 }))
 m.renderOrder=4;m.layers.set(1);world.add(m)
}
export function lens(renderer){
 let main=new T.WebGLRenderTarget(1,1),soft=new T.WebGLRenderTarget(1,1,{depthBuffer:false,minFilter:T.LinearMipmapLinearFilter,generateMipmaps:true})
 let scene=new T.Scene(),cam=new T.Camera(),plane=new T.PlaneGeometry(2,2)
 let uniforms={img:{value:main.texture},glare:{value:soft.texture},pixel:{value:new T.Vector2()}}
 function material(fs){
  return new T.ShaderMaterial({uniforms,depthTest:false,depthWrite:false,
   vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position,1.);}',
   fragmentShader:'uniform sampler2D img,glare;uniform vec2 pixel;varying vec2 v;'+fs})
 }
 let pre=material(`
  void main(){
   vec3 c=texture2D(img,v+pixel).rgb+texture2D(img,v-pixel).rgb+
    texture2D(img,v+pixel*vec2(-1.,1.)).rgb+texture2D(img,v+pixel*vec2(1.,-1.)).rgb;
   c*=.25;gl_FragColor=vec4(c*c*smoothstep(.5,.98,max(c.r,max(c.g,c.b))),1.);
  }`)
 let tone=material(`
  void main(){
   vec3 a=texture2D(img,v).rgb;
   vec3 b=textureLod(glare,v,1.35).rgb*.162+textureLod(glare,v,2.95).rgb*.14+textureLod(glare,v,4.1).rgb*.072;
   vec3 c=max(vec3(0.),(a-.16)*1.116+.147);
   float grey=dot(c,vec3(.22,.714,.066));
   c=mix(vec3(grey),c,.941);
   c+=vec3(.015,.008,0.)*smoothstep(.22,.7,grey);
   c+=b*(1.-.78*c);
   c*=vec3(1.036,1.013,.99)*(1.028-.428*dot(v-.5,v-.5));
   float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00583))));
   c=mix(c,.777+.223*(1.-exp(-max(vec3(.0),c-.777)/.214)),step(vec3(.777),c));
   gl_FragColor=vec4(c+.012*(grain-.5),1.);
  }`)
 let mesh=new T.Mesh(plane,pre);mesh.frustumCulled=false;scene.add(mesh)
 return {
  resize(w,h,hq){
   if(main.samples!==(hq?4:0))main.dispose();main.samples=hq?4:0;main.setSize(w,h);soft.setSize(Math.ceil(w/4),Math.ceil(h/4))
   uniforms.pixel.value.set(1/w,1/h)
  },
  render(view){
   renderer.setRenderTarget(main);renderer.render(world,view)
   let stats={...renderer.info.render}
   renderer.setRenderTarget(soft);mesh.material=pre;renderer.render(scene,cam)
   renderer.setRenderTarget(null);mesh.material=tone;renderer.render(scene,cam)
   return stats
  }
 }
}
