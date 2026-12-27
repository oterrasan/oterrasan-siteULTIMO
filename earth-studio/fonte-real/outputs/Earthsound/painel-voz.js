
// Extensão exclusiva do servidor local
{
 const open=document.createElement('button')
 open.id='robertoVocal';open.className='hot';open.textContent='Cantar com minha voz'
 $('mode').before(open)
 const css=document.createElement('style')
 css.textContent='#robertoVocal{display:inline-flex;background:#183e71;color:white;white-space:nowrap}#rtVoice{display:grid;gap:14px;text-align:left;color:#183353}#rtVoice label{display:grid;gap:6px;font-size:14px;font-weight:600}#rtVoice textarea,#rtVoice select,#rtVoice input{box-sizing:border-box;width:100%;min-width:0;background:white;color:#183353;padding:10px;border:1px solid #bfcfe0;border-radius:7px;font:inherit}#rtVoice textarea{resize:vertical;min-height:89px}#rtVoice small{line-height:1.45;color:#495f77}#rtVoice .rtrow{display:grid;grid-template-columns:1fr 1fr;gap:12px}#rtVoice audio{width:100%}#rtVoice [hidden]{display:none!important}#rtVoice progress{width:100%;accent-color:#b64420}#rtVoice button{padding:10px;min-height:38px;white-space:normal}#rtVoice button:disabled{opacity:.55}#rtVoice .rtbadge{border-left:3px solid #d5572a;padding:10px;background:#f4f8fc;font-size:14px}#rtVoice [role=status]{font-size:14px;line-height:1.45}body:has(#rtVoice) #modal{max-height:88dvh;overflow:auto}'
 document.head.append(css)
 let last=''
 open.onclick=()=>{
 if(locked||recording)return msg('Conclua a gravação ou o processamento atual.')
 stop()
 const point=pos,guide=C(),source=T(),dialog=$('modal')
 modal('Cantar com minha voz',`<div id="rtVoice">
 <div class="rtbadge"><strong>Roberto Terrasan</strong> · Perfil vocal local<br><small>Síntese experimental com referência de voz. O processamento acontece neste computador.</small></div>
 <label>Letra em inglês<textarea id="rtWords" placeholder="Escreva uma frase para cantar" maxlength="250" rows="3"></textarea></label>
 <small>Até 32 sílabas e 20 segundos por tomada. Use vírgulas ou quebras de linha para separar frases.</small>
 <label>Melodia<select id="rtMode"><option value="auto">Criar melodia simples a partir da letra</option><option value="guide" ${guide&&guide.len<=20&&guide.len>=.5&&guide.speed===1?'':'disabled'}>Seguir as notas do clipe selecionado</option></select></label>
 <small id="rtHint"></small>
 <div class="rtrow"><label>Andamento (BPM)<input id="rtBpm" type="number" min="60" max="160"></label><label>Tom em semitons<select id="rtShift">${Array.from({length:15},(_,i)=>'<option value="'+(i-7)+'">'+(i>7?'+':'')+(i-7)+'</option>').join('')}</select></label></div>
 <label>Processamento<select id="rtQuality"><option value="10">Teste · 10 etapas</option><option value="18">Detalhado · 18 etapas</option></select></label>
 <button class="hot" id="rtRun" disabled>Gerar canto</button>
 <progress id="rtProgress" hidden></progress><span role="status" id="rtState">Verificando perfil…</span>
 <button hidden id="rtCancel">Cancelar processamento</button>
 <div hidden id="rtPreview"><audio controls id="rtAudio"></audio><div class="rtrow"><button class="hot" id="rtInsert">Adicionar como pista</button><button id="rtSave">Salvar WAV</button></div></div></div>`)
 const el=id=>document.getElementById('rt'+id)
 const state=el('State'),player=el('Audio'),run=el('Run'),bar=el('Progress'),cancel=el('Cancel'),fields=Array.from(el('Voice').querySelectorAll('textarea,input,select'))
 el('Words').value=last||p.lyrics.slice(0,250);el('Shift').value='0';el('Bpm').value=Math.min(160,Math.max(60,Math.round(p.bpm)))
 const guideMode=()=>el('Mode').value==='guide'
 const hint=()=>{el('Bpm').disabled=guideMode();el('Hint').textContent=guideMode()?'Use a mesma letra da guia vocal isolada. O encaixe das sílabas é aproximado. A pista da guia inteira será silenciada ao inserir a nova voz.':'Para seguir uma guia, selecione no estúdio um clipe de voz isolada de 0,5 a 20 segundos em velocidade normal.'}
 hint();el('Mode').onchange=hint
 let ctl,url,blob,timer,closed=false,buffer
 function discard(){player.pause();if(url)URL.revokeObjectURL(url);url=blob=buffer=null;el('Preview').hidden=true}
 for(const field of fields)field.addEventListener('input',()=>{if(blob){discard();state.textContent='Ajustes alterados. Gere uma nova tomada.'}})
 dialog.addEventListener('close',()=>{closed=true;ctl?.abort();clearInterval(timer);discard()},{once:true})
 const check=async()=>await (await fetch('/voz-local',{cache:'no-store'})).json()
 check().then(v=>{run.disabled=!v.ready;state.textContent=v.ready?'Perfil carregado. A geração pode levar alguns minutos.':'Perfil ou motor indisponível neste computador.'}).catch(()=>state.textContent='Servidor local indisponível.')
 cancel.onclick=()=>ctl?.abort()
 run.onclick=async()=>{
 if(!el('Words').value.trim()){state.textContent='Escreva a letra.';return}
 if(!guideMode()&&!el('Bpm').checkValidity()){state.textContent='Use de 60 a 160 BPM.';return}
 discard();last=el('Words').value
 const body={text:last,bpm:guideMode()?90:+el('Bpm').value,shift:+el('Shift').value,quality:el('Quality').value==='18',seed:crypto.getRandomValues(new Uint32Array(1))[0]}
 ctl=new AbortController()
 fields.forEach(f=>f.disabled=true);run.disabled=true;bar.hidden=cancel.hidden=false;bar.max=body.quality?18:10;bar.removeAttribute('value');state.textContent='Analisando a letra e preparando sua voz…'
 try{
 if(guideMode()){
 const [l,r=l]=A.slice(guide),ctx=new OfflineAudioContext(1,Math.round(l.length*24000/A.rate),24000)
 const src=ctx.createBufferSource();src.buffer=A.make([l.map((x,i)=>(x+r[i])*.5)]);src.connect(ctx.destination);src.start()
 const data=new Uint8Array((await ctx.startRendering()).getChannelData(0).buffer)
 let bin='';for(let i=0;i<data.length;i+=16384)bin+=String.fromCharCode(...data.subarray(i,i+16384))
 body.guide=btoa(bin)
 }
 timer=setInterval(async()=>{try{const v=await check();if(!closed&&run.disabled&&v.step){bar.value=v.step;state.textContent=v.step===bar.max?'Finalizando o áudio…':'Gerando voz · '+v.step+' de '+bar.max}}catch{}},2000)
 const result=await fetch('/voz-local',{method:'POST',headers:{'Content-Type':'application/json'},signal:ctl.signal,body:JSON.stringify(body)})
 if(!result.ok)throw Error(await result.text())
 blob=await result.blob();buffer=await A.decode(blob)
 if(closed)return
 url=URL.createObjectURL(blob);player.src=url;el('Preview').hidden=false;state.textContent='Tomada de '+buffer.duration.toFixed(1)+' s. Ouça antes de inserir.';player.scrollIntoView({block:'nearest'})
 }catch(e){state.textContent=e.name==='AbortError'?'Processamento cancelado.':e.message}
 finally{clearInterval(timer);if(!closed){fields.forEach(f=>f.disabled=false);hint();run.disabled=false;bar.hidden=cancel.hidden=true}}
 }
 el('Save').onclick=()=>download(blob,'Earthsound-Vocal-'+Date.now()+'.wav')
 el('Insert').onclick=()=>{
 if(!buffer)return
 const use=guideMode()
 edit(()=>{if(use){source.mute=true;source.solo=false}add('Roberto · Síntese',blob,buffer,use?guide.at:point)})
 fit();dialog.close();msg('Tomada adicionada. Use Desfazer para voltar.')
 }
 }
}

