let ctx,master,train,enabled=false,white
export function audio(toggle=false){
 if(!ctx&&window.AudioContext){
  ctx=new AudioContext();master=ctx.createGain();master.gain.value=0;master.connect(ctx.destination)
  white=ctx.createBuffer(1,ctx.sampleRate*3,ctx.sampleRate)
  let data=white.getChannelData(0)
  for(let j=0;j<data.length;j++)data[j]=Math.random()*2-1
  noise(497,.075);train=noise(158,.01)
 }
 if(!ctx)return false
 if(ctx.state==='suspended')ctx.resume()
 if(toggle){enabled=!enabled;master.gain.setTargetAtTime(enabled?.6:0,ctx.currentTime,.072)}
 return enabled
}
function noise(freq,amp,len=0){
 const gain=ctx.createGain(),source=ctx.createBufferSource(),filter=ctx.createBiquadFilter()
 filter.type='lowpass';filter.frequency.value=freq
 gain.gain.value=amp;source.buffer=white;source.loop=!len
 source.connect(filter).connect(gain).connect(master);source.start()
 if(len){gain.gain.exponentialRampToValueAtTime(.0001,ctx.currentTime+len);source.stop(ctx.currentTime+len)}
 return gain
}
export function soundscape(distance,trainX){
 if(train&&enabled)train.gain.setTargetAtTime(.001+.68*Math.max(0,1-trainX/63)*Math.max(.02,1-distance/53),ctx.currentTime,.135)
}
export function chime(){
 if(!enabled)return
 ;[880,1174.66,1318.51].forEach((f,j)=>{
  let a=ctx.createOscillator(),g=ctx.createGain(),t=ctx.currentTime+j*.112
  a.frequency.value=f;g.gain.value=.058;g.gain.exponentialRampToValueAtTime(.0001,t+.44)
  a.connect(g).connect(master);a.start(t);a.stop(t+.46)
 })
}
export function stepSound(v){if(enabled)noise(390+Math.random()*290,.77*v,.182)}
