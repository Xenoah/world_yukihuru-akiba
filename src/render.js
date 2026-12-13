import {asphalt} from './aggregate.js'
import {facades,probesGLSL} from './probes.js'
import {cull,restore,geometryReport} from './visibility.js'
import {pavement} from './winter.js'
import {lens,halos,occlusion} from './lens.js'
import {weather} from './weather.js'
import * as T from 'three'
import {sheet,canvas,goods,stock} from './art.js'
import {world,finish,V,rand,meshes} from './mesh.js'
import {lights} from './city.js'
export const camera=new T.PerspectiveCamera(63,1,.043,220),mirror=camera.clone()
camera.rotation.order=mirror.rotation.order='YXZ'
export let renderer,high=true,scale=1
let surfaces,mirrorMaterial,reflection,post,flurry,lods,blocks,horizon
const u={
 aggregate:{value:null},street:{value:null},shade:{value:null},goods:{value:goods},sheet:{value:sheet},noiseMap:{value:null},lightMap:{value:null},
 time:{value:0},mirrorTex:{value:null},res:{value:new T.Vector2()},torch:{value:0},eye:{value:V()},dir:{value:V()}
}
function noiseTexture(){
 let dim=512,p=new Uint8Array(dim*dim*4)
 for(let i=0;i<p.length;i++)p[i]=rand()*256
 let t=new T.DataTexture(p,dim,dim)
 t.wrapS=t.wrapT=T.RepeatWrapping;t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.needsUpdate=true;return t
}
function lightMap(){
 let g=canvas(2048);g.fillStyle='#000';g.fillRect(0,0,2048,2048)
 g.globalCompositeOperation='lighter'
 for(let [x,z,w,d,col,a] of lights){
  g.save();g.translate(1024+x*12.8,1024-z*12.8);g.scale(w*12.8,d*12.8)
  let f=g.createRadialGradient(0,0,0,0,0,1)
  f.addColorStop(0,'#'+col);f.addColorStop(1,'#'+col+'00')
  g.fillStyle=f;g.globalAlpha=a;g.fillRect(-1,-1,2,2);g.restore()
 }
 return new T.CanvasTexture(g.canvas)
}
const common=`
uniform sampler2D shade, noiseMap, lightMap, sheet, goods;
uniform vec3 eye,dir;
uniform float torch,time;
varying vec3 P;
vec4 noise4x(vec2 p){return texture2D(noiseMap,p/512.);}
vec3 lamp(vec3 p){
 vec3 v=p-eye;
 float d=length(v);
 float cone=smoothstep(.82,.965,dot(dir,v/d));
 return vec3(1.,.94,.78)*torch*cone*2.4/(1.+.095*d*d);
}
vec3 fog(vec3 col,float dist){
 return mix(col,vec3(.232,.311,.409),1.-exp(-pow(.008*dist,1.63)));
}
`
const solidVS=`
attribute vec4 tint;
varying vec4 color;
varying vec3 P,N;
varying vec2 tex;
void main(){
 color=tint;tex=uv;N=mat3(modelMatrix)*normal;
 vec4 p=modelMatrix*vec4(position,1.);P=p.xyz;
 gl_Position=projectionMatrix*viewMatrix*p;
}`
// The mirror is filtered twice by the asphalt. Keep the same geometry,
// signs, colour and light pools. Micro-detail here would be sub-pixel.
const mirrorFS=common+`
varying vec4 color;
varying vec3 N;
varying vec2 tex;
void main(){
 vec3 base=color.rgb;
 float d=length(cameraPosition-P);
 float e=color.a;
 if(tex.x>=0.)base*=texture2D(sheet,tex).rgb;
 else if(tex.x>-.9)base*=texture2D(goods,vec2(-tex.x-.008,tex.y)).rgb;
 if(e>0.)base*=e;
 else{
  vec3 local=texture2D(lightMap,P.xz/160.+.5).rgb;
  base*=vec3(.33,.383,.44)+.15*N.y+local*(.7/(1.+abs(P.y-2.)*.34));
  #ifdef MOBILE
   vec3 eyeDir=normalize(cameraPosition-P);
   base+=.49*lamp(P)*max(0.,dot(eyeDir,N));
   if(e<0.&&e> -1.5)base+=vec3(.067,.073,.082)*(.75+.69*abs(N.y));
  #endif
  if(e< -2.5&&e> -3.5)base+=.11;
  if(e< -3.5&&e> -5.5)base+=.061;
 }
 gl_FragColor=vec4(fog(base,d),1.);
}`
const solidFS=common+probesGLSL+`
varying vec4 color;
varying vec3 N;
varying vec2 tex;
void main(){
 vec3 n=normalize(N);
 vec3 d=cameraPosition-P;
 float dist=length(d); d/=dist;
 vec3 base=color.rgb;
 float e=color.a;
 if(tex.x>=0.)base*=texture2D(sheet,tex).rgb;
 else if(tex.x>-.9)base*=texture2D(goods,vec2(-tex.x-.008,tex.y)).rgb;
 vec2 uv=vec2(P.x+P.z,P.y+P.z*abs(n.y));
 vec3 grain=noise4x(uv*148.).rgb-.5;
 vec3 grime=noise4x(uv*vec2(7.,.85)).rgb-.5;
 
 if(e>0.){
  float faceLight=1.;
  // Printed panel joints, uplight spill and directional pools below the hoods.
  if(tex.x>0.&&P.y>5.4&&P.y<31.){
   vec2 fac=vec2(dot(P.xz,vec2(n.z,-n.x)),P.y);
   vec2 seam=abs(fract(fac*vec2(.88,.58))-.5);
   float join=smoothstep(.486,.499,seam.x)*(1.-smoothstep(18.,42.,dist));
   float lobe=pow(.5+.5*sin(fac.x*2.337+grime.g*.25),3.);
   faceLight=.89+.205*lobe+.07*grime.r-.115*join;
   if(P.z< -6.&&P.z> -8.&&abs(P.x-20.76)<5.12&&P.y>14.){
    float down=25.36-P.y;
    float offset=abs(fract((P.x-20.76)/2.4+.5)-.5)*2.4;
    float falloff=1./(1.+.13*down*down);
    faceLight=.835+falloff*.616*exp(-1.77*offset*offset/(1.+.4*down))-.11*join+.067*grime.r;
   }
  }
  vec3 col=base*(e+.054*grain.r)*faceLight;
  if(e<.8)col+=.12*environment(P,reflect(-d,n),2.7);
  gl_FragColor=vec4(fog(col,dist),1.);return;
 }
 vec3 bounce=texture2D(lightMap,P.xz/160.+.5).rgb;
 float ao=.55+.45*smoothstep(0.,1.9,P.y);
 vec3 amb=vec3(.324,.37,.446)+n.y*vec3(.151,.163,.189)+.074*dot(n,vec3(-.67,.4,.61));
 float streak=noise4x(uv*vec2(47.,2.1)).x;
 float rust=smoothstep(.62,.93,streak*.57+grime.r*.43+.215);
 vec3 albedo=base*(1.+.16*grain.r+.13*grime.g+.065*grime.r);
 albedo*=1.-(.31*rust+.13*max(0.,grime.g))*smoothstep(.11,.59,1.-P.y);
 if(e==0.&&abs(n.y)<.1&&P.y>5.5&&tex.x<0.){
  vec2 seam=abs(fract(uv*vec2(.87,1.22))-.5);
  albedo*=1.-.21*step(.494,max(seam.x,seam.y));
 }
 if(P.y<5.62 && abs(P.z+44.34)<4.63){
  float soft=1.-smoothstep(3.2,4.61,abs(P.z+44.34));
  amb*=1.-soft*(.20+.47*smoothstep(4.,5.6,P.y));
  amb+=vec3(.58,.46,.32)*soft*exp(-2.62*abs(P.y-4.69));
  float band=sin(P.y*6.28);
  albedo*=.886+.19*streak+.08*grime.r-.136*step(.996,band);
 }
 if(P.y>.12&&P.y<5.43&&abs(n.y)<.24){
  float edge=min(abs(abs(P.x)-12.74),abs(abs(P.z)-7.15));
  amb*=1.-.53*exp(-edge*2.3)*exp(-abs(P.y-3.39)*1.74);
 }
 if(abs(P.z+40.34)<.57&&P.y>5.55&&P.y<7.6){
  float dy=7.6-P.y;
  float dx=abs(abs(P.x)-3.);
  dx=min(dx,min(abs(abs(P.x)-8.),abs(abs(P.x)-17.)));
  amb+=vec3(.59,.51,.37)*exp(-dx*dx/(.68+dy*dy)-dy*.73);
  albedo*=1.-.44*rust;
 }
 vec3 col=albedo*(amb*ao+bounce*(.886/(1.+abs(P.y-2.)*.34))+lamp(P)*max(0.,dot(d,n)));
 if(dist<42.&&P.y>2.26&&abs(n.y)<.6){
  vec3 gi=streetLight(P,n,4.86);
  col+=albedo*gi*.58*(1.-smoothstep(32.,42.,dist));
 }
 if(e<0.&&e>-1.5){
  float f=pow(max(.0,1.-abs(dot(d,n))),3.);
  vec3 r=reflect(-d,n);
  col+=environment(P,r,2.6+1.16*grime.r)*(.18+.54*f);
  col+=vec3(.24,.273,.31)*smoothstep(-.21,.65,r.y)*(.14+.29*f);
  col+=vec3(.31,.33,.36)*pow(max(0.,dot(r,normalize(vec3(.4,.8,-.25)))),32.);
 }
 #ifdef EXTRA
 if(e < -6.5){
  vec3 dir=reflect(-d,n);
  float fuzz=pow(1.-abs(dot(n,d)),3.);
  float crease=noise4x(uv*vec2(32.,3.)+grime.rg*.51).r*2.-1.;
  float fibre=noise4x(uv*vec2(38.,9.)).g;
  col=col*1.26*(.956+.067*crease+.127*fibre+.118*grain.g);
  col+=(.051+.162*fuzz)*environment(P,dir,4.07);
  col+=vec3(.13,.112,.105)*fuzz;
 }else if(e < -5.5){
  float coverage=smoothstep(.42,.88,abs(n.y)+grain.r*.82+grime.b*.41);
  if(dot(n,d)>0.)col=mix(col,vec3(.68,.76,.86),coverage*.71);
  col+=.093*environment(P,reflect(-d,n),3.3);
 }else if(e < -3.5){
  bool glass=e< -4.5;
  vec3 reflected=reflect(-d,n);
  vec3 env=environment(P,reflected,glass?.66:1.69);
  float fr=pow(1.-clamp(abs(dot(d,n)),.0,1.),3.);
  float grimeLine=1.-smoothstep(.22,.55,P.y+grime.x*.06);
  float runoff=smoothstep(.32,.49,noise4x(uv*vec2(156.,24.)).r-.5);
  col=glass?vec3(.042,.063,.079)+env*(.279+.53*fr):col*.85+env*(.123+.44*fr);
  col+=vec3(.21,.24,.27)*pow(max(.0,reflected.y),3.);
  col=mix(col,vec3(.137,.115,.096),grimeLine*.53);
  col+=.055*runoff+.026*grain.r;
 }else if(e < -2.5){
  vec3 crystal=noise4x(P.xz*168.).rgb-.5;
  float granular=noise4x(P.xz*27.).b-.5;
  float contact=smoothstep(.01,.174,P.y);
  vec3 dirty=mix(vec3(.49,.486,.482),vec3(.81,.904,1.),contact);
  col=dirty*(.49+.17*abs(n.y)+.19*crystal.r+.11*granular)+base*bounce*.246+lamp(P)*.41;
  col+=vec3(.135)*smoothstep(.41,.493,crystal.x);

 }
 #endif

 gl_FragColor=vec4(fog(col,dist),1.);
}`
const glassFS=common+probesGLSL+`
varying vec3 N;
void main(){
 vec3 n=normalize(N),d=normalize(cameraPosition-P);
 vec2 uv=vec2(P.x+P.z,P.y);
 vec3 grain=noise4x(uv*148.).rgb-.5;
 vec3 grime=noise4x(uv*vec2(7.,.85)).rgb-.5;
 vec3 col;
  vec3 r=reflect(-d,n);
  vec2 drip=noise4x(uv*vec2(86.,11.)).xy-.5;
  r+=vec3(drip.x,drip.y,drip.x)*(.0009+.0012*grime.r);
  vec3 through=environment(P,normalize(r),.54);
  float fresnel=pow(max(0.,1.-abs(dot(n,d))),3.);
  float moisture=smoothstep(.26,.45,drip.x)*smoothstep(.05,.44,grain.g+.22);
  col=vec3(.016,.026,.037)+through*vec3(.85,.95,.98)+.094*moisture;
  gl_FragColor=vec4(col,.245+.53*fresnel+.10*moisture);return;
}`
const skyFS=common+`
void main(){
 vec3 d=normalize(P-cameraPosition);
 float f=smoothstep(-.03,.87,d.y);
 vec3 col=mix(vec3(.36,.427,.508),vec3(.088,.139,.221),pow(f,.58));
 vec2 p=d.xz/(max(.0,d.y)+.12);
 col+=.042*(noise4x(p*4.).g+noise4x(p*18.).g-1.);
 gl_FragColor=vec4(col,1.);
}`
const plainVS=`varying vec3 P;
void main(){
 vec4 p=modelMatrix*vec4(position,1.);P=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;
}`
const floorFS=common+`
uniform vec2 res;
uniform sampler2D mirrorTex,aggregate;
float edge(float x,float w){float aa=clamp(fwidth(x),.001,.14);return 1.-smoothstep(w-aa,w+aa,abs(x));}
void main(){
 vec2 st=gl_FragCoord.xy/res;st.y=1.-st.y;
 st.y+=P.y*1.5/(length(P-cameraPosition)+.1);
 vec3 ray=cameraPosition-P;float dist=length(ray);
 vec2 p=P.xz;
 float x=abs(p.x), z=abs(p.y);
 vec4 fine=noise4x(p*163.);
 vec4 grit=noise4x(p*37.);
 vec4 b=noise4x(p*4.);
 vec4 a=noise4x(p*.86);
 float speck=a.x*.24+b.g*.23+grit.r*.34+fine.r*.19;
 float curb=min(x-8.,z-5.);
 vec3 chip=texture2D(aggregate,p/6.4+.041*(a.rg-.5)).rgb;
 #ifdef MOBILE
 vec3 bit=vec3(grit.r,1.,b.b);
 #else
 vec3 bit=texture2D(aggregate,mat2(.8,.6,-.6,.8)*p/10.5).rgb;
 #endif
 float damage=min(chip.g,bit.g+.096);
 float stone=chip.r*.6+bit.b*.4;
 float stripe=0.;
 if(z>10.){
  stripe=max(edge(x,.085),max(edge(x-7.55,.09),edge(x-3.85,.087)*edge(mod(z,8.)-2.,2.)));
  stripe=max(stripe,edge(z-10.6,.22)*step(p.x*p.y,0.)*step(x,7.6));
 }
 if(x<7.98&&z>5.2&&z<9.7)stripe=max(stripe,edge(fract(x)-.5,.237));
 if(x>8.2&&x<11.8&&z<4.94)stripe=max(stripe,edge(fract(z)-.5,.22));
 if(x>12.)stripe=max(stripe,edge(z,.068)+edge(z-4.5,.098));
 vec3 paint=mix(vec3(.87,.86,.795),vec3(.97,.56,.064),step(x,.16)*step(9.9,z));
 float wear=clamp((.48-speck)*3.+(.48-stone)*1.4+.35*step(damage,.62),0.,1.);
 float bound=abs(mod(p.y+13.,17.)-8.5);
 float repair=step(bound,1.7)*step(abs(x-3.2),1.23);
 stripe*=1.-.82*smoothstep(.39,.983,wear);
 vec3 albedo=mix(vec3(.174,.167,.17)*(.77+.46*stone-.14*repair),paint*(.81+.17*stone),stripe);
 albedo*=.28+.72*damage;
 // Access covers, drain rings and aggregate follow the same world coordinates as the paint.
 vec2 manhole=vec2(x-4.42,mod(p.y+1.4,18.)-9.);
 float mr=length(manhole);
 float grate=step(mr,.386);
 if(mr<.386){
  float pattern=step(.35,length(fract((manhole*mat2(.72,-.7,.7,.72))*27.)-.5));
  float ring=edge(mr-.341,.014)+edge(mr-.283,.006)+edge(mr-.122,.006);
  albedo=vec3(.187,.183,.18)*(.61+.32*pattern+.66*ring);
  if(mr>.37||abs(mr-.317)<.007)albedo*=.24;
 }
 vec2 drain=vec2(x-7.766,mod(z,7.177)-3.31);
 if(abs(drain.x)<.188&&abs(drain.y)<.31&&z>10.){
  albedo=vec3(.31,.295,.261)*(.16+.8*max(edge(fract(drain.y*22.)-.5,.145),edge(drain.x,.022)));
  grate=1.;
 }
 if(x<7.5&&z>13.&&z<21.){
  vec2 k=vec2(abs(mod(x,3.85)-1.925),z-14.);
  if(x<3.85&&p.x*p.y<0.&&(k.y>0.&&k.y<5.)){
   float arrow=k.y>1.86?edge(k.x,.155):edge(k.x-.388*k.y,.154);
   albedo=mix(albedo,vec3(.78),arrow*smoothstep(.25,.55,speck));stripe+=arrow;
  }
 }
 vec2 tile=abs(fract(vec2(p.x/.48+floor(p.y/.32)*.5,p.y/.32))-.5);
 if(curb>0.){
  float lines=(edge(tile.x-.5,.019)+edge(tile.y-.5,.023));
  albedo=vec3(.34,.324,.336)*(.95-.32*lines+.16*a.g);
  if(curb<.27)albedo=vec3(.62,.63,.67);
  if(abs(curb-1.49)<.165){
   float trail=x-8.<z-5.?p.y:p.x;
   vec2 q=vec2((curb-1.49)/.33+.5,fract(trail/.33));
   float line=abs(fract(q.x*4.)-.5);
   bool stopTile=abs(x-9.49)<.24&&abs(z-6.49)<.24;
   float ridge=stopTile?length(fract(q*5.)-.5):max(line,.61-1.6*min(q.y,1.-q.y));
   float lum=1.-smoothstep(.14,.28,ridge);
   vec2 grout=abs(q-.5);
   float join=step(.481,max(grout.x,grout.y));
   albedo=vec3(.838,.55,.085)*(.68+.28*lum-.36*join+.27*stone+.084*cos(q.x*25.13));
  }
  albedo*=.85+.19*chip.g;

 }
 vec2 axis=x>12.&&z<=5.?vec2(p.y,p.x):p;
 float lane=abs(axis.x);
 float wander=.102*sin(axis.y*.23+lane*.22)+.131*sin(axis.y*.059+lane*.41);
 float trackA=abs(abs(mod(lane+wander,3.85)-1.925)-.82);
 float trackB=abs(abs(mod(lane-wander*.63+.21,3.85)-1.925)-.793);
 float dust=noise4x(axis*vec2(12.7,.51)).z;
 float rut=smoothstep(.102,.773,.57*trackA+.43*trackB+.16*(dust-.5));
 float sideMask=1.-smoothstep(.031,1.59,abs(curb+.03));
 float crossing=smoothstep(6.,11.,z);
 float cut=1.-.61*smoothstep(.21,1.54,curb);
 float flake=noise4x(p*2.17).r;
 float drift=.195*(a.r-.5)+.15*(b.b-.5)+.22*(flake-.45)+.14*(grit.b-.5);
 float snowMask=.67*sideMask+(.52+.094*cut)*step(0.,curb)+.57*rut*crossing;
 float snow=smoothstep(.819,1.042,snowMask+speck*.98+drift);
 // Swept strips under the awnings and salt gathered along the kerb.
 if(curb>1.12&&curb<1.83)snow*=.24;
 float eave=1.-smoothstep(.0,.68,min(abs(x-12.94)-.73,abs(z-7.19)-.45)+.21*(b.r-.5));
 if(curb>1.64)snow*=1.-.87*eave;
 if(curb>0.&&curb<.32)snow*=.31+.61*stone;
 float covered=1.-smoothstep(3.48,4.66,abs(p.y+44.34));
 snow*=1.-covered;
 if(curb>1.77){
  float trail=x-8.<z-5.?p.y:p.x;
  float stepIndex=floor(trail/.59);
  float footX=curb-2.44+.121*cos(stepIndex*3.14)+.155*sin(stepIndex*.36);
  float footY=mod(trail,.59)-.283;
  float foot=length(vec2((footX+footY*.17+.027*(b.r-.5))*2.,footY));
  snow*=.21+.79*smoothstep(.083,.17,foot+.057*grit.x);
 }
 snow*=1.-grate*.82;
 float greySnow=(.027+.067*stone+.062*flake);
 albedo=mix(albedo,vec3(.693,.753,.82)+greySnow,snow);
 albedo*=1.-.24*covered;
 vec3 pool=texture2D(lightMap,P.xz/160.+.5).rgb;
 float ao=texture2D(shade,p/160.+.5).r;
 vec3 col=albedo*(vec3(.402,.497,.621)+pool*(1.-.52*snow)+lamp(P)*(.97-.6*snow))*(1.+(speck-.5)*.72);
 float fr=pow(1.-clamp(ray.y/dist,0.,1.),4.);
 float puddle=smoothstep(.364,.613,.39*a.g+.211*b.b+.16*grit.g+.239*flake);
 float wet=(1.-snow*.97)*mix(1.,.43,step(0.,curb))*(.536+.522*puddle);
 vec2 rough=(grit.rb-.5)*.031+(b.rb-.5)*.026+(fine.bg-.5)*.027+(bit.br-.5)*.061;
 rough*=1.-.781*puddle;
 wet*=1.-.42*grate;
 vec2 offset=rough*vec2(.27,1.18)*clamp(14./dist,.16,1.);
 vec2 center=clamp(st+offset,.004,.996);
 #ifdef MOBILE
 vec3 refl=texture2D(mirrorTex,center).rgb;
 #else
 vec2 blur=vec2(.0009,.0097)*(1.-puddle)*min(1.,18./dist);
 vec3 refl=texture2D(mirrorTex,center).rgb*.44;
 refl+=.28*(texture2D(mirrorTex,center+blur).rgb+texture2D(mirrorTex,center-blur).rgb);
 #endif
 col+=refl*wet*(.218+.645*fr)*(1.-stripe*.44)*(.7+.32*damage);
 col+=vec3(.105,.13,.174)*smoothstep(.77,.98,chip.r)*snow;
 col*=ao;
 gl_FragColor=vec4(fog(col,dist),1.);
}`
function shader(vs,fs,extra={}){return new T.ShaderMaterial({uniforms:u,vertexShader:vs,fragmentShader:fs,side:T.DoubleSide,...extra})}
export function setup(){
 renderer=new T.WebGLRenderer({antialias:false,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:location.search.includes('test')})
 renderer.setOpaqueSort((a,b)=>a.renderOrder-b.renderOrder||a.z-b.z||a.id-b.id)
 document.body.prepend(renderer.domElement)
 stock();u.aggregate.value=asphalt();u.noiseMap.value=noiseTexture();u.lightMap.value=lightMap()
 u.street.value=facades();halos(u);u.shade.value=occlusion();post=lens(renderer);flurry=weather(u)
 const shell=shader(solidVS,solidFS,{side:T.FrontSide})
 const double=shader(solidVS,solidFS)
 const extra=shader(solidVS,solidFS,{defines:{EXTRA:1}})
 mirrorMaterial=shader(solidVS,mirrorFS)
 const fast=shader(solidVS,mirrorFS,{defines:{MOBILE:1}})
 surfaces=[]
 finish(shell)
 for(const [id,m] of Object.entries(meshes)){
  if(/^(barrier|simple|far|end|skyline)/.test(id))m.material=mirrorMaterial
  else if(/^(reduced)?(waiting|drift|van|machine)/.test(id))m.material=extra
  else if(/^(reduced)?(stand|tree|block|return)/.test(id))m.material=double
  if(m.material!==extra&&id!=='glass')surfaces.push([m,m.material,fast])
 }
 if(location.search.includes('test'))console.log('geometry '+JSON.stringify(geometryReport))
 blocks=Object.keys(meshes).filter(id=>id.startsWith('block')).map(id=>[meshes[id],meshes[id.replace('block','simple')]])
 horizon=Object.keys(meshes).filter(id=>id.startsWith('skyline')).map(id=>meshes[id])
 lods=Object.entries(meshes).filter(([,x])=>x.userData.center).map(([id,x])=>[x,meshes['reduced'+id],id.startsWith('van')?24:id.startsWith('tree')?22:15])
 meshes.glass.material=shader(solidVS,glassFS,{transparent:true,depthWrite:false,allowOverride:false,side:T.FrontSide})
 const sky=new T.Mesh(new T.SphereGeometry(190,24,16),shader(plainVS,skyFS,{depthWrite:false,allowOverride:false,side:T.BackSide}));sky.renderOrder=2;world.add(sky)
 const floor=new T.Mesh(pavement(),shader(plainVS,floorFS))
 surfaces.push([floor,floor.material,shader(plainVS,floorFS,{defines:{MOBILE:1}})])
 floor.renderOrder=1;floor.layers.set(1);world.add(floor);camera.layers.enable(1)
 reflection=new T.WebGLRenderTarget(1,1);u.mirrorTex.value=reflection.texture
 resize()
}
export function resize(){
 let w=innerWidth,h=innerHeight
 camera.aspect=w/h;camera.fov=w<h?78:61;camera.updateProjectionMatrix()
 renderer.setPixelRatio(Math.min(devicePixelRatio,high?1.65:1.25,Math.sqrt((high?4900000:1450000)/(w*h)))*scale)
 renderer.setSize(w,h)
 renderer.getDrawingBufferSize(u.res.value)
 post.resize(u.res.value.x,u.res.value.y,high)
 flurry.geometry.setDrawRange(0,high?44000:21500)
 const ratio=high?.65:.34
 reflection.setSize(Math.ceil(u.res.value.x*ratio),Math.ceil(u.res.value.y*ratio))
}
export function draw(t,torch){
 u.time.value=t;u.torch.value=torch
 u.eye.value.copy(camera.position);camera.getWorldDirection(u.dir.value)
 mirror.copy(camera);mirror.layers.set(0);mirror.layers.enable(2)
 mirror.position.y*=-1;mirror.rotation.x*=-1;mirror.rotation.z*=-1
 for(const [complex,simple] of blocks){
  let distance=complex.geometry.boundingSphere.center.distanceTo(camera.position)
  // Layer 0 is shared, 1 eye only, 2 mirror only.
  const eye=distance<(high?79:42), reflected=distance<(high?52:28)
  complex.visible=eye
  complex.layers.mask=reflected?1:2
  simple.visible=!reflected
  simple.layers.mask=eye?4:1
 }
 for(let item of horizon)item.layers.mask=high?1:2
 for(let [item,proxy,r] of lods){
  let {maxDistance,center,radius}=item.userData
  let distance=center.distanceTo(camera.position)-radius
  item.visible=distance<maxDistance*(high?1.29:.69)
  const showReflection=distance<maxDistance*(high?.846:.407)
  item.layers.mask=showReflection?1:2
  if(proxy){
   const eyeDetail=distance<(high?r:r*.621),mirrorDetail=distance<(high?r*.52:r*.368)
   proxy.visible=item.visible&&(!eyeDetail||showReflection&&!mirrorDetail)
   proxy.layers.mask=eyeDetail?4:showReflection?1:2
   item.visible=item.visible&&eyeDetail
   item.layers.mask=showReflection&&mirrorDetail?1:2
  }
 }
 cull(meshes,mirror,true)
 // A horizontal surface only uses the top of the reflected image.
 // Leave a margin for slopes, head roll, snow, blur and normal distortion.
 const margin=Math.min(.99,.125+Math.abs(camera.rotation.z))
 const crop=Math.max(0,Math.min(.98,.5+.5*Math.tan(camera.rotation.x)/Math.tan(camera.fov*Math.PI/360)-margin))
 const top=Math.floor(crop*reflection.height)
 reflection.scissor.set(0,top,reflection.width,reflection.height-top)
 reflection.scissorTest=top>0
 world.overrideMaterial=mirrorMaterial
 renderer.setRenderTarget(reflection);renderer.render(world,mirror)
 world.overrideMaterial=null
 cull(meshes,camera,false)
 let reflected=renderer.info.render.triangles
 const stats=post.render(camera)
 restore()
 return {...stats,reflected}
}
export function quality(hq){
 high=hq;scale=hq?1:.79
 for(let [m,fine,quick] of surfaces)m.material=hq?fine:quick
 resize()
}
let sum=0,count=0
export function adaptive(dt){
 sum+=dt;count++
 if(count<41)return
 let avg=sum/count;sum=0;count=0
 let next=scale
 if(avg>.021)next=Math.max(high?.65:.48,scale-.085)
 if(avg<.01695)next=Math.min(high?1:.86,scale+.04)
 if(next!==scale){scale=next;resize()}
}
