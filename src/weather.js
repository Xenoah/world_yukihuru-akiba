import * as T from 'three'
import {world,rand} from './mesh.js'
export function weather(uniforms){
 let geo=new T.BufferGeometry(),data=[]
 for(let i=0;i<44000;i++)data.push(rand(),rand(),rand())
 geo.setAttribute('position',new T.Float32BufferAttribute(data,3))
 let flakes=new T.Points(geo,new T.ShaderMaterial({
 uniforms,transparent:true,depthWrite:false,
 vertexShader:`
 uniform sampler2D lightMap; uniform float time;
 uniform vec2 res;
 varying float alpha,squash,angle;varying vec3 hue;
 void main(){
  float seed=fract(position.z*2931.225);
  float size=.018+.043*pow(seed,3.);
  float speed=.58+seed*.92;
  float t=time*speed;
  vec3 range=vec3(49.,28.,49.);
  vec3 drift=vec3(.47*time+.56*sin(t+position.y*17.),-t,.21*time+.33*sin(t+position.x*90.));
  vec3 p=mod(position*range+drift-cameraPosition+range*.5,range)-range*.5;
  float r=length(p);
  vec4 cp=viewMatrix*vec4(p+cameraPosition,1.);
  float w=size*res.y/max(.5,-cp.z);
  gl_PointSize=clamp(1.42*w,2.1,34.);
  gl_Position=projectionMatrix*cp;
  alpha=(1.-smoothstep(15.,24.,r))*smoothstep(.29,1.35,r)*clamp(w*.85,.45,.98);
  vec3 q=p+cameraPosition;
  bool roof=abs(q.z+44.34)<4.04 && q.y<7.;
  bool awning=(abs(q.x)>11.57&&abs(q.z)>7.03)||(abs(q.x)>12.9&&abs(q.z)>5.93);
  if(roof||(q.y<3.57&&awning)||q.y<.02)alpha=0.;
  squash=1.07+seed*.415;angle=.12+.36*sin(time*.38+position.x*15.);hue=vec3(.71,.81,.96)+.39*texture2D(lightMap,(p.xz+cameraPosition.xz)/160.+.5).rgb;
 }`,
 fragmentShader:`
 varying float alpha,squash,angle;varying vec3 hue;
 void main(){
  vec2 uv=gl_PointCoord-.5;uv.x=uv.x*squash+uv.y*angle;
  float f=1.-smoothstep(.04,.51,length(uv));
  gl_FragColor=vec4(hue,f*alpha);
 }`
 }))
 flakes.frustumCulled=false;flakes.layers.set(1);flakes.renderOrder=6;world.add(flakes)
 return flakes
}
