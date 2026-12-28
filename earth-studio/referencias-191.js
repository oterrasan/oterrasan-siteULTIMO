export function mount(){
 const shortcuts=document.querySelector('#garden .voiceShortcuts')
 const singer=[...document.querySelectorAll('#garden .topline button')].find(b=>b.textContent.trim()==='Cantar com minha voz')
 if(!shortcuts||!singer)return
 const modal=document.createElement('dialog')
 modal.id='earthReferences'
 modal.setAttribute('aria-label','Referências vocais')
 modal.style.cssText='width:min(94vw,860px);max-height:90vh;max-height:90dvh;overflow:auto;border:1px solid #d4dfe9;background:white;border-radius:18px;padding:0;margin:auto;box-shadow:0 20px 70px #10294430'
 const wrap=document.createElement('div')
 const root=wrap.attachShadow({mode:'open'})
 root.innerHTML="<style>\n*{box-sizing:border-box}:host{display:block;margin:0;background:white;color:#102944;font:16px/1.55 system-ui}main,header{max-width:1000px;margin:auto;padding:22px 5%}header{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #dce6ef;font-size:13px}strong{letter-spacing:2px}strong:before{content:'〽';color:#1463dc;font-size:24px}h1{font-size:clamp(29px,5vw,48px);line-height:1.1;letter-spacing:-.04em;margin:12px 0}p,small{color:#475e75}p{max-width:68ch}button,.button,a{display:inline-block;cursor:pointer;font:600 15px system-ui;padding:12px 16px;border-radius:9px;border:1px solid #c7d7e5;color:#114f9a;background:white;text-decoration:none}#rec{background:#125cca;color:white;border-color:#125cca}#rec.live{background:#a32736}button:disabled{opacity:.5}section{display:flex;gap:10px;flex-wrap:wrap;align-items:center}#status{min-height:30px;color:#1558a9;margin:13px 0}article{border-top:1px solid #dce6ef;padding:18px 0}h2{font-size:19px;margin:0 0 8px;overflow-wrap:anywhere}audio,canvas{display:block;width:100%;height:48px;margin:10px 0}small{display:block}b{color:#08705e}.bad{color:#a13d18}footer{border-top:1px solid #dce6ef;padding:18px 0}input{display:none}\nheader{gap:8px;flex-wrap:wrap}header button{font-size:13px}#privacy{font-size:14px}section .use{background:#145cca;color:#fff}button:focus-visible,a:focus-visible{outline:3px solid #ef8d2e}button:disabled{cursor:wait}</style>\n<header><strong>EARTHSOUND</strong><button id=\"back\" type=\"button\">Voltar ao estúdio</button></header>\n<main><h1 id=\"labtitle\">Referências vocais</h1><p>Cante a mesma frase em registros diferentes, sem forçar os agudos. Grave de 2 a 20 segundos por vez, sem acompanhamento. Ouça cada trecho antes de escolher.</p>\n<section><button id=\"rec\">Gravar voz</button><button id=\"pick\">Abrir áudios</button><input type=\"file\" id=\"files\" multiple accept=\"audio/*,.wav,.m4a,.aiff\"></section>\n<div id=\"status\" role=\"status\">Grave um trecho ou abra seus arquivos para comparar.</div><div id=\"takes\"></div>\n<p id=\"privacy\">Salve o que quiser guardar antes de sair. “Usar como guia” leva a melodia ao painel de canto. Só “Gerar canto” envia a guia para processamento. O timbre cadastrado permanece o mesmo.</p><footer><small>A triagem estima o nível e a frequência. A letra e a identidade da voz precisam de conferência por escuta.</small></footer></main>\n"
 modal.append(wrap)
 document.body.append(modal)
 
const $=id=>root.getElementById(id),say=s=>$('status').textContent=s
let count=0,recording,stream,timer,deadline
function stopPlayers(){root.querySelectorAll('audio').forEach(a=>a.pause())}
function inspect(x,r){
 let sum=0,n=0,peak=0,power=0
 for(const v of x){sum+=v;if(Math.abs(v)>=.999)n++}
 const mean=sum/x.length
 for(let i=0;i<x.length;i++){const v=x[i]-mean;power+=v*v;peak=Math.max(peak,Math.abs(v))}
 const rms=Math.sqrt(power/x.length),notes=[],stride=Math.max(1,Math.round(r/6000)),rate=r/stride
 const y=new Float32Array(Math.floor(x.length/stride))
 for(let i=0;i<y.length;i++){for(let j=0;j<stride;j++)y[i]+=(x[i*stride+j]-mean)/stride}
 const max=Math.ceil(rate/55),w=2*max
 for(let i=0;i+w+max<y.length;i+=Math.round(rate*.025)){
 let e=0;for(let k=0;k<w;k++)e+=y[i+k]**2
 if(e<w*.000001)continue
 let best=.72,lag=0
 for(let j=Math.floor(rate/1000);j<=max;j++){
 let ab=0,b=0;for(let k=0;k<w;k++){let t=y[i+k+j];ab+=y[i+k]*t;b+=t*t}
 let corr=2*ab/(e+b)
 if(corr>best){best=corr;lag=j}
 else if(lag&&best>.86&&corr<best-.02)break
 }
 if(lag)notes.push(rate/lag)
 }
 notes.sort((a,b)=>a-b)
 const warn=n>x.length*.001?'Saturação detectada. Reduza o ganho.':rms<.001?'Sinal muito baixo.':notes.length*.025<Math.max(.7,x.length/r*.25)?'Pouco som afinável. Confira o trecho.':''
 return {warn,hz:notes.length?Math.round(notes[notes.length>>1]):0,level:rms?Math.round(20*Math.log10(rms))+' dBFS':'silêncio'}
}
async function add(f){
 if(!f.size||f.size>24e6)throw Error('Escolha um arquivo de até 24 MB.')
 let buf
 try{buf=await new OfflineAudioContext(1,1,24000).decodeAudioData(await f.arrayBuffer())}catch{throw Error('Não foi possível abrir o áudio. Tente um WAV.')}
 if(buf.duration<2||buf.duration>20.1)throw Error('Use trechos de 2 a 20 segundos.')
 const x=new Float32Array(buf.length)
 for(let c=0;c<buf.numberOfChannels;c++){const v=buf.getChannelData(c);for(let i=0;i<x.length;i++)x[i]+=v[i]/buf.numberOfChannels}
 const info=inspect(x,buf.sampleRate),card=document.createElement('article'),url=URL.createObjectURL(f)
 function item(tag,s){const el=document.createElement(tag);el.textContent=s;card.append(el);return el}
 item('h2',++count+' · '+f.name)
 item('b',info.warn||'Pronto para ouvir').className=info.warn?'bad':''
 item('small',buf.duration.toFixed(2)+' s  ·  Nível médio '+info.level+(info.hz?'  ·  Frequência estimada '+info.hz+' Hz':''))
 const canvas=item('canvas','');canvas.width=900;canvas.height=48;const g=canvas.getContext('2d');g.fillStyle='#2571cf'
 for(let i=0;i<300;i++){let a=0;for(let j=Math.floor(i*x.length/300);j<(i+1)*x.length/300;j++)a=Math.max(a,Math.abs(x[j]));g.fillRect(i*3,24-23*a,2,1+46*a)}
 const player=item('audio','');player.controls=true;player.src=url;player.onplay=()=>root.querySelectorAll('audio').forEach(a=>{if(a!==player)a.pause()})
 const row=item('section',''),save=item('a','Salvar áudio'),del=item('button','Retirar da lista');row.append(save,del);save.href=url;save.download=f.name
 del.onclick=()=>{player.pause();URL.revokeObjectURL(url);card.remove();say('Trecho retirado da lista.')}
 if(!info.warn&&buf.duration<=20){const use=item('button','Usar como guia');use.className='use';use.onclick=()=>choose(f);row.prepend(use)}
 $('takes').prepend(card)
}
$('pick').onclick=()=>$('files').click()
$('files').onchange=async e=>{const files=[...e.target.files];e.target.value='';const errors=[];for(const f of files){try{await add(f)}catch(ex){errors.push(f.name+' · '+ex.message)}}say(errors.join(' / ')||'Trechos disponíveis para comparação.')}
function release(){clearInterval(timer);clearTimeout(deadline);stream?.getTracks().forEach(t=>t.stop());stream=null;recording=null;$('rec').className='';$('rec').textContent='Gravar voz';$('rec').disabled=false;$('pick').disabled=false}
$('rec').onclick=async()=>{
 if(recording){if(recording.state==='recording')recording.stop();return}
 stopPlayers();$('rec').disabled=true;$('pick').disabled=true
 try{
 stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:false,noiseSuppression:false,autoGainControl:false}})
 const m=recording=new MediaRecorder(stream),parts=[]
 m.ondataavailable=e=>parts.push(e.data)
 m.onstop=async()=>{if(m!==recording)return;release();const type=m.mimeType||parts[0]?.type||'audio/webm'
 try{await add(new File(parts,['Voz-'+Date.now()+(type.includes('mp4')?'.m4a':type.includes('ogg')?'.ogg':'.webm')],{type}));say('Trecho gravado. Ouça antes de salvar.')}catch(ex){say(ex.message)}}
 m.onerror=()=>{release();say('Gravação interrompida. Verifique o microfone.')}
 m.start();$('rec').disabled=false;$('rec').className='live';$('rec').textContent='Parar gravação';const start=Date.now();say('Gravando…');timer=setInterval(()=>say('Gravando · '+Math.floor((Date.now()-start)/1000)+' s'),500);deadline=setTimeout(()=>{if(m.state==='recording')m.stop()},19900)
 }catch{release();say('Microfone indisponível. Confira a permissão ou abra um arquivo.')}
}
window.addEventListener('pagehide',release)

 function closeLab(){
   if(recording||$('rec').disabled){say('Finalize a gravação antes de sair.');return false}
   stopPlayers();modal.close();return true
 }
 $('back').onclick=closeLab
 modal.oncancel=e=>{e.preventDefault();closeLab()}
 function choose(f){
   if(recording||$('rec').disabled){say('Finalize a gravação antes de escolher a guia.');return}
   const panel=[...document.querySelectorAll('dialog > div')].map(el=>el.shadowRoot).find(r=>r?.getElementById('words')&&r.getElementById('file'))
   if(!panel||typeof DataTransfer!=='function'){say('Salve o trecho e abra o arquivo em Cantar com minha voz.');return}
   const file=panel.getElementById('file'),mode=panel.getElementById('mode')
   if(file.closest('fieldset')?.disabled){say('Aguarde a conclusão do canto em andamento.');return}
   if(file.files.length&&!confirm('Substituir a guia selecionada no painel de canto?'))return
   try{
     const transfer=new DataTransfer()
     transfer.items.add(f)
     file.files=transfer.files
     if(!file.files.length)throw Error()
     mode.value='guide'
     mode.dispatchEvent(new Event('change'))
     closeLab()
     singer.click()
   }catch{say('Salve o trecho e selecione o arquivo no painel de canto.')}
 }
 const open=()=>{
    if(document.querySelector('dialog[open]'))return
    modal.showModal()
    modal.scrollTop=0
 }
 const button=document.createElement('button')
 button.type='button'
 button.textContent='Referências vocais'
 button.setAttribute('aria-haspopup','dialog')
 button.onclick=open
 shortcuts.append(button)
 const label=document.querySelector('#lobby .kicker')
 if(label)label.textContent='EARTH 83  /  ESTÚDIO 1.9.1'
 if(new URLSearchParams(location.search).get('teste')==='voz')open()
}
