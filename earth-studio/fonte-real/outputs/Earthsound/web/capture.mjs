// Captação PCM no relógio do dispositivo de áudio.
const source=`class Recorder extends AudioWorkletProcessor {
 constructor(){
 super();this.active=false;this.port.onmessage=e=>{
 if(e.data==='start')this.active=true
 if(e.data==='stop'){this.active=false;this.flush();this.port.postMessage(null)}
 }
 this.left=new Float32Array(4096);this.right=new Float32Array(4096);this.n=0
 }
 flush(){
 if(!this.n)return
 const x=this.left.slice(0,this.n),y=this.right.slice(0,this.n)
 this.port.postMessage([x,y],[x.buffer,y.buffer]);this.n=0
 }
 process(inputs){
 if(!this.active||!inputs[0][0])return true
 const [a,b=a]=inputs[0]
 for(let j=0;j<a.length;j++){
 this.left[this.n]=a[j];this.right[this.n++]=b[j]
 if(this.n===this.left.length)this.flush()
 }
 return true
 }
}
registerProcessor('earth-capture',Recorder)`
let init
export async function pcm(ctx,src){
 if(!init){
 const url=URL.createObjectURL(new Blob([source],{type:'text/javascript'}))
 init=ctx.audioWorklet.addModule(url).finally(()=>URL.revokeObjectURL(url))}
 await init
 const node=new AudioWorkletNode(ctx,'earth-capture')
 const silent=ctx.createGain();silent.gain.value=0
 const blocks=[]
 src.connect(node).connect(silent).connect(ctx.destination)
 let frames=0
 const api={state:'inactive',start(){api.state='recording';node.port.postMessage('start')},stop(){api.state='inactive';node.port.postMessage('stop')}}
 node.port.onmessage=e=>{
 if(e.data){
 blocks.push(e.data);frames+=e.data[0].length
 if(frames>=ctx.sampleRate*600&&api.state==='recording')api.stop()
 return
 }
 node.disconnect();silent.disconnect();node.port.close()
 api.audio=[new Float32Array(frames),new Float32Array(frames)]
 let pos=0
 for(const [a,b] of blocks){api.audio[0].set(a,pos);api.audio[1].set(b,pos);pos+=a.length}
 blocks.length=0;api.onstop()
 }
 return api
}
export function tuner(ctx,src,display){
 const tap=ctx.createAnalyser();tap.fftSize=ctx.sampleRate>58000?8192:4096;src.connect(tap)
 const wave=new Float32Array(tap.fftSize),stride=Math.max(1,Math.round(ctx.sampleRate/12000)),rate=ctx.sampleRate/stride
 const hi=Math.ceil(rate/52),lo=Math.floor(rate/1050),diff=new Float64Array(hi+2),win=Math.ceil(rate*.042)
 const x=new Float32Array(win+hi+2),recent=[]
 let begin=ctx.currentTime
 const timer=setInterval(()=>{
  tap.getFloatTimeDomainData(wave)
  let peak=0,dc=0
  for(let i=0;i<x.length;i++){
   let sum=0
   for(let j=0;j<stride;j++)sum+=wave[wave.length-(x.length-i)*stride+j]
   x[i]=sum/stride;dc+=x[i]
  }
  dc/=x.length
  for(let i=0;i<x.length;i++){x[i]-=dc;peak=Math.max(peak,Math.abs(x[i]))}
  let hz=0,sum=0,best=0
  if(peak>.0025)for(let lag=1;lag<=hi+1;lag++){
   let d=0
   for(let j=0;j<win;j++)d+=(x[j]-x[j+lag])**2
   sum+=d;diff[lag]=sum?lag*d/sum:1
   const k=lag-1
   if(k<lo||diff[k]>.24||diff[k]>diff[k+1]||diff[k]>=diff[k-1])continue
   if(!best||diff[k]<diff[best]*.38)best=k
   if(diff[best]<.055)break
  }
  if(best){
   const k=best,a=diff[k-1]/(k-1),b=diff[k]/k,d=diff[k+1]/(k+1)
   hz=rate/(k+.5*(a-d)/(a+d-2*b||1))
   if(recent.length&&Math.abs(Math.log2(hz/recent[recent.length-1]))>.07)recent.length=0
   recent.push(hz);if(recent.length>3)recent.shift()
   if(recent.length===3)hz=recent.slice().sort((a,b)=>a-b)[1]
  }else recent.length=0
  const m=hz?69+12*Math.log2(hz/440):0,n=Math.round(m),c=Math.round(100*(m-n))
  const name=hz?['Dó','Dó♯','Ré','Ré♯','Mi','Fá','Fá♯','Sol','Sol♯','Lá','Lá♯','Si'][n%12]+(Math.floor(n/12)-1)+' · '+hz.toFixed(1)+' Hz · '+(c>0?'+':'')+c+' cents':'Aguardando nota estável'
  display(ctx.currentTime-begin,name,peak,hz,c,n)
 },60)
 return ()=>{clearInterval(timer);src.disconnect(tap)}
}

export function legacyPCM(ctx,src){
 const proc=ctx.createScriptProcessor(2048,1,1),chunks=[]
 let frames=0
 const rec={state:'inactive',start(){rec.state='recording';src.connect(proc);proc.connect(ctx.destination)},stop(){
 if(rec.state!=='recording')return
 rec.state='inactive';src.disconnect(proc);proc.disconnect();proc.onaudioprocess=null
 const x=new Float32Array(frames);let off=0
 for(const data of chunks){x.set(data,off);off+=data.length}
 rec.audio=[x];rec.onstop()
 }}
 proc.onaudioprocess=e=>{if(rec.state!=='recording')return;const block=e.inputBuffer.getChannelData(0).slice();frames+=block.length;chunks.push(block)}
 return rec
}
