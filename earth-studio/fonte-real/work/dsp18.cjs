const fs=require('fs'),vm=require('vm'),assert=require('assert'),rate=44100,ctx={}
vm.runInNewContext(fs.readFileSync('work/noise18.js','utf8'),ctx)
const eng=fs.readFileSync('outputs/Earthsound/web/engine.mjs','utf8')
vm.runInNewContext(eng.slice(eng.indexOf('function vocalEngine('),eng.indexOf('export {encodeWav')),ctx)
function hz(x,r){let prev=-1,count=0,first=0
for(let i=rate*.25;i<x.length-rate*.25;i++)if(x[i]<0&&x[i+1]>=0){let at=i+x[i]/(x[i]-x[i+1]);if(prev<0)first=at;else count++;prev=at}
return count*r/(prev-first)}
const test=(samples,r=rate)=>ctx.vocalEngine({samples:samples.slice(),rate:r,amount:1,root:-1,dry:true},()=>{})
for(let f of [73,98.9,113,133,175.8,216,226,320,432,449,527]){
 let x=Float32Array.from({length:rate*2},(_,i)=>.24*Math.sin(i*2*Math.PI*f/rate))
 let result=test(x),out=hz(result.main,rate),cents=1200*Math.log2(out/440),error=cents-Math.round(12*Math.log2(f/440))*100
 console.log(f,out.toFixed(2),error.toFixed(2),result.voiced)
}
let seed=123,rand=()=>((seed=(16807*seed)%2147483647)/2147483647-.5)
const noisy=x=>ctx.reduceRoomNoise({samples:x,rate,depth:16},()=>{})
let ref=Float32Array.from({length:rate*5},(_,i)=>i>rate&&i<rate*4?.18*Math.sin(i*2*Math.PI*180/rate)+.05*Math.sin(i*2*Math.PI*360/rate):0)
let x=ref.map((v,i)=>v+.04*rand()+.007*Math.sin(i*2*Math.PI*60/rate)),y=noisy(x).main
function rms(x,start=0,end=x.length){let e=0;start=Math.round(start);end=Math.round(end);for(let i=start;i<end;i++)e+=x[i]**2;return Math.sqrt(e/(end-start))}
for(let [i,j] of [[0,rate*.9],[rate*1.1,rate*3.9]])console.log('noise dB',20*Math.log10(rms(y.map((v,k)=>v-ref[k]),i,j)/rms(x.map((v,k)=>v-ref[k]),i,j)))
const dir='../../EARTH83-Acervo-2026-12-24/Anexos/',buf=fs.readFileSync(dir+fs.readdirSync(dir).find(f=>f.includes('crua')&&f.endsWith('.aifc'))),off=buf.indexOf('SSND')+16
const v=Float32Array.from({length:48000*22},(_,i)=>buf.readIntBE(off+(i+48000*10)*6,3)/8388608)
const cleaned=ctx.reduceRoomNoise({samples:v,rate:48000,depth:16},()=>{}),corrected=test(cleaned.main,48000)
console.log('local',rms(v),rms(cleaned.main),rms(corrected.main),corrected.voiced,corrected.cents,corrected.main.length)
assert(corrected.main.every(Number.isFinite)&&corrected.main.length===v.length)

let wins=[]
for(let i=0;i+4800<v.length;i+=4800)wins.push([rms(v,i,i+4800),rms(cleaned.main,i,i+4800)])
wins.sort((a,b)=>a[0]-b[0])
for(let band of [wins.slice(0,22),wins.slice(-22)])console.log('change dB',20*Math.log10(band.reduce((s,k)=>s+k[1],0)/band.reduce((s,k)=>s+k[0],0)))
