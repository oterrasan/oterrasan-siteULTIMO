{
 const host=document.createElement('dialog')
 host.style.cssText='background:#fff;color:#132f49;width:min(94vw,720px);max-height:91vh;overflow:auto;padding:0;border:1px solid #d5e1ec;border-radius:18px;box-shadow:0 16px 90px #132f493d'
 document.body.append(host)

 const inner=document.createElement('div')
 host.append(inner)
 const shadow=inner.attachShadow({mode:'open'})
 shadow.innerHTML=HTML19
 const el=id=>shadow.getElementById(id),say=t=>el('msg').textContent=t
 let timer,busy=false,id='',waveURL='',loaded='',checking=false
 function button(parent,first){
 if(!parent)return
 const b=document.createElement('button')
 b.textContent='Cantar com minha voz'
 b.type='button'
 b.style.cssText='background:#123c63;color:white;border:0;border-radius:9px;padding:10px 14px;font-weight:650;min-height:40px;white-space:normal;cursor:pointer'
 b.onclick=()=>{
 if(recording||locked||preparing)return alert('Finalize a gravação ou o processamento em andamento.')
 stop();quiet()
 el('words').value=p.voiceDraft==null?(p.lyrics||'').slice(0,250):p.voiceDraft
 if(typeof host.showModal==='function')host.showModal();else{host.setAttribute('open','');host.style.cssText+=';position:fixed;z-index:99999;top:4vh;left:0;right:0;margin:auto';host.close=()=>{host.removeAttribute('open');host.onclose()}};poll()
 }
 if(first)parent.prepend(b);else parent.append(b)
 }

 button(document.querySelector('body > header'),false)
 button(document.querySelector('#garden .topline'),false)
 el('words').oninput=()=>{p.voiceDraft=el('words').value;persist()}
 const api=async(op,extra={})=>{
 const r=await fetch('/api/crm?action=earth_voice',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({op,...extra})})
 if(r.status===401||r.status===403)throw Error('Sua sessão expirou. Entre novamente no Earthsound.')
 const data=await r.json()
 if(!r.ok)throw Error(data.error||'Não foi possível concluir o pedido.')
 return data
 }
 function lock(v){
 busy=v;el('controls').disabled=v;el('progress').hidden=el('cancel').hidden=!v
 }
 function discard(){
 el('player').pause();el('listen').hidden=true
 if(waveURL)URL.revokeObjectURL(waveURL)
 waveURL='';loaded=''
 }
 async function poll(){
 if(checking)return
 clearTimeout(timer);checking=true
 try{
 const s=await api('state')
 id=s.id
 if(loaded!==id||s.state!=='ok')discard()
 lock(['queued','running'].includes(s.state))
 el('create').disabled=!s.online
 el('connection').textContent=s.online?'Windows conectado · Perfil de Roberto':'Windows desconectado · Abra “Conectar Earthsound ao portal” no computador de processamento.'
 if(busy){
 el('progress').removeAttribute('value')
 say(s.state==='queued'?'Aguardando o Windows…':s.step?'Gerando a voz · etapa '+s.step:'Preparando sua voz…')
 }else if(s.state==='ok'){
 if(loaded!==id){
 const data=await api('take',{id})
 const blob=new Blob([Uint8Array.from(atob(data.wav),c=>c.charCodeAt(0))],{type:'audio/wav'})
 waveURL=URL.createObjectURL(blob);loaded=id
 el('player').src=waveURL;el('save').href=waveURL;el('save').download='Earthsound-'+Date.now()+'.wav'
 el('insert').onclick=async()=>{
 try{
 const b=await A.decode(blob)
 edit(()=>add('Roberto · Síntese',blob,b,pos))
 host.close();studio('Mesa');msg('Tomada adicionada ao projeto.')
 }catch(e){say(e.message)}
 }
 }
 el('listen').hidden=false
 say('Sua última tomada está disponível. Salve antes de gerar outra.')
 }else say(s.error||'')
 }catch(e){say(e.message);el('create').disabled=true}
 finally{checking=false;if(host.hasAttribute('open'))timer=setTimeout(poll,busy?7000:35000)}
 }
 el('leave').hidden=false
 el('leave').onclick=()=>host.close()
 host.onclose=()=>{clearTimeout(timer);el('player').pause()}
 el('refresh').onclick=poll
 el('cancel').onclick=async()=>{try{await api('cancel',{id});await poll()}catch(e){say(e.message)}}
 el('forget').onclick=async()=>{if(confirm('Retirar a tomada do portal? As cópias salvas serão mantidas.')){try{await api('cancel',{id});await poll()}catch(e){say(e.message)}}}
 GUIDE19
 el('create').onclick=async()=>{
 if(busy||checking)return
 try{
 if(!el('listen').hidden&&!confirm('Você ainda não salvou a tomada atual. Gerar uma nova vai substituí-la. Continuar?'))return
 const text=el('words').value.trim()
 if(!text)throw Error('Escreva a letra.')
 const guided=el('mode').value==='guide'
 const bpm=guided?96:+el('bpm').value
 if(!Number.isInteger(bpm)||bpm<60||bpm>160)throw Error('Use de 60 a 160 BPM.')
 const request={text,bpm,shift:+el('shift').value,quality:el('quality').value==='18',seed:crypto.getRandomValues(new Uint32Array(1))[0]}
 clearTimeout(timer);el('controls').disabled=true;say('Preparando o pedido…')
 if(guided)request.guide=await guide()
 const result=await api('generate',{request})
 id=result.id;discard();lock(true);await poll()
 }catch(e){lock(false);say(e.message)}
 }
 el('create').disabled=true
 el('notice').textContent='Letra, guia opcional e resultado passam pelo portal via HTTPS. A última tomada é compartilhada entre seus aparelhos por até 48 horas. Seus projetos ficam no navegador de cada aparelho.'
}

