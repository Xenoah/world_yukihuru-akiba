import * as T from 'three'
import {rand,pick,tau} from './mesh.js'
export function canvas(w,h=w){
 let el=document.createElement('canvas');el.width=w;el.height=h;return el.getContext('2d')
}
const dim=4096,atlas=canvas(dim),rows=[],memo={}
export const sheet=new T.CanvasTexture(atlas.canvas)
sheet.anisotropy=4
function tile(key,w,h,paint){
 if(memo[key])return memo[key]
 let row=rows.find(r=>r.h===h&&r.x+w+4<=dim)
 if(!row){
  let y=rows.reduce((n,r)=>n+r.h+4,0)
  if(y+h+4>dim)throw Error('Atlas full '+key+' '+y)
  row={x:0,y,h};rows.push(row)
 }
 let {x,y}=row;x+=2;y+=2;row.x+=w+4
 let g=atlas
 g.save();g.translate(x,y);g.beginPath();g.rect(0,0,w,h);g.clip();paint(g,w,h);g.restore()
 return memo[key]=[(x+.6)/dim,1-(y+h-.6)/dim,(x+w-.6)/dim,1-(y+.6)/dim]
}
function rect(g,x,y,w,h,c){g.fillStyle=c;g.fillRect(x,y,w,h)}
function grad(g,x,y,u,v,...colors){
 let f=g.createLinearGradient(x,y,u,v);colors.forEach((c,i)=>f.addColorStop(i/(colors.length-1),c));return f
}
function text(g,label,x,y,w,h,fill,outline=null,border=2,style=''){
 g.font=style+' 900 100px AK,sans-serif'
 g.textAlign='center';g.textBaseline='middle';g.lineJoin='round'
 g.save();g.translate(x,y);g.scale(w/g.measureText(label).width,h/100)
 if(outline){g.strokeStyle=outline;g.lineWidth=border;g.strokeText(label,0,-3)}
 g.fillStyle=fill;g.fillText(label,0,-3);g.restore()
}
function oval(g,x,y,w,h,col){g.fillStyle=col;g.beginPath();g.ellipse(x,y,w,h,0,0,tau);g.fill()}
export const shops=[
// storefront, subline, main colour, type, blade
 ['アキバ電気館','AKIBA  ELECTRIC  TOWN','e42128','fffdf0','電気館'],
 ['GIGA','GAME   STATION    1F – 7F','e11128','ffffff','ゲーム'],
 ['無線パーツ','RADIO  PARTS    2F  •  3F','ffd42b','162b7c','高価買取'],
 ['ソラマップ','PC・カメラ・スマートフォン','0955ce','ffffff','ソラマップ'],
 ['まんが市場','同人誌   コミック   文庫   グッズ','fcf8e4','dc1633','まんが'],
 ['トレカの森','CARD SHOP    AKIHABARA','22a686','fffde1','トレカ'],
 ['星空喫茶','HOSHIZORA   COFFEE','15273c','ffe3a0','喫茶室'],
 ['ボルト電器','免税  TAX FREE  STORE','ff9924','23212e','免税店'],
 ['らぁ麺  秋月','東京醤油  ・  味噌  ・  つけ麺','a2160d','fff3ba','中華そば'],
 ['N E X U S','AUDIO  &  VISUAL     本館','142b62','e1ffff','オーディオ'],
 ['めいどりーむ','MAID CAFE    ♡    AKIBA','ff4f99','fff9ee','メイド喫茶'],
 ['駿河模型','プラモデル   鉄道模型   フィギュア','064caa','fffef0','鉄道模型'],
 ['カラオケ','全室個室  24時間営業','fcee43','da1233','カラオケ'],
 ['ホビー館','HOBBY   SQUARE  1号店','6d2ba9','fffffc','ホビー館'],
 ['免税本舗','JAPAN TAX FREE SHOP','fbf4eb','d12c28','免税本舗'],
 ['AKIBA','MULTIMEDIA  CENTER','00a9ce','ffffff','家電販売'],
 ['秋葉原駅','Akihabara Station   電気街口','20332d','f2fff6','秋葉原駅']
]
export function logo(i,form=0){
 let [a,b,c,d,e]=shops[i],bg='#'+c,fg='#'+d
 return tile('logo'+i+':'+form,form===1?132:form===2?382:578,form===1?604:form===2?360:142,(g,w,h)=>{
  rect(g,0,0,w,h,bg)
  if(form===1){
   rect(g,7,7,w-14,h-14,fg);rect(g,10,10,w-20,h-20,bg)
   let n=e.length
   for(let j=0;j<n;j++){text(g,e[j]==='ー'?'｜':e[j],66,58+(j+.5)*486/n,106,Math.min(116,465/n),fg)}
   rect(g,13,13,106,44,fg);text(g,(i%7+1)+'F',66,36,54,34,bg)
   text(g,'秋葉原店',66,563,91,20,fg)
  }else if(form===2){
   for(let j=0;j<14;j++)rect(g,0,j*26,w,2,'#ffffff14')
   if(i===2||i===7||i===12){
    text(g,'激安販売',w/2,72,w*.91,106,'#e3182a','#fff',8,'italic')
    text(g,'高額買取',w/2,189,w*.92,101,'#082999','#fff',8,'italic')
    rect(g,0,258,w,90,'#e41c2a');text(g,a,w/2,300,w*.91,75,'#fff')
   }else{
    text(g,a,w/2,155,w*.91,a.length<6?155:100,fg,bg,4,'italic')
    rect(g,19,255,w-38,3,fg);text(g,b,w/2,297,w*.82,30,fg)
   }
  }else{
   rect(g,0,h-31,w,31,fg);text(g,b,w*.5,h-16,w*.66,23,bg)
   text(g,a,w*.5,53,w*.87,96,fg,bg,2,i%3===1?'italic':'')
  }
  rect(g,0,0,w,h,grad(g,0,0,0,h,'#00113235','#ffffff08','#03052820'))
 })
}
export function ad(i){
 const palette=[['#89f6ff','#167dc0','#151c52','#fd2468'],['#ffd9ed','#fe5996','#4b1352','#ffc34f'],['#f2f8ff','#a9aff0','#492772','#ff3555'],['#735dec','#272e76','#190f32','#19f1fb'],['#fff4bd','#ffab4e','#7c1f47','#f22444']][i%5]
 return tile('ad'+i,490,708,(g,w,h)=>{
  let [hi,mid,lo,accent]=palette
  rect(g,0,0,w,h,grad(g,0,0,w,h,lo,mid,hi))
  for(let j=0;j<46;j++){
   g.save();g.translate(rand()*w,rand()*h);g.rotate(-.5);rect(g,-350,0,700,rand()*25,'#ffffff22');g.restore()
   oval(g,rand()*w,rand()*h,rand()*18,rand()*18,'#fffae640')
  }
  text(g,'0'+(i+1),142,118,280,268,'#ffffff38')
  g.save();g.translate(i%2?204:279,288);g.rotate(i%2?.24:-.2);g.scale(i%2?-1:1,1)
  let path=(d,color,edge=lo,k=2)=>{let p=new Path2D(d);g.fillStyle=color;g.fill(p);if(edge){g.strokeStyle=edge;g.lineWidth=k;g.stroke(p)}}
  let hair=grad(g,0,-215,0,240,hi,mid,lo,mid)
  path('M-175 -28 Q-178 -215 0 -226 Q174 -226 179 -40 Q182 108 345 108 Q265 190 131 92 Q170 221 333 256 Q115 343 30 152 L-175 259 Q-266 226 -297 144 Q-201 155 -175 -28',hair)
  path('M-65 118 L-55 212 Q-180 230 -211 400 L247 400 Q199 213 68 203 L57 113Z',grad(g,0,120,0,257,'#cc6270','#fff0e1','#ffcfb9'))
  path('M-73 191 L6 253 L80 183 Q216 212 233 399 L-222 409 Q-208 262 -150 217Z',grad(g,-150,200,180,341,mid,lo,'#111132'))
  path('M-158 212 L-66 159 L7 246 L65 162 L157 204 L20 311 L-5 311Z','#fff')
  path('M-88 219 L2 255 L84 216 L70 316 L2 281 L-67 330Z',accent)
  path('M-150 -52 Q-171 111 -15 166 Q3 170 52 142 Q161 80 136 -54 L85 -148 L-90 -141 Z',grad(g,0,-70,0,158,'#edaa9e','#ffead9','#ffefe5'))
  for(let side of [-1,1]){
   g.save();g.scale(side,1)
   oval(g,80,62,33,11,'#ffa5aa55')
   path('M26 5 Q58 -30 106 1 Q87 73 38 39Z','#fff',null)
   oval(g,62,16,25,31,grad(g,0,-7,0,45,lo,mid,hi))
   oval(g,61,12,12,20,lo);oval(g,72,2,9,10,'white');oval(g,53,28,4,5,'white')
   path('M19 7 Q43 -32 99 -11 L119 -19 L109 -7 L123 -6 L97 12 Q62 -13 19 7','#251232',null)
   path('M28 -33 Q56 -57 90 -38 Q55 -51 28 -33',lo)
   for(let j=0;j<6;j++)path('M'+(64+j*5)+' 54 l-4 9','#eb8080','#ec9999',1)
   g.restore()
  }
  path('M-32 89 Q-12 100 14 86 Q-3 129 -32 89','#f97780','#ac5561')
  path('M-146 86 Q-256 -37 -135 -190 Q-2 -302 139 -157 Q223 -83 128 124 Q136 -26 47 -101 Q61 -47 97 -32 Q28 -28 0 -94 Q-14 -39 -70 -20 L-45 -90 Q-69 -29 -145 9 Q-100 -39 -130 -103Z',hair)
  for(let j=0;j<22;j++){
   let a=rand()*300-150
   path('M0 -214 Q'+a+' -200 '+a*1.1+' '+(-90+rand()*85)+' Q'+a+' -190 0 -214',j%3?'#ffffff38':'#ffffff68',null)
  }
  for(let j=0;j<6;j++){
   let x=128+j*6;path('M'+x+' -103 Q'+(x+30)+' 32 '+(x+5)+' 142 Q'+(x+58)+' 45 '+(x+39)+' 223 Q'+(x+24)+' 82 '+x+' -103',j%2?mid:hi,lo,1)
  }
  path('M115 -121 L200 -221 L188 -113 L231 -69 L137 -76Z',accent)
  oval(g,147,-99,25,25,'#fff');oval(g,147,-99,17,17,lo)
  g.restore()
  for(let j=0;j<21;j++){
   let x=rand()*w,y=rand()*h;rect(g,x-12,y,24,1,'#fff');rect(g,x,y-12,1,24,'#fff')
  }
  rect(g,0,467,w,241,grad(g,0,468,0,685,'#00000000',lo))
  text(g,'AKIBA  /  WINTER COLLECTION   +   '+(i+1),245,31,408,21,'#ffffff',lo,6)
  g.save();g.translate(245,552);g.rotate(-.106)
  text(g,['星屑シグナル','夢色パレット','白夜の魔法','電脳クロニカ','キミと冬空'][i%5],0,0,451,92,'#fff',lo,12,'italic')
  g.restore()
  text(g,'—   SPECIAL   LIVE    12.24   —',245,626,399,28,hi)
  rect(g,0,657,w,51,accent);text(g,'限定グッズ販売中    秋葉原店  5F',245,681,415,27,'#fff',lo,3)
 })
}
export function label(a,b,c='14458a',d='ffffff',size=0){
 return tile('label'+a+b+c,size?205:384,size?88:142,(g,w,h)=>{
  rect(g,0,0,w,h,'#'+c);g.strokeStyle='#'+d;g.lineWidth=3;g.strokeRect(5,5,w-10,h-10)
  text(g,a,w/2,b?h*.38:h/2,w*.86,b?h*.5:h*.73,'#'+d)
  if(b)text(g,b,w/2,h*.78,w*.76,h*.205,'#'+d)
 })
}
export function pane(i){
 return tile('pane'+i,246,182,(g,w,h)=>{
  let on=i%4!==0
  let a=on?pick(['#ffdfa3','#fff3cc','#c2f9ff','#f9b57d']):'#476180'
  rect(g,0,0,w,h,grad(g,0,0,33,h,'#192533',a,on?'#553631':'#151f2c'))
  for(let j=0;j<5;j++)rect(g,rand()*w,8+rand()*41,54+rand()*56,6,on?'#ffffff':'#52728a')
  for(let j=0;j<28;j++)rect(g,rand()*w,h-rand()*75,rand()*38,99,'#0b122774')
  for(let j=0;j<14;j++)rect(g,0,j*8,w,4,i%2?'#20182750':'#22252c13')
  rect(g,0,0,w,h,grad(g,0,0,w,0,'#0e2037cd','#05142a15','#0f122780'))
  rect(g,0,0,w,8,'#121522b0')
 })
}
export function racks(i){
 return tile('shop'+i,494,360,(g,w,h)=>{
  let colors=['#ffeecc','#f13924','#ffb033','#4d98ef','#effaff','#333c55','#231c24','#ef586b','#e6de44']
  rect(g,0,0,w,h,'#293049')
  for(let y=0;y<6;y++){
   for(let x=0;x<w;){
    let tw=rand()*23+6,t=rand()*22
    rect(g,x,y*60+t,tw-1,55-t,pick(colors))
    rect(g,x+2,y*60+t+7,tw*.64,11,pick(colors))
    for(let p=0;p<4;p++)rect(g,x+2,y*60+t+20+p*3,tw*.65,1,'#1d1536')
    x+=tw
   }
   rect(g,0,y*60+51,w,9,'#fff')
   for(let x=0;x<w;x+=36){rect(g,x+3,y*60+51,25,9,'#ffd905');text(g,'¥'+pick([198,360,980]),x+15,y*60+55,21,7,'#d20')}
   rect(g,0,y*60,w,55,grad(g,0,0,0,55,'#15060680','#ffffff00','#17070710'))
  }
  rect(g,0,0,w,h,grad(g,0,0,w,0,'#12192981','#ffffff00','#1219298a'))
 })
}
export function cans(){
 return tile('can',654,504,(g,w,h)=>{
  let colors=['#b61111','#002970','#48cefd','#ffe618','#0e8d41','#fc7233','#2c1c13','#de2743','#178cba']
  for(let j=0;j<3;j++){
   let y=j*168;rect(g,0,y,w,168,grad(g,0,y,0,y+168,'#bfd6ed','#fff','#dce3fc'))
   for(let i=0;i<10;i++){
    let x=i*65+12,c=pick(colors),b=rand()<.55,a=y+(b?29:10)
    const word=pick(['玄米茶','天然水','珈琲','SODA','果汁','COLA']),price=pick([120,130,150])
    const hue=({'天然水':'#269cd7','玄米茶':'#378144','COLA':'#ba1729','果汁':'#f99903','珈琲':'#543421','SODA':'#1151a1'})[word]
    const dye=i%4===0?c:hue
    a+=b?14+((j+i)%3)*5:2
    let bottom=y+114
    oval(g,x+21,bottom,30,6,'#37466061')
    rect(g,x-22,a+14,14,bottom-a-10,grad(g,x-22,0,x-8,0,'#00133500','#19203d33'))
    g.save();g.beginPath()
    if(!b){
     g.moveTo(x+11,a+9);g.lineTo(x+32,a+9)
     g.lineTo(x+32,a+17);g.quadraticCurveTo(x+44,a+23,x+44,a+36)
     g.lineTo(x+44,bottom-6);g.quadraticCurveTo(x+40,bottom+5,x,bottom-3)
     g.lineTo(x,a+35);g.quadraticCurveTo(x,a+25,x+11,a+17)
    }else g.roundRect(x,a,44,bottom-a,5)
    g.clip()
    rect(g,x,a,44,116,!b?'#aed1db':'#b8bbc8')
    const y1=b?a+5:a+31,y2=bottom-(b?5:13)
    rect(g,x,y1,44,y2-y1,dye)
    for(let k=0;k<3;k++)rect(g,x,a+5+k*3,44,1,'#ffffff76')
    for(let k=0;k<4;k++)rect(g,x,bottom-13+k*3,44,1,'#07134551')
    oval(g,x+26,y1+17,18,11,'#ffffff25')
    rect(g,x,y2-6,44,3,i%2?'#e7c153':'#fff')
    text(g,word,x+22,y1+24,40,word.length>3?18:22,'#fff','#0007',4,word.length>3?'italic':'')
    text(g,i%2?'PREMIUM':'AKIBA',x+23,y1+8,26,5,'#fff')
    text(g,b?'190ml':'500ml',x+26,y2-12,20,6,'#fff')
    rect(g,x,a,44,120,grad(g,x,0,x+44,0,'#0009','#fffeff55','#fff2','#0001','#0006','#ffffff70','#0009'))
    rect(g,x+7,a,2,115,'#ffffff69')
    g.restore()
    if(!b)rect(g,x+9,a,25,11,grad(g,x+9,0,x+34,0,'#132035',i%2?dye:'#f9ffec','#63848b'))
    rect(g,x-10,y+118,65,50,'#f5f7ff')
    rect(g,x-10,y+118,65,3,'#454864')
    rect(g,x-4,y+122,53,15,j?'#0057c5':'#e43420')
    text(g,j?'つめたい':'あったかい',x+22,y+129,44,10,'#fff')
    text(g,'¥'+price,x+22,y+146,41,16,'#0e1728')
   }
  }
 })
}

// Eight complete product displays share a single front wall. The most visible
// shelves and ticket rails stand in front, so a second room is unnecessary.
const showcase=canvas(2048,1024)
export const goods=new T.CanvasTexture(showcase.canvas)
goods.anisotropy=4
export function display(type) {
 const l=(type%4)*.25,t=1-Math.floor(type/4)*.5
 // Negative U distinguishes the second atlas from sign UVs and solid colours.
 return [-.011-l,t-.497,-.257-l,t-.003]
}
export function stock(){
 let seed=639846
 const u=()=>((seed=Math.imul(seed,16807)>>>0)/4294967296)
 const choose=a=>a[Math.floor(u()*a.length)]
 const tones=['#ae1930','#d0edf1','#fff6b9','#e76d3d','#005688','#442f7f','#137a7a','#142536','#eeebe2']
 let g=showcase
 for(let i=0;i<8;i++){
  g.save();g.translate(i%4*512,Math.floor(i/4)*512);g.beginPath();g.rect(0,0,512,512);g.clip()
  rect(g,0,0,512,512,grad(g,0,0,0,512,'#343039','#292431','#131421'))
  if(i<2){
   // Prize cranes. Brushed rails, spiral cable, hook, toys and coin slots.
   for(let k=0;k<2;k++){
    const x=12+248*k,accent=i?(k?'#ff5089':'#3293ce'):(k?'#ff732a':'#b23cff')
    rect(g,x,11,238,497,'#e7edf9')
    rect(g,x+6,24,226,437,accent)
    rect(g,x+10,32,218,38,'#1c174b')
    text(g,'★  PRIZE  ZONE  ★',x+119,51,202,27,'#fffcc2',accent,3,'italic')
    rect(g,x+14,81,210,256,grad(g,x,0,x+238,0,'#53427f','#eeeaff','#9799d8','#e7ddff','#725375'))
    for(let a of [4,220]){
     rect(g,x+a,74,12,290,'#fff9e6')
     for(let y=80;y<350;y+=14)oval(g,x+a+6,y,4,6,'#faeead')
    }
    for(let j=0;j<16;j++){
     let X=x+46+j%4*45+u()*12,Y=221+Math.floor(j/4)*27+u()*9
     let c=choose(['#eb9476','#fff7f7','#92c9de','#ffd8ec','#f9d383'])
     for(let a of [-1,1])oval(g,X+14*a,Y-15,9,13,c)
     oval(g,X,Y,25,22,grad(g,X,Y-14,X,Y+22,c,'#7d5467'))
     for(let a of [-1,1])oval(g,X+10*a,Y,3,4,'#2e263a')
     oval(g,X,Y+5,3,2,'#744446')
    }
    let X=x+86+u()*70
    for(let j=0;j<14;j++)oval(g,X,82+j*4,6,1.6,'#23263a')
    rect(g,X-12,137,24,18,'#c9d6e0')
    for(let a of [-1,1]){
     g.strokeStyle='#596179';g.lineWidth=3
     g.beginPath();g.moveTo(X,148);g.lineTo(X+23*a,178);g.lineTo(X+18*a,198);g.lineTo(X+7*a,203);g.stroke()
    }
    rect(g,x+6,335,226,9,'#faf6ff');rect(g,x+8,357,222,34,'#251e47')
    text(g,'1 PLAY   ¥100',x+77,375,113,18,'#ffbf4a')
    for(let j of [153,191])oval(g,x+j,371,12,10,'#eb194f')
    rect(g,x+9,408,222,92,'#e0e6fb');rect(g,x+42,422,152,69,'#433748')
    text(g,'景品取出口',x+116,449,100,16,'#ffffff')
   }
  }else if(i<4){
   rect(g,0,0,512,512,grad(g,0,0,80,512,'#422726','#ad6b37','#40211d'))
   for(let y=26;y<390;y+=112){
    for(let k=0;k<16;k++){
     let x=k*32+4,c=choose(['#715b31','#294035','#321712','#e8c476'])
     rect(g,x+8,y+13,10,23,c);rect(g,x+2,y+32,22,64,c)
     rect(g,x+3,y+48,20,32,'#fbe5bc')
     text(g,choose(['茶','酒','米','夢']),x+13,y+63,17,20,'#3f2422')
     rect(g,x+6,y+19,2,73,'#fff7')
    }
    rect(g,0,y+96,512,12,'#271612')
    rect(g,0,y+107,512,5,'#ffd98b')
   }
   for(let j=0;j<4;j++){
    let x=56+j*138
    rect(g,x,0,4,84,'#2f1b13');oval(g,x,99,44,42,'#291819')
    oval(g,x,126,47,16,'#ffdc99');oval(g,x,125,20,18,'#fffbd8')
   }
   rect(g,0,391,512,138,'#271415');rect(g,0,391,512,22,'#d59852')
   text(g,i===2?'珈琲と焼き菓子':'自家製麺   只今営業中',256,463,341,42,'#ffe4b5')
  }else if(i<6){
   for(let j=0;j<6;j++){
    const y=j*84
    for(let x=0;x<512;){
     let w=7+u()*10,h=48+u()*17
     rect(g,x,y+71-h,w-1,h,choose(tones))
     for(let k=0;k<4;k++)rect(g,x+2,y+21+k*7,w*.64,4,choose(['#fff9','#0504089d']))
     rect(g,x+1,y+57,w-2,9,'#fee7c4')
     x+=w
    }
    rect(g,0,y+71,512,11,'#ab7d4b')
   }
  }else{
   for(let j=0;j<5;j++){
    let y=100*j
    for(let k=0;k<7;k++){
     let x=73*k+4,c=choose(tones)
     rect(g,x,y+4,68,84,c);rect(g,x+4,y+8,60,62,'#11131d')
     if((i+j+k)%2){
      oval(g,x+32,y+38,23,19,'#999ca2');oval(g,x+32,y+38,22,16,'#191b24')
      for(let a of [-1,1])oval(g,x+32+a*19,y+47,8,12,choose(tones))
     }else{
      rect(g,x+14,y+17,40,43,grad(g,x,y,x+50,y+50,c,'#313556'));oval(g,x+32,y+37,12,12,'#11151f')
     }
     text(g,choose(['N-20','AUDIO','Hi-Fi','16 GB','STEREO','M 7']),x+34,y+76,54,10,'#fff','#202331',6)
     rect(g,x,y+86,68,13,'#ffe268');text(g,'¥'+choose(['3,980','1,480','6,980','980']),x+34,y+92,47,11,'#902017')
    }
   }
  }
  rect(g,0,0,512,512,grad(g,0,0,512,0,'#13091390','#0000','#0000','#13091376'))
  rect(g,0,0,512,512,grad(g,0,0,0,512,'#160e1d60','#0000','#100d2444'))
  for(let j=0;j<7500;j++)rect(g,u()*512,u()*512,u()*2,.7,'#ffffff1b')
  g.restore()
 }
 goods.needsUpdate=true
}

// Opposite doors, strap hangers and silhouettes behind safety glass.
export function carriage(i){
 return tile('train'+i,246,182,(g,w,h)=>{
  rect(g,0,0,w,h,grad(g,0,0,0,h,'#918c78','#fffde0','#97aaa7','#343947'))
  for(let x=-5;x<w;x+=125){
   rect(g,x,48,118,128,'#d3d1c6')
   rect(g,x+10,53,99,106,'#363845')
   rect(g,x+13,57,93,98,grad(g,0,57,0,150,'#557178','#131e35'))
   rect(g,x+7,17,106,27,['#ce5c2b','#2e8187','#eea929','#695085'][(i+Math.floor(x/120)+1)%4])
   for(let l=0;l<4;l++)rect(g,x+14,20+l*5,55-l*5,3,'#fff9db')
  }
  rect(g,0,6,w,8,'#ffffff')
  for(let x=30-i*5;x<w;x+=66){
   rect(g,x-2,0,5,52,'#424449')
   g.strokeStyle='#302d28';g.lineWidth=7;g.beginPath();g.arc(x,63,14,0,tau);g.stroke()
   g.strokeStyle='#f2ede3';g.lineWidth=4;g.stroke()
  }
  for(let j=0;j<3;j++){
   let x=25+j*88+(i*13)%39,y=109+((i+2*j)%4)*17
   oval(g,x,y,24,30,'#22232c');oval(g,x+5,y+81,53,64,['#343c46','#3c3840','#5c5252'][j])
  }
  rect(g,69+i*39,0,7,h,grad(g,69+i*39,0,76+i*39,0,'#49484b','#fff9dc','#858779'))
  rect(g,0,0,w,h,grad(g,0,0,0,h,'#e7ffff40','#afdfef11','#12233380'))
  rect(g,0,0,w,h,grad(g,0,0,w,0,'#1b233795','#daffff11','#14233980'))
 })
}

// A screen-printed, two-colour arcade mascot on the cross street.
export function arcadeWall(){
 return tile('starplay',492,360,(g,w,h)=>{
  rect(g,0,0,w,h,grad(g,0,0,w,h,'#fb202d','#d61030','#860822'))
  g.save();g.translate(230,151)
  for(let j=0;j<24;j++){
   g.rotate(tau/24)
   g.beginPath();g.moveTo(0,0);g.lineTo(420,0);g.lineTo(420,56);g.fillStyle='#ff894534';g.fill()
  }
  oval(g,0,0,166,119,'#fcce43');oval(g,0,0,160,115,'#fffaf5')
  oval(g,0,0,148,106,'#192863')
  g.rotate(-.131)
  const sprite=['10000000001','11000000011','11111111111','11111111111','11011111011','11011011011','11111111111','01110001110','00111111100']
  sprite.forEach((s,y)=>[...s].forEach((v,x)=>{
   if(v==='1')rect(g,x*20-110,y*18-91,20.3,18.3,y<6?'#ffcc54':'#fff4ec')
  }))
  text(g,'★',159,-96,62,58,'#fbdb42','#911025',5)
  text(g,'★',-169,56,43,40,'#fff')
  g.restore()
  text(g,'ゲームセンター',246,273,460,59,'#fff','#ac0d23',12,'italic')
  rect(g,0,307,w,53,'#fdf5ed')
  text(g,'G I G A    •    秋 葉 原 店',246,333,359,32,'#c70c2c')
  for(let j=0;j<7;j++)rect(g,j*78,0,1,h,'#13223633')
 })
}

export function partsStore(){
 return tile('transistor',368,708,(g,w,h)=>{
  rect(g,0,0,w,h,grad(g,0,0,w,h,'#ffde41','#ffb80a','#ff9a0d'))
  for(let j=0;j<2;j++)for(let l=0;l<36;l++){
   oval(g,10+j*348,9+l*19.75,6,6,'#c85e17')
   oval(g,10+j*348,8+l*19.75,4,4,'#fff4bb')
  }
  rect(g,22,10,324,61,'#d61919')
  text(g,'秋 葉 原 電 気 街',184,40,284,39,'#fff')
  text(g,'電子部品',184,137,300,105,'#161d62','#fff',6,'italic')
  text(g,'専門店',181,245,293,112,'#ec1e0e','#fff',7,'italic')
  for(let j=0;j<5;j++){
   let y=j*63+308,c=j%2?'#bd1917':'#1b4097'
   rect(g,25,y,317,59,c)
   rect(g,27,y+2,71,55,'#fffcdb')
   text(g,5-j+'F',63,y+29,59,43,c)
   text(g,['オーディオ','無線機・アンテナ','工具・測定器','ＬＥＤ・照明','パーツ・ケーブル'][j],220,y+30,219,33,'#fff')
  }
  text(g,'AKIBA   RADIO   PARTS',184,655,293,29,'#752313')
  rect(g,21,686,326,6,'#b7260b')
  rect(g,0,0,w,h,grad(g,0,0,w,0,'#49210869','#fff0','#5220045e'))
 })
}
