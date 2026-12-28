import {macBridge} from './mac.mjs'
import * as Capture from './capture.mjs'
import * as Notes from './notes.mjs'
import * as Studio from './studio.mjs'
import * as A from './audio.mjs'
import * as E from './engine.mjs'
import * as DB from './store.mjs'
const $=id=>document.getElementById(id),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const val=id=>$(id).value,num=id=>+val(id),msg=s=>$('status').textContent=s,uid=()=>crypto.randomUUID?.()||Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
const act=fn=>async e=>{try{await fn(e)}catch(err){console.error(err);msg(err.message);if($('feedback'))$('feedback').textContent=err.message;if($('modal').open)$('modal').close()}}
const on=(id,fn)=>$(id).onclick=act(fn),change=(id,fn)=>$(id).onchange=act(fn)
const catalog=await (await fetch('/catalog.json')).json()
function empty(){return {title:'Sessão sem título',tracks:[],bpm:96,meter:'4/4',master:85,color:0,compress:false,marks:[],pads:Array(16).fill(null),pattern:Array.from({length:16},()=>[]),lyrics:'',brief:'',draft:'',voiceDraft:null,notes:'',a:0,b:8}}
let p=empty(),ti=0,ci=0,pos=0,tab='Voz',undo=[],redo=[],player,recording,token=0,locked=false
const T=()=>p.tracks[ti],C=()=>T()?.clips[ci],need=()=>{if(!C())throw Error('Selecione um clipe.');return C()}
const beat=()=>60/p.bpm*(p.meter.endsWith('/8')?.5:1),bar=()=>beat()*parseInt(p.meter),zoom=()=>num('zoom'),snap=x=>Math.max(0,$('snap').checked?Math.round(x*4/beat())*beat()/4:x)
const colors=['#be472e','#7052a3','#ae600e','#2764ad','#be4d78']
const clock=t=>String(Math.floor(Math.round(t*100)/6000)).padStart(2,'0')+':'+((Math.round(t*100)%6000)/100).toFixed(2).padStart(5,'0')
function persist(){
 const n=++token;$('saved').textContent='Salvando…'
 DB.save(p).then(()=>{if(n===token)$('saved').textContent='Salvo localmente'}).catch(e=>{msg('Falha ao salvar. Use Backup. '+e.message);$('saved').textContent='Não salvo'})
}
function before(live=false){
 if(!live)stop();undo.push(typeof structuredClone==='function'?structuredClone(p):JSON.parse(JSON.stringify(p)));if(undo.length>60)undo.shift();redo=[]
}
function commit(){draw();persist()}
function edit(fn){before();fn();commit()}
function history(from,to){if(!from.length)return;stop();to.push(p);p=from.pop();commit()}
on('undo',()=>history(undo,redo));on('redo',()=>history(redo,undo))
function download(blob,name){
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name.replace(/[\\/:*?"<>|]/g,'_');a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000)
}
function modal(title,html){$('body').innerHTML='<h2>'+esc(title)+'</h2>'+html;$('modal').showModal()}
on('close',()=>$('modal').close())
on('save',async()=>{await DB.save(p,uid());msg('Versão salva em Projetos.')})
on('backup',()=>download(DB.backup(p),p.title+'.earth'))
async function switchTo(next){
 if(recording||preparing)throw Error('Pare a gravação primeiro.')
 stop();if(A.end(p)||p.midiData||p.lyrics||p.notes||p.brief||p.marks.length||p.pads.some(Boolean))await DB.save(p,uid())
 mac.disconnect('Nova sessão. Conecte a pasta de tomadas se desejar.');p=next;ti=ci=pos=0;undo=[];redo=[];$('modal').close();commit();fit()
}
on('versions',async()=>{
 const all=(await DB.list()).filter(x=>x.key!=='draft').sort((a,b)=>b.time-a.time)
 modal('Projetos e versões','<div class="row"><button id="new">Nova sessão</button><button id="recover">Abrir backup .earth</button></div><p>Abra pelo título ou traga pistas de outra versão para o cursor. Os arquivos ficam neste navegador.</p><div class="row"><input id="search" placeholder="Buscar título, pista ou pasta"><label><input type="checkbox" id="stars"> Favoritos</label></div><div id="results"></div>')
 on('new',()=>switchTo(empty()));on('recover',()=>$('restore').click())
 function refresh(){
 $('results').replaceChildren()
 for(const x of all.filter(x=>(!$('stars').checked||x.favorite)&&[x.p.title,x.folder,...x.p.tracks.map(t=>t.name)].join(' ').toLowerCase().includes(val('search').toLowerCase()))){
 const row=document.createElement('div');row.className='row'
 function button(name,fn){const el=document.createElement('button');el.textContent=name;el.onclick=act(fn);row.append(el)}
 button(x.favorite?'★':'☆',async()=>{x.favorite=!x.favorite;await DB.metadata(x);refresh()})
 button((x.folder?x.folder+' / ':'')+x.p.title+' · '+new Date(x.time).toLocaleString('pt-BR'),async()=>switchTo(await DB.load(x.key)))
 button('Pasta',async()=>{const folder=prompt('Nome da pasta',x.folder||'');if(folder!==null){x.folder=folder.trim();await DB.metadata(x);refresh()}})
 if(x.p.tracks.length){
 const select=document.createElement('select')
 select.add(new Option('Todas as pistas','all'))
 x.p.tracks.forEach((t,i)=>select.add(new Option(t.name,i)))
 row.append(select)
 button('Trazer',async()=>{
 if(recording)throw Error('Encerre a gravação antes de trazer pistas.')
 const source=await DB.load(x.key)
 const tracks=select.value==='all'?source.tracks:[source.tracks[Number(select.value)]]
 const offset=pos
 for(const t of tracks){t.solo=false;t.group=0;t.compTrack=false;for(const c of t.clips)c.at+=offset;for(const point of t.auto)point[0]+=offset}
 $('modal').close();edit(()=>{ti=p.tracks.length;ci=0;p.tracks.push(...tracks)});fit();msg('Pistas adicionadas ao cursor. O projeto mantém seu BPM e seus grupos.')
 })
 }
 $('results').append(row)}
 }
 $('search').oninput=refresh;$('stars').onchange=refresh;refresh()
})
change('restore',async()=>{const file=$('restore').files[0];$('restore').value='';if(file)await switchTo(await DB.load(null,file))})
function add(name,blob,b,at=pos,mute=false){
 const id=uid();A.buffers.set(id,b);A.blobs.set(id,blob)
 const t=A.track(name);t.mute=mute;t.clips.push(A.clip(id,name,at));ti=p.tracks.push(t)-1;ci=0
}
async function importFiles(files,at=pos){
 const items=[],errors=[];if(locked)return;locked=true;document.querySelector("main").inert=true
 for(const f of files){try{msg('Lendo '+f.name);items.push([f.name,f,await A.decode(f)])}catch(e){errors.push(f.name)}}
 locked=false;document.querySelector("main").inert=false;if(items.length)edit(()=>{for(const x of items)add(...x,at)})
 fit();msg(items.length+' pista(s) adicionada(s). '+(errors.length?'Falha ao decodificar '+errors.join(', '):''))
}
on('import',()=>$('audio').click())
change('audio',()=>{const f=[...$('audio').files];$('audio').value='';return importFiles(f)})
window.ondragover=e=>e.preventDefault();window.ondrop=act(e=>{e.preventDefault();if(!locked)return importFiles([...e.dataTransfer.files])})
on('blank',()=>edit(()=>{ti=p.tracks.push(A.track('Pista '+(p.tracks.length+1)))-1;ci=0}))
on('mark',()=>{const name=prompt('Nome da seção ou comentário');if(name)edit(()=>{p.marks.push({name,at:pos});p.marks.sort((a,b)=>a.at-b.at)})})
for(const [id,k,min,max] of [['bpm','bpm',30,300],['start','a',0,7200],['end','b',0,7200],['meter','meter'],['title','title']])change(id,()=>edit(()=>p[k]=min==null?val(id):Math.max(min,Math.min(max,num(id)))))
on('A',()=>edit(()=>p.a=pos));on('B',()=>edit(()=>p.b=pos))
function ab(){if(p.b<=p.a)throw Error('Defina B depois de A.')}
on('cut',()=>{const c=need(),l=A.section(c,0,pos),r=A.section(c,pos,Infinity);if(!l||!r)throw Error('Clique na régua dentro do clipe.');edit(()=>{T().clips.splice(ci,1,l,r);ci++})})
on('trim',()=>{ab();const c=A.section(need(),p.a,p.b);if(!c)throw Error('Intervalo fora do clipe.');edit(()=>T().clips[ci]=c)})
on('dup',()=>{const c=need();edit(()=>ci=T().clips.push({...c,at:c.at+c.len})-1)})
on('reverse',()=>{const c=need();edit(()=>c.rev=!c.rev)})
on('remove',()=>{need();edit(()=>T().clips.splice(ci,1))})
function fit(){$('zoom').value=Math.max(2,($('scroll').clientWidth-200)/Math.max(10,A.end(p)));timeline()}
on('fit',fit);$('zoom').oninput=timeline
function wave(canvas,c,color){
 const x=A.buffers.get(c.id).getChannelData(0),w=canvas.width=Math.min(6000,Math.max(2,Math.round(zoom()*c.len))),d=canvas.getContext('2d')
 canvas.height=54;d.fillStyle=color
 const stride=c.len*c.speed*A.rate/w,off=Math.round(c.off*A.rate)
 for(let i=0;i<w;i++){
 let lo=0,hi=0;for(let j=Math.floor(i*stride);j<(i+1)*stride;j+=Math.max(1,Math.floor(stride/120))){
 const v=x[off+j]||0;lo=Math.min(lo,v);hi=Math.max(hi,v)}
 d.fillRect(c.rev?w-1-i:i,27-26*hi,1,Math.max(1,(hi-lo)*26))}
}
function timeline(){
 const sheet=$('sheet'),z=zoom(),screen=$('scroll').clientWidth,w=Math.max(screen,174+z*Math.max(A.end(p)+4,30,p.b+1,pos+2,...p.marks.map(m=>m.at+3)))
 sheet.style.width=w+'px';sheet.style.setProperty('--screen',screen+'px');sheet.style.setProperty('--unit',bar()*z+'px')
 let html='<div class="ruler"><div class="head">COMPASSO　/　TEMPO</div>'
 for(let i=0;i*bar()*z<w-174;i+=Math.ceil(84/(bar()*z)))html+='<span style="left:'+(176+i*bar()*z)+'px">'+(i+1)+' · '+clock(i*bar()).slice(0,5)+'</span>'
 p.marks.forEach(m=>html+='<b style="left:'+(174+m.at*z)+'px">⚑ '+esc(m.name)+'</b>')
 html+='</div><div id="range" style="left:'+(174+p.a*z)+'px;width:'+Math.max(0,(p.b-p.a)*z)+'px"></div>'
 if(!p.tracks.length)html+='<div class="empty"><h2>O que você quer gravar?</h2>Use Gravar para cantar ou Adicionar áudio para trazer uma base.<p>WAV · MP3 · AIFF · AIFC · formatos do navegador</p></div>'
 p.tracks.forEach((t,i)=>{
 html+='<div class="lane" style="--c:'+colors[i%5]+'"><div class="head '+(ti===i?'active':'')+'"><div>'+String(i+1).padStart(2,'0')+'　'+esc(t.name)+'</div><button title="Silenciar" class="'+(t.mute?'on':'')+'">Mudo</button><button title="Solo" class="'+(t.solo?'on':'')+'">Só esta</button></div>'
 t.clips.forEach((c,j)=>html+='<div class="clip '+(i===ti&&j===ci?'selected':'')+'" style="left:'+(174+c.at*z)+'px;width:'+Math.max(5,z*c.len)+'px">'+esc(c.name)+'<canvas></canvas></div>')
 html+='</div>'})
 sheet.classList.toggle('noTracks',!p.tracks.length)
 sheet.innerHTML=html+'<div id="needle"></div>';needle()
 const at=e=>snap((e.clientX-sheet.getBoundingClientRect().left-174)/z)
 sheet.firstChild.onclick=e=>seek(at(e))
 sheet.querySelectorAll('.lane').forEach((lane,i)=>{
 const t=p.tracks[i]
 lane.onclick=e=>{if(e.target===lane)seek(at(e));ti=i;ci=0;draw()}
 lane.querySelectorAll('button').forEach((b,j)=>b.onclick=e=>{e.stopPropagation();const k=j?'solo':'mute';const resume=!!player;edit(()=>t[k]=!t[k]);if(resume)play()})
 lane.querySelectorAll('.clip').forEach((el,j)=>{
 const c=t.clips[j];wave(el.lastChild,c,colors[i%5])
 el.onclick=e=>e.stopPropagation()
 el.onpointerdown=e=>{
 e.stopPropagation();el.setPointerCapture(e.pointerId);const x=e.clientX;let dest=c.at
 el.onpointermove=m=>{if(Math.abs(m.clientX-x)>3){dest=snap(c.at+(m.clientX-x)/z);el.style.left=174+dest*z+'px'}}
 el.onpointerup=m=>{el.onpointermove=null;ti=i;ci=j
 if(dest!==c.at)edit(()=>c.at=dest);else{if(!player)pos=at(m);draw()}}
 }
 })
 })
}
function needle(){syncVideo();
 $('time').textContent=clock(pos);if($('needle'))$('needle').style.left=(174+pos*zoom())+'px'
 $('pulse').style.background=$('click').checked&&pos%beat()<.12?'#ad321d':''
}
function seek(x){const resume=!!player;stop();pos=x;needle();if(resume)play()}
on('home',()=>{stop();pos=0;$('scroll').scrollLeft=0;needle()})
function stop(){preview?.stop();preview=null;$('video').pause();
 if(player){clearTimeout(player.pulse);player.clickOut?.disconnect();player.mix.stop();player.meter.disconnect();player=null}
 $('play').textContent='▶ Ouvir';$('vu').value=0
}
function play(){
 if(preview)stop();if(player)return stop()
 let to=A.end(p);const loop=$('loop').checked
 if(loop){ab();to=p.b;if(pos<p.a||pos>=to)pos=p.a}else if(pos>=to)pos=0
 if(!to)throw Error('Importe ou grave áudio primeiro.')
 A.ctx.resume();const meter=A.ctx.createAnalyser(),now=A.ctx.currentTime+.03;meter.connect(A.ctx.destination)
 const session=player={mix:A.schedule(A.ctx,p,pos,to,now,meter),meter},initial=pos,data=new Float32Array(512)
 if(prefs.metronome&&p.pads[0]){
 const c=p.pads[0],sample=A.make(A.slice({...c,len:Math.min(.16,c.len)})),g=A.ctx.createGain()
 g.gain.value=.32;g.connect(A.ctx.destination);session.clickOut=g;let next=beat()*Math.ceil(initial/beat())
 function pulse(){
 if(player!==session)return
 while(next<to&&next-initial< A.ctx.currentTime-now+.25){
 const src=A.ctx.createBufferSource();src.buffer=sample;src.connect(g);src.start(now+next-initial);next+=beat()}
 session.pulse=setTimeout(pulse,75)
 }
 pulse()
 }
 $('play').textContent='Ⅱ Pausar'
 function tick(){
 if(player!==session)return
 pos=initial+Math.max(0,A.ctx.currentTime-now)
 if(pos>=to){stop();pos=loop?p.a:to;needle();if(loop)play();return}
 readMeters();meter.getFloatTimeDomainData(data);$('vu').value=Math.max(...data,-Math.min(...data));needle()
 const sc=$('scroll');if(pos*zoom()+184>sc.scrollLeft+sc.clientWidth||pos*zoom()<sc.scrollLeft)sc.scrollLeft=Math.max(0,pos*zoom()-30)
 requestAnimationFrame(tick)
 }
 tick()
}
on('play',play)
window.onkeydown=act(e=>{if($('modal').open||locked||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return
 if(e.code==='Space'){e.preventDefault();play()}
 if(e.ctrlKey&&['z','y','s'].includes(e.key)){e.preventDefault();$(({z:'undo',y:'redo',s:'save'})[e.key]).click()}})
function region(){
 const c=C();$('region').innerHTML=!c?'<small>Selecione um clipe para editar posição, ganho, velocidade e fades. Espaço toca ou pausa.</small>':'<div class="row"><b>'+clock(c.len)+'</b>'+[['at','Início (s)',0,7200],['gain','Ganho %',0,300],['speed','Velocidade ×',.25,4],['fi','Entrada (s)',0,c.len],['fo','Saída (s)',0,c.len]].map(([k,label,min,max])=>'<label>'+label+' <input id="c'+k+'" type="number" min="'+min+'" max="'+max+'" step=".01" value="'+(+c[k].toFixed(3))+'"></label>').join('')+'<select id="move">'+p.tracks.map((t,i)=>'<option value="'+i+'" '+(i===ti?'selected':'')+'>'+esc(t.name)+'</option>').join('')+'</select></div>'
 if(!c)return
 for(const k of ['at','gain','speed','fi','fo'])change('c'+k,e=>edit(()=>{
 const v=Math.max(+e.target.min,Math.min(+e.target.max,+e.target.value))
 if(k==='speed')c.len*=c.speed/v;c[k]=v}))
 change('move',()=>edit(()=>{T().clips.splice(ci,1);ti=num('move');ci=T().clips.push(c)-1}))
}
function arrange(){
 const panel=$('tools')
 panel.innerHTML='<div class="row"><button id="abClip">A–B no clipe</button><button id="cutAll">Dividir todas no cursor</button><button id="repeatAll">Repetir A–B</button><button id="removeAll">Excluir A–B e fechar espaço</button><button id="blankAll">Inserir pausa de B − A</button></div><p>Editar uma seção desloca o áudio, marcadores e pontos de volume em todas as pistas. A letra, o MIDI e o vídeo externo mantêm suas posições. Desfaça com Ctrl Z.</p><div class="row" id="regions"></div>'
 const duration=A.end(p)
 for(const [i,m] of p.marks.entries()){
 const b=document.createElement('button');b.textContent=clock(m.at)+' · '+m.name
 b.onclick=()=>edit(()=>{p.a=m.at;p.b=p.marks.slice(i+1).find(x=>x.at>m.at)?.at||Math.max(m.at,duration);pos=p.a})
 $('regions').append(b)
 }
 on('abClip',()=>{const c=need();edit(()=>{p.a=c.at;p.b=c.at+c.len;pos=p.a})})
 on('cutAll',()=>edit(()=>{
 for(const t of p.tracks)t.clips=t.clips.flatMap(c=>pos>c.at+.001&&pos<c.at+c.len-.001?[A.section(c,0,pos),A.section(c,pos,Infinity)]:[c])
 }))
 function splice(mode){
 ab()
 const a=p.a,b=p.b,delta=b-a
 if(a>duration||mode!=='pause'&&b>duration+.00001)throw Error('Selecione uma seção dentro da sessão.')
 if(mode!=='remove'&&duration+delta>7200)throw Error('A linha do tempo aceita até duas horas.')
 const segments=mode==='repeat'?[[0,b,0],[a,b,delta],[b,Infinity,delta]]:mode==='remove'?[[0,a,0],[b,Infinity,-delta]]:[[0,a,0],[a,Infinity,delta]]
 const points=xs=>segments.flatMap(([l,r,offset])=>xs.filter(([t])=>t>=l&&t<r).map(([t,v])=>[t+offset,v]))
 const tracks=p.tracks.map(t=>{
 const clips=segments.flatMap(([l,r,offset])=>t.clips.map(c=>A.section(c,l,r)).filter(Boolean).map(c=>({...c,at:c.at+offset})))
 if(clips.length>3000)throw Error('A operação excede 3.000 clipes em uma pista.')
 return {...t,clips,auto:points(t.auto)}
 })
 edit(()=>{
 p.tracks=tracks;p.marks=points(p.marks.map(m=>[m.at,m])).map(([at,m])=>({...m,at}))
 if(mode==='repeat'){p.a=b;p.b=b+delta}
 if(mode==='remove')p.b=a
 pos=p.a;ci=0
 })
 }
 on('repeatAll',()=>splice('repeat'));on('removeAll',()=>splice('remove'));on('blankAll',()=>splice('pause'))
}

function consolePanel(){
 const parent=$('tools')
 parent.innerHTML='<div class="row"><b>Mesa de mixagem</b><span class="fill"></span><button id="clearSolo">Limpar solos</button><button id="copyfx">Copiar efeitos da seleção</button><button id="pastefx">Colar efeitos</button></div><div class="desk" id="desk"></div><p>Os quatro grupos têm volume, panorama e compressão próprios. A exportação de pistas individuais ignora o grupo e o master.</p>'
 const labels=['Vozes','Instrumentos','Ritmo','Ambiência']
 const groups=p.groups||labels.map(name=>({name,pan:0,vol:100,comp:0}))
 function groupEdit(fn){if(!p.groups)p.groups=groups;fn()}
 on('clearSolo',()=>edit(()=>p.tracks.forEach(t=>t.solo=false)))
 on('copyfx',()=>{if(!T())return;fxCache=Object.fromEntries(['hp','bass','mid','treble','comp','echo','room','bypass'].map(k=>[k,T()[k]]));msg('Efeitos copiados. Selecione a pista de destino.')})
 on('pastefx',()=>{if(T()&&fxCache)edit(()=>Object.assign(T(),fxCache))})
 function strip(t,i,group){
 const el=document.createElement('div');el.className='strip'+(group?' bus':ti===i?' current':'')
 el.innerHTML='<button class="stripname">'+esc(t.name)+'</button><meter min="0" max="1" value="0" id="'+(group?'bus':'meter')+i+'"></meter>'
 if(!group){
 el.firstChild.onclick=()=>{ti=i;ci=0;draw()}
 const select=document.createElement('select')
 select.add(new Option('Master',0));groups.forEach((g,j)=>select.add(new Option(g.name,j+1)))
 select.value=t.group||0;select.onchange=()=>edit(()=>t.group=+select.value);el.append(select)
 }else el.firstChild.disabled=true
 for(const [k,label,min,max] of [['vol','Volume',0,160],['pan','Esq. / Dir.',-100,100],...(group?[['comp','Compr.',0,40]]:[])]){
 const row=document.createElement('label')
 row.innerHTML=label+' <small>'+t[k]+'</small><input aria-label="'+label+'" type="range" min="'+min+'" max="'+max+'" value="'+t[k]+'">'
 const control=row.lastChild
 let changing=false
 control.oninput=()=>{
 if(!changing){before(true);changing=true}
 groupEdit(()=>t[k]=+control.value);row.querySelector('small').textContent=t[k]
 const node=(group?player?.mix.buses[i]:player?.mix.nodes[i])?.[k]
 if(node&&k!=='comp')node[k==='vol'?'gain':'pan'].setTargetAtTime(t[k]/100,A.ctx.currentTime,.01)
 if(!group&&i===ti){$('s'+k).value=t[k];$('s'+k+'v').textContent=t[k]}
 }
 control.onchange=()=>{changing=false;persist();if(k==='comp'&&player){stop();play()}}
 el.append(row)
 }
 if(!group)for(const k of ['mute','solo']){
 const button=document.createElement('button');button.textContent=k==='mute'?'M':'S';button.className=t[k]?'on':''
 button.onclick=()=>{const resume=!!player;edit(()=>t[k]=!t[k]);if(resume)play()};el.append(button)}
 $('desk').append(el)
 }
 p.tracks.forEach((t,i)=>strip(t,i,false));groups.forEach((g,i)=>strip(g,i,true))
}
var fxCache
function readMeters(){
 if(tab!=='Mesa'||!player)return
 for(const [list,prefix] of [[player.mix.nodes,'meter'],[player.mix.buses,'bus']])list.forEach((n,i)=>{
 const m=$(prefix+i);if(!m)return
 n.tap.getFloatTimeDomainData(n.data);let peak=0;for(const f of n.data)peak=Math.max(peak,Math.abs(f));m.value=peak})
}

function confirmRemoveTrack(index,label){
 const track=p.tracks[index]
 if(!track||recording||preparing||locked||$('modal').open)return
 const title=label||track.name||'Sem nome'
 const idLabel='Pista '+(index+1)+' · '+title
 const detail=track.clips.length>1?'Os '+track.clips.length+' trechos desta pista serão retirados da música.':'Ela será retirada desta música.'
 stop()
 modal('Excluir esta pista?', '<p style="overflow-wrap:anywhere;font-size:17px;font-weight:650">'+esc(idLabel)+'</p><p>'+detail+' A letra, as outras pistas e o arquivo original ficam intactos.</p><p>Você pode desfazer antes de sair do projeto ou recarregar a página.</p><div class="row"><button id="keepTrack" autofocus>Cancelar</button><button id="removeTrackNow" style="background:#ad3026;color:white;border-color:#ad3026">Excluir pista</button></div>')
 $('keepTrack').focus()
 on('keepTrack',()=>$('modal').close())
 on('removeTrackNow',()=>{
 $('modal').close()
 if(p.tracks[index]!==track||recording||preparing||locked)return
 edit(()=>{
 p.tracks.splice(index,1)
 if(ti>index)ti--
 else if(ti===index)ci=0
 pos=Math.min(pos,A.end(p))
 })
 msg('Pista excluída. Use Desfazer para recuperar.')
 const undoButton=document.body.classList.contains('atelier')?$('backStep'):$('undo')
 if(undoButton){undoButton.disabled=false;undoButton.focus({preventScroll:true})}
 })
}
function mixer(){
 const t=T(),box=$('inspector'),sliders=[]
 function slider(obj,k,label,min,max){
 const id='s'+k;sliders.push({obj,k,id})
 return '<label>'+label+' <input type="range" id="'+id+'" min="'+min+'" max="'+max+'" value="'+obj[k]+'"><small id="'+id+'v">'+obj[k]+'</small></label>'
 }
 box.innerHTML='<h2>Volume e efeitos</h2>'+(t?'<input id="name" value="'+esc(t.name)+'" aria-label="Nome da pista">'+slider(t,'vol','Volume',0,160)+slider(t,'pan','Pan',-100,100)+'<hr><select id="fx"><option value="">Ajustes de efeitos</option><option>Voz próxima</option><option>Voz suave</option><option>Baixo definido</option><option>Espaço amplo</option><option>Limpar efeitos</option></select><div class="row"><b>Efeitos</b><span class="fill"></span><button id="bypass">'+(t.bypass?'Ativar':'Suspender')+'</button></div>'+[['hp','Corte Hz',0,400],['bass','Grave',-15,15],['mid','Médio',-15,15],['treble','Agudo',-15,15],['comp','Compr.',0,40],['echo','Eco',0,65],['room','Sala',0,50]].map(x=>slider(t,...x)).join('')+'<div class="row"><button id="balance">Nivelar pistas</button><button id="del" class="red">Excluir pista</button></div>':'<p>Controles de cada pista aparecem aqui após a importação.</p>')+'<h3>Som final</h3>'+slider(p,'master','Saída',0,135)+slider(p,'color','Brilho',-8,8)+'<label>Compressor geral <input type="checkbox" id="compress" '+(p.compress?'checked':'')+'></label><hr><p>44,1 kHz · Estéreo<br>O backup inclui as fontes de áudio. Guarde uma cópia fora do navegador.</p>'
 for(const {obj,k,id} of sliders){
 let changing=false
 $(id).oninput=()=>{if(!changing){before(true);changing=true}
 obj[k]=num(id);$(id+'v').textContent=obj[k]
 const node=player?.mix.nodes[ti]?.[k];if(node)node[k==='vol'?'gain':'pan'].setTargetAtTime(obj[k]/100,A.ctx.currentTime,.01)}
 change(id,()=>{changing=false;persist();if(player&&!['vol','pan'].includes(k)){stop();play()}})
 }
 change('compress',()=>edit(()=>p.compress=!p.compress))
 if(!t)return
 change('fx',()=>{const values=[[75,0,1,2,14,0,4],[68,1,-1,-2,17,0,6],[32,3,2,-1,18,0,0],[50,0,0,1,10,15,19],[0,0,0,0,0,0,0]][$('fx').selectedIndex-1]
 if(values)edit(()=>{t.bypass=false;['hp','bass','mid','treble','comp','echo','room'].forEach((k,i)=>t[k]=values[i])})})
 change('name',()=>edit(()=>t.name=val('name')));on('bypass',()=>edit(()=>t.bypass=!t.bypass))
 on('del',()=>confirmRemoveTrack(ti))
 on('balance',()=>edit(()=>{for(const t of p.tracks){
 let sum=0,n=0;for(const c of t.clips){const x=A.slice(c)[0];for(let i=0;i<x.length;i+=16){sum+=(x[i]*c.gain/100)**2;n++}}
 if(sum)t.vol=Math.max(1,Math.min(150,Math.round(10/Math.sqrt(sum/n)/Math.sqrt(Math.max(1,p.tracks.length)))))}
 msg('Volumes estimados pelo RMS do primeiro canal. Confira de ouvido.') }))
}
function draw(){
 ti=Math.max(0,Math.min(p.tracks.length-1,ti));ci=Math.max(0,Math.min((T()?.clips.length||0)-1,ci))
 for(const [id,k] of Object.entries({title:'title',bpm:'bpm',meter:'meter',start:'a',end:'b'}))$(id).value=p[k]
 $('undo').disabled=!undo.length;$('redo').disabled=!redo.length
 timeline();region();mixer();tools()
}
async function job(label,fn){
 if(locked||recording||preparing)throw Error('Conclua a operação atual.')
 stop();locked=true;E.begin();modal(label,'<p id="progress">Processando neste computador…</p>');$('close').textContent='Cancelar'
 const cancel=()=>E.cancel();$('modal').addEventListener('cancel',cancel);$('close').onclick=cancel
 try{await fn(x=>$('progress').textContent=typeof x==='number'?x+'%':x)}
 finally{locked=false;$('modal').removeEventListener('cancel',cancel);$('modal').close();$('close').textContent='Fechar ×';on('close',()=>$('modal').close())}
}
const prefs={root:-1,amount:85,minor:false,clean:false,third:false,space:false,align:false,pcm:true,monitor:false,metronome:false,back:true,delay:0,count:0}
function field(id,label){return '<label><input id="'+id+'" type="checkbox" '+(prefs[id]?'checked':'')+'> '+label+'</label>'}
function bindPrefs(){for(const id in prefs)if($(id))change(id,()=>prefs[id]=$(id).type==='checkbox'?$(id).checked:num(id))}
async function model(name){
 const r=await fetch('/'+name);if(!r.ok)throw Error('Modelo local ausente.')
 return new File([await r.blob()],name)
}
// Self-contained worker. Estimate a separate noise floor in each frequency band.
function reduceRoomNoise({samples,rate,depth},progress){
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
 const indices=[],out=new Float32Array(n)
 let peak=0
 for(let i=0;i+N<=n;i+=H){
  let p=0;for(let j=i;j<i+N;j+=4)p+=samples[j]*samples[j]
  peak=Math.max(p,peak);if(p>1e-10)indices.push({i,p})
 }
 if(indices.length<4)throw Error('Use uma gravação com pelo menos 0,1 segundo de som.')
 indices.sort((a,b)=>a.p-b.p)
 const count=Math.min(350,Math.max(3,Math.ceil(indices.length*.18))),floor=new Float64Array(K)
 function forward(offset){
  im.fill(0);for(let i=0;i<N;i++)re[i]=(samples[offset+i]||0)*win[i]
  fft(-1)
 }
 for(let j=0;j<count;j++){
  forward(indices[Math.floor(j*Math.max(count,indices.length*.18)/count)].i)
  for(let k=0;k<K;k++)floor[k]+=(re[k]**2+im[k]**2)/count
 }
 const noPause=indices[count-1].p>peak*.09,raw=floor.slice()
 for(let k=0;k<K;k++){
  const neighborhood=raw.slice(Math.max(0,k-10),k+11).sort()
  const median=neighborhood[neighborhood.length>>1]
  if(noPause)floor[k]=Math.min(raw[k],1.7*median)
  else if(k>6)floor[k]=Math.min(raw[k],Math.max(7*median,raw[k]*.45))
 }
 const smoothed=new Float64Array(K).fill(1),gain=smoothed.slice(),min=10**(-depth/20)
 const over=1.1+depth*.045
 for(let f=0;f<frames;f++){
  if(!(f%35))progress(Math.round(f/frames*100))
  const offset=(f-3)*H;forward(offset)
  for(let k=0;k<K;k++){
   const power=re[k]**2+im[k]**2,noise=floor[k]+1e-16
   let target=Math.max(min,1-over*noise/(power+noise*.1))
   if(power>noise*12)target=Math.max(target,.97)
   if(k*rate/N<50)target*=Math.max(min,(k*rate/N/50)**2)
   smoothed[k]+=(target-smoothed[k])*(target>smoothed[k]?.87:.32)
  }
  for(let k=0;k<K;k++)gain[k]=.6*smoothed[k]+.2*(smoothed[k-1]??smoothed[k])+.2*(smoothed[k+1]??smoothed[k])
  for(let k=0;k<N;k++){let g=gain[Math.min(k,N-k)];re[k]*=g;im[k]*=g}
  fft(1)
  for(let j=Math.max(0,-offset);j<Math.min(N,n-offset);j++)out[offset+j]+=re[j]*win[j]/(1.5*N)
 }
 let max=0;for(let i=0;i<n;i++)max=Math.max(max,Math.abs(out[i]))
 if(max>.995)for(let i=0;i<n;i++)out[i]*=.995/max
 return {main:out,noPause}
}

// The same clip editor is used from the dashboard and the multitrack workspace.
function openVoiceLab(type){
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
 '<label class="labDepth">Intensidade <input type="range" id="labDepth" min="'+(isTune?10:4)+'" max="'+(isTune?100:30)+'" value="'+(isTune?85:16)+'"><output id="labAmount"></output></label>'+
 '<button class="hot" id="labRun">'+(isTune?'Afinar gravação':'Limpar ruído')+'</button><p role="status" id="labMessage">O áudio é processado neste dispositivo.</p>'+
 '<label>Ouvir a partir de <output id="labTime">00:00</output><input id="labSeek" type="range" min="0" step=".05" value="0" max="'+Math.max(0,c.len-.1)+'"></label>'+
 '<div class="row"><button id="labBefore">Ouvir original</button><button id="labAfter" disabled>Ouvir resultado</button><button id="labStop">Parar</button></div>'+
 '<p>Ao aplicar, a pista original fica silenciada e disponível no projeto. A edição pode ser desfeita.</p><button class="hot" id="labApply" disabled>Aplicar em nova pista</button></div>')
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

async function processVoice(split){
 const c=need(),t=T();if(c.speed!==1)throw Error('Retorne a velocidade a 1 para processar.')
 if(c.len>(split?300:600))throw Error('Apare uma cópia para até '+(split?5:10)+' minutos.')
 await job(split?'Separar instrumentos':'Tratar voz',async report=>{
 const [left,right=left]=A.slice(c),arr=[]
 let info=''
 if(split){
 let result
 if(Studio.local.split){
 const x=await Studio.processLocal('split',Studio.stereo(left,right),{},E.signal(),report)
 const n=left.length
 if(x.length!==n*8)throw Error('Saída de separação incompleta.')
 result=Array.from({length:4},(_,i)=>[x.subarray(i*2*n,(2*i+1)*n),x.subarray((2*i+1)*n,(2*i+2)*n)])
 }else result=await E.runEngine(E.separateEngine,{left,right,base:location.origin+E.enginePath,model:await model('demucs.onnx')},report)
 result.forEach((x,i)=>arr.push([['Voz','Bateria','Baixo','Outros'][i],A.make(x)]))
 info='Quatro grupos estimados. Pode haver vazamento entre pistas.'
 }else{
 const samples=left.map((v,i)=>(v+right[i])/2)
 if(prefs.align)E.alignPhrases(samples,p.bpm,A.rate)
 const r=await E.runEngine(E.vocalEngine,{...prefs,amount:prefs.amount/100,samples,rate:A.rate},report)
 arr.push(['Voz tratada',A.make([r.main])]);if(r.backing)arr.push(['Segunda voz',A.make([r.backing]),true])
 info='Voz detectada em '+r.voiced+'% · Correção média '+r.cents+' cents. Segunda voz inicia em silêncio quando criada.'
 }
 edit(()=>{t.mute=true;t.solo=false;for(const [name,b,m] of arr)add(name,A.wav(b),b,c.at,m);ti-=arr.length-1})
 msg(info+' Pista original silenciada por inteiro.')
 })
}
function voice(){
 $('tools').innerHTML='<div class="row"><select id="root">'+['Todas as notas','Dó','Dó ♯','Ré','Ré ♯','Mi','Fá','Fá ♯','Sol','Sol ♯','Lá','Lá ♯','Si'].map((s,i)=>'<option value="'+(i-1)+'">'+s+'</option>').join('')+'</select>'+field('minor','Escala menor')+'<label>Correção de afinação % <input type="number" min="0" max="100" id="amount"></label>'+field('clean','Atenuar pausas')+field('space','Som de sala')+field('third','Segunda voz')+field('align','Alinhar frases')+'</div><div class="row"><button class="hot" id="polish">Aplicar ajustes à voz</button><button id="split">Separar voz e instrumentos</button><button id="compare">Ouvir original</button></div><p>Para afinar, escolha um trecho só com sua voz. Os ajustes criam novas pistas e silenciam a original. Separar instrumentos pode levar alguns minutos.</p>'
 if(document.body.classList.contains('simple')){
 const row=$('root').parentElement,more=document.createElement('details')
 more.innerHTML='<summary>Escolher tom e escala</summary>'
 more.append($('root'),$('minor').parentElement)
 row.after(more)
 const tip=document.createElement('p')
 tip.textContent='O Afinador mostra a nota ao vivo. Aqui você corrige uma gravação. Quanto maior a porcentagem, mais forte a correção.'
 row.before(tip)
 }
 $('root').value=prefs.root;$('amount').value=prefs.amount;bindPrefs()
 change('amount',()=>prefs.amount=$('amount').value=Math.max(0,Math.min(100,num('amount'))))
 on('polish',()=>processVoice(false));on('split',()=>processVoice(true));on('compare',()=>audition(need()))
}
let preview
function audition(c){
 if(preview){stop();return}stop();A.ctx.resume();preview=A.ctx.createBufferSource();preview.buffer=A.make(A.slice(c));preview.playbackRate.value=c.speed;preview.connect(A.ctx.destination);const node=preview;node.onended=()=>{if(node===preview)preview=null};preview.start()
}
function takes(){
 $('tools').innerHTML='<div class="row">'+field('pcm','WAV 32 float')+field('back','Ouvir sessão ao gravar')+field('metronome','Metrônomo com Pad 1')+field('monitor','Retorno ao vivo com fones')+'<label>Compensar ms <input type="number" id="delay" value="'+prefs.delay+'"></label><label>Contagem (s) <input type="number" min="0" max="15" id="count" value="'+prefs.count+'"></label></div><p>O afinador exibe a nota durante a gravação. WAV 32 float aceita até dez minutos por tomada. Use fones para evitar microfonia. Para montar uma interpretação, escolha um clipe, ajuste A e B e copie o trecho.</p><button id="comp">Copiar A–B para montagem</button>'
 bindPrefs()
 on('comp',()=>{ab();const c=A.section(need(),p.a,p.b);if(!c)throw Error('Intervalo fora do clipe.')
 edit(()=>{let t=p.tracks.find(x=>x.compTrack);if(!t){t={...A.track('Montagem'),compTrack:true};p.tracks.push(t)}
 t.clips=t.clips.flatMap(x=>[A.section(x,0,c.at),A.section(x,c.at+c.len,Infinity)].filter(Boolean));ci=t.clips.push(c)-1;ti=p.tracks.indexOf(t);t.solo=true})})
}
let preparing=false
const appleDesktop=/Macintosh/.test(navigator.userAgent)&&navigator.maxTouchPoints<2
let link=(()=>{
 const match=/^#entrada-mac=(\d{1,5})$/.exec(location.hash)
 if(!match||!window.opener||Number(match[1])>65535)return null
 const other=window.opener,origin='http://127.0.0.1:'+match[1]
 const state={ready:false,record:null}
 state.send=type=>{if(!other.closed)other.postMessage({earthmic:1,type},origin)}
 window.addEventListener('message',e=>{
 if(e.origin!==origin||e.source!==other||e.data?.earthmic!==1)return
 const {type,payload}=e.data
 if(type==='ready'){
 state.ready=true;preferMac('native');macUI('Conectado pelo conector anterior.');$('macOpen').textContent='Mac • ao vivo';$('rec').textContent='● Gravar no Mac'
 msg('Entrada do Mac conectada. Clique em Gravar no Mac.')
 }else if(state.record)state.record.receive(type,payload)
 })
 window.addEventListener('pagehide',()=>state.send('stop'))
 state.send('hello')
 return state
})()
const macEndpoint='http://127.0.0.1:48383'
const macKey='earthsound.mac.input.15'
let macChoice='',macFrame,macPoll,macWait=0,macHeartbeat=0,macLast=0,macText='',macBusy=false
try{macChoice=localStorage.getItem(macKey)||''}catch{}
function preferMac(v){macChoice=v;try{localStorage.setItem(macKey,v)}catch{}}
function usingMac(){return !!link?.ready && macChoice!=='browser' && (link.embedded?!!macFrame?.isConnected:!!window.opener&&!window.opener.closed)}
function needsMac(){return (appleDesktop||!!link||macChoice==='native')&&macChoice!=='browser'}
function macUI(note){
 if(note!==undefined)macText=note
 const connected=usingMac(),active=recording||preparing
 const title=connected?'Microfone do Mac ✓':macBusy?'Conectando Mac…':'Microfone do Mac'
 for(const id of ['macTransport','macDashboard','macOpen','macPanel']){
 const el=$(id);if(!el)continue
 el.textContent=title;el.disabled=!!active
 el.title=connected?'Entrada do Mac conectada. Clique para ver opções.':'Conecte o Mac sem sair da sua música.'
 el.classList.toggle('macOK',connected)
 }
 if($('macState'))$('macState').textContent=connected?'Mac conectado. Use Gravar ou Afinador.':macText||(macChoice==='browser'?'Entrada do navegador selecionada.':'Conecte o Mac para usar o microfone nesta aba.')
 if($('macStatus15'))$('macStatus15').textContent=macText
 if(!active)$('rec').textContent=connected?'● Gravar no Mac':'● Gravar'
}
function releaseMac(){
 clearTimeout(macPoll);clearInterval(macHeartbeat);macBusy=false
 if(link?.embedded){link.ready=false;link=null}
 macFrame?.remove();macFrame=null
}
function offlineMac(){
 if(link?.record)link.record.receive('error')
 releaseMac();macUI('Conector desligado. Clique em Microfone do Mac para reconectar.')
}
function findMac(ms){
 if(usingMac()||recording||preparing||link?.record)return
 releaseMac();macBusy=true;macWait=Date.now()+ms
 macUI('Procurando o conector nesta máquina…')
 function probe(){
 if(!macBusy||recording||preparing)return
 if(Date.now()>macWait){releaseMac();macUI('Conector desligado. Clique em Microfone do Mac para conectar ou abra Earthsound Microfone em Aplicativos.');return}
 macFrame?.remove()
 macFrame=document.createElement('iframe')
 macFrame.hidden=true;macFrame.title='Entrada local do Earthsound';macFrame.referrerPolicy='no-referrer'
 macFrame.src=macEndpoint+'/entrada'
 document.body.append(macFrame)
 macPoll=setTimeout(probe,ms>60000?2300:1100)
 }
 probe()
}
window.addEventListener('message',event=>{
 if(!macFrame||event.source!==macFrame.contentWindow||event.origin!==macEndpoint||event.data?.earthmic!==1)return
 const {type,payload}=event.data
 if(type==='ready'&&macBusy){
 if(recording||preparing||link?.record){releaseMac();return}
 clearTimeout(macPoll);macBusy=false;macLast=Date.now()
 link={embedded:true,ready:true,record:null,send(type){macFrame?.contentWindow?.postMessage({earthmic:1,type},macEndpoint)}}
 preferMac('native');macUI('Conectado nesta aba. O microfone fica desligado até você iniciar uma gravação ou teste.')
 if($('macStatus15')&&$('modal').open)$('modal').close()
 msg('Microfone do Mac conectado.')
 macHeartbeat=setInterval(()=>{
 if(!link?.embedded||link.record)return
 if(!macFrame?.isConnected){offlineMac();return}
 if(Date.now()-macLast>35000&&document.visibilityState==='visible'){offlineMac();return}
 link.send('ping')
 },7000)
 }else if(link?.embedded){
 macLast=Date.now()
 if(type==='offline'){offlineMac();return}
 if(link.record&&['started','audio','stopped','error'].includes(type))link.record.receive(type,payload)
 }
})
window.addEventListener('pagehide',()=>{if(link?.embedded)link.send('stop')})
function macShortcut(){
 if(!usingMac()&&macChoice==='native'&&!recording&&!preparing&&!locked&&!macBusy){
 macOptions();$('macLaunch')?.click()
 }else macOptions()
}
function manualMac(){
 releaseMac()
 const child=window.open(macEndpoint+'/janela','_blank','width=460,height=300')
 if(!child){macUI('Autorize a janela do conector e tente novamente.');return}
 macFrame={contentWindow:child,get isConnected(){return !child.closed},remove(){if(!child.closed)child.close()}}
 macBusy=true;macUI('Na janela local, clique em Conectar ao Earthsound e volte aqui.')
 macPoll=setTimeout(()=>{if(macBusy){releaseMac();macUI('Verifique se o Terminal do conector está aberto.')}},75000)
}
function macOptions(){
 if(locked||preparing||recording)return
 const ok=usingMac()
 modal('Microfone do Mac','<p id="macStatus15" role="status"></p>'+
 (ok?'':'<button class="hot" id="macLaunch">Conectar agora</button> <button id="macRetry">Já está aberto</button><p>Se o Chrome pedir acesso à rede local, ele serve para falar com o conector deste Mac. Se preferir usar uma janela local separada, abra o conector primeiro.</p><button id="localWindow">Conectar por janela local</button>')+
 '<p>Continue nesta aba. Se o navegador perguntar, escolha Abrir Earthsound Microfone. Deixe o Terminal aberto.</p>'+
 '<details '+(!ok&&macChoice!=='native'?'open':'')+'><summary>Primeiro uso neste Mac</summary><p>1. <a id="getMic15" href="https://www.grupoterrasan.com.br/earth-studio/Earthsound-Conectar-Mac.zip" download>Baixar instalador do Mac</a></p><p>2. Descompacte e abra <b>Instalar Earthsound Microfone.command</b>. No Catalina, se necessário, use Control + clique e Abrir. Confirme com Enter no Terminal.</p><p>3. Volte a esta janela. Se ainda não conectou, clique em Já está aberto. O antigo Earthsound-Mac.command não instala este atalho.</p></details>'+
 '<p><button id="chooseBrowser">Usar microfone do navegador</button></p><small>A preferência fica neste navegador. Para encerrar o conector, pressione Control + C no Terminal.</small>')
 macUI(ok?'Microfone do Mac conectado. Pode fechar esta janela.':macBusy?macText:'Se já instalou o novo conector, clique em Conectar agora.')
 if(!ok){
 on('macLaunch',()=>{preferMac('native');findMac(32000);location.href='earthsound-mic://connect'})
 on('localWindow',manualMac)
 on('macRetry',()=>{preferMac('native');findMac(12000)})
 }
 $('getMic15').onclick=()=>{preferMac('native');findMac(180000)}
 on('chooseBrowser',()=>{preferMac('browser');releaseMac();macUI('Usando o microfone do navegador.');$('modal').close()})
}
function initMacControl(){
 const macDevice=appleDesktop||link||macChoice==='native'
 if(!macDevice)return
 if(link)preferMac('native')
 for(const id of ['macDashboard','macTransport']){
 const btn=document.createElement('button');btn.id=id;btn.type='button'
 if(id==='macTransport')$('practice').before(btn);else $('experience').before(btn)
 btn.onclick=macShortcut
 }
 const status=document.createElement('div');status.id='macState';status.setAttribute('role','status');$('transport').after(status)
 $('macOpen').onclick=macShortcut
 macUI()
 if(!link&&macChoice==='native')findMac(2600)
}

function liveRecorder(src,listenOnly=false){
 const blocks=[]
 let frames=0,scheduled=0,timer,last=Date.now(),ended=false,stopping=false
 const finish=failed=>{
 if(ended)return
 ended=true;clearInterval(timer);link.record=null;rec.state='inactive';link.send('stop')
 if(otherClosed())link.ready=false;macLast=Date.now()
 const mono=new Float32Array(listenOnly?0:frames)
 let i=0
 for(const block of blocks){mono.set(block,i);i+=block.length}
 blocks.length=0
 rec.audio=[mono];rec.interrupted=failed;rec.onstop()
 }
 const otherClosed=()=>link?.embedded?!macFrame?.isConnected:!window.opener||window.opener.closed
 const rec={state:'inactive',native:true,start(){
 link.record=rec;rec.state='recording';link.send('start');last=Date.now()
 timer=setInterval(()=>{
 if(otherClosed()||Date.now()-last>(rec.started?8500:60000)){finish(true);return}
 link.send('alive')
 },1000)
 },stop(){if(stopping||ended)return;stopping=true;link.send('stop');$('rec').textContent='Finalizando…';setTimeout(()=>finish(true),3000)},
 receive(type,data){
 if(ended)return
 if(type==='started'){rec.started=true;last=Date.now();rec.onready();return}
 if(type==='stopped'||type==='error'){finish(type==='error');return}
 if(type!=='audio'||!(data instanceof ArrayBuffer)||data.byteLength%2||data.byteLength>2097152)return
 last=Date.now()
 const pcm=new Int16Array(data),x=Float32Array.from(pcm,v=>v/32768)
 if(!listenOnly)blocks.push(x);frames+=x.length
 const node=A.ctx.createBufferSource();node.buffer=A.make([x]);node.connect(src)
 const now=A.ctx.currentTime
 if(scheduled<now||scheduled>now+.5)scheduled=now+.06
 node.start(scheduled);scheduled+=x.length/A.rate
 if(frames>=A.rate*600)rec.stop()
 }}
 return rec
}
async function directInput(){
 const legacy=navigator.getUserMedia||navigator.webkitGetUserMedia||navigator.mozGetUserMedia
 const get=c=>navigator.mediaDevices?.getUserMedia?navigator.mediaDevices.getUserMedia(c):
 legacy?new Promise((ok,no)=>legacy.call(navigator,c,ok,no)):Promise.reject(Error('Entrada de áudio indisponível'))
 try{return await get({audio:{echoCancellation:false,noiseSuppression:false,autoGainControl:false}})}
 catch(e){if(['OverconstrainedError','ConstraintNotSatisfiedError','TypeError','NotSupportedError'].includes(e.name))return get({audio:true});throw e}
}
function micHelp(error){
 if(appleDesktop){macOptions();return}
 const reason=error.name==='NotAllowedError'?'O navegador não recebeu permissão para usar o microfone.':error.name==='NotFoundError'?'Não encontrei uma entrada de áudio.':'Não foi possível abrir o microfone.'
 modal('Entrada de voz','<p>'+reason+'</p><p>Abra o Earthsound no navegador principal, fora de aplicativos de mensagens. Autorize o microfone nas permissões do site e do sistema e feche outros aplicativos que estejam usando a entrada.</p><div class="row"><button id="again">Tentar novamente</button><button id="fromFile">Importar áudio</button></div>')
 on('again',()=>{$('modal').close();$('rec').click()})
 on('fromFile',()=>{$('modal').close();$('audio').click()})
}
function showNote(hz,c,n){
 const label=hz?['Dó','Dó♯','Ré','Ré♯','Mi','Fá','Fá♯','Sol','Sol♯','Lá','Lá♯','Si'][n%12]:'—'
 $('pitchNote').textContent=hz?label+(Math.floor(n/12)-1):label
 $('frequency').textContent=hz?hz.toFixed(1)+' Hz · '+(c>0?'+':'')+c+' cents':''
 $('pin').hidden=!hz
 $('pin').style.left=50+(c||0)+'%'
 $('instruction').textContent=!hz?'Cante uma nota ou toque uma corda':Math.abs(c)<=5?'✓ Afinado':c<0?'↑ Suba um pouco a nota':'↓ Baixe um pouco a nota'
 $('instruction').style.color=hz&&Math.abs(c)>5?'#a9341f':''
}
on('fastNoise',()=>openVoiceLab('noise'));on('fastTune',()=>openVoiceLab('pitch'));on('listen',()=>captureInput(true))
on('rec',()=>captureInput(false))
async function captureInput(listenOnly){
 if(recording){if(recording.state==='recording')recording.stop();return}
 if(locked||preparing)return
 if(needsMac()&&!usingMac()){macShortcut();return}
 preparing=true;macUI();$('listen').disabled=true;$('rec').disabled=true
 let stream,src,rec,endMeter,autoStop
 const viaMac=usingMac()
 const reset=()=>{
 $('tunerPanel').hidden=true;$('listen').textContent='Afinador ao vivo';$('listen').disabled=false;clearTimeout(autoStop);endMeter?.();$('vu').value=0;src?.disconnect()
 stream?.getTracks().forEach(t=>t.stop());recording=null;preparing=false;stop()
 $('rec').disabled=false;macUI()
 }
 try{
 stop();await A.ctx.resume()
 if(viaMac){
 src=A.ctx.createGain();rec=liveRecorder(src,listenOnly)
 }else{
 try{stream=await directInput()}catch(e){reset();micHelp(e);return}
 src=A.ctx.createMediaStreamSource(stream)
 if(listenOnly)rec={state:'inactive',start(){this.state='recording'},stop(){this.state='inactive';this.onstop()}}
 else if(prefs.pcm&&A.ctx.audioWorklet)try{rec=await Capture.pcm(A.ctx,src)}catch{}
 if(!rec&&typeof MediaRecorder==='function')try{rec=new MediaRecorder(stream)}catch{}
 if(!rec&&A.ctx.createScriptProcessor)rec=Capture.legacyPCM(A.ctx,src)
 if(!rec)throw Error('Gravação indisponível neste navegador. Use Importar áudio.')
 }
 const chunks=[],at=pos
 rec.ondataavailable=e=>{if(e.data?.size)chunks.push(e.data)}
 rec.onstop=act(async()=>{
 const project=p;reset()
 if(listenOnly){msg(rec.interrupted?'Conexão com o Mac interrompida.':'Afinador desligado. Nenhum áudio foi salvo.');return}
 if(rec.audio&&!rec.audio[0].length)throw Error(viaMac?'Sem áudio do Mac. Confira a permissão do microfone para o Terminal e abra o conector de novo.':'Tomada vazia. Confira a entrada de áudio.')
 const mime=rec.mimeType||chunks[0]?.type||'audio/webm'
 const blob=rec.audio?A.floatWav(A.make(rec.audio)):new Blob(chunks,{type:mime})
 const ext=rec.audio?'wav':mime.includes('mp4')?'m4a':mime.includes('ogg')?'ogg':'webm'
 const name=(viaMac?'Mac · ':'')+'Tomada '+(p.tracks.length+1)+'.'+ext
 let b
 try{b=rec.audio?A.make(rec.audio):await A.decode(blob)}catch(e){download(blob,name);throw Error('Não consegui decodificar a gravação. Salvei o arquivo original.')}
 if(project!==p){download(blob,name);return}
 pos=at;edit(()=>add(name,blob,b,Math.max(0,at-prefs.delay/1000)));fit()
 msg((rec.interrupted?'Conexão interrompida. Parte recebida salva. ':'Tomada adicionada. ')+clock(b.duration))
 })
 const startBacking=()=>{
 if(!listenOnly&&prefs.back&&A.end(p)>at){$('loop').checked=false;play()}
 }
 rec.onready=startBacking
 for(let i=listenOnly?0:Math.min(15,prefs.count);i>0;i--){msg('Gravação em '+i);await new Promise(r=>setTimeout(r,1000))}
 if(!listenOnly&&prefs.monitor)src.connect(A.ctx.destination)
 rec.start();recording=rec;preparing=false;$('rec').disabled=false;$('rec').textContent='■ Encerrar'
 $('tunerPanel').hidden=false;showNote(0)
 $('sourceHint').textContent=(viaMac?'Mac':'Microfone')+(listenOnly?' · Sem gravar':' · Gravando')
 if(listenOnly){$('listen').disabled=false;$('listen').textContent='Parar afinador';$('rec').disabled=true;$('rec').textContent=viaMac?'● Gravar no Mac':'● Gravar'}
 if(!viaMac)startBacking()
 if(stream)for(const track of stream.getAudioTracks())track.onended=()=>{if(recording===rec&&rec.state==='recording')rec.stop()}
 autoStop=setTimeout(()=>{if(recording===rec&&rec.state==='recording')rec.stop()},600000)
 msg(viaMac?'Autorizando microfone do Mac…':'Gravando…')
 endMeter=Capture.tuner(A.ctx,src,(elapsed,name,peak,hz,c,n)=>{
 if(viaMac&&!rec.started)return
 showNote(hz,c,n);if(listenOnly){$('vu').value=peak;msg('Afinador ligado. Para gravar, pare o afinador primeiro.');return}
 const db=(20*Math.log10(Math.max(peak,.00001))).toFixed(1)
 if(!player){$('vu').value=peak;$('time').textContent=clock(elapsed)}
 msg((peak>=.995?'⚠ Pico alto · ':'● ')+clock(elapsed)+' · '+(viaMac?'Mac ao vivo':typeof MediaRecorder==='function'&&rec instanceof MediaRecorder?'Formato do navegador':'PCM 32 float')+' · '+db+' dBFS · '+name)
 })
 }catch(e){if(viaMac)link.send('stop');reset();throw e}
}
window.addEventListener('pagehide',()=>{if(recording?.state==='recording')recording.stop()})

function writer(){
 $('tools').innerHTML='<div class="row"><select id="catalog"><option value="">Catálogo EARTH 83 · 36 títulos</option>'+catalog.map(x=>'<option>'+esc(x)+'</option>').join('')+'</select><button id="useTitle">Usar título</button><button id="txt">Baixar TXT</button></div><textarea id="lyrics" rows="6" placeholder="Sua letra original"></textarea><textarea id="brief" rows="2" placeholder="Tema da letra ou pergunta sobre a sessão"></textarea><div class="row"><button id="write">Rascunho local</button><button id="ask">Consultar assistente</button><button id="insert">Acrescentar à letra</button></div><textarea id="draft" rows="4" placeholder="Resposta do Qwen local, sujeita a erros. A letra acima fica preservada."></textarea>'
 for(const id of ['lyrics','brief','draft']){$(id).value=p[id];$(id).oninput=()=>{p[id]=val(id);persist()}}
 on('useTitle',()=>{if(val('catalog'))edit(()=>p.title=val('catalog'))})
 on('txt',()=>download(new Blob([p.lyrics]),p.title+'.txt'));on('insert',()=>edit(()=>p.lyrics+='\n'+p.draft))
 for(const id of ['write','ask'])on(id,()=>job('Qwen · processamento local',async report=>{
 if(!p.brief.trim())throw Error('Escreva um tema ou uma pergunta.')
 const task=id==='write'?'Escreva somente uma letra original curta dividida em seções.':'Ajude com edição de áudio. Apenas texto. Projeto '+p.title+', '+p.bpm+' BPM, pistas '+p.tracks.map(t=>t.name).join(', ').slice(0,250)
 const result=await E.inferText(await model('qwen.gguf'),task,p.brief,report)
 edit(()=>p.draft=result)
 }))
}
function auto(){
 const t=T();if(!t){$('tools').textContent='Adicione uma pista.';return}
 $('tools').innerHTML='<p>O ganho varia linearmente entre pontos e multiplica o volume da pista.</p><label>Ganho % <input id="level" type="number" value="100"></label> <button id="point">Marcar no cursor</button><div class="row">'+t.auto.map(([x,v],i)=>'<button id="pt'+i+'">'+clock(x)+' · '+v+'% ×</button>').join('')+'</div>'
 on('point',()=>edit(()=>{t.auto=t.auto.filter(([x])=>Math.abs(pos-x)>.001);t.auto.push([pos,Math.min(200,Math.max(0,num('level')))]);t.auto.sort((a,b)=>a[0]-b[0])}))
 t.auto.forEach((_,i)=>on('pt'+i,()=>edit(()=>t.auto.splice(i,1))))
}
function pads(){
 $('tools').innerHTML='<p>Escolha um clipe e atribua a um pad. Clique no pad para ouvir. A grade coloca suas amostras em 16 passos de um compasso.</p><div class="row"><select id="slot">'+p.pads.map((_,i)=>'<option value="'+i+'">Pad '+(i+1)+'</option>').join('')+'</select><button id="assign">Vincular clipe</button><button id="pattern">Inserir no cursor</button><button id="midi">Conectar pads MIDI</button></div><div class="pads">'+p.pads.map((c,i)=>'<button id="pad'+i+'">'+(i+1)+' · '+esc(c?.name||'Livre')+'</button>').join('')+'</div><div class="scrollbox"><div class="grid" id="steps"></div></div>'
 on('assign',()=>{const c=need();edit(()=>p.pads[num('slot')]={...c})})
 p.pads.forEach((c,i)=>{
 if(!c)return
 on('pad'+i,()=>audition(c))
 const label=document.createElement('small');label.textContent='Pad '+(i+1);$('steps').append(label)
 for(let j=0;j<16;j++){
 const b=document.createElement('button');b.textContent=j+1;const row=p.pattern[i];b.className=row.includes(j)?'on':''
 b.onclick=()=>edit(()=>row.includes(j)?row.splice(row.indexOf(j),1):row.push(j));$('steps').append(b)}
 })
 on('pattern',()=>{const clips=p.pads.flatMap((c,i)=>c?p.pattern[i].map(j=>({...c,at:pos+j*bar()/16})):[])
 if(!clips.length)throw Error('Marque os passos desejados.')
 edit(()=>{ti=p.tracks.push({...A.track('Amostras'),clips})-1;ci=0})})
 on('midi',async()=>{const inputs=[...(await navigator.requestMIDIAccess()).inputs.values()]
 for(const input of inputs)input.onmidimessage=({data:[type,n,v]})=>{if((type&240)===144&&v&&p.pads[n-36])audition(p.pads[n-36])}
 msg(inputs.length+' entrada(s) MIDI · notas 36 a 51')})
}
function notes(){
 $('tools').innerHTML='<textarea id="notes" rows="4" placeholder="Créditos, referências, versão, instrumento e orientações de interpretação"></textarea><div id="markers"></div>'
 $('notes').value=p.notes;$('notes').oninput=()=>{p.notes=val('notes');persist()}
 p.marks.forEach((m,i)=>{const b=document.createElement('button');b.textContent=clock(m.at)+' '+m.name;b.onclick=()=>seek(m.at);const d=document.createElement('button');d.textContent='×';d.onclick=()=>edit(()=>p.marks.splice(i,1));$('markers').append(b,d)})
}
function tools(){
 document.body.classList.toggle('editing',['Edição','Arranjo'].includes(tab))
 const tabs={'Voz':voice,'Mac':mac.render,'Mesa':consolePanel,'Estúdio':studioPanel,'Arranjo':arrange,'Master':masterPanel,'Tomadas':takes,'Automação':auto,'Pads':pads,'MIDI':()=>Notes.panel({p,edit,download,$,on,change,num,val,esc}),'Letras e IA':writer,'Edição':actions,'Vídeo':videoPanel,'Notas':notes,'Ajuda':help}
 $('tabs').replaceChildren()
 const groups=[
 ['Gravar e cantar',{Voz:'Ajustar voz',Tomadas:'Opções de gravação',Mac:'Microfone do Mac'}],
 ['Editar áudio',{Edição:'Editar trechos',Arranjo:'Organizar música',Estúdio:'Tom, tempo e ruído'}],
 ['Criar',{ 'Letras e IA':'Escrever letra',Pads:'Criar batidas',MIDI:'Editar notas musicais',Vídeo:'Vídeo',Notas:'Anotações'}],
 ['Finalizar',{Mesa:'Misturar pistas',Automação:'Variar volume',Master:'Som final'}],
 ['Suporte',{Ajuda:'Ajuda'}]]
 const menu=document.createElement('select');menu.id='allTools';menu.setAttribute('aria-label','Todas as ferramentas')
 menu.add(new Option('Todas as ferramentas',''))
 const shortcuts=['Voz','Tomadas','Edição','Mesa','Letras e IA']
 for(const [group,items] of groups){
 const opt=document.createElement('optgroup');opt.label=group;menu.append(opt)
 for(const [k,label] of Object.entries(items)){
 const full=document.body.classList.contains('full')
 const o=new Option(label+(full&&label!==k?' · '+k:''),k);opt.append(o)
 if(!shortcuts.includes(k)&&tab===k)o.selected=true
 if(!full&&!shortcuts.includes(k))continue
 const b=document.createElement('button');b.textContent=full?k:label;b.title=label;b.className=k===tab?'on':'';b.onclick=()=>{tab=k;tools()};$('tabs').append(b)
 }}
 menu.onchange=()=>{if(menu.value){tab=menu.value;tools()}}
 $('tabs').append(menu)
 tabs[tab]()
 if($('macPanel')){$('macPanel').onclick=macOptions;macUI()}
}
on('export',()=>{
 if(!A.end(p))throw Error('Adicione uma pista com áudio.')
 modal('Exportar áudio','<p>Mixagem e pista · Estéreo · 44,1 kHz</p><select id="what"><option>Mixagem</option><option>Pista selecionada</option><option>Clipe seco</option><option>Fonte original</option></select><p><label><input type="checkbox" id="part"> Somente A–B na mixagem ou pista</label></p><p><label><input type="checkbox" id="norm" checked> Normalizar mixagem ou pista para −1 dB de pico</label></p><button class="hot" id="bounce">Baixar</button> <button id="stems">Todas as pistas em ZIP</button><p>ZIP inclui pistas com sinal, inclusive silenciadas, sem o master. Clipe seco mantém o corte na velocidade original.</p>')
 $('what').insertAdjacentHTML('afterend',' <select id="codec" aria-label="Formato"><option value="wav">WAV 16 bits</option><option value="float">WAV float 32</option>'+(Studio.local.audio?'<option value="wav24">WAV 24 bits</option><option value="flac">FLAC 24 bits</option><option value="mp3">MP3 320 kbps</option>':'')+'</select>')
 $('what').onchange=()=>$('codec').disabled=$('what').selectedIndex>=2
 on('stems',stems);on('bounce',async()=>{
 const i=$('what').selectedIndex
 if(i>=2){const c=need();download(i===3?A.blobs.get(c.id):A.wav(A.make(A.slice(c))),i===3?(c.name.includes('.')?c.name:c.name+(A.blobs.get(c.id).type.includes('webm')?'.webm':'.wav')):c.name+'.wav');$('modal').close();return}
 const part=$('part').checked,norm=$('norm').checked;if(part)ab();$('modal').close()
 const format=val('codec')
 await job('Exportando áudio',async progress=>{
 const mix=await A.render(p,part?p.a:0,part?p.b:A.end(p),i?ti:-1,norm)
 const blob=format==='wav'?mix.blob:format==='float'?A.floatWav(A.make(mix.channels)):await Studio.processLocal('encode',Studio.stereo(...mix.channels),{format},E.signal(),progress)
 download(blob,p.title+(i?' - '+T().name:'')+'.'+(['mp3','flac'].includes(format)?format:'wav'));msg(mix.report)})
 })
})
import {zip,transcribe,midi} from './files.mjs'
function actions(){
 $('tools').innerHTML='<div class="row"><button id="silence">Aparar silêncio nas pontas</button><button id="chop">Fatiar por compasso</button><button id="cross">Crossfade com anterior</button><button id="tune">Transcrever voz em MIDI</button></div><p>A transcrição estima uma nota por vez a partir do clipe selecionado. Use uma voz ou instrumento isolado. O MIDI mantém o tempo relativo ao início do trecho.</p><div id="trans"></div>'
 on('silence',()=>{
 const c=need(),x=A.slice(c)[0];let lo=0,hi=x.length
 while(lo<hi&&Math.abs(x[lo])<.005)lo++
 while(hi>lo&&Math.abs(x[hi-1])<.005)hi--
 if(lo===hi)throw Error('Sem sinal acima de −46 dBFS.')
 const s=A.section(c,c.at+Math.max(0,lo-2205)/A.rate/c.speed,c.at+(hi+2205)/A.rate/c.speed)
 if(s)edit(()=>T().clips[ci]=s)
 })
 on('chop',()=>{
 const c=need(),arr=[]
 for(let i=Math.floor(c.at/bar());i*bar()<c.at+c.len;i++){
 const part=A.section(c,i*bar(),(i+1)*bar());if(part)arr.push(part)}
 if(arr.length>600)throw Error('Selecione um trecho menor para fatiar.')
 edit(()=>T().clips.splice(ci,1,...arr))
 })
 on('cross',()=>{
 const c=need(),prev=T().clips.filter(x=>x.at<c.at&&x.at+x.len>c.at).sort((x,y)=>y.at-x.at)[0]
 if(!prev)throw Error('Sobreponha dois clipes na mesma pista e selecione o segundo.')
 edit(()=>prev.fo=c.fi=Math.min(prev.at+prev.len-c.at,c.len))
 })
 on('tune',async()=>{
 const c=need();if(c.speed!==1||c.len>600)throw Error('Use velocidade 1 e até 10 minutos.')
 await job('Transcrever clipe',async report=>{
 const {periods}=await E.runEngine(E.vocalEngine,{samples:A.slice(c)[0],rate:A.rate,analysisOnly:true},report)
 const ns=transcribe(periods,A.rate).map(n=>({...n,original:n.pitch}))
 if(!ns.length)throw Error('Não encontrei notas estáveis.')
 $('trans').innerHTML='<button id="toRoll">Abrir no editor MIDI</button> <button id="midOut">Salvar MIDI</button> <button id="retune">Aplicar notas à voz</button> <small>Correção vocal limitada a ±3 semitons por nota. Use material monofônico.</small> <small>'+ns.length+' notas estimadas · clique na linha para ouvir a fonte a partir da nota</small><div class="scrollbox" id="roll"></div>'
 function update(){
 $('roll').replaceChildren()
 ns.forEach((n,i)=>{
 const row=document.createElement('div');row.className='row'
 row.innerHTML='<button>'+clock(n.from/100)+' → '+clock(n.to/100)+'</button><label>Nota MIDI <input type="number" min="0" max="127" value="'+n.pitch+'"></label><span style="height:6px;background:#2a5293;margin-left:'+Math.max(0,n.pitch-30)*2+'px;width:'+Math.min(130,n.to-n.from)+'px"></span><button>×</button>'
 row.firstChild.onclick=()=>{stop();pos=c.at+n.from/100;play()}
 row.querySelector('input').onchange=e=>{n.pitch=Math.round(Math.max(0,Math.min(127,+e.target.value)));update()}
 row.lastChild.onclick=()=>{ns.splice(i,1);update()};$('roll').append(row)
 })
 }
 on('retune',()=>job('Ajustar notas da gravação',async report=>{
 const t=T(),[l,r=l]=A.slice(c),samples=l.map((x,i)=>(x+r[i])/2)
 const plan=new Float32Array(periods.length).fill(-1)
 for(const n of ns)plan.fill(n.pitch,n.from,n.to)
 const result=await E.runEngine(E.vocalEngine,{samples,rate:A.rate,amount:1,plan,root:-1,space:0,dry:true},report)
 const b=A.make([result.main])
 edit(()=>{t.mute=true;t.solo=false;add('Ajuste manual.wav',A.wav(b),b,c.at)})
 msg('Ajuste aplicado em nova pista. A pista de origem ficou silenciada.')
 }))
 on('toRoll',async()=>{const data=Notes.parse(await midi(ns,p.bpm).arrayBuffer());tab='MIDI';edit(()=>p.midiData={...data,name:c.name+'.mid',index:0})})
 update();on('midOut',()=>download(midi(ns,p.bpm),c.name+'.mid'));msg('Salve o MIDI antes de trocar de painel. Para corrigir o áudio, use Aplicar notas à voz.')
 })
 })
}
let videoURL
function videoPanel(){
 $('tools').innerHTML='<div class="row"><input id="videoFile" type="file" accept="video/*"><button id="hideVideo">Fechar vídeo</button><button id="syncLine">Marcar linha da letra</button><button id="lrc">Exportar LRC</button></div><p>O vídeo local acompanha o cursor sem som e fica fora do backup. Use os marcadores para sincronizar a letra. O LRC inclui todos os marcadores.</p>'
 change('videoFile',()=>{const f=$('videoFile').files[0];if(!f)return
 if(videoURL)URL.revokeObjectURL(videoURL);videoURL=URL.createObjectURL(f);$('video').src=videoURL;$('video').hidden=false;$('video').onloadedmetadata=syncVideo})
 on('hideVideo',()=>{$('video').pause();$('video').hidden=true;$('video').removeAttribute('src');URL.revokeObjectURL(videoURL);videoURL=null})
 on('syncLine',()=>{
 const line=p.lyrics.split('\n').filter(x=>x.trim())[p.marks.filter(m=>m.lyric).length]
 if(!line)throw Error('Faltam linhas de letra para marcar.')
 before(true);p.marks.push({name:line,at:pos,lyric:true});p.marks.sort((a,b)=>a.at-b.at);timeline();persist();msg(line)
 })
 on('lrc',()=>download(new Blob([p.marks.map(m=>'['+clock(m.at)+']'+m.name).join('\n')]),p.title+'.lrc'))
}
function syncVideo(){
 const v=$('video');if(!videoURL||v.hidden||!v.duration)return
 if(Math.abs(v.currentTime-pos)>.14)v.currentTime=Math.min(pos,v.duration)
 if(player&&v.paused&&pos<v.duration)v.play().catch(()=>{})
 if(!player&&!v.paused)v.pause()
}
async function stems(){
 $('modal').close()
 await job('Exportar pistas alinhadas',async report=>{
 const files=[]
 for(const [i,t] of p.tracks.entries()){
 if(!t.clips.length)continue
 report(t.name+' · '+(i+1)+' / '+p.tracks.length)
 try{const {blob}=await A.render({...p,master:100,color:0,compress:false},0,A.end(p),i,false)
 files.push([String(i+1).padStart(2,'0')+'-'+t.name.replace(/[^\p{L}\d -]/gu,'_')+'.wav',blob])}
 catch(e){if(!e.message.startsWith('Saída silenciosa'))throw e}
 }
 if(!files.length)throw Error('Nenhuma pista audível.')
 const count=files.length
 files.push(['sessao.txt',new Blob([p.title+'\n'+p.bpm+' BPM · '+p.meter+'\n'+p.notes+'\n'+p.lyrics])])
 download(await zip(files),p.title+'-pistas.zip');msg(count+' pistas exportadas com os efeitos individuais, sem master. Inclui pistas silenciadas com sinal.')
 })
}

function help(){
 $('tools').innerHTML='<h2>Atalhos e comandos locais</h2><p>Espaço toca e pausa. Ctrl Z desfaz, Ctrl Y refaz, Ctrl S guarda uma versão. Clique na régua para mover o cursor e arraste um clipe para reposicioná-lo. M silencia e S isola.</p><p>Defina A e B em segundos para cortes, montagem e loop. Em Tomadas, o metrônomo usa os primeiros 160 ms do pad 1 durante a reprodução. O BPM altera a grade, sem esticar gravações.</p><div class="row"><input id="cmd" placeholder="Ex. volume 80"><button id="run">Executar</button></div><small>Comandos disponíveis · tocar, parar, voltar, dividir, duplicar, desfazer, salvar, bpm 96, volume 80, pan -20, ir 12, marcar Refrão.</small>'
 on('run',()=>{
 const [verb,...rest]=val('cmd').trim().split(/ +/),v=rest.join(' '),n=Number(v.replace(',','.')),k=verb.toLowerCase()
 if(k==='tocar'){if(!player)play();return}
 if(k==='parar')return stop()
 const btn=new Map([['voltar','home'],['dividir','cut'],['duplicar','dup'],['desfazer','undo'],['salvar','save']])
 if(btn.has(k))return $(btn.get(k)).click()
 if(k==='marcar'&&v)return edit(()=>{p.marks.push({name:v,at:pos});p.marks.sort((x,y)=>x.at-y.at)})
 if(v&&Number.isFinite(n)){
 if(k==='ir'&&n>=0&&n<=7200)return seek(n)
 if(k==='bpm'&&n>=30&&n<=300)return edit(()=>p.bpm=n)
 if(T()&&k==='volume'&&n>=0&&n<=160)return edit(()=>T().vol=n)
 if(T()&&k==='pan'&&Math.abs(n)<=100)return edit(()=>T().pan=n)}
 throw Error('Confira o comando, o valor e a seleção de pista.')
 })
 $('cmd').onkeydown=e=>{if(e.key==='Enter')$('run').click()}
}
function studioPanel(){
 if(!Studio.local.audio){$('tools').textContent='Para andamento e tom independentes, redução de ruído e medição LUFS, abra Abrir Earthsound.cmd. Transfira a sessão usando Backup.';return}
 $('tools').innerHTML=Studio.form()
 on('fitAB',()=>{ab();const v=need().len/(p.b-p.a);if(v<.5||v>2)throw Error('Escolha uma duração entre metade e o dobro do clipe.');$('tempoRatio').value=v})
 on('applyStudio',()=>{
 const c=need(),t=T()
 if(c.speed!==1)throw Error('Use velocidade 1 no clipe.')
 const opts={tempo:num('tempoRatio'),pitch:num('pitchShift'),noise:num('noise'),deess:num('deess')/100,clicks:+$('clicks').checked,preserve:+$('preserve').checked}
 return job('Tratamento de estúdio',async report=>{
 const raw=await Studio.processLocal('edit',Studio.stereo(...A.slice(c)),opts,E.signal(),report)
 const b=A.make(Studio.channels(raw))
 edit(()=>{t.mute=true;t.solo=false;add('Edição · '+c.name+'.wav',A.floatWav(b),b,c.at);T().vol=100})
 msg('Nova pista de '+b.duration.toFixed(3)+' s. A origem está silenciada.')
 })
 })
}
async function finishMaster(apply){
 if(!A.end(p))throw Error('Adicione áudio primeiro.')
 const opts={target:num('lufs'),ceiling:num('ceiling')}
 await job('Masterização local',async report=>{
 const mix=await A.render(p,0,A.end(p),-1,false)
 let audio=Studio.stereo(...mix.channels)
 const measure=()=>Studio.processLocal('meter',audio,opts,E.signal(),report)
 const before=await measure()
 let text='Entrada · '+Studio.formatMeter(before)
 if(apply){
 audio=await Studio.processLocal('master',audio,opts,E.signal(),report)
 let after=await measure()
 if(+after.input_tp>opts.ceiling){
 const k=10**((opts.ceiling-Number(after.input_tp)-.05)/20)
 for(let i=0;i<audio.length;i++)audio[i]*=k
 after=await measure()
 }
 const b=A.make(Studio.channels(audio))
 await DB.save(p,uid())
 edit(()=>{for(const t of p.tracks)t.solo=false
 add('Master '+after.input_i+' LUFS.wav',A.floatWav(b),b,0)
 T().vol=100;T().solo=true;p.color=0;p.master=100;p.compress=false})
 text+=' / Saída · '+Studio.formatMeter(after)+' · Master em solo. Versão anterior salva.'
 }
 $('ebureport').textContent=text;msg(text)
 })
}
function masterPanel(){
 $('tools').innerHTML='<div class="row"><select id="masterPreset"><option>Neutro</option><option>Quente</option><option>Presença</option><option>Contido</option></select><button id="applyMaster">Aplicar perfil</button><button id="measure">Medir mix</button><button id="ref">Comparar com clipe seco</button></div><p id="stats">Os perfis ajustam brilho, ganho e compressão. Para comparar, use o mesmo trecho de referência em uma pista silenciada. Os valores são de pico amostral e RMS.</p>'
 if(Studio.local.audio){
 $('tools').insertAdjacentHTML('beforeend',Studio.delivery())
 on('analyze',()=>finishMaster(false));on('finalize',()=>finishMaster(true))
 }
 on('applyMaster',()=>edit(()=>{[p.master,p.color,p.compress]=[[85,0,false],[84,-2,true],[82,3,true],[72,0,true]][$('masterPreset').selectedIndex]}))
 for(const id of ['measure','ref'])on(id,()=>job('Medindo a saída',async()=>{
 const c=id==='ref'?need():null
 const r=await A.render(p,0,A.end(p),-1,false)
 let report='Mix · '+r.report
 if(c){const src={...p,master:100,color:0,compress:false,tracks:[{...A.track('Ref'),vol:100,clips:[{...c,at:0,gain:100,fi:0,fo:0}]}]}
 const ref=await A.render(src,0,c.len,0,false);report+=' / Referência · '+ref.report}
 $('stats').textContent=report
 }))
}
const mac=macBridge({
 decode:A.decode,clock,cursor:()=>pos,notify:msg,download,
 ready:()=>!preparing&&!recording&&!locked&&!$('modal').open&&!player&&!preview&&(!document.hasFocus()||!document.activeElement?.matches('input,textarea,select')),
 show:()=>{tab='Mac';tools()},
 insert:(name,blob,b,at)=>{edit(()=>add(name,blob,b,at));fit()}
})
on('macOpen',()=>mac.open(false));if(appleDesktop||link)document.body.classList.add('mac-device');else $('macOpen').textContent='Entrada Mac'
function chooseMode(full){
 document.body.classList.toggle('full',full);document.body.classList.toggle('simple',!full)
 $('mode').textContent=full?'Modo simples':'Modo completo'
 try{localStorage.setItem('earth-layout',full?'full':'simple')}catch{}
}
let fullMode=false
try{fullMode=localStorage.getItem('earth-layout')==='full'}catch{}
for(const id of ['snap','click','bpm','loop'])$(id).parentElement.classList.add('advanced')
chooseMode(fullMode)
on('mode',()=>{chooseMode(!document.body.classList.contains('full'));tools();timeline()})
try{p=await DB.load('draft')||p;draw();fit()}catch(e){msg('Falha ao restaurar. '+e.message);console.error(e);draw()}

