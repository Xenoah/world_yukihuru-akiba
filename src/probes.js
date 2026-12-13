import * as T from 'three'
import {canvas,sheet,goods} from './art.js'

// Orthographic facade radiance cache. Four street elevations in a single
// texture, also used at lower mip levels for indirect, spatially varying light.
const width=2048,side=512,scale=width/152,rows=[[],[],[],[]]
export function capture(x,y,z,nx,nz,w,h,uv,intensity){
 const avenue=Math.abs(nx)>.9
 if(Math.max(Math.abs(nx),Math.abs(nz))<.9||y<.25||y>36||intensity<=0||!uv)return
 if(avenue?Math.abs(x)>18:Math.abs(z)>12)return
 const q=avenue?x:z
 if(q*(avenue?nx:nz)>0)return
 const row=(avenue?0:2)+(q>0?1:0)
 rows[row].push({u:avenue?z:x,y,w,h,uv,intensity,dist:Math.abs(q),flip:avenue?nx>0:nz<0})
}
export function facades(){
 const g=canvas(width,width),src=sheet.image
 for(let i=0;i<4;i++){
  g.save()
  g.translate(width/2,(i+1)*side-2)
  g.fillStyle='#111925';g.fillRect(-width/2,-side,width,side+2)
  g.beginPath();g.rect(-width/2,-side,width,side);g.clip()
  for(let s of rows[i].sort((a,b)=>b.dist-a.dist)){
   let [l,b,r,t]=s.uv
   g.save()
   g.translate(s.u*scale,-s.y*scale)
   g.scale(s.flip?-1:1,1)
   g.globalAlpha=Math.min(s.intensity,1)
   const img=l<0?goods.image:src
   if(l<0){l=-l-.008;r=-r-.008}
   g.drawImage(img,l*img.width,(1-t)*img.height,(r-l)*img.width,(t-b)*img.height,-s.w*scale/2,-s.h*scale/2,s.w*scale,s.h*scale)
   g.restore()
  }
  g.restore();rows[i]=[]
 }
 return new T.CanvasTexture(g.canvas)
}
export const probesGLSL=`
uniform sampler2D street;
vec3 elevation(float along,float y,float row,float lod){
 vec2 st=vec2(along/152.+.5, .75-row*.25+clamp((y+0.148)/152.,.001,.249));
 return textureLod(street,st,lod).rgb;
}
vec3 streetLight(vec3 p,vec3 n,float lod){
 bool axis=abs(n.x)>abs(n.z);
 float row=(axis?0.:2.)+step(0.,axis?p.x:p.z);
 return elevation(axis?p.z:p.x,p.y,row,lod);
}
vec3 environment(vec3 p,vec3 r,float rough){
 // First plausible hit in the two intersecting street canyons.
 float tx=((r.x<0.?-12.72:12.72)-p.x)/(abs(r.x)>.0001?r.x:.0001);
 float tz=((r.z<0.?-7.18:7.18)-p.z)/(abs(r.z)>.0001?r.z:.0001);
 bool mainWall=tx>.001 && abs(p.z+tx*r.z)>6.91;
 bool sideWall=tz>.001 && abs(p.x+tz*r.x)>12.4;
 if(sideWall && tz<tx)mainWall=false;
 float d=mainWall?tx:tz;
 vec3 hit=p+d*r;
 float coord=mainWall?hit.z:hit.x;
 float height=abs(hit.y);
 float row=mainWall?step(0.,r.x):2.+step(0.,r.z);
 vec3 sky=mix(vec3(.24,.311,.426),vec3(.064,.092,.147),max(0.,r.y));
 if((!mainWall&&!sideWall)||abs(coord)>74.)return sky*.67;
 vec3 radiance=elevation(coord,height,row,rough);
 float fade=smoothstep(16.,32.,height);
 return mix(radiance,sky,fade)*(hit.y<0.?.36:1.);
}
`
