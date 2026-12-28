import {prepareVoice,encodeWav} from './engine.mjs'
export const rate=44100, buffers=new Map(), blobs=new Map()
const Context=window.AudioContext||window.webkitAudioContext
export const ctx=(()=>{try{return new Context({sampleRate:rate})}catch{return new Context()}})()
export async function decode(blob){
 const {play}=prepareVoice(await blob.arrayBuffer(),blob)
 return ctx.decodeAudioData(await play.arrayBuffer())
}
export function floatWav(b){
 const n=b.numberOfChannels,arr=Array.from({length:n},(_,i)=>b.getChannelData(i)),data=new Float32Array(n*b.length)
 for(let i=0;i<b.length;i++)for(let j=0;j<n;j++)data[i*n+j]=arr[j][i]
 const h=new DataView(new ArrayBuffer(44))
 for(const [off,t] of [[0,'RIFF'],[8,'WAVEfmt '],[36,'data']])for(let i=0;i<t.length;i++)h.setUint8(off+i,t.charCodeAt(i))
 for(const [off,v] of [[4,36+data.byteLength],[16,16],[24,rate],[28,rate*4*n],[40,data.byteLength]])h.setUint32(off,v,true)
 for(const [off,v] of [[20,3],[22,n],[32,n*4],[34,32]])h.setUint16(off,v,true)
 return new Blob([h,data],{type:'audio/wav'})
}
export function wav(b){return encodeWav(Array.from({length:b.numberOfChannels},(_,i)=>b.getChannelData(i)),rate)}
export function make(data){
 const b=ctx.createBuffer(data.length,data[0].length,rate)
 data.forEach((d,i)=>b.copyToChannel(d,i));return b
}
export function slice(c){
 const b=buffers.get(c.id),a=Math.round(c.off*rate),n=Math.round(c.len*c.speed*rate)
 return Array.from({length:Math.min(2,b.numberOfChannels)},(_,i)=>{
 const x=b.getChannelData(i).slice(a,a+n);return c.rev?x.reverse():x})
}
export function section(c,l,r){
 const a=Math.max(l,c.at),z=Math.min(r,c.at+c.len)
 if(z-a<.001)return null
 return {...c,at:a,len:z-a,off:c.off+(c.rev?c.at+c.len-z:a-c.at)*c.speed,fi:Math.max(0,c.fi-(a-c.at)),fo:Math.max(0,c.fo-(c.at+c.len-z))}
}
export const end=p=>Math.max(0,...p.tracks.flatMap(t=>t.clips.map(c=>c.at+c.len)))
export function track(name){return {name,vol:85,pan:0,bass:0,mid:0,treble:0,hp:0,comp:0,echo:0,room:0,auto:[],clips:[]}}
export const clip=(id,name,at)=>({id,name,at,off:0,len:buffers.get(id).duration,speed:1,rev:false,fi:0,fo:0,gain:100})
function gain(ac,v){const g=ac.createGain();g.gain.value=v;return g}
function eq(ac,node,type,f,v){
 const e=ac.createBiquadFilter();e.type=type;e.frequency.value=f;e.gain.value=v;node.connect(e);return e
}
function compressor(ac,node,amount){
 const e=ac.createDynamicsCompressor(); e.threshold.value=-amount;e.ratio.value=4;e.attack.value=.008;e.release.value=.19;node.connect(e);return e
}
function automation(param,points,from,to,now){
 if(!points.length)return
 const value=t=>{
 const b=points.findIndex(p=>p[0]>=t)
 if(b<0)return points.at(-1)[1]
 if(!b)return points[0][1]
 const [x,y]=points[b-1],[u,v]=points[b];return y+(v-y)*(t-x)/(u-x)}
 param.setValueAtTime(value(from)/100,now)
 for(const [t,v] of points)if(t>from&&t<to)param.linearRampToValueAtTime(v/100,now+t-from)
 param.linearRampToValueAtTime(value(to)/100,now+to-from)
}
export function schedule(ac,p,from,to,now,dest,only=-1){
 const master=gain(ac,p.master/100),solo=p.tracks.some(t=>t.solo),nodes=[],stops=[]
 let out=master
 if(p.color)out=eq(ac,out,'highshelf',3600,p.color)
 if(p.compress)out=compressor(ac,out,15)
 out.connect(dest)
 function monitor(vol,pan){
 const tap=ac.createAnalyser();tap.fftSize=512;pan.connect(tap)
 return {vol,pan,tap,data:new Float32Array(512)}
 }
 const buses=only>=0?[]:Array.from({length:4},(_,i)=>{
 const settings=p.groups?.[i]||{vol:100,pan:0}
 const vol=gain(ac,settings.vol/100),pan=ac.createStereoPanner();pan.pan.value=settings.pan/100
 const fx=settings.comp?compressor(ac,vol,settings.comp):vol
 fx.connect(pan).connect(master)
 return monitor(vol,pan)
 })
 p.tracks.forEach((t,i)=>{
 if(only>=0?i!==only:t.mute||solo&&!t.solo)return
 const input=gain(ac,1),vol=gain(ac,t.vol/100),pan=ac.createStereoPanner(),auto=gain(ac,1)
 nodes[i]=monitor(vol,pan);pan.pan.value=t.pan/100
 let fx=input
 if(!t.bypass){
 if(t.hp)fx=eq(ac,fx,'highpass',t.hp,0)
 for(const [k,f,type] of [['bass',150,'lowshelf'],['mid',1200,'peaking'],['treble',5600,'highshelf']])if(t[k])fx=eq(ac,fx,type,f,t[k])
 if(t.comp)fx=compressor(ac,fx,t.comp)
 for(const [delay,v] of [[30/p.bpm,t.echo],[60/p.bpm,t.echo*.5],[.031,t.room],[.047,t.room*.7],[.082,t.room*.5],[.113,t.room*.3]])if(v){
 const d=ac.createDelay(3);d.delayTime.value=delay;fx.connect(d).connect(gain(ac,v/100)).connect(vol)}
 }
 fx.connect(vol).connect(auto).connect(pan).connect(buses[t.group-1]?.vol||master)
 automation(auto.gain,t.auto,from,to,now)
 for(const c of t.clips){
 const s=section(c,from,to);if(!s)continue
 const src=ac.createBufferSource(),g=gain(ac,1),start=now+s.at-from
 src.buffer=s.rev?make(slice(s)):buffers.get(c.id);src.playbackRate.value=c.speed
 const amp=x=>c.gain/100*Math.max(0,Math.min(1,c.fi?x/c.fi:1,c.fo?(c.len-x)/c.fo:1))
 const a=s.at-c.at,b=a+s.len
 g.gain.setValueAtTime(amp(a),start)
 for(const x of [c.fi,c.len-c.fo,c.len*c.fi/(c.fi+c.fo)].sort((x,y)=>x-y))if(x>a&&x<b)g.gain.linearRampToValueAtTime(amp(x),start+x-a)
 g.gain.linearRampToValueAtTime(amp(b),start+s.len)
 src.connect(g).connect(input);src.start(start,s.rev?0:s.off);src.stop(start+s.len);stops.push(src)
 }
 })
 return {nodes,buses,stop(){master.disconnect();for(const s of stops)s.stop()}}
}
export async function render(p,a,b,only,normalize){
 if(!(b>a)||b-a>1800)throw Error('Escolha um intervalo de até 30 minutos.')
 const ac=new OfflineAudioContext(2,Math.ceil(rate*(b-a)),rate)
 schedule(ac,p,a,b,0,ac.destination,only)
 const buf=await ac.startRendering(),channels=[buf.getChannelData(0),buf.getChannelData(1)]
 let peak=0,sum=0
 for(const x of channels)for(let i=0;i<x.length;i++){peak=Math.max(peak,Math.abs(x[i]));sum+=x[i]*x[i]}
 if(!peak)throw Error('Saída silenciosa. Verifique as pistas e o intervalo.')
 const k=normalize?.89125/peak:1
 if(normalize)for(const x of channels)for(let i=0;i<x.length;i++)x[i]*=k
 const db=v=>(20*Math.log10(v)).toFixed(1)
 return {channels,get blob(){return wav(buf)},report:'Pico '+db(peak*k)+' dBFS · RMS '+db(k*Math.sqrt(sum/(2*buf.length)))+' dBFS'+(peak*k>1?' · Há saturação. Reduza o master.':'')}
}
