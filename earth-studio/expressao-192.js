// Upgrade only the two known voice functions inside the authenticated studio.
const engine=function vocalEngine({samples:x,rate,amount,third,root,minor,clean,space,analysisOnly,plan,dry,response,flex=0,edits=[]},progress){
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
    let delta=plan?(plan[f]<0?0:clamp(plan[f]-center,-3,3)):clamp(target-center,-1.05,1.05)*amount
    if(response && !plan){
      const edit=edits.find(e=>f/100>=e.start&&f/100<e.end)
      const fixed=edit&&edit.note>=0
      const diff=(fixed?edit.note:target)-center
      const free=flex*.005
      const step=Math.sign(diff)*Math.max(0,Math.abs(diff)-free)
      delta=clamp(step,fixed?-5:-1.05,fixed?5:1.05)*amount
      if(fixed)delta*=Math.min(1,(f/100-edit.start)/.035,(edit.end-f/100)/.035)
      if(f&&periods[f-1])delta=tune[f-1]+(delta-tune[f-1])*(1-Math.exp(-.01/(response*.001)))
    }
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
      smoothed+=(1-Math.exp(-period/(rate*(response?.005:.022))))*(change-smoothed)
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
// Process only the selected vowel or phrase. Source timeline stays intact outside edits.
function shapeVoice(y,edits){
 const parts=[]
 let cursor=0,total=n
 for(const e of edits){
  const a=Math.round(e.start*rate),b=Math.min(n,Math.round(e.end*rate))
  if(a<cursor||b-a<rate*.06||!Number.isFinite(a+b+e.db+e.form+e.hold))throw Error('Confira os intervalos de edição.')
  const v=y.slice(a,b),length=v.length
  if(e.form)shiftEnvelope(v,e.form)
  // Repeat whole periods with a phase-matched overlap inside the most periodic region.
  if(e.hold){
   let best=null
   for(let f=Math.ceil((a+.04*rate)/hop);f<Math.floor((b-.04*rate)/hop);f++){
    let period=periods[f]
    if(!period||!periods[f-2]||!periods[f+2]||Math.abs(periods[f+2]-periods[f-2])>.08*period)continue
    const mid=f*hop-a,span=Math.round(period*Math.max(2,Math.round(.06*rate/period))),over=Math.round(.018*rate)
    if(mid-span/2-over<0||mid+span/2+over>=length)continue
    let l=Math.floor(mid-span/2)
    for(let d=span-Math.round(period*.5);d<=span+period*.5;d+=2){
     let energy=0,err=0
     if(l+d+over>=length)break
     for(let j=0;j<over;j+=5){const u=v[l+j],w=v[l+d+j];energy+=u*u+w*w;err+=(u-w)**2}
     if(energy<over*.00002)continue
     const score=err/energy+.06*Math.abs(mid/length-.6)
     if(!best||score<best.score)best={l,d,over,score}
    }
   }
   if(!best||best.score>.32)throw Error('Selecione pelo menos 0,2 s de uma vogal firme para sustentar.')
   const {l,d,over}=best
   const extra=d*Math.max(1,Math.round(e.hold*rate/1000/d))
   const out=new Float32Array(length+extra)
   out.set(v.subarray(0,l))
   for(let j=0;j<extra+over;j++){
    const k=j%d,t=Math.min(1,k/over)
    out[l+j]=j<over?v[l+j]:k>=over?v[l+k]:v[l+k]*t+v[l+d+k]*(1-t)
   }
   out.set(v.subarray(l+over),l+extra+over)
   e.add=extra/rate
   total+=extra
   parts.push([a,b,out,e])
  }else parts.push([a,b,v,e])
  cursor=b
 }
 let offset=0
 const out=new Float32Array(total)
 cursor=0
 for(const [a,b,v,e] of parts){
  out.set(y.subarray(cursor,a),offset);offset+=a-cursor
  for(let i=0;i<v.length;i++){
   const edge=Math.min(1,i/(rate*.028),(v.length-1-i)/(rate*.028))
   const gain=10**(e.db*edge*(e.rise?i/(v.length-1):1)/20)
   out[offset++]=v[i]*gain
  }
  cursor=b
 }
 out.set(y.subarray(cursor),offset)
 return out
}
// Move the smoothed spectral envelope without moving the harmonics.
function shiftEnvelope(samples,semitones){

 const n=samples.length,N=2048,H=N/4,K=N/2+1,frames=Math.ceil(n/H)+3
 const win=new Float64Array(N),re=win.slice(),im=win.slice(),cos=win.slice(),sin=win.slice(),rev=new Uint16Array(N)
 for(let i=0;i<N;i++){
  win[i]=.5-.5*Math.cos(2*Math.PI*i/N)
  cos[i]=Math.cos(2*Math.PI*i/N);sin[i]=Math.sin(2*Math.PI*i/N)
  rev[i]=(rev[i>>1]>>1)|((i&1)*(N>>1))
 }
 function fft(direction){
  for(let i=0;i<N;i++){let j=rev[i];if(j>i){let a=re[i],b=im[i];re[i]=re[j];im[i]=im[j];re[j]=a;im[j]=b}}
  for(let half=1;half<N;half*=2)for(let p=0;p<N;p+=2*half){
   for(let j=p,w=0;j<p+half;j++,w+=N/(half*2)){
    const k=j+half,c=cos[w],s=direction*sin[w],a=c*re[k]-s*im[k],b=c*im[k]+s*re[k]
    re[k]=re[j]-a;im[k]=im[j]-b;re[j]+=a;im[j]+=b
   }
  }
 }
 const out=new Float32Array(n)
 const ratio=2**(semitones/12),env=new Float64Array(K),sum=new Float64Array(K+1)
 const radius=Math.max(3,Math.round(225*N/rate))
 for(let i=-N+H;i<n;i+=H){
  im.fill(0)
  for(let k=0;k<N;k++)re[k]=(samples[i+k]||0)*win[k]
  fft(-1)
  for(let k=0;k<K;k++)sum[k+1]=sum[k]+Math.hypot(re[k],im[k])
  for(let k=0;k<K;k++){
   const a=Math.max(0,k-radius),b=Math.min(K,k+radius+1)
   env[k]=(sum[b]-sum[a])/(b-a)+.00001
  }
  for(let k=1;k<K-1;k++){
   const hz=k*rate/N
   if(hz>8500)break
   const z=Math.min(K-2,k/ratio),q=Math.floor(z)
   const target=env[q]+(env[q+1]-env[q])*(z-q)
   const gain=clamp(target/env[k],.5,2)**Math.min(1,hz/450,(8500-hz)/1400)
   for(const j of [k,N-k]){re[j]*=gain;im[j]*=gain}
  }
  fft(1)
  for(let k=Math.max(0,-i);k<Math.min(N,n-i);k++)out[i+k]+=re[k]*win[k]/(1.5*N)
 }
 for(let i=0;i<n;i++)samples[i]+=(out[i]-samples[i])*Math.min(1,i/(rate*.02),(n-1-i)/(rate*.02))
}

  let main=amount?psola(tune,false):x
  if(edits.length)main=shapeVoice(main,edits)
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
    for(let i=0;i<main.length;i++)peak=Math.max(peak,Math.abs(main[i]))
    if(peak>.995)for(let i=0;i<main.length;i++)main[i]*=.995/peak
  }
  if(backing)polish(backing)
  pitches.sort((a,b)=>a-b)
  return {main,backing,edits,voiced:Math.round(voiced/frames*100),cents:Math.round(100*shift/(voiced||1)),median:pitches[pitches.length>>1]||0}
}
const lab=function openVoiceLab(type){
 if(locked||recording||preparing){msg('Encerre a operação atual antes de tratar a gravação.');return}
 stop()
 const c=C(),source=T(),isTune=type==='pitch',title=isTune?'Afinador de voz':'Limpar ruído'
 if(!c){
  modal(title,'<p>Escolha uma pista de voz ou traga uma gravação para começar.</p><button id="getVocal">Importar voz</button>')
  on('getVocal',()=>{$('modal').close();$('import').click()});return
 }
 if(c.speed!==1||c.len>600||c.len<.1){modal(title,'<p>Escolha um clipe entre 0,1 segundo e 10 minutos na velocidade original.</p>');return}
 const input=A.slice(c)
 let signal=input[0]
 if(input.length===2){
  let ll=0,rr=0,lr=0
  for(let i=0;i<signal.length;i+=4){ll+=input[0][i]**2;rr+=input[1][i]**2;lr+=input[0][i]*input[1][i]}
  signal=lr<-.5*Math.sqrt(ll*rr)||Math.min(ll,rr)<.01*Math.max(ll,rr)?input[+(rr>ll)]:input[0].map((v,i)=>(v+input[1][i])/2)
 }
 let result=null,playerNode=null,raw=null,processing=false,disposed=false
 const dlg=$('modal')
 const keys=['Cromático','Dó','Dó ♯','Ré','Ré ♯','Mi','Fá','Fá ♯','Sol','Sol ♯','Lá','Lá ♯','Si']
 modal(title,'<div id="voiceLab"><p><b>'+esc(source.name)+'</b> · '+clock(c.len)+' · Voz isolada em mono</p>'+
 (isTune?'<p>Ajuste o centro das notas cantadas. Use o modo cromático quando não souber o tom da música.</p><div class="row"><label>Tom <select id="labKey">'+keys.map((k,i)=>'<option value="'+(i-1)+'">'+k+'</option>').join('')+'</select></label><label>Escala <select id="labScale" disabled><option>Maior</option><option>Menor</option></select></label></div>':
 '<p>Reduz chiado e ruído de fundo contínuo, inclusive entre as palavras. Inclua um instante de som ambiente na tomada. Se a voz perder brilho, reduza a intensidade.</p>')+
 '<label class="labDepth">Intensidade <input type="range" id="labDepth" min="'+(isTune?0:4)+'" max="'+(isTune?100:30)+'" value="'+(isTune?85:16)+'"><output id="labAmount"></output></label>'+
 '<button class="hot" id="labRun">'+(isTune?'Afinar gravação':'Limpar ruído')+'</button><p role="status" id="labMessage">O áudio é processado neste dispositivo.</p>'+
 '<label>Ouvir a partir de <output id="labTime">00:00</output><input id="labSeek" type="range" min="0" step=".05" value="0" max="'+Math.max(0,c.len-.1)+'"></label>'+
 '<div class="row"><button id="labBefore">Ouvir original</button><button id="labAfter" disabled>Ouvir resultado</button><button id="labStop">Parar</button></div>'+
 '<p>Ao aplicar, a pista original fica silenciada e disponível no projeto. A edição pode ser desfeita.</p><button class="hot" id="labApply" disabled>Aplicar em nova pista</button></div>')
function expressionLab(){
 const edits=[]
 const root=document.createElement('div')
 root.id='expression'
 const field=(id,title,min,max,v,step=1)=>'<label style="display:grid;gap:4px">'+title+'<input style="min-width:0;width:100%;box-sizing:border-box" type="number" id="ex'+id+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+v+'"></label>'
 const grid='<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(122px,1fr));gap:10px;margin:10px 0">'
 root.innerHTML='<h3>Expressão vocal</h3>'+grid+field('Time','Resposta (ms)',5,300,85)+field('Flex','Vibrato livre (%)',0,100,24)+'</div>'+
 '<p>Para ajustar uma frase, marque os segundos no áudio original. Para alongar, escolha o centro da vogal.</p>'+
 grid+field('Start','Início (s)',0,c.len,0,.01)+field('End','Fim (s)',0,c.len,Math.min(c.len,1),.01)+
 '<label>Nota alvo<select id="exNote" style="display:block;width:100%"><option value="-1">Automática</option>'+
 Array.from({length:49},(_,j)=>'<option value="'+(36+j)+'">'+keys[1+j%12]+(2+Math.floor(j/12))+'</option>').join('')+'</select></label>'+
 field('Hold','Sustentar (ms)',0,1500,0)+field('Db','Ganho (dB)',-12,9,0,.5)+field('Form','Formantes (st)',-4,4,0,.1)+'</div>'+
 '<label><input type="checkbox" id="exRise"> Aumentar ou reduzir o ganho gradualmente</label>'+
 '<div class="row"><button id="exMark">Início no cursor</button><button id="exFinish">Fim no cursor</button><button id="exAdd">Adicionar trecho</button></div><p id="exNotice" role="status"></p><div id="exList"></div>'
 $('labRun').before(root)
 const seek=s=>{$('labSeek').value=s;$('labSeek').oninput()}
 const notice=s=>$('exNotice').textContent=s
 const read=id=>{
  const input=$('ex'+id)
  if(input.value===''||!Number.isFinite(+input.value)||+input.value<+input.min||+input.value>+input.max)throw Error('Confira o campo '+input.parentNode.textContent.trim()+'.')
  return +input.value
 }
 $('exMark').onclick=()=>$('exStart').value=val('labSeek')
 $('exFinish').onclick=()=>$('exEnd').value=val('labSeek')
 function render(){
  const list=$('exList');list.replaceChildren()
  edits.forEach((e,i)=>{
   const row=document.createElement('div');row.className='row'
   const go=document.createElement('button'),remove=document.createElement('button')
   go.textContent=e.start+'–'+e.end+' s · '+e.label+' · +'+e.hold+' ms · '+e.db+' dB'+(e.rise?' ↗':'')+' · '+e.form+' st'
   go.onclick=()=>seek(Math.max(0,e.start-.35))
   remove.textContent='Remover';remove.onclick=()=>{edits.splice(i,1);invalidate();render()}
   row.append(go,remove);list.append(row)
  })
  notice(edits.length?'Trechos marcados — '+edits.length+'. A sustentação desloca o áudio seguinte nesta pista.':'Sem marcações. A afinação automática vale para o clipe inteiro.')
 }
 $('exAdd').onclick=()=>{
  try{
   const start=read('Start'),end=read('End'),note=num('exNote'),hold=read('Hold')
   if(end-start<.08||hold&&end-start<.2)throw Error('Escolha ao menos '+(hold?'0,2':'0,08')+' s.')
   if(edits.some(e=>e.start<end&&start<e.end))throw Error('Os trechos não podem se sobrepor.')
   if(hold&&end-start>10)throw Error('Marque só a vogal a sustentar, até 10 segundos.')
   if(edits.length>=100)throw Error('Até 100 marcações por edição.')
   edits.push({start,end,note,hold,form:read('Form'),db:read('Db'),rise:$('exRise').checked,label:$('exNote').selectedOptions[0].textContent})
   edits.sort((a,b)=>a.start-b.start);invalidate();render();seek(Math.max(0,start-.35))
  }catch(err){notice(err.message)}
 }
 $('exTime').oninput=$('exFlex').oninput=invalidate
 render()
 return ()=>({response:read('Time'),flex:read('Flex'),edits:edits.map(e=>({...e}))})
}

 const expression=isTune?expressionLab():null;let marks=[]
 function end(){if(playerNode){playerNode.stop();playerNode.disconnect();playerNode=null}}
 const leave=()=>{disposed=true;end();if(processing)E.cancel();if(!dlg.open)$('body').replaceChildren()}
 dlg.addEventListener('close',leave,{once:true})
 const status=$('labMessage'),strength=$('labDepth'),unit=isTune?'%':' dB'
 function invalidate(){
  end();result=null;$('labAfter').disabled=$('labApply').disabled=true
  $('labAmount').textContent=strength.value+unit
  if(isTune)$('labScale').disabled=num('labKey')<0
 }
 invalidate()
 strength.oninput=invalidate
 if(isTune)$('labKey').onchange=$('labScale').onchange=invalidate
 $('labSeek').oninput=()=>{end();$('labTime').textContent=clock(num('labSeek'))}
 async function listenTo(buf){
  await A.ctx.resume();if(disposed)return;end()
  const node=playerNode=A.ctx.createBufferSource()
  node.buffer=buf;node.connect(A.ctx.destination);const from=num('labSeek')
  node.start(0,from+(buf===result?marks.reduce((s,e)=>s+(from>=e.end?e.add||0:0),0):0))
  node.onended=()=>{node.disconnect();if(playerNode===node)playerNode=null}
 }
 on('labBefore',()=>listenTo(raw??=A.make([signal])))
 on('labAfter',()=>listenTo(result));on('labStop',end)
 on('labRun',async()=>{
  if(processing)return
  end();invalidate();E.begin();locked=processing=true
  const controls=[...$('voiceLab').querySelectorAll('button,input,select')].filter(e=>!e.disabled)
  controls.forEach(e=>e.disabled=true)
  try{
   const data={samples:signal,rate:A.rate,depth:+strength.value}
   if(isTune)Object.assign(data,expression(),{amount:data.depth/100,root:num('labKey'),minor:$('labScale').selectedIndex===1,dry:true,third:false})
   status.textContent='Analisando a voz…'
   const r=await E.runEngine(isTune?E.vocalEngine:reduceRoomNoise,data,v=>status.textContent='Processando · '+v+'%')
   if(disposed)return
   if(isTune&&!r.voiced)throw Error('Nenhuma nota estável encontrada. Selecione uma gravação de voz isolada.')
   result=A.make([r.main]);marks=r.edits||[]
   status.textContent=isTune?'Duração '+result.duration.toFixed(2)+' s · Trechos afináveis: '+r.voiced+'% · Ajuste médio: '+r.cents+' cents. Compare o resultado.':(r.noPause?'Poucas pausas detectadas. Confira se o timbre ficou natural.':'Limpeza concluída. Compare os dois áudios.')
   $('labAfter').disabled=$('labApply').disabled=false
  }catch(e){status.textContent=e.message}finally{locked=processing=false;controls.forEach(e=>e.disabled=false)}
 })
 on('labApply',()=>{
  if(!result||c!==C()||source!==T())return
  end()
  const id=uid(),label=isTune?'Voz afinada':'Voz limpa',copy=structuredClone(source)
  A.buffers.set(id,result);A.blobs.set(id,A.wav(result))
  copy.name=label;copy.mute=false
  const extra=result.duration-c.len
  if(extra>.0001)for(const other of copy.clips)if(other!==copy.clips[ci]&&other.at>=c.at+c.len-.00001)other.at+=extra
  copy.clips[ci].len=result.duration
  Object.assign(copy.clips[ci],{id,name:label,off:0,rev:false})
  edit(()=>{source.solo=false;source.mute=true;ti=p.tracks.push(copy)-1})
  dlg.close();msg(label+' · Original preservado.')
  if($('feedback'))$('feedback').textContent=label+' · Original preservado. Use Desfazer para voltar.'
 })
}
async function fingerprint(s){
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),x=>x.toString(16).padStart(2,'0')).join('')
}
export async function upgrade(source){
 let src=source.replaceAll('\r','')
  const engineAt=src.indexOf("function vocalEngine(")
  if(engineAt<0||src.indexOf("function vocalEngine(",engineAt+1)!==-1||await fingerprint(src.slice(engineAt,engineAt+6592))!=="0bc36ff739363ebdf787a5fa38193dd3446dea702b00e5b161b43cd2084b8c7e")throw Error("Base incompatível")
  src=src.slice(0,engineAt)+engine.toString()+src.slice(engineAt+6592)
  const labAt=src.indexOf("function openVoiceLab(")
  if(labAt<0||src.indexOf("function openVoiceLab(",labAt+1)!==-1||await fingerprint(src.slice(labAt,labAt+5441))!=="f43e34377d395c23c2ef5afa2c39bce8719b64b20dd3692913c82c85ccf1c159")throw Error("Base incompatível")
  src=src.slice(0,labAt)+lab.toString()+src.slice(labAt+5441)
 return src
}
export function label(){
 const k=document.querySelector('#lobby .kicker')
 if(k)k.textContent='EARTH 83  /  ESTÚDIO 1.9.2'
 const button=document.querySelector('#garden .voiceShortcuts [data-do="tune"]')
 if(button)button.textContent='Afinador · Expressão vocal'
}