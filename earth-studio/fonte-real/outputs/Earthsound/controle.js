'use strict'
const el=id=>document.getElementById(id),say=t=>el('msg').textContent=t
let timer,busy=false,session=0
const post=async(url,data)=>{
 const r=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{cache:'no-store'})
 if(r.status===401)show(false)
 if(!r.ok)throw Error(await r.text())
 return r.json()
}
function show(connected){
 el('panel').hidden=el('leave').hidden=!connected
 el('pair').hidden=connected
 if(!connected){clearTimeout(timer);el('listen').hidden=true;el('player').removeAttribute('src');el('words').value='';el('file').value='';session++}
}
function lock(b){
 busy=b;el('controls').disabled=b;el('progress').hidden=el('cancel').hidden=!b
}
async function poll(){
 clearTimeout(timer)
 const id=session
 try{
 const s=await post('/state')
 if(session!==id)return
 show(true);lock(s.state==='run')
 if(busy){
 el('listen').hidden=true
 el('progress').max=s.steps
 if(s.step)el('progress').value=s.step
 else el('progress').removeAttribute('value')
 say(s.step?'Gerando voz · '+s.step+' de '+s.steps:'Preparando voz no Windows…')
 timer=setTimeout(poll,2400)
 }else if(s.state==='ok'){
 say('Tomada pronta.')
 el('player').src='/take.wav'
 el('listen').hidden=false
 el('save').download='Earthsound-'+Date.now()+'.wav'
 }else say(s.error||'Perfil conectado. Você já pode gerar uma tomada.')
 }catch(e){say(e.message);if(busy&&!el('panel').hidden)timer=setTimeout(poll,5000)}
}
el('join').onclick=async()=>{
 try{const code=el('code').value.trim();if(!/^\d{10}$/.test(code))throw Error('Digite os dez dígitos do código.')
 await post('/pair',{code});el('code').value='';await poll()}catch(e){say(e.message)}
}
el('code').onkeydown=e=>{if(e.key==='Enter')el('join').click()}
el('leave').onclick=async()=>{try{await post('/leave',{});show(false);lock(false);say('Aparelho desconectado.')}catch(e){say(e.message)}}
el('cancel').onclick=async()=>{try{await post('/cancel',{});await poll()}catch(e){say(e.message)}}
for(let n=-7;n<=7;n++)el('shift').add(new Option((n>0?'+':'')+n,n,false,n===0))
el('mode').onchange=()=>{el('guide').hidden=el('mode').value==='auto';el('bpm').disabled=!el('guide').hidden}
async function guide(){
 const f=el('file').files[0]
 if(!f||f.size>16000000)throw Error('Escolha uma guia curta de até 16 MB.')
 const Off=window.OfflineAudioContext||window.webkitOfflineAudioContext
 const decoder=new Off(1,1,24000)
 const bytes=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=no;reader.readAsArrayBuffer(f)})
 const buf=await new Promise((ok,no)=>decoder.decodeAudioData(bytes,ok,()=>no(Error('Formato incompatível. Use WAV.'))))
 if(buf.duration<.5||buf.duration>20)throw Error('A guia precisa ter entre 0,5 e 20 segundos.')
 const ctx=new Off(1,Math.round(buf.duration*24000),24000),src=ctx.createBufferSource()
 src.buffer=buf;src.connect(ctx.destination);src.start()
 const samples=new Uint8Array((await ctx.startRendering()).getChannelData(0).buffer)
 let str=''
 for(let i=0;i<samples.length;i+=8192)str+=String.fromCharCode.apply(null,samples.subarray(i,i+8192))
 return btoa(str)
}
el('create').onclick=async()=>{
 if(busy)return
 try{
 const text=el('words').value.trim()
 if(!text)throw Error('Digite a letra em inglês.')
 if(!el('bpm').disabled&&!el('bpm').checkValidity())throw Error('Use de 60 a 160 BPM.')
 const body={text,bpm:el('bpm').disabled?96:+el('bpm').value,shift:+el('shift').value,quality:el('quality').value==='18',seed:crypto.getRandomValues(new Uint32Array(1))[0]}
 el('controls').disabled=true;say('Preparando o pedido…')
 if(el('mode').value==='guide')body.guide=await guide()
 await post('/generate',body)
 el('player').pause();el('listen').hidden=true;lock(true);await poll()
 }catch(e){lock(false);say(e.message)}
}
el('notice').textContent=location.protocol==='https:'?'Mantenha o Windows ligado até salvar a tomada.':'Wi-Fi privado · Conexão HTTP sem criptografia. Use apenas em rede de confiança e mantenha o Windows ligado.'
poll()
