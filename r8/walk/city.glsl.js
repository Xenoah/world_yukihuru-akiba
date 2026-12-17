// Scene linear-light rendering. Inputs are metres (east, north, up).
export const vertex = `
attribute vec4 tint;
varying vec3 P,N,T;
varying float glow;
varying vec2 U;
varying vec4 F;
uniform mat4 mirrored;
uniform float seconds;
void main(){
 P=(modelMatrix*vec4(position,1.)).xyz;
 N=mat3(modelMatrix)*normal;
 U=uv;
 T=pow(max(tint.rgb, vec3(0.0)),vec3(2.2));
 glow=tint.a;
 #ifdef SOLID
  // Only the marked bulb vertices carry a negative U. The slow travelling
  // crest never switches off; ordinary solid and printed faces stay fixed.
  if(uv.x>=-6. && uv.x<=-5.){
   T=vec3(1.,.325,.051);
   float phase=-5.-uv.x;
   glow*=.62+.95*pow(max(0.,cos(6.283185*(phase-seconds/5.))),6.);
  } else {
   // Restrict the warmer lamp response to emitting warm and pink fittings.
   float lamp=smoothstep(.035,.38,T.r-.65*T.g-.35*T.b)*smoothstep(.14,.68,glow);
   T+=lamp*vec3(.18*T.r,.046*T.r,-.32*T.b);
   T.g*=1.-.16*lamp;
  }
 #endif
 F=mirrored * vec4(P.xy,0.,1.);
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}
`;
export const frag = `
varying vec3 P,N,T;
varying float glow;
varying vec2 U;
varying vec4 F;
uniform sampler2D ink, reflection, bounce, platformLight, grainMap, shade;
uniform vec4 rect;
uniform vec2 pixel;
uniform float night, bounceGain, trainVisibility;
uniform bool isMirror;
vec3 lightAt(vec3 pos){
 vec2 q=(pos.xy-rect.xy)*rect.zw;
 vec3 col=texture2D(bounce,clamp(q,.001,.999)).rgb/(1.+pow(max(0.,pos.z-3.)*.16,2.));
 if(pos.x>95.&&pos.y> -38.&&pos.y<42.&&pos.z>4.){
  // Lighting pools on the platform must not leak through the solid deck.
  vec3 above=texture2D(platformLight,clamp(q,.001,.999)).rgb;
  float f=smoothstep(4.,8.1,pos.z)*(1.-smoothstep(12.,16.,pos.z));
  col+=f*above;
 }
 return col*bounceGain;
}
float hash(vec2 p){
 vec3 a=fract(vec3(p.xyx)*.1031);
 a+=dot(a,a.yzx+33.33);
 return fract((a.x+a.y)*a.z);
}
void main(){
 if(isMirror && P.z<.02)discard;
 vec3 n=normalize(N);
 if(!gl_FrontFacing)n=-n;
 vec3 v=normalize(cameraPosition-P);
 float d=distance(cameraPosition,P);
 vec3 fogColor=mix(vec3(.045,.085,.169),vec3(.041,.073,.16),smoothstep(0.,.45,-v.z));
 float fog=1.-exp(-max(0.,d-6.)*.0043*max(1.,d/130.));
 #ifdef HALO
  float a=dot(U-.5,U-.5)*4.;
  float l=max(0.,exp(-4.5*a)-.012);
  gl_FragColor=vec4(T*glow*(1.-fog)*l,1.);return;
 #endif
 vec3 albedo=T;
 #ifdef PRINT
  albedo*=texture2D(ink,U).rgb;
  #ifndef BOARD
   albedo*=.88;
   // Only red-rich ink receives the amber fill. Preserve neutral type and cyan.
   float warm=smoothstep(.08,.50,albedo.r-albedo.g*.66-albedo.b*.34);
   albedo+=warm*vec3(.17*albedo.r,.16*albedo.r,-.44*albedo.b);
   float gold=smoothstep(.12,.60,min(albedo.r,albedo.g)-albedo.b);
   albedo.g*=1.-.20*gold;
  #endif
 #endif
 #if defined(SOLID) || defined(SNOWBANK)
  // Weathering follows the physical surfaces, so it cannot drift when walking.
  vec2 axis=abs(n.z)>.8?P.xy:vec2(abs(n.x)>abs(n.y)?P.y:P.x,P.z);
  vec4 rough=texture2D(grainMap,axis*.135);
  vec4 stains=texture2D(grainMap,axis*vec2(.055,.019)+vec2(.32,.675));
  float age=(rough.r-.19)*1.07+(stains.r-.19)*.68;
  float fade=1.-smoothstep(20.,85.,d);
  float base=1.-smoothstep(.12,1.05,P.z);
  float m=clamp(1.+age*fade,.76,1.25);
  if(abs(n.z)<.6) m*=1.-base*(.13+.17*(1.-stains.a));
  vec2 footprint=fwidth(U);
  if(P.z<.17&&n.z>.87) {
   m*=.90+clamp((rough.a-.55)*.48,0.,.27);
   // Thin joints in the station pavement become sub-pixel at walking height.
   // Blend their fractional coverage with the underlying slab colour.
   if(abs(P.z-.101)<.0002&&T.r<.07){
    float coverage=clamp(.85/max(.001,max(footprint.x,footprint.y)),0.,1.);
    albedo=mix(vec3(.174,.19,.247),albedo,coverage);
   }
  }
  albedo*=mix(m,1.,min(1.,glow*1.8));
 #endif
 vec3 b=lightAt(P+n*.75)*.60;
 #if defined(SOLID) || defined(ASPHALT) || defined(GLASS)
 // Bounce from lit shop bays, attenuated above their canopies.
 float shop=smoothstep(.005,.16,b.r-.45*b.b)*(1.-smoothstep(3.4,5.1,P.z));
 b+=shop*vec3(.32*b.r+.038,.054*b.r,-.20*b.b);
 #endif
 vec3 key=normalize(vec3(-.34,-.46,.86));
 float facing=max(0.,dot(n,key));
 vec3 ai=vec3(.115,.17,.28)*(.8+n.z*.35) + facing*vec3(.151,.217,.315);
 vec3 c=albedo*(ai+b);
 #ifdef PRINT
  c=albedo*(ai*.35+b*.26);
 #endif
 float alpha=1.;
 #ifdef ASPHALT
  vec4 t=texture2D(ink,U);
  float wet=smoothstep(.616,.91,t.a);
  vec2 wobble=texture2D(ink,U*.34+vec2(.613,.173)).rg;
  float g=t.r-.21;
  vec2 uv=F.xy/max(.0001,F.w)*.5+.5;
  float off=mix(.045,.009,wet);
  uv+=vec2(g*.085,(wobble.r-.21)*.7+g*.28)*off*4.;
  vec3 refl=texture2D(reflection,uv).rgb*.3;
  vec2 du=vec2(max(.00045,pixel.x),off*.97);
  refl+=(texture2D(reflection,uv+du).rgb+texture2D(reflection,uv-du).rgb)*.195;
  refl+=(texture2D(reflection,uv+du.yx*vec2(.012,2.7)).rgb+texture2D(reflection,uv-du.yx*vec2(.012,2.7)).rgb)*.095;
  refl+=(texture2D(reflection,uv+du*2.63).rgb+texture2D(reflection,uv-du*2.63).rgb)*.06;
  // Preserve cold sky and cyan in the coloured reflection.
  float amber=smoothstep(.008,.17,refl.r-.65*refl.b);
  refl+=amber*vec3(.43*refl.r,.115*refl.r,-.20*refl.b);
  float grazing=pow(1.-clamp(v.z,0.,1.),3.);
  c*=t.rgb*4.6*(1.-wet*.45);
  vec3 streak=vec3(0.);
  float phase=hash(floor(P.xy*40.));
  for(int i=0;i<6;i++){
   float k=(float(i)-2.5+(phase-.5)*.32)*(.029+.009*(1.-wet));
   vec3 u=texture2D(reflection,uv+vec2((phase-.5)*.002,k)).rgb;
   streak+=max(u-.052,vec3(0.))*.16667;
  }
  float wave=smoothstep(.02,.91,t.r*3.1-.12);
  c+=refl*(.016+wet*.21+grazing*(.04+.17*wet))*(.71+.52*wave);
  streak+=amber*vec3(.27*streak.r,.095*streak.r,-.12*streak.b);
  c+=streak*(.056+.25*grazing+.036*wet)*(.58+wave*.83);
  c+=b*(.035+.04*wet);
  // Fine highlights stay on the grains of the asphalt, strongest in puddles.
  c+=refl*(max(0.,g)*2.2)*(.24+.55*wet)*smoothstep(.08,.29,v.z);
  c*=.88+.16*wet;
 #endif
 #ifdef GLASS
  float fx=pow(1.-abs(dot(n,v)),3.);
  c+=vec3(.026,.065,.11)+b*.25+fx*vec3(.07,.13,.22);
  alpha=.155+.13*fx;
 #endif
 #ifdef BOARD
  c=albedo*(.08*ai+vec3(.87));
 #else
  c+=albedo*glow*night;
 #endif
 #ifdef TRAIN
  alpha*=trainVisibility;
 #endif
 #if defined(ASPHALT) || defined(SOLID) || defined(SNOWBANK)
  if(P.z<.30 && n.z>.7){
   float darkness=texture2D(shade,(P.xy-rect.xy)*rect.zw).r;
   c*=1.-darkness*.86*(1.-smoothstep(.14,.30,P.z));
  }
 #endif
 gl_FragColor=vec4(mix(c,fogColor,fog),alpha);
}
`;
export const skyV=`
varying vec3 ray;
void main(){
 ray=position;
 gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
 gl_Position.z=gl_Position.w;
}
`;
export const skyF=`
varying vec3 ray;
uniform float seconds;
float randomAt(vec2 q){
 vec3 a=fract(vec3(q.xyx)*.1031);
 a+=dot(a,a.zyx+31.17);
 return fract((a.x+a.z)*a.y);
}
float noiseAt(vec2 q){
 vec2 u=fract(q),i=floor(q);
 u=u*u*(3.-2.*u);
 return mix(mix(randomAt(i),randomAt(i+vec2(1.,0.)),u.x),
            mix(randomAt(i+vec2(0.,1.)),randomAt(i+vec2(1.,1.)),u.x),u.y);
}
void main(){
 vec3 r=normalize(ray);
 float h=max(r.z,0.);
 vec2 q=r.xy*(1.6/(h+.19))+vec2(.0037,.002)*seconds;
 float cloud=0.;
 float a=.54;
 for(int i=0;i<4;i++){
  cloud+=a*noiseAt(q);
  q=mat2(1.43,1.42,-1.42,1.43)*q+vec2(.43,1.77);
  a*=.50;
 }
 float overcast=smoothstep(.15,.91,cloud)*smoothstep(0.,.36,h);
 vec3 col=mix(vec3(.045,.085,.169),vec3(.004,.009,.032),pow(h,.58));
 vec3 warm=vec3(.075,.025,.031)*pow(max(0.,r.x),3.)*exp(-h*4.5);
 col+=warm+overcast*(vec3(.029,.027,.047)+warm*.51)*exp(-h*1.32);
 gl_FragColor=vec4(col,1.);
}
`;
export const snowV=`
uniform float seconds,pscale;
uniform vec4 rect;
uniform sampler2D cover,bounce,platformLight;
attribute vec4 params;
varying float alpha;
varying vec3 light;
varying float slant;
void main(){
 float t=seconds;
 vec3 p=position;
 vec2 wind=vec2(.26,.08)*t;
 wind+=vec2(sin(params.w*13.+t*.48),cos(params.x*17.+t*.33)*.83);
 wind+=vec2(.39,.21)*sin(t*.78+position.x*.074+position.z*.058);
 p.xy=mod(position.xy-cameraPosition.xy+vec2(24.)+wind,48.)-24.+cameraPosition.xy;
 p.z=mod(p.z-t*(.47+params.x*.52+params.y*.26)+sin(t*2.+params.z*11.)*.055,17.);
 vec2 u=(p.xy-rect.xy)*rect.zw;
 vec2 shelter=texture2D(cover,u).rg;
 float covered=mix(shelter.r,shelter.g,smoothstep(7.15,7.65,p.z));
 light=vec3(.50,.66,.91)+texture2D(bounce,u).rgb*2.45*(1.-smoothstep(3.,10.,p.z));
 light+=texture2D(platformLight,u).rgb*1.7*smoothstep(7.2,8.2,p.z);
 slant=sin(t*.59+params.w*10.)*.20+.11;
 vec4 eye=viewMatrix*vec4(p,1.);
 float d=length(eye.xyz);
 float size=pscale*(.010+params.y*params.y*.032)/max(-eye.z,.5);
 alpha=(1.-smoothstep(11.,23.,d))*smoothstep(.5,1.9,d)*smoothstep(.12,.5,p.z)*(1.-smoothstep(14.,17.,p.z))*(1.-covered)*min(1.,size)*(.34+params.z*.52);
 gl_Position=projectionMatrix*eye;
 gl_PointSize=clamp(size,1.35,13.);
}
`;
export const snowF=`
varying float alpha;
varying vec3 light;
varying float slant;
void main(){
 vec2 x=(gl_PointCoord-.5)*vec2(2.5,2.);
 x.x+=x.y*slant;
 float a=1.-smoothstep(.018,.97,dot(x,x));
 gl_FragColor=vec4(light,a*alpha);
}
`;
export const quadV=`
varying vec2 coord;
void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}
`;
export const blurF=`
varying vec2 coord;
uniform sampler2D source;
uniform vec2 du;
uniform bool first;
vec3 sampleAt(vec2 uv){
 vec3 c=texture2D(source,uv).rgb;
 if(first){
  float p=max(c.r,max(c.g,c.b));
  return c*smoothstep(.38,1.9,p);
 }
 return c;
}
void main(){
 vec3 c=sampleAt(coord)*.227027;
 c+=(sampleAt(coord+du*1.384615)+sampleAt(coord-du*1.384615))*.316216;
 c+=(sampleAt(coord+du*3.230769)+sampleAt(coord-du*3.230769))*.070270;
 gl_FragColor=vec4(c,1.);
}
`;
export const composeF=`
varying vec2 coord;
uniform sampler2D source,bloom0,bloom1;
uniform float exposure;
uniform sampler2D depthMap;
uniform vec2 eyeScale,pixel;
vec3 reconstruct(vec2 u){
 float z=texture2D(depthMap,u).r;
 float d=.048*465./(465.+z*(.048-465.));
 return vec3((2.*u-1.)*eyeScale,-1.)*d;
}
float occlusion(){
 vec3 p=reconstruct(coord),n=normalize(cross(dFdx(p),dFdy(p)));
 if(p.z< -50.)return 0.;
 float range=clamp(-.1/p.z,.001,.069);
 vec2 d=vec2(.63246,.7746);
 float sum=0.;
 for(int i=0;i<12;i++){
  float t=(float(i)+1.)/12.;
  d=mat2(-.73737,.67549,-.67549,-.73737)*d;
  vec2 u=coord+d*(range*t*t/eyeScale+pixel*1.4);
  vec3 delta=reconstruct(u)-p;
  float r2=dot(delta,delta);
  sum+=max(dot(n,delta)*inversesqrt(.00001+r2)-.07,0.)/(1.+r2*8.);
 }
 return min(.61,sum*.245);
}
float grain(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
float lum(vec3 c){return dot(c,vec3(.299,.587,.114));}
vec3 smoothEdge(vec3 center){
 vec3 tl=texture2D(source,coord+pixel*vec2(-1.,1.)).rgb;
 vec3 bl=texture2D(source,coord+pixel*vec2(-1.,-1.)).rgb;
 vec3 tr=texture2D(source,coord+pixel*vec2(1.,1.)).rgb;
 vec3 br=texture2D(source,coord+pixel*vec2(1.,-1.)).rgb;
 float a=lum(tl),b=lum(bl),c=lum(tr),d=lum(br),m=lum(center);
 float hi=max(m,max(max(a,b),max(c,d))),lo=min(m,min(min(a,b),min(c,d)));
 if(hi-lo<max(.018,hi*.14))return center;
 vec2 tangent=vec2(b+d-a-c,a+b-c-d);
 tangent=clamp(tangent/(min(abs(tangent.x),abs(tangent.y))+.12*(a+b+c+d)+.003),-4.,4.)*pixel;
 vec3 u=.5*(texture2D(source,coord-tangent*.19).rgb+texture2D(source,coord+tangent*.19).rgb);
 vec3 v=.5*u+.25*(texture2D(source,coord-tangent*.5).rgb+texture2D(source,coord+tangent*.5).rgb);
 return mix(center,lum(v)<lo||lum(v)>hi?u:v,.83);
}
vec3 film(vec3 c){
 c=max(c-.002,vec3(0.));
 vec3 t=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 return clamp(t,0.,1.);
}
void main(){
 vec3 c=smoothEdge(texture2D(source,coord).rgb);
 c*=1.-occlusion()*(1.-smoothstep(.3,1.1,max(c.r,max(c.b,c.g))));
 vec3 b0=texture2D(bloom0,coord).rgb;
 vec3 b1=texture2D(bloom1,coord).rgb;
 vec2 p=(coord-.5)*vec2(1.0,.91);
 c+=b0*.097+b1*.181;
 c*=exposure*(1.-.52*dot(p,p));
 c=film(c);
 c=max(mix(vec3(lum(c)),c,1.12),vec3(0.));
 c=pow(c,vec3(1./2.2));
 c+=(grain(gl_FragCoord.xy)-.5)/255.;
 gl_FragColor=vec4(c,1.);
}
`;
