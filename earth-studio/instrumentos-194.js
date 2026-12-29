const bank={"0":"Piano de cauda","16":"Órgão • registros","18":"Órgão • rock","21":"Acordeão","24":"Violão • nylon","25":"Violão • aço","27":"Guitarra • limpa","28":"Guitarra • abafada","29":"Guitarra • drive","30":"Guitarra • distorção","31":"Guitarra • harmônicos","32":"Baixo acústico","33":"Baixo • dedos","34":"Baixo • palheta","36":"Baixo • slap","40":"Violino","41":"Viola","42":"Violoncelo","43":"Contrabaixo","45":"Pizzicato","47":"Tímpanos","48":"Cordas","65":"Sax alto","66":"Sax tenor","73":"Flauta","80":"Sintetizador • solo","89":"Sintetizador • atmosfera","108":"Kalimba","128":"Bateria acústica","129":"Percussão"}
const drums={36:"Bumbo",37:"Aro",38:"Caixa",41:"Surdo",42:"Chimbal fechado",44:"Pedal",45:"Tom médio",46:"Chimbal aberto",48:"Tom alto",49:"Crash",51:"Ride",53:"Cúpula",55:"Splash",57:"Crash 2",59:"Ride 2"}
const perc={54:"Pandeirola",56:"Cowbell",60:"Bongô alto",61:"Bongô grave",62:"Conga abafada"}
const keys=[0,24,27,128,40,73,33,89,21,108,48,66,25,28,29,30,31,32,34,36,41,42,43,45,16,18,65,80,129,47]
const cache=new Map()
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x))
const kit=k=>k===128?drums:k===129?perc:null
function sample(k,e){
 const v=e.v??94
 if(kit(k)){
  const hits={35:36,39:38,40:38,43:41,47:45,50:48,52:49}
  const n=e.n in drums||e.n in perc?e.n:hits[e.n]
  if(!n)throw Error('Peça GM '+e.n+' indisponível. Selecione outra peça.')
  return [n+'v'+(v<55?0:v<102?1:2)+'.wav',0]
 }
 const max=k===43?56:[65,36,34,33,31,28].includes(k)?84:96
 const root=clamp(Math.round(e.n/4)*4,24,max)
 return [k+'-'+root+'.mp3',e.n-root]
}
async function read(file,ctx){
 if(!cache.has(file)){
  const promise=(async()=>{
   const r=await fetch('/earth-studio/banco194/'+file)
   if(!r.ok)throw Error()
   const b=await ctx.decodeAudioData(await r.arrayBuffer())
   const x=b.getChannelData(0).slice(),y=b.numberOfChannels>1?b.getChannelData(1):null
   let peak=0
   for(let i=0;i<x.length;i++){if(y)x[i]=(x[i]+y[i])*.5;peak=Math.max(peak,Math.abs(x[i]))}
   if(peak<.0009)throw Error()
   let start=0
   while(start<x.length&&Math.abs(x[start])<peak*.006)start++
   return {x:x.subarray(Math.max(0,start-110)),peak,sr:b.sampleRate}
  })().catch(()=>{cache.delete(file);throw Error('Falha na amostra '+file+'. Confira a conexão e tente novamente.')})
  cache.set(file,promise)
  if(cache.size>42)cache.delete(cache.keys().next().value)
 }
 return cache.get(file)
}
export async function render(A,k,notes,start=0,end=null,level=.72){
 if(!notes.length||notes.length>5000)throw Error('Escolha de 1 a 5.000 notas.')
 const sr=A.rate,hit=!!kit(k)
 const until=end??notes.reduce((m,e)=>Math.max(m,e.at+(hit?Math.max(e.d,2.5):e.d+.23)),0)
 if(!(until>start)||until-start>360)throw Error('Escolha um trecho de até seis minutos.')
 const out=new Float32Array(Math.ceil((until-start)*sr))
 const events=notes.filter(e=>e.at<until&&e.at+Math.max(e.d+.23,hit?5:0)>start)
 const data=new Map(),queue=[...new Set(events.map(e=>sample(k,e)[0]))]
 await Promise.all(Array.from({length:4},async()=>{while(queue.length){const f=queue.pop();data.set(f,await read(f,A.ctx))}}))
 let cost=0
 for(const e of events){
  const [f,detune]=sample(k,e),{x,peak,sr:rate}=data.get(f)
  const step=rate/sr*2**(detune/12),a=e.a||'',v=clamp(e.v??94,1,127)/127
  const short=a==='Curta'||a==='Abafada',len=short?Math.min(e.d*.5,.24):e.d
  const hold=hit&&!short?Math.min(x.length/step/sr,5):len
  const offset=Math.round((e.at-start)*sr),release=short?.035:hit?.05:.19
  const count=Math.min(out.length-offset,Math.ceil((hold+release)*sr))
  if((cost+=count)>sr*1800)throw Error('Reduza a região para ouvir menos notas simultâneas.')
  const loop=!hit&&![28,45,47,108].includes(k)&&x.length>rate*.8&&hold*sr*step>x.length*.83
  const top=Math.floor(x.length*.76),low=Math.floor(x.length*.44),cross=Math.floor(rate*.065)
  const gain=level*(.22+.78*v)*Math.sqrt(v)/peak*(hit?.82:.69)
  const alpha=Math.min(.99,(a==='Abafada'?.075:.21+.77*v))
  let phase=0,smooth=0
  for(let j=0;j<count;j++){
   const t=j/sr
   if(loop&&phase>=top)phase-=top-low-cross
   if(phase>=x.length-1)break
   const i=phase|0,frac=phase-i
   let val=x[i]+frac*(x[i+1]-x[i])
   if(loop&&phase>=top-cross){
    const z=i-top+cross,w=(z+frac)/cross
    val=val*(1-w)+w*(x[low+z]+frac*(x[low+z+1]-x[low+z]))
   }
   let pitch=0
   if(a==='Vibrato')pitch=.28*Math.sin(t*33)*Math.min(1,t*3)
   if(a==='Bend')pitch=2*clamp((t/len-.18)*2,0,1)
   if(a==='Slide')pitch=-3*Math.max(0,1-t/.16)
   phase+=step*(pitch?2**(pitch/12):1)
   smooth+=alpha*(val-smooth)
   let env=Math.min(1,t/(a==='Crescendo'?len*.85:.002),Math.max(0,(hold+release-t)/release))
   if(a==='Leslie')env*=.8+.2*Math.sin(t*34)
   if(j+offset>=0)out[j+offset]+=smooth*gain*env
  }
 }
 let pk=1
 for(const x of out)pk=Math.max(pk,Math.abs(x))
 for(let i=0;i<out.length;i++)out[i]*=Math.min(1,i/65,(out.length-1-i)/140)/pk
 return A.make([out])
}
export function editor(api){
 const {A,project,bar,beat,noteName,save,listen,quiet,add,parse,active,transcribe}=api
 const $=id=>document.getElementById('ins'+id)
 let turn=0,sel=-1,origin=-1,model,root
 const options=(items)=>Object.entries(items).map(([key,name])=>'<option value="'+key+'">'+name+'</option>').join('')
 const buttons=(id,t)=>'<button type="button" id="ins'+id+'">'+t+'</button>'
 function stop(){turn++;quiet()}
 function info(t){$('Status').textContent=t}
 function action(id,fn,event='onclick'){
  $(id)[event]=async()=>{try{if(!active())return;await fn()}catch(e){if($('Status'))info(e.message)}}
 }
 const num=id=>Number($(id).value)
 function pitch(reset){
  const k=num('Bank'),old=num('Pitch')
  $('Pitch').innerHTML=options(kit(k)||Object.fromEntries(Array.from({length:88},(_,i)=>[i+21,noteName(i+21)])))
  $('Pitch').value=reset||!old?(kit(k)?Object.keys(kit(k))[0]:[32,33,34,36,43].includes(k)?40:60):old
  if($('Pitch').selectedIndex<0)$('Pitch').selectedIndex=0
 }
 function range(){
  const l=Math.max(1,Math.floor(num('From'))),h=Math.max(l,Math.floor(num('To')))
  $('From').value=l;$('To').value=h
  return [(l-1)*bar(),h*bar()]
 }
 function current(){
  return {n:num('Pitch'),at:(Math.max(1,Math.floor(num('Bar')))-1)*bar()+clamp(num('Beat')-1,0,parseInt(project().meter)-.001)*beat(),d:clamp(num('Length'),.0625,32)*beat(),v:clamp(num('Vel'),1,127),a:$('Art').value}
 }
 function persist(){
  model.k=num('Bank');model.source=project().tracks[origin]?.clips[0]?.id
  save({...model,events:model.events.map(e=>({...e}))})
 }
 function redraw(fit=false){
  const notes=model.events,k=num('Bank')
  const last=Math.max(1,...notes.map(e=>Math.ceil((e.at+e.d-.00001)/bar())))
  if(fit){$('From').value=1;$('To').value=last}
  const grid=$('Bars')
  grid.replaceChildren()
  const total=Math.max(last,Math.ceil(A.end(project())/bar()),1)
  const bins=Array.from({length:Math.min(total,512)},()=>Array(16).fill(0))
  for(const e of notes){
   const col=(e.at+.00001)/bar()
   const row=bins[Math.floor(col)]
   if(row){const i=Math.floor(col%1*16);row[i]=Math.max(row[i],e.v||94)}
  }
  const [lo,hi]=range()
  bins.forEach((values,i)=>{
   const b=document.createElement('button')
   b.type='button';b.setAttribute('aria-label','Selecionar compasso '+(i+1));b.setAttribute('aria-pressed',i*bar()>=lo&&i*bar()<hi)
   b.innerHTML='<b>'+(i+1)+'</b><span>'+values.map(x=>'<i style="height:'+Math.max(2,x*.2)+'px"></i>').join('')+'</span>'
   b.onclick=()=>{stop();$('From').value=$('To').value=$('Bar').value=i+1;$('Beat').value=1;redraw();grid.scrollLeft=i*86}
   grid.append(b)
  })
  $('List').replaceChildren()
  const [a,b]=range()
  let count=0
  notes.forEach((e,i)=>{
   if(e.at<a-.00001||e.at>=b-.00001)return
   const btn=document.createElement('button')
   btn.type='button';btn.setAttribute('aria-pressed',i===sel)
   btn.textContent=(Math.floor((e.at+.00001)/bar())+1)+' · '+(+((e.at+.00001)%bar()/beat()+1).toFixed(2))+'  '+(kit(k)?.[e.n]||noteName(e.n))
   btn.onclick=()=>select(i,true)
   $('List').append(btn);count++
  })
  $('Summary').textContent=count+' de '+notes.length+' notas  ·  '+last+' compasso(s)  ·  '+project().bpm+' BPM  ·  '+project().meter
  $('Edit').disabled=$('Remove').disabled=sel<0
 }
 function select(i,play){
  sel=i;const e=model.events[i]
  if(!e)return
  $('Pitch').value=e.n;$('Length').value=+(e.d/beat()).toFixed(4);$('Vel').value=e.v??94
  $('Bar').value=Math.floor((e.at+.00001)/bar())+1;$('Beat').value=+(1+(e.at+.00001)%bar()/beat()).toFixed(4)
  $('Art').value=e.a||'Natural'
  const children=$('List').children
  for(const b of children)b.setAttribute('aria-pressed',false)
  if(play)audition('Note').catch(e=>info(e.message))
  redraw()
 }
 async function audition(mode){
  stop();const id=turn,p=project(),k=num('Bank')
  await A.ctx.resume()
  info('Preparando áudio…')
  const [a,b]=range(),one=mode==='Note',whole=mode==='All'||mode==='Print'
  let x=whole||one?0:a,y=whole||one?null:b
  const events=one?[{...current(),at:0}]:model.events
  if(!events.length&&mode!=='Mix'&&mode!=='Audio')throw Error('Inclua uma nota ou carregue uma pista primeiro.')
  let buf
  if(mode==='Mix'||mode==='Audio'){
   if(y-x>360)throw Error('Selecione até seis minutos.')
   const copy=structuredClone(p),idx=num('Track')
   if(mode==='Audio'&&!copy.tracks[idx])throw Error('Selecione uma pista de áudio.')
   if(mode==='Mix'&&events.length&&origin>=0&&copy.tracks[origin]){copy.tracks[origin].mute=true;copy.tracks[origin].solo=false}
   if(mode==='Mix'&&events.length){
    const preview=await render(A,k,events,x,y,.55)
    let channels=[new Float32Array(preview.length)]
    if(copy.tracks.length)try{channels=(await A.render(copy,x,y,-1,false)).channels}catch(e){if(!e.message.startsWith('Saída silenciosa'))throw e}
    for(const ch of channels){const z=preview.getChannelData(0);for(let i=0;i<ch.length;i++)ch[i]=clamp(ch[i]*.78+z[i]*.8,-1,1)}
    buf=A.make(channels)
   }else buf=A.make((await A.render(copy,x,y,mode==='Audio'?idx:-1,false)).channels)
  }else{
   if(!whole&&!one&&!events.some(e=>e.at<y&&e.at+e.d>x))throw Error('Não há notas nesse intervalo.')
   buf=await render(A,k,events,x,y)
  }
  if(id!==turn||project()!==p||!root.isConnected||!active())return
  if(mode==='Print'){
   add(bank[k],buf,{k,events:structuredClone(events)})
   tracks();origin=p.tracks.length-1;$('Track').value=origin;persist();redraw()
   info('Nova pista adicionada. As anteriores continuam no projeto.');return
  }
  const repeat=$('Repeat').checked&&!one
  listen(buf,repeat)
  info((repeat?'Repetindo':'Reprodução')+' · '+(mode==='Audio'?p.tracks[num('Track')].name:mode==='Mix'?'Mixagem':bank[k])+' · '+buf.duration.toFixed(2)+' s')
 }
 function tracks(){
  $('Track').replaceChildren(new Option('Selecionar pista','-1'))
  project().tracks.forEach((t,i)=>$('Track').add(new Option((i+1)+' · '+t.name+(t.score194?' • notas':''),i)))
 }
 function load(score,source=-1){
  if(!score.events.length||score.events.length>5000)throw Error('Escolha uma pista com 1 a 5.000 notas.')
  if(model.events.length&&!confirm('Substituir as notas do rascunho? As pistas do projeto ficam preservadas.'))return
  stop();origin=source;model=structuredClone(score);sel=-1;$('Bank').value=model.k;pitch(true);redraw(true);persist();info('Selecione uma nota para ouvir e editar.')
 }
 let midi
 function listMidi(s){
  midi=s;$('Midi').replaceChildren()
  if(s)for(const id of new Set(s.notes.map(n=>n.track+':'+n.channel)))$('Midi').add(new Option('Pista '+(+id.split(':')[0]+1)+' • canal '+(+id.split(':')[1]+1),id))
 }
 function mount(){
  root=$('Root');model=structuredClone(project().draft194||{k:27,events:[]});origin=model.source?project().tracks.findIndex(t=>t.clips[0]?.id===model.source):-1;sel=-1
  $('Bank').value=model.k;pitch(true);tracks();listMidi(project().midiData);redraw(true)
  action('Bank',()=>{stop();pitch(true);sel=-1;redraw();if(!model.events.length||!!kit(model.k)===!!kit(num('Bank')))persist();return audition('Note')},'onchange')
  action('Pitch',()=>audition('Note'),'onchange')
  for(const id of ['Note','All','Print','Audio','Mix','Region'])action(id,()=>audition(id))
  action('Stop',()=>{stop();info('Reprodução interrompida.')})
  for(const id of ['From','To'])action(id,()=>{stop();redraw()},'onchange')
  for(const id of ['Add','Edit','Remove'])action(id,()=>{
   stop();const e=current(),list=model.events
   if(id==='Add'&&list.length>=5000)throw Error('Limite de 5.000 notas.')
   if(id!=='Add'&&sel<0)return
   if(id==='Remove')list.splice(sel,1)
   else if(id==='Edit')list[sel]=e
   else list.push(e)
   list.sort((a,b)=>a.at-b.at);sel=list.indexOf(e)
   if(id==='Add'){
    const next=e.at+e.d
    $('Bar').value=Math.floor((next+.00001)/bar())+1;$('Beat').value=+(1+(next+.00001)%bar()/beat()).toFixed(4)
   }
   persist();redraw(true);info('Rascunho atualizado.')
  })
  action('Clear',()=>{if(!model.events.length||confirm('Limpar as notas do rascunho?')){stop();model.events=[];origin=sel=-1;persist();redraw(true);$('Bar').value=$('Beat').value=1}})
  action('Load',()=>{const i=num('Track'),t=project().tracks[i]
   if(!t?.score194)throw Error('Essa pista não tem partitura salva. Use Transcrever para uma melodia isolada.')
   load(t.score194,i)
  })
  action('Trans',async()=>{const i=num('Track'),t=project().tracks[i]
   if(!t)throw Error('Escolha uma pista.')
   info('Analisando a melodia…')
   const notes=await transcribe(i)
   if(root.isConnected)load({k:num('Bank'),events:notes},i)
  })
  action('File',async()=>{const f=$('File').files[0];if(!f)return
   if(f.size>2000000)throw Error('Limite de 2 MB.')
   listMidi(parse(await f.arrayBuffer()));info('Escolha o canal e clique em Carregar MIDI.')
  },'onchange')
  action('Import',()=>{
   if(!midi||!$('Midi').value)throw Error('Abra um MIDI primeiro.')
   const step=60/project().bpm/midi.ppq
   load({k:$('Midi').value.endsWith(':9')?128:num('Bank'),events:midi.notes.filter(n=>n.track+':'+n.channel===$('Midi').value).map(n=>({at:n.tick*step,d:(n.end-n.tick)*step,n:n.pitch,v:n.velocity}))})
  })
 }
 function view(){
  return `<section id="insRoot">
  <style>
  #garden #insRoot{display:block!important;width:100%;flex:1 1 100%;color:#162d4c;background:white;font:15px/1.4 system-ui,sans-serif;max-width:100%;min-width:0;padding:6px 0 14px}
  #garden #insRoot .ir{display:flex!important;width:100%;align-items:end;gap:9px;flex-wrap:wrap;margin:10px 0}
  #insRoot label{font-size:13px;font-weight:600;display:grid;gap:5px;min-width:0;max-width:100%}
  #insRoot :is(button,input,select){font:500 14px/1.25 system-ui;color:#163456;background:white;padding:9px;border:1px solid #cdd9e9;border-radius:7px;max-width:100%;min-width:0;height:auto}
  #insRoot input[type=number]{width:92px}
  #insRoot button{cursor:pointer}
  #insRoot button:disabled{opacity:.45}
  #garden #insRoot button:hover,#insRoot button[aria-pressed=true],#insRoot #insRegion,#insRoot #insNote{background:#164fcb!important;color:white!important}
  #garden #insRoot :is(h3,output,small,details){display:block!important;width:100%;text-transform:none;letter-spacing:normal}
  #garden #insRoot details{padding:10px 0}
  #garden #insRoot #insList:empty{display:none!important}
  #insRoot h3{font:650 17px system-ui;margin:17px 0 8px;color:#132e56}
  #garden #insBars{display:flex;gap:4px;overflow:auto;max-width:100%;margin:10px 0 0;padding-bottom:4px}
  #garden #insBars button{flex:0 0 82px;padding:4px 6px;text-align:left;font-size:12px;background:#f0f5ff;color:#154384}
  #garden #insBars button[aria-pressed=true]{background:#164fcb;color:white}
  #insBars span{display:flex;align-items:flex-end;height:26px;gap:1px}
  #insBars i{background:currentColor;flex:1}
  #garden #insRoot #insStatus{font:500 14px/1.5 system-ui;padding:6px 0}
  #insRoot #insList{max-height:180px;overflow:auto;padding:3px 0}
  #insRoot #insStatus{display:block;color:#164ca3;min-height:26px;font-size:14px}
  #insRoot #insSummary{color:#425672}#insRoot details{background:white;color:#17314d}
  #insRoot #insFile{width:240px}#insRoot #insRepeat{width:17px;height:17px}
  </style>
  <div class="ir"><label>Instrumento<select id="insBank">${keys.map(i=>'<option value="'+i+'">'+bank[i]+'</option>').join('')}</select></label>
  <label>Nota ou peça<select id="insPitch"></select></label>
  <label>Expressão<select id="insArt">${['Natural','Curta','Abafada','Crescendo','Vibrato','Bend','Slide','Leslie'].map(t=>'<option>'+t+'</option>').join('')}</select></label>
  ${buttons('Note','▶ Ouvir nota')}</div>
  <div class="ir">${[['Bar','Compasso',1,1,9999,1],['Beat','Tempo',1,1,16,.25],['Length','Duração em tempos',1,.0625,32,.25],['Vel','Intensidade',94,1,127,1]].map(([i,t,v,l,h,s])=>'<label>'+t+'<input id="ins'+i+'" type="number" value="'+v+'" min="'+l+'" max="'+h+'" step="'+s+'"></label>').join('')}
  ${buttons('Add','＋ Nota')+buttons('Edit','Aplicar edição')+buttons('Remove','Remover nota')}</div>
  <h3>Partitura por compasso e tempo</h3>
  <span id="insSummary"></span><div id="insBars" aria-label="Compassos"></div>
  <div class="ir" id="insList"></div>
  <div class="ir"><label>Do compasso<input id="insFrom" type="number" min="1" value="1"></label><label>Até<input id="insTo" type="number" min="1" value="1"></label>
  <label>Repetir<input id="insRepeat" type="checkbox"></label>
  ${buttons('Region','▶ Trecho')+buttons('All','Instrumento inteiro')+buttons('Mix','Na mixagem')+buttons('Stop','■ Parar')}</div>
  <output role="status" id="insStatus">Escolha uma nota para ouvir. Use ＋ Nota para montar a pista.</output>
  <div class="ir">${buttons('Print','Adicionar como nova pista')+buttons('Clear','Limpar rascunho')}</div>
  <h3>Pistas do projeto</h3>
  <div class="ir"><label>Pista<select id="insTrack"></select></label>${buttons('Audio','Solo do trecho')+buttons('Load','Carregar notas')+buttons('Trans','Transcrever melodia')}</div>
  <small>A transcrição estima uma nota por vez. Use uma pista isolada de até 60 segundos. A partitura salva corresponde à criação da pista.</small>
  <details><summary>Importar notas MIDI</summary><div class="ir"><input aria-label="Abrir MIDI" id="insFile" type="file" accept=".mid,.midi"><select aria-label="Canal MIDI" id="insMidi"></select>${buttons('Import','Carregar MIDI')}</div><small>Usa o andamento atual do projeto. Carregue um canal por vez.</small></details>
  <small><a target="_blank" rel="noopener" href="/earth-studio/banco194/creditos.txt">Amostras e licenças</a></small></section>`
 }
 return {view,mount,refresh(){if(root?.isConnected){tracks();redraw()}},cancel:()=>{turn++},base:async(events,idx,level)=>{
  const k=keys[idx],notes=events.map(e=>({...e,n:idx===3?[36,38,42][e.n%3]:idx===6?e.n-12:e.n}))
  const buf=await render(A,k,notes,0,null,level)
  return [bank[k],A.wav(buf),buf,0,false,{k,events:notes}]
 }}
}

export function upgrade(original){
 let src=original.replaceAll('\r','')
 function replace(a,b){
  if(src.split(a).length!==2)throw Error('Base instrumental incompatível: '+a.slice(0,32))
  src=src.replace(a,()=>b)
 }
 replace("say('Base pronta em três pistas.","es194.refresh();say('Base pronta em três pistas.")
 replace("if(A.end(p)||p.midiData||p.lyrics", "if(A.end(p)||p.draft194?.events?.length||p.midiData||p.lyrics")
 replace('function add(name,blob,b,at=pos,mute=false){','function add(name,blob,b,at=pos,mute=false,score194){')
 replace('const t=A.track(name);t.mute=mute;', 'const t=A.track(name);if(score194)t.score194=score194;t.mute=mute;')
 replace('sounds:()=>library(false)',"sounds:()=>es194.view()+arrangementControls()+row(button('midiOpen','Editor MIDI ↗'))")
 replace("if(k==='sounds'||k==='voices')refreshNotes()","if(k==='sounds')es194.mount();else if(k==='voices')refreshNotes()")
 replace('function quiet(){clearInterval(practiceTimer);','function quiet(){es194?.cancel();clearInterval(practiceTimer);')
 replace('const patches=[',`var es194=(await import('${location.origin}/earth-studio/instrumentos-194.js')).editor({
 A,project:()=>p,beat,bar,noteName,parse:Notes.parse,quiet,
 active:()=>route==='sounds'&&!locked&&!recording&&!preparing,
 save:d=>{p.draft194=d;persist()},
 listen:(buf,loop)=>{listenBuffer(buf);listenNode.loop=loop},
 add:(name,buf,score)=>{edit(()=>add(name,A.wav(buf),buf,0,false,score));fit()},
 transcribe:async i=>{
  const t=p.tracks[i],end=Math.max(...t.clips.map(c=>c.at+c.len))
  if(!(end>0)||end>60)throw Error('Selecione uma melodia de até 60 segundos.')
  const mix=await A.render(p,0,end,i,false)
  let result
  await job('Lendo notas',async report=>{
   const {periods}=await E.runEngine(E.vocalEngine,{samples:mix.channels[0],rate:A.rate,analysisOnly:true},report)
   result=transcribe(periods,A.rate).map(n=>({at:n.from/100,n:n.pitch,d:(n.to-n.from)/100,v:94}))
  })
  if(!result?.length)throw Error('Nenhuma nota estável encontrada.')
  return result
 }
})
const patches=[`)
 replace('const buf=synth(layers[i],ids[i],{gain:[.48,.38,.32][i]});rendered.push([patches[ids[i]],A.wav(buf),buf,0])','rendered.push(await es194.base(layers[i],ids[i],[.62,.55,.58][i]))')
 replace('const selected=pattern.filter(n=>n!==null)','const selected=(p.draft194?.k<128?p.draft194.events:[]).map(e=>e.n)')
 replace('O MIDI é salvo no projeto e exportado em arquivo separado, sem renderização de instrumento.','Para ouvir, abra Instrumentos e escolha Importar notas MIDI.')
 return src
}
