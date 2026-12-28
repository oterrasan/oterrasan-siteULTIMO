class ImportError extends Error {}
function verifyAudio(ok){
  if(!ok)throw new ImportError('Cabeçalho inválido ou áudio incompleto. Confira se o arquivo foi copiado inteiro.')
}
function tag(v,p){
  return String.fromCharCode(v.getUint8(p),v.getUint8(p+1),v.getUint8(p+2),v.getUint8(p+3))
}
function* chunks(v,start,end,le){
  for(let p=start;p+8<=end;){
    const size=v.getUint32(p+4,le), stop=p+8+size
    verifyAudio(stop<=end)
    yield {id:tag(v,p),data:p+8,end:stop,size}
    p=stop+(size&1)
  }
}
function waveFile(ch,rate,bits,format,bytes){
  verifyAudio(ch>=1&&ch<=32&&rate>=1000&&rate<=768000&&bytes.length>0)
  const stride=ch*bits/8
  verifyAudio(Number.isInteger(stride)&&stride>0&&bytes.length%stride===0)
  const header=new DataView(new ArrayBuffer(44))
  header.setUint32(0,0x52494646)
  header.setUint32(4,36+bytes.length+(bytes.length&1),true)
  header.setUint32(8,0x57415645)
  header.setUint32(12,0x666d7420)
  header.setUint32(16,16,true)
  header.setUint16(20,format,true)
  header.setUint16(22,ch,true)
  header.setUint32(24,rate,true)
  header.setUint32(28,rate*stride,true)
  header.setUint16(32,stride,true)
  header.setUint16(34,bits,true)
  header.setUint32(36,0x64617461)
  header.setUint32(40,bytes.length,true)
  return new Blob([header,bytes,new Uint8Array(bytes.length&1)],{type:'audio/wav'})
}
function expandLaw(byte,alaw){
  const u=byte^(alaw?85:255), exponent=(u>>4)&7, mantissa=u&15
  if(alaw){
    const magnitude=exponent?((mantissa*16+264)<<(exponent-1)):mantissa*16+8
    return u&128?magnitude:-magnitude
  }
  const magnitude=((mantissa*8+132)<<exponent)-132
  return u&128?-magnitude:magnitude
}
function decodeIma4(v,start,length,ch){
  // Apple IMA4 uses one 34-byte packet per channel for each 64-frame group.
  verifyAudio(length>0&&length%(34*ch)===0)
  const steps=[7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767]
  const changes=[-1,-1,-1,-1,2,4,6,8]
  const out=new Uint8Array(length/34*128), pcm=new DataView(out.buffer)
  for(let c=0;c<ch;c++){
    let sample=0,index=-1,frame=0
    for(let p=start+c*34;p<start+length;p+=34*ch){
      const head=v.getInt16(p), predictor=head&~127
      verifyAudio((head&127)<=88)
      if(index!==(head&127)||Math.abs(sample-predictor)>127)sample=predictor
      index=head&127
      for(let j=0;j<64;j++){
        const n=(v.getUint8(p+2+(j>>1))>>((j&1)*4))&15, step=steps[index]
        const delta=(step>>3)+(n&1?step>>2:0)+(n&2?step>>1:0)+(n&4?step:0)
        sample=Math.max(-32768,Math.min(32767,sample+(n&8?-delta:delta)))
        index=Math.min(88,Math.max(0,index+changes[n&7]))
        pcm.setInt16((frame++*ch+c)*2,sample,true)
      }
    }
  }
  return out
}
function readAiff(v,end,kind){
  let common,sound
  for(const part of chunks(v,12,end,false)){
    if(part.id==='COMM')common=part
    if(part.id==='SSND')sound=part
  }
  verifyAudio(common?.size>=(kind==='AIFC'?22:18)&&sound?.size>=8)
  const p=common.data,ch=v.getUint16(p),frames=v.getUint32(p+2),bits=v.getUint16(p+6)
  const rate=Math.round((v.getUint32(p+10)+v.getUint32(p+14)/2**32)*2**(v.getUint16(p+8)-16383-31))
  const start=sound.data+8+v.getUint32(sound.data),length=sound.end-start
  verifyAudio(ch>0&&ch<=32&&rate>=1000&&rate<=768000&&length>0)
  const codec=kind==='AIFC'?tag(v,p+18).toLowerCase():'none'
  if(codec==='ima4')return waveFile(ch,rate,16,1,decodeIma4(v,start,length,ch))
  const law=['ulaw','alaw'].includes(codec),float=['fl32','fl64'].includes(codec)
  if(!law&&!float&&!['none','twos','sowt','in24','in32','raw '].includes(codec))
    throw new ImportError('Compressão '+kind+' não suportada ('+codec+'). Exporte a faixa em WAV PCM.')
  const width=law?1:float?Number(codec.slice(2))/8:Math.ceil(bits/8)
  verifyAudio(width>=1&&width<=(float?8:4))
  const count=frames?frames*ch:Math.floor(length/(width*ch))*ch
  verifyAudio(count>0&&count*width<=length)
  const outWidth=law?2:float?4:width
  const bytes=new Uint8Array(count*outWidth),dst=new DataView(bytes.buffer)
  for(let i=0,pos=start;i<count;i++,pos+=width){
    if(law)dst.setInt16(i*2,expandLaw(v.getUint8(pos),codec==='alaw'),true)
    else if(float)dst.setFloat32(i*4,width===4?v.getFloat32(pos):v.getFloat64(pos),true)
    else if(width===1)bytes[i]=v.getUint8(pos)^(codec==='raw '?0:128)
    else for(let k=0;k<width;k++)bytes[i*width+k]=v.getUint8(pos+(codec==='sowt'?k:width-1-k))
  }
  return waveFile(ch,rate,outWidth*8,float?3:1,bytes)
}
function readAvi(v,end){
  let track=0,stream,fmt,movie
  for(const part of chunks(v,12,end,true)){
    if(part.id!=='LIST'||part.size<4)continue
    const type=tag(v,part.data)
    if(type==='movi')movie=part
    if(type!=='hdrl')continue
    for(const list of chunks(v,part.data+4,part.end,true)){
      if(list.id!=='LIST'||list.size<4||tag(v,list.data)!=='strl')continue
      let isAudio=false,format
      for(const item of chunks(v,list.data+4,list.end,true)){
        if(item.id==='strh'&&item.size>=4)isAudio=tag(v,item.data)==='auds'
        if(item.id==='strf')format=item
      }
      if(isAudio&&!stream){stream=String(track).padStart(2,'0')+'wb';fmt=format}
      track++
    }
  }
  if(!stream)throw new ImportError('Este AVI não contém uma faixa de áudio.')
  verifyAudio(movie&&fmt?.size>=16)
  const p=fmt.data,ch=v.getUint16(p+2,true),rate=v.getUint32(p+4,true),bits=v.getUint16(p+14,true)
  let codec=v.getUint16(p,true)
  if(codec===65534&&fmt.size>=40)codec=v.getUint16(p+24,true)
  function* packets(list,nested){
    for(const item of chunks(v,list.data+4,list.end,true)){
      if(item.id===stream&&item.size)yield item
      if(!nested&&item.id==='LIST'&&item.size>=4&&tag(v,item.data)==='rec ')yield* packets(item,true)
    }
  }
  let length=0
  for(const item of packets(movie,false))length+=item.size
  if(!length)throw new ImportError('A faixa de áudio deste AVI está vazia.')
  const bytes=new Uint8Array(length)
  let offset=0
  for(const item of packets(movie,false)){
    bytes.set(new Uint8Array(v.buffer,item.data,item.size),offset)
    offset+=item.size
  }
  if(codec===85)return new Blob([bytes],{type:'audio/mpeg'})
  if((codec===1&&[8,16,24,32].includes(bits))||(codec===3&&bits===32))return waveFile(ch,rate,bits,codec,bytes)
  throw new ImportError('AVI com áudio não suportado (código '+codec+'). Use uma faixa PCM ou MP3.')
}
export function prepareVoice(buffer,original){
  const v=new DataView(buffer)
  if(v.byteLength<12)throw new ImportError('O arquivo está vazio ou incompleto.')
  const head=tag(v,0),kind=tag(v,8)
  const avi=head==='RIFF'&&kind==='AVI ',aiff=head==='FORM'&&['AIFF','AIFC'].includes(kind)
  if(!aiff&&!avi)return {play:original,kind:head==='RIFF'&&kind==='WAVE'?'WAV':''}
  const end=8+v.getUint32(4,avi)
  verifyAudio(end>=12&&end<=v.byteLength)
  return {play:avi?readAvi(v,end):readAiff(v,end,kind),kind:kind.trim()}
}
function encodeWav(data,rate){
  const bytes=new Uint8Array(data[0].length*data.length*2),view=new DataView(bytes.buffer)
  for(let c=0;c<data.length;c++){
    const x=data[c]
    for(let i=0;i<x.length;i++)view.setInt16(2*(data.length*i+c),Math.max(-32768,Math.min(32767,Math.round(x[i]*32767))),true)
  }
  return waveFile(data.length,rate,16,1,bytes)
}
// Move frases inteiras nas pausas. A posição dos ataques internos permanece a do cantor.
function alignPhrases(data,bpm,rate){
  const hop=Math.round(rate*.01),levels=[]
  let peak=0
  for(let i=0;i<data.length;i+=hop){
    let sum=0
    for(let j=i;j<Math.min(data.length,i+hop);j++)sum+=data[j]**2
    const rms=Math.sqrt(sum/hop)
    levels.push(rms)
    peak=Math.max(peak,rms)
  }
  const threshold=peak*.047,steps=[]
  let last=-1
  for(let i=0;i<levels.length;i++){
    if(levels[i]<=threshold)continue
    if(last<0||i-last>=25)steps.push(i)
    last=i
  }
  const grid=rate*30/bpm
  const changes=steps.map((i,j)=>{
    const pos=i*hop,cut=j===0?0:pos-4*hop
    const shift=Math.round(Math.max(-.065*rate,Math.min(.065*rate,Math.round(pos/grid)*grid-pos)))
    return {cut,shift:Math.max(shift,-pos)}
  })
  if(!changes.length)return 0
  const out=new Float32Array(data.length)
  // Interpolação do deslocamento só nas pausas que delimitam frases.
  let previous=changes[0].shift,start=0
  for(let k=1;k<=changes.length;k++){
    const stop=changes[k]?.cut??data.length
    const target=changes[k]?.shift??previous
    const transition=Math.round(.16*rate)
    for(let i=start;i<stop;i++){
      const alpha=Math.max(0,1-(stop-i)/transition)
      const src=i-previous-(target-previous)*alpha
      const lo=Math.floor(src),frac=src-lo
      out[i]=(data[lo]||0)*(1-frac)+(data[lo+1]||0)*frac
    }
    previous=target
    start=stop
  }
  data.set(out)
  return changes.filter(c=>c.shift!==0).length
}

const enginePath='/assets/earth-engines/'
async function separateEngine({model,left,right,base},progress){
  const ort=await import(base+'ort.mjs')
  ort.env.wasm.numThreads=1
  ort.env.wasm.wasmPaths=base
  const {DemucsProcessor}=await import(base+'demucs/index.js')
  const dsp=new DemucsProcessor({ort,sessionOptions:{executionProviders:['wasm']},onProgress:p=>progress(Math.min(98,Math.round(95*p.currentSegment/Math.ceil(left.length/257985))))})
  await dsp.loadModel(await model.arrayBuffer())
  progress(3)
  const data=await dsp.separate(left,right)
  return ['vocals','drums','bass','other'].map(k=>[data[k].left,data[k].right])
}
let languageModel,taskController
async function inferText(file,task,question,update){
  if(!languageModel){
    const {Wllama}=await import(location.origin+enginePath+'wllama.js')
    const llm=new Wllama({'single-thread/wllama.wasm':location.origin+enginePath+'wllama.wasm'})
    try{
      await llm.loadModel([file],{n_ctx:1536,n_threads:1,n_batch:128})
      languageModel=llm
    }catch(e){await llm.exit().catch(()=>{});throw e}
  }
  const clean=s=>s.replaceAll(/<\|.*?\|>/g,'').slice(-1400)
  const prompt='<|im_start|>system\n'+task+' Responda em português brasileiro.<|im_end|>\n<|im_start|>user\n'+clean(question)+'<|im_end|>\n<|im_start|>assistant\n'
  if(taskController?.signal.aborted)throw Error('Operação cancelada.')
  const reply=await languageModel.createCompletion(prompt,{abortSignal:taskController?.signal,nPredict:200,sampling:{temp:.74,top_k:35,top_p:.91,penalty_repeat:1.12},stopTokens:[151645,151643],onNewToken:(_id,_piece,text)=>update(text)})
  if(taskController?.signal.aborted)throw Error('Operação cancelada.')
  if(!reply.trim())throw Error('Sem resposta do modelo. Tente uma descrição mais curta.')
  return reply.trim()
}
function runEngine(fn,data,notify){
  const code='const run='+fn.toString()+'; self.onmessage=async({data})=>{try{const result=await run(data,progress=>postMessage({progress}));postMessage({result})}catch(e){postMessage({error:e.message})}}'
  const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}))
  const worker=new Worker(url,{type:'module'})
  URL.revokeObjectURL(url)
  return new Promise((resolve,reject)=>{
    const signal=taskController?.signal
    const cancel=()=>finish('Operação cancelada.')
    if(signal?.aborted)return cancel()
    signal?.addEventListener('abort',cancel,{once:true})
    function finish(error,result){
      signal?.removeEventListener('abort',cancel)
      worker.terminate()
      if(error)reject(new Error(error))
      else resolve(result)
    }
    worker.onmessage=({data})=>{
      if(data.progress!==undefined)notify(data.progress)
      else finish(data.error,data.result)
    }
    worker.onerror=e=>finish(e.message||'O navegador interrompeu o processamento.')
    worker.postMessage(data)
  })
}
// Análise por diferença normalizada (YIN) em sinal reduzido, síntese no sinal original.
function vocalEngine({samples:x,rate,amount,third,root,minor,clean,space,analysisOnly,plan,dry},progress){
  const n=x.length,hop=Math.round(rate*.01),frames=Math.ceil(n/hop)
  const step=Math.max(1,Math.floor(rate/9000)),fs=rate/step,min=Math.floor(fs/650),max=Math.ceil(fs/55)
  const reduced=new Float32Array(Math.ceil(n/step)+max*2+4)
  const periods=new Float32Array(frames),diff=new Float64Array(max+2)
  const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v))
  const midi=f=>69+12*Math.log2(f/440)
  const scale=minor?[0,2,3,5,7,8,10]:[0,2,4,5,7,9,11]
  function closest(note,interval){
    if(root<0)return Math.round(note)+interval
    let best=Infinity,deg=0
    for(let k=-1;k<=1;k++)for(let j=0;j<7;j++){
      const v=root+12*(Math.floor((note-root)/12)+k)+scale[j]
      if(Math.abs(note-v)<Math.abs(note-best)){best=v;deg=j}
    }
    return interval?best+scale[(deg+2)%7]+(deg>4?12:0)-scale[deg]:best
  }
  let dc=0,energy=0
  const highpass=1-Math.exp(-2*Math.PI*64/rate)
  for(let i=0;i<n;i++){
    dc+=highpass*(x[i]-dc)
    x[i]-=dc
    reduced[Math.floor(i/step)]+=x[i]/step
    energy+=x[i]*x[i]
  }
  if(energy/n<1e-10)throw Error('Não detectei som. Verifique o volume da gravação.')
  for(let f=0;f<frames;f++){
    if(f%150===0)progress(Math.floor(f/frames*55))
    const start=Math.max(0,Math.floor(f*hop/step)-max)
    let total=0
    for(let lag=1;lag<=max+1;lag++){
      let sum=0
      for(let j=start;j<start+max;j++){
        const d=reduced[j]-reduced[j+lag]
        sum+=d*d
      }
      total+=sum
      diff[lag]=total>1e-6?sum*lag/total:1
      const t=lag-1
      if(t>=min&&diff[t]<.16&&diff[t]<=diff[t+1]&&diff[t]<diff[t-1]){
        const a=diff[t-1]/(t-1),b=diff[t]/t,c=diff[t+1]/(t+1)
        const offset=.5*(a-c)/(a+c-2*b||1)
        periods[f]=(t+offset)*step
        break
      }
    }
  }
  // Corrige falhas breves de rastreamento apenas entre períodos compatíveis.
  // Não inventa um tom para uma pausa longa nem para uma mudança de registro.
  let previous=-1
  for(let f=0;f<frames;f++){
    if(!periods[f])continue
    const gap=f-previous
    if(previous>=0&&gap>1&&gap<=4&&Math.abs(12*Math.log2(periods[f]/periods[previous]))<1.2){
      for(let j=1;j<gap;j++)periods[previous+j]=periods[previous]+(periods[f]-periods[previous])*j/gap
    }
    previous=f
  }
  if(analysisOnly)return {periods}
  const pitches=[],tune=new Float32Array(frames),harmony=new Float32Array(frames)
  const valid=periods.slice()
  let voiced=0,shift=0,target=null
  for(let f=0;f<frames;f++){
    if(!valid[f]){target=null;continue}
    const window=[]
    for(let j=Math.max(0,f-4);j<=Math.min(f+4,frames-1);j++)if(valid[j])window.push(midi(rate/valid[j]))
    window.sort((a,b)=>a-b)
    const center=window[window.length>>1],note=midi(rate/valid[f])
    if(Math.abs(center-note)>2||window.length<3){periods[f]=0;target=null;continue}
    // Histerese nas fronteiras das notas para não alternar o alvo a cada vibrato.
    const nearest=closest(center,0)
    if(target===null||Math.abs(center-nearest)+.24<Math.abs(center-target))target=nearest
    const delta=plan?(plan[f]<0?0:clamp(plan[f]-center,-3,3)):clamp(target-center,-1.05,1.05)*amount
    tune[f]=delta
    // A terça acompanha a mesma correção da voz principal, inclusive em 0%.
    harmony[f]=closest(target,4)-target+delta
    pitches.push(center)
    voiced++
    shift+=Math.abs(delta)
  }
  progress(56)
  function psola(changes,isHarmony){
    const y=new Float32Array(n),weight=new Float32Array(n)
    function at(values,pos){
      const frame=pos/hop,i=Math.floor(frame),a=values[i],b=values[i+1]
      if(!periods[i]||!periods[i+1])return values[Math.min(frames-1,Math.round(frame))]
      return a+(b-a)*(frame-i)
    }
    // Centros de leitura e escrita separados. Marcas de leitura em ciclos
    // completos da fonte, mesmo quando a nota de saída está subindo.
    let source=0,dest=0,smoothed=0,tracking=false
    while(dest<n){
      const period=at(periods,dest)
      if(!period){dest+=hop/4;tracking=false;continue}
      const change=at(changes,dest)
      if(!tracking){
        source=dest
        smoothed=change
        tracking=true
      }
      let stride=at(periods,source)||period
      while(source+stride*.5<dest){
        source+=stride
        stride=at(periods,source)||period
      }
      const b=Math.round(dest),radius=Math.ceil(period*1.18)
      const read=source+b-dest,a=Math.floor(read),fraction=read-a
      for(let j=Math.max(-radius,-a,-b);j<Math.min(radius,n-a-1,n-b);j++){
        const w=.5+.5*Math.cos(Math.PI*j/radius)
        y[b+j]+=(x[a+j]+fraction*(x[a+j+1]-x[a+j]))*w
        weight[b+j]+=w
      }
      smoothed+=(1-Math.exp(-period/(rate*.022)))*(change-smoothed)
      dest+=period*2**(-smoothed/12)
    }
    // Transição bilateral nas bordas de regiões periódicas, sem apagar
    // respirações e consoantes nem amplificar grãos de peso quase nulo.
    const fade=Math.round(rate*.012)
    let distance=0
    for(let i=0;i<n;i++){
      const w=weight[i]
      if(w<=.08){distance=0;weight[i]=0;continue}
      y[i]/=w
      weight[i]=Math.min(1,++distance/fade)
    }
    distance=0
    for(let i=n-1;i>=0;i--){
      distance=weight[i]?distance+1:0
      const t=Math.min(weight[i],distance/fade),blend=t*t*(3-2*t)
      const dry=isHarmony?.76*x[i]:x[i]
      y[i]=dry+(y[i]-dry)*blend
    }
    return y
  }
  const main=amount?psola(tune,false):x
  progress(72)
  const backing=third&&voiced?psola(harmony,true):null
  function polish(y){
    const trim=clamp(.12/Math.sqrt(energy/n),.15,10)
    let env=0,low=0,bright=0,gain=1,peak=0
    const delay=Math.round(rate*.079),echo=Math.round(rate*.113)
    for(let i=0;i<n;i++){
      let v=y[i]*trim
      low+=.04*(v-low)
      bright+=.52*(v-bright)
      v+=.17*(bright-low)
      env+=(Math.abs(v)>env?.008:.00035)*(Math.abs(v)-env)
      const gate=clean?clamp(env/.012,.15,1):1
      const target=gate*Math.pow(.21/Math.max(.21,env),.66)
      gain+=(target<gain?.005:.00045)*(target-gain)
      v=v*gain+space*((y[i-delay]||0)*.13+(y[i-echo]||0)*.09)
      y[i]=Math.tanh(v*1.25)
      peak=Math.max(peak,Math.abs(y[i]))
    }
    const level=Math.min(2,.89/(peak||1))
    for(let i=0;i<n;i++)y[i]*=level
  }
  if(!dry)polish(main)
  else {
    let peak=0
    for(let i=0;i<n;i++)peak=Math.max(peak,Math.abs(main[i]))
    if(peak>.995)for(let i=0;i<n;i++)main[i]*=.995/peak
  }
  if(backing)polish(backing)
  pitches.sort((a,b)=>a-b)
  return {main,backing,voiced:Math.round(voiced/frames*100),cents:Math.round(100*shift/(voiced||1)),median:pitches[pitches.length>>1]||0}
}
export {encodeWav, alignPhrases, runEngine, vocalEngine, separateEngine, inferText, enginePath};
export function signal(){return taskController?.signal}
export function begin(){taskController=new AbortController()}
export function cancel(){taskController?.abort()}

