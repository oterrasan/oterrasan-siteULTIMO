// The same clip editor is used from the dashboard and the multitrack workspace.
function openVoiceLab(type){
 if(locked||recording||preparing){msg('Pare o microfone antes de tratar a gravação.');return}
 stop()
 const c=C(),source=T(),isTune=type==='pitch',title=isTune?'Afinador de voz':'Limpar ruído'
 if(!c){
  modal(title,'<p>Escolha uma pista de voz ou traga uma gravação para começar.</p><button id="getVocal">Importar voz</button>')
  on('getVocal',()=>{$('modal').close();$('import').click()});return
 }
 if(c.speed!==1||c.len>600||c.len<.1){modal(title,'<p>Escolha um clipe entre 0,1 segundo e 10 minutos na velocidade original.</p>');return}
 const input=A.slice(c),signal=input.length===1?input[0]:input[0].map((v,i)=>(v+input[1][i])/2)
 let result=null,playerNode=null,raw=null,processing=false,disposed=false
 const dlg=$('modal')
 const keys=['Cromático','Dó','Dó ♯','Ré','Ré ♯','Mi','Fá','Fá ♯','Sol','Sol ♯','Lá','Lá ♯','Si']
 modal(title,'<div id="voiceLab"><p><b>'+esc(source.name)+'</b> · '+clock(c.len)+' · Voz isolada</p>'+
 (isTune?'<p>Ajuste o centro das notas cantadas. Use o modo cromático quando não souber o tom da música.</p><div class="row"><label>Tom <select id="labKey">'+keys.map((k,i)=>'<option value="'+(i-1)+'">'+k+'</option>').join('')+'</select></label><label>Escala <select id="labScale" disabled><option>Maior</option><option>Menor</option></select></label></div>':
 '<p>Reduz chiado e ruído de fundo contínuo, inclusive entre as palavras. Inclua um instante de som ambiente na tomada. Se a voz perder brilho, reduza a intensidade.</p>')+
 '<label class="labDepth">Intensidade <input type="range" id="labDepth" min="'+(isTune?10:4)+'" max="'+(isTune?100:30)+'" value="'+(isTune?85:16)+'"><output id="labAmount"></output></label>'+
 '<button class="hot" id="labRun">'+(isTune?'Afinar gravação':'Limpar ruído')+'</button><p role="status" id="labMessage">O áudio é processado neste dispositivo.</p>'+
 '<label>Ouvir a partir de <output id="labTime">00:00</output><input id="labSeek" type="range" min="0" step=".05" value="0" max="'+Math.max(0,c.len-.1)+'"></label>'+
 '<div class="row"><button id="labBefore">Ouvir original</button><button id="labAfter" disabled>Ouvir resultado</button><button id="labStop">Parar</button></div>'+
 '<p>Ao aplicar, a pista original fica silenciada e disponível no projeto. A edição pode ser desfeita.</p><button class="hot" id="labApply" disabled>Aplicar em nova pista</button></div>')
 function end(){if(playerNode){playerNode.stop();playerNode.disconnect();playerNode=null}}
 const leave=()=>{disposed=true;end();if(processing)E.cancel()}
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
  node.buffer=buf;node.connect(A.ctx.destination);node.start(0,num('labSeek'))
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
   if(isTune)Object.assign(data,{amount:data.depth/100,root:num('labKey'),minor:$('labScale').selectedIndex===1,dry:true,third:false})
   status.textContent='Analisando a voz…'
   const r=await E.runEngine(isTune?E.vocalEngine:reduceRoomNoise,data,v=>status.textContent='Processando · '+v+'%')
   if(disposed)return
   if(isTune&&!r.voiced)throw Error('Nenhuma nota estável encontrada. Selecione uma gravação de voz isolada.')
   result=A.make([r.main])
   status.textContent=isTune?'Trechos afináveis: '+r.voiced+'% · Ajuste médio: '+r.cents+' cents. Compare o resultado.':(r.noPause?'Poucas pausas detectadas. Confira se o timbre ficou natural.':'Limpeza concluída. Compare os dois áudios.')
   $('labAfter').disabled=$('labApply').disabled=false
  }catch(e){status.textContent=e.message}finally{locked=processing=false;controls.forEach(e=>e.disabled=false)}
 })
 on('labApply',()=>{
  if(!result||c!==C()||source!==T())return
  end()
  const id=uid(),label=isTune?'Voz afinada':'Voz limpa',copy=structuredClone(source)
  A.buffers.set(id,result);A.blobs.set(id,A.wav(result))
  copy.name=label;copy.mute=false
  Object.assign(copy.clips[ci],{id,name:label,off:0,rev:false})
  edit(()=>{source.solo=false;source.mute=true;ti=p.tracks.push(copy)-1})
  dlg.close();msg(label+' · Original preservado.')
  if($('feedback'))$('feedback').textContent=label+' · Original preservado. Use Desfazer para voltar.'
 })
}
