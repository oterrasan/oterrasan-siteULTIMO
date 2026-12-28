{
const front=$('garden'),stage=$('room'),homeScreen=$('lobby'),returnBtn=$('outStudio')
$('mode').before(returnBtn)
let art='<svg viewBox="0 0 700 600"><defs><linearGradient id="sunset" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ffad60"/><stop offset="1" stop-color="#e53626"/></linearGradient></defs><circle cx="374" cy="262" r="201" fill="url(#sunset)"/>'
for(let j=0;j<3;j++){
 let shape=''
 for(let i=0;i<48;i++){
 let path=''
 for(let x=0;x<=700;x+=2){
 const t=x/700,k=i/47,u=t*Math.PI,d=Math.sin(u)**1.4
 const y=319+d*((k-.47)*125+65*j+Math.sin(u*(3+j)+k*2+j*1.8)*66+Math.sin(u*7+k+j)*27-68)
 path+=(x?'L':'M')+x+' '+y.toFixed(1)
 }
 if(!i)shape='<path d="'+path+'L700 575H0Z" fill="#ffffff"/>'
 shape+='<path d="'+path+'" fill="none" stroke="'+['#b73527','#5f4861','#242440'][j]+'" stroke-width="1.4"/>'
 }
 art+=shape
}
$('landscape').innerHTML=art+'</svg>'
function updateRoom(){
 if(document.activeElement!==$('songName'))$('songName').value=p.title==='Sessão sem título'?'':p.title
 if(document.activeElement!==$('verses'))$('verses').value=p.lyrics
 syncPanel();$('resumeSong').hidden=!(p.tracks.length||p.lyrics||$('songName').value)
 $('resumeSong').textContent='Continuar • '+($('songName').value||'Minha música')+' →'
 const list=$('parts');list.replaceChildren()
 p.tracks.forEach((track,index)=>{
 const line=document.createElement('div')
 const name=/^Tomada /.test(track.name)?'Minha voz '+(index+1):track.name
 line.innerHTML='<button class="selectTrack" title="Escolher esta pista para editar">'+(index===ti?'✓ ':'')+esc(name)+'</button><input type="range" min="0" max="160" value="'+track.vol+'" aria-label="Volume de '+esc(name)+'"><button>'+(track.mute?'Ativar':'Silenciar')+'</button>'
 line.querySelector('input').onchange=e=>edit(()=>track.vol=+e.target.value)
 line.querySelector('.selectTrack').onclick=()=>{ti=index;ci=0;updateRoom()};line.lastElementChild.onclick=()=>edit(()=>track.mute=!track.mute)
 const remove=document.createElement('button')
 remove.className='deletePart'
 remove.textContent='Excluir'
 remove.title='Excluir somente esta pista da música'
 remove.setAttribute('aria-label','Excluir pista '+(index+1)+' · '+name)
 remove.onclick=()=>{quiet();confirmRemoveTrack(index,name)}
 line.append(remove)
 list.append(line)
 })
}
function enterRoom(){
 document.body.classList.add('atelier');front.hidden=false;returnBtn.hidden=true;homeScreen.hidden=true;stage.hidden=false
 updateRoom();window.scrollTo(0,0)
}
function lobby(){
 if(recording||preparing||locked)return
 stop();enterRoom();loadRecent();homeScreen.hidden=false;stage.hidden=true
}
function studio(panel){
 if(recording||preparing||locked)return
 quiet();stop();front.hidden=true;returnBtn.hidden=false;document.body.classList.remove('atelier')
 if(!document.body.classList.contains('full'))$('mode').click()
 tab=panel;draw();fit()
 if(panel!=='Mesa')$('lower').scrollIntoView()
 else window.scrollTo(0,0)
}
const icons=[
'M3 12h4m5-9v18m5-14v10M7 8v8m14-6v4',
'M8 6a4 4 0 0 1 8 0v6a4 4 0 0 1-8 0zM5 11a7 7 0 0 0 14 0M12 18v4m-4 0h8',
'M3 20q0-7 7-7t7 7M6 7a4 4 0 1 0 8 0 4 4 0 1 0-8 0M17 4q6 4 0 7m1 3q4 1 4 6',
'M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4',
'M9 17V5l12-3v13M9 17a3 3 0 1 1-6 0 3 3 0 1 1 6 0M21 15a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
'M2 6q5-3 10 0 5-3 10 0v14q-5-3-10 0-5-3-10 0zM12 6v14',
'M3 17a9 9 0 1 1 18 0M12 15l4-7M6 18h12',
'M12 2l2 7 7 3-7 2-2 8-2-8-8-2 8-3zM20 2v5m-2-3h4',
'M3 4h18v16H3zM7 4v10m5-10v10m5-10v10M9 14v6m6-6v6',
'M4 5l16 15M4 19 20 4M3 6a3 3 0 1 0 6 0 3 3 0 1 0-6 0M3 18a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
'M2 12h5q4 0 6-6h8m-4-4 4 4-4 4M7 12q4 0 6 6h8m-4-4 4 4-4 4',
'M4 5h16M4 12h16M4 19h16M8 2v6m8 1v6m-6 1v6',
'M3 11 12 3l9 8v10H3zM10 21v-7h4v7',
'M3 5h7l3 3h8v12H3z',
'M3 4h18v13H9l-6 5zM7 9h10M7 13h6']
const icon=i=>'<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7" aria-hidden="true"><path d="'+icons[i]+'"/></svg>'
const paths=[
['start','Criar uma música','Comece com uma ideia, uma letra ou uma melodia.'],
['mine','Criar com minha voz','Cante um trecho e construa a base a partir dele.'],
['voices','Criar com outras vozes','Ouça timbres sintéticos e crie uma guia vocal.'],
['poem','Escrever uma letra','Escreva versos, crie um refrão ou traduza a letra.'],
['sing','Quero cantar','Grave sua voz sozinha ou sobre uma base.'],
['learn','Aprender a cantar','Treine o ouvido, o ritmo e a interpretação.'],
['tune','Afinador','Veja a nota ao vivo ou corrija uma gravação.'],
['clean','Limpar ruído','Reduza o ruído de fundo da gravação e compare o resultado.'],
['sounds','Criar um instrumental','Experimente instrumentos e monte sua base.'],
['edit','Editar uma música','Corte, junte ou repita partes de uma gravação.'],
['split','Separar voz e instrumentos','Divida a música em voz, bateria, baixo e outros sons.'],
['master','Masterizar ou remasterizar','Ajuste o som final e compare com o original.'],
['profile','Minha voz','Guarde uma região confortável e pratique sem forçar.'],
['assistant','Assistente','Diga o que quer ajustar ou escolha um pedido abaixo.']]
let route='start',lastRoute='start',chosen=0,voicing=0,pattern=[],profile=[],target=57,listenNode,practiceTimer
const panel=$('guide'),say=t=>$('feedback').textContent=t
const actions={},bind=(id,fn)=>{actions[id]=fn},button=(id,text,cls='')=>'<button class="'+cls+'" data-do="'+id+'">'+text+'</button>'
const row=(...items)=>'<div class="row">'+items.join('')+'</div>'
const info=(title,text)=>'<button class="info" aria-label="'+esc(title)+'" title="'+esc(text)+'" data-tip="'+esc(text)+'">ⓘ</button>'
const hint=t=>'<p class="assist">'+t+'</p>'
const choice=(id,items,pick=0)=>'<select aria-label="'+esc(({arrMood:'Clima da música',arrSize:'Duração da base',arrGenre:'Estilo musical',patch:'Instrumento',meterChoice:'Ritmo',keyOct:'Altura',spaceSize:'Ambiente',loud:'Equilíbrio',strength:'Correção',voiceRole:'Função',vowel:'Vogal',feel:'Interpretação',kind:'Tipo',baseStyle:'Estilo',voiceLang:'Idioma',partPick:'Parte',beatStyle:'Forma de tocar'})[id]||id)+'" id="'+id+'">'+items.map((x,i)=>'<option value="'+i+'" '+(i===pick?'selected':'')+'>'+esc(x)+'</option>').join('')+'</select>'
const homeTiles=['Criar','Cantar e aprender','Produzir']
$('board').innerHTML=homeTiles.map((g,i)=>'<div class="group"><h2>'+g+'</h2>'+paths.slice(i*4,i*4+4).map(([id,name,desc],j)=>button(id,'<i>'+icon(4*i+j)+'</i><div><strong>'+name+'</strong><small>'+desc+'</small></div>','tile')).join('')+'</div>').join('')
const menuItems=[['homePage','Início',12],['projects','Minhas músicas',13],['profile','Minha voz',1],['voices','Vozes',2],['sounds','Instrumentos',8],['learn','Aprender',5],['desk','Estúdio',11],['assistant','Assistente',14]]
$('links').innerHTML=menuItems.map(([k,name,n])=>'<button data-do="'+k+'" title="'+name+'" aria-label="'+name+'">'+icon(n)+'<span>'+name+'</span></button>').join('')
function highlight(k){for(const el of $('links').children)el.classList.toggle('current',el.dataset.do===k)}
async function loadRecent(){
 highlight('homePage');$('recent').replaceChildren()
 try{
 const list=(await DB.list()).filter(x=>x.key!=='draft').sort((a,b)=>b.time-a.time).slice(0,2)
 for(const x of list){
 const el=document.createElement('button');el.textContent='Abrir • '+x.p.title
 el.onclick=act(async()=>{await switchTo(await DB.load(x.key));go('sing')});$('recent').append(el)
 }
 }catch{}
}
function guarded(fn){return async()=>{try{await fn()}catch(e){say(e.message);if(stage.hidden){msg(e.message);modal('Earthsound','<p>'+esc(e.message)+'</p>')}}}}
front.addEventListener('click',e=>{
 const el=e.target.closest('button[data-do],button[data-tip]');if(!el)return
 if(el.dataset.tip){$('explain').textContent=el.dataset.tip;return}
 const k=el.dataset.do
 if(recording||preparing||locked){say('Pare a gravação ou o teste antes de trocar de atividade.');return}
 guarded(()=>actions[k]?actions[k]():go(k))()
})
function explain(e){const el=e.target.closest('[data-tip]');if(el&&$('explain'))$('explain').textContent=el.dataset.tip}
front.addEventListener('mouseover',explain);front.addEventListener('focusin',explain)
bind('homePage',()=>{quiet();lobby()});bind('projects',()=>$('versions').click());bind('desk',()=>studio('Mesa'))
on('front',actions.homePage);on('goBack',actions.homePage);on('outStudio',()=>{if(!recording&&!preparing&&!locked){$('experience').selectedIndex=0;front.classList.remove('free');if(stage.hidden)lobby();else go(lastRoute)}})
on('mySongs',actions.projects);on('deep',actions.desk);on('cleanUp',()=>{go('clean');$('extraMix').open=true});on('resumeSong',()=>go('sing'));on('writerMore',()=>studio('Letras e IA'))
on('fresh',async()=>{if(!locked&&!recording&&!preparing){await switchTo(empty());pattern=[];go('start')}})
on('fold',()=>{const folded=front.querySelector('.shell').classList.toggle('folded');$('fold').textContent=folded?'☰':'☰  Menu';$('fold').setAttribute('aria-expanded',String(!folded))})
change('experience',()=>{if($('experience').selectedIndex===2){studio('Mesa');return}
 front.classList.toggle('free',$('experience').selectedIndex===1);if(stage.hidden&&front.classList.contains('free'))go('sing')})
function syncPanel(){
 if($('sourcePart'))$('sourcePart').textContent=T()?'Parte escolhida • '+T().name:'Grave ou traga um áudio para começar.'
 if($('promptText')&&document.activeElement!==$('promptText'))$('promptText').value=p.brief||''
}
function needAudio(){if(!C())throw Error('Primeiro grave ou traga um áudio e escolha a parte que deseja ajustar.');return C()}
function quiet(){clearInterval(practiceTimer);try{listenNode?.stop()}catch{}}
const sourcePick='<div id="sourcePart" class="assist"></div>'
function go(k){
 const current=paths.find(x=>x[0]===k);if(!current){say('Este comando está indisponível.');return}
 quiet();stop();route=lastRoute=k;highlight(k);say('');enterRoom()
 panel.innerHTML='<h2>'+current[1]+'</h2>'+hint(current[2])+views[k]()+'<div id="explain"></div>'
 syncPanel()
 if(k==='sing'&&link)$('feedback').textContent='Conector do Mac aberto. Mantenha a aba de entrada e o Terminal abertos.'
 if(k==='poem'){$('verses').focus();$('verses').scrollIntoView({block:'center'})}
 if(k==='sounds'||k==='voices')refreshNotes()
 if(k==='learn'||k==='profile')showRange();
}
const views={
start:()=>row(button('mine','Tenho uma melodia','primary'),button('poem','Tenho uma letra'),button('importNow','Tenho uma gravação'),button('sounds','Começar pelos instrumentos'),button('idea','Só tenho uma ideia'),button('sing','Do zero'))+hint('Use o mesmo projeto para juntar letra, instrumentos e voz. Nova música guarda a versão anterior antes de começar outra.')+arrangementControls(),
mine:()=>row(button('recordNow','Gravar minha melodia','primary'),button('importNow','Usar minha gravação'),button('sounds','Criar acompanhamento'),button('tune','Conferir afinação'))+hint('Cante ou cantarole uma frase. Em Criar acompanhamento, escolha um instrumento e clique em Seguir minha melodia.'),
sing:()=>row(button('importNow','Escolher uma base'),button('poem','Abrir letra'),button('recOptions','Opções de gravação'))+hint('Ao gravar, as partes ativas tocam desde o começo. Use fones e silencie as que não quiser ouvir.'),
poem:()=>'<input id="promptText" aria-label="Tema da letra" placeholder="Sobre o que você quer escrever?" maxlength="1500" style="width:100%">'+row(button('outline','Organizar em versos'),button('aiWrite','Desenvolver ideia'),button('translate','Traduzir para inglês'),button('sing','Cantar lendo a letra'))+hint('A escrita assistida usa um modelo no navegador e pode exigir um download de 491 MB. Os versos ficam salvos no projeto.'),
tune:()=>sourcePick+row(button('testPitch','Afinador ao vivo'),button('importNow','Importar voz'),button('correct','Afinar gravação','primary'))+hint('Ao vivo, cante uma nota por vez. Para corrigir uma gravação, selecione a pista de voz e escolha o tom e a intensidade.'),
clean:()=>sourcePick+row(button('importNow','Importar voz'),button('noise','Limpar ruído','primary'),button('correct','Afinar gravação'))+hint('Para uma voz já gravada, escolha a pista e clique em Limpar ruído. Ouça o resultado antes de aplicar.')+'<details id="extraMix"><summary>Volume, acústica e segunda voz</summary>'+row('Acústica',choice('spaceSize',['Sem ambiente','Estúdio','Sala','Teatro','Espaço amplo'],1),info('Acústica','Reverb simula reflexos do som. Uma sala pequena deixa a voz mais próxima. Um teatro faz a voz soar mais distante.'),'Volume',choice('loud',['Natural','Suave','Equilibrado','Firme'],2),info('Volume equilibrado','O compressor reduz a diferença entre as palavras mais baixas e as mais fortes.'))+row(button('beforeFx','Ouvir antes'),button('afterFx','Ouvir depois'),button('applyFx','Aplicar','primary'),button('harmony','Criar segunda voz'))+hint('Compare os primeiros 12 segundos da parte escolhida. Aplicar altera a pista inteira.')+'</details>',
edit:()=>sourcePick+row(button('importNow','Abrir áudio'),button('editOpen','Cortar ou juntar ↗','primary'),button('arrangeOpen','Organizar e repetir ↗'),button('desk','Misturar volumes ↗'))+hint('No estúdio, clique na linha do tempo para marcar o corte. Use Dividir e arraste o trecho. A e B marcam o início e o fim de uma seleção.'),
split:()=>sourcePick+row(button('importNow','Trazer uma música'),button('separate','Separar em quatro partes','primary'),info('Separar pistas','O modelo Demucs estima a voz, a bateria, o baixo e o restante da música. Alguns sons podem aparecer em mais de uma parte.'))+hint('No primeiro uso, o navegador baixa cerca de 181 MB. O processamento pode demorar. Selecione um trecho de até 5 minutos.'),
master:()=>row(button('importNow','Carregar música'),choice('baseStyle',['Natural','Mais quente','Mais presença','Mais contido']),button('beforeFx','Ouvir antes'),button('afterFx','Ouvir depois'),button('applyFx','Aplicar ao conjunto','primary'),button('masterOpen','Ajustar volume final ↗'),info('Masterização','Ajusta o brilho e o equilíbrio da música inteira antes de baixar. Para remasterizar, carregue a versão antiga e compare os perfis.'))+hint('Compare os 12 segundos iniciais. Se o som distorcer, diminua o volume antes de baixar.'),
sounds:()=>library(false),voices:()=>library(true),profile:()=>school(true),learn:()=>school(false),
assistant:()=>row('<input id="askLocal" aria-label="Pedido" placeholder="Ex. Aumente minha voz">',button('execute','Executar','primary'))+row(...['Aumente minha voz','Abaixe o volume','Tire o eco','Afine minha voz','Criar segunda voz','Desfazer'].map((x,i)=>button('cmd'+i,x)))+sourcePick+hint('Comandos locais sobre a parte escolhida. Faça um pedido por vez. Para perguntas abertas, use o assistente de escrita.')+button('talk','Perguntar ao assistente de escrita ↗')
}
for(const [id,key] of Object.entries({recOptions:'Tomadas',voiceMore:'Voz',editOpen:'Edição',arrangeOpen:'Arranjo',masterOpen:'Master',talk:'Letras e IA'}))bind(id,()=>studio(key))
bind('importNow',()=>$('baseFile').click());bind('recordNow',()=>$('take').click());bind('testPitch',()=>$('practice').click())
bind('idea',()=>{go('poem');$('promptText').focus()})
panel.oninput=e=>{if(e.target.id==='promptText'){p.brief=e.target.value;persist()}}
bind('outline',()=>{edit(()=>p.lyrics+=(p.lyrics?'\n\n':'')+'[Verso 1]\n\n[Refrão]\n\n[Verso 2]\n\n[Refrão]\n');$('verses').value=p.lyrics;$('verses').focus()})
for(const id of ['translate','aiWrite'])bind(id,()=>{
 const brief=id==='translate'?'Traduza esta letra para inglês natural, mantendo os versos.\n'+p.lyrics:p.brief
 if(!((id==='translate'?p.lyrics:p.brief)||'').trim())throw Error('Escreva primeiro a letra ou o tema.')
 studio('Letras e IA');$('brief').value=brief;$('brief').dispatchEvent(new Event('input'));$(id==='translate'?'ask':'write').click()
})
bind('separate',()=>{needAudio();return processVoice(true)})
async function fixVoice(second){
 needAudio();const old={...prefs}
 try{Object.assign(prefs,{amount:second?0:[22,50,85][+$('strength')?.value||0],third:second,clean:false,align:false,space:false,root:-1});await processVoice(false);say(second?'A segunda voz começa silenciada. Clique em Ativar para ouvir.':'Voz corrigida. Ouça a nova pista ou use Desfazer.')}
 finally{Object.assign(prefs,old);tools()}
}
bind('correct',()=>{quiet();openVoiceLab('pitch')});bind('noise',()=>{quiet();openVoiceLab('noise')});on('quickNoise',actions.noise);on('quickTune',actions.correct);bind('harmony',()=>fixVoice(true))
function adjust(project){
 if(route==='master'){[project.master,project.color,project.compress]=[[85,0,false],[84,-2,true],[82,3,true],[72,0,true]][num('baseStyle')]}
 else Object.assign(project.tracks[ti],{room:[0,7,16,28,40][num('spaceSize')],comp:[0,6,14,24][num('loud')],bypass:false})
}
function listenBuffer(buf){
 quiet();stop();A.ctx.resume();listenNode=A.ctx.createBufferSource();listenNode.buffer=buf;listenNode.connect(A.ctx.destination);listenNode.start()
}
for(const k of ['beforeFx','afterFx','applyFx'])bind(k,async()=>{
 if(!A.end(p))throw Error('Traga uma música ou grave primeiro.')
 if(route!=='master')needAudio()
 if(k==='applyFx'){quiet();edit(()=>adjust(p));say('Ajustes aplicados. Use Desfazer para voltar.');return}
 await A.ctx.resume();const copy=JSON.parse(JSON.stringify(p));if(k==='afterFx')adjust(copy)
 const start=route==='master'?0:C().at
 const mix=await A.render(copy,start,Math.min(start+12,route==='master'?A.end(p):start+C().len),route==='master'?-1:ti,false)
 if(!recording&&!preparing&&!front.hidden&&!stage.hidden)listenBuffer(A.make(mix.channels))
})
const names=['Dó','Dó♯','Ré','Ré♯','Mi','Fá','Fá♯','Sol','Sol♯','Lá','Lá♯','Si']
const noteName=n=>names[(n+120)%12]+(Math.floor(n/12)-1)
const patches=['Piano','Violão','Guitarra','Bateria','Violino','Flauta','Baixo','Sintetizador','Acordeão','Kalimba','Cordas','Saxofone']
const voices=['Brisa','Cedro','Aurora','Luar','Horizonte','Coral']
const traits=['Suave • aguda','Quente • grave','Clara • média','Aveludada • grave','Aberta • média','Vozes em conjunto']
const tones=[[1,.42,.18,.11],[1,.57,.25,.14,.1],[1,.56,.42,.23,.18],[1],[.8,1,.65,.54,.38,.24],[1,.1,.08],[1,.34,.11],[1,0,.55,0,.3],[1,.85,.48,.36],[1,.12,.05,.48],[1,.75,.53,.35,.31],[.7,1,.56,.3,.27]]
function library(v){
 const list=v?voices:patches
 return hint(v?'Guias sintetizadas por vogais. Use a melodia que você tocar ou cantarolar. Para ouvir uma letra cantada por uma pessoa, traga uma gravação autorizada.':'Escolha um som para ouvir. Toque as notas na ordem que quiser ou use sua gravação como melodia.')+
 '<div class="palette">'+list.map((name,i)=>button('sound'+i,icon(v?2:[8,4,4,0,4,4,0,11,8,8,4,4][i])+name+(v?'<small>'+traits[i]+'</small>':''),(v?voicing:chosen)===i?'chosen':'')).join('')+'</div>'+
 (v?row(choice('vowel',['Ah','Ê','I','Oh','Uh','Vogais da letra']),choice('voiceRole',['Voz principal','Segunda voz','Dueto']),choice('feel',['Suave','Marcante','Sustentada']),button('importNow','Trazer voz autorizada')):row(choice('beatStyle',['Uma nota por vez','Acorde maior','Acorde menor','Dedilhado','Batida']),choice('meterChoice',['Lento','Moderado','Rápido'],1)))+
 '<details open><summary>Toque sua melodia</summary>'+row(choice('keyOct',['Grave','Médio','Agudo'],1),button('removeNote','Voltar uma nota'),button('resetNotes','Limpar notas'))+
 '<div class="row keys">'+[0,2,4,5,7,9,11,12].map((n,i)=>button('key'+i,names[n%12]+(n===12?' ↑':''))).join('')+button('restNote','Pausa')+'</div><div id="sequence"></div></details>'+
 row(button('hearNotes','Ouvir sequência'),button('addNotes','Adicionar à música','primary'),button('follow','Seguir minha melodia'),button('midiOpen','Editar notas ↗'))+sourcePick+(v?'':arrangementControls())
}
function refreshNotes(){if($('sequence'))$('sequence').textContent=pattern.map(x=>x===null?'·':noteName(x)).join('  ')||'Escolha as notas acima.'}
function synth(events,kind,options={}){
 const sr=A.rate,sec=Math.min(65,events.reduce((n,e)=>Math.max(n,e.at+e.d+.12),.1)),data=new Float32Array(Math.ceil(sr*sec)),voice=kind>=12
 const shape=tones[kind]||[],tau=Math.PI*2
 for(const [idx,e] of events.entries()){
 if(e.n===null)continue
 const start=Math.floor(sr*e.at),size=Math.floor(sr*e.d),base=440*2**((e.n-69)/12)
 const frequencies=[[780,1160,2500],[480,1900,2550],[280,2250,2950],[500,850,2450],[330,720,2140]][options.vowels?.[idx%options.vowels.length]||0]
 const choir=kind===17||options.role===2||kind===10
 const offsets=choir?[-.085,0,.08]:[0]
 if(options.role===1)for(let i=0;i<offsets.length;i++)offsets[i]+=4
 if(options.role===2)offsets.push(7)
 for(const off of offsets){
 const hz=base*2**((off+([12,-12,0,-12,0,0][kind-12]||0)+(kind===6?-12:0))/12)
 const harmonics=voice?Array.from({length:Math.min(50,Math.ceil(5000/hz))},(_,h)=>{
 const f=(h+1)*hz,form=frequencies.map((fr,j)=>Math.exp(-(((f-fr*(1+.03*(kind-14)))/[120,160,220][j])**2)))
 return (h===0?.52:0)+form[0]+.54*form[1]+.22*form[2]
 }):shape
 const weight=harmonics.reduce((a,b)=>a+b,0)||1
 const wave=new Float32Array(2048)
 if(kind!==3)for(let h=0;h<harmonics.length;h++)if(harmonics[h]>.001&&hz*(h+1)<sr*.46)for(let j=0;j<2048;j++)wave[j]+=harmonics[h]*Math.sin(tau*j*(h+1)/2048)/weight
 const sustained=voice||[4,5,8,10,11].includes(kind),drum=e.n%3
 let phase=0
 for(let j=0;j<size&&start+j<data.length;j++){
 const t=j/sr
 const env=Math.min(1,t/(sustained?.052:.005),(size-j)/sr/.048)*(sustained?1:Math.exp(-t*([3,9].includes(kind)?6:2.6)))
 phase+=hz*2048/sr*(1+(sustained?.0038*Math.sin(tau*5*t):0))
 const sample=kind===3?(drum===0?Math.sin(tau*(48*t+1.7*(1-Math.exp(-55*t)))):(Math.random()*2-1)*Math.exp(-t*(drum===1?16:35))):wave[Math.floor(phase)&2047]
 data[start+j]+=sample*env/offsets.length
 }
 }
 }
 let peak=.00001
 for(const x of data)peak=Math.max(peak,Math.abs(x))
 for(let j=0;j<data.length;j++)data[j]*=(options.gain||.66)/peak
 return A.make([data])
}
function makePattern(events){
 const vocal=route==='voices',kind=vocal?12+voicing:chosen,opts={}
 if(vocal){
 opts.role=num('voiceRole');opts.gain=[.44,.76,.61][num('feel')]
 const vowels=Array.from((p.lyrics||'').normalize('NFD').toLowerCase()).map(c=>'aeiou'.indexOf(c)).filter(n=>n>=0)
 if(num('vowel')===5&&!vowels.length)throw Error('Escreva a letra primeiro ou escolha uma vogal.')
 opts.vowels=num('vowel')===5?vowels:[num('vowel')]
 }
 const mode=vocal?0:num('beatStyle')
 const chords=[[0],[0,4,7],[0,3,7],[0,4,7,12],[0,7,12,7]][mode]
 const score=[]
 for(const e of events){
 if(e.n===null)continue
 chords.forEach((h,i)=>score.push({n:e.n+h,at:e.at+(mode>=3?e.d*i/4:0),d:mode>=3?e.d*.34:e.d*(vocal&&num('feel')===2?1:.95)}))
 }
 return synth(score,kind,opts)
}
function saveSound(buf,at=0){
 const name=route==='voices'?'Guia vocal • '+voices[voicing]:patches[chosen]
 quiet();edit(()=>add(name,A.wav(buf),buf,at));fit();say(name+' adicionada. Clique em Ouvir para conferir.')
}
for(let i=0;i<12;i++)bind('sound'+i,()=>{
 if(route==='voices')voicing=i;else chosen=i
 for(const el of panel.querySelectorAll('.palette button'))el.classList.toggle('chosen',el.dataset.do==='sound'+i)
 listenBuffer(makePattern([{n:60,at:0,d:.85}]))
})
;[0,2,4,5,7,9,11,12].forEach((key,i)=>bind('key'+i,()=>{
 const n=48+num('keyOct')*12+key
 if(pattern.length>=64)throw Error('Adicione esta sequência antes de começar outra.')
 pattern.push(n);refreshNotes();listenBuffer(makePattern([{n,at:0,d:.55}]))
}))
bind('restNote',()=>{if(pattern.length<64)pattern.push(null);refreshNotes()})
bind('removeNote',()=>{pattern.pop();refreshNotes()});bind('resetNotes',()=>{pattern=[];refreshNotes()})
bind('midiOpen',()=>studio('MIDI'))
for(const id of ['hearNotes','addNotes'])bind(id,()=>{
 if(!pattern.some(n=>n!==null))throw Error('Toque pelo menos uma nota primeiro.')
 const dt=route==='voices'?60/p.bpm:[.82,60/p.bpm,.36][num('meterChoice')]
 const buf=makePattern(pattern.map((n,i)=>({n,at:i*dt,d:dt})))
 if(id==='hearNotes')listenBuffer(buf);else saveSound(buf)
})
bind('follow',async()=>{
 const c=needAudio();if(c.len>60||c.speed!==1)throw Error('Escolha um trecho de até um minuto em velocidade normal.')
 await job('Descobrindo as notas',async report=>{
 const {periods}=await E.runEngine(E.vocalEngine,{samples:A.slice(c)[0],rate:A.rate,analysisOnly:true},report)
 const notes=transcribe(periods,A.rate)
 if(!notes.length)throw Error('Não encontrei notas estáveis. Cante uma melodia sem acompanhamento.')
 saveSound(makePattern(notes.map(n=>({at:n.from/100,n:n.pitch,d:(n.to-n.from)/100}))),c.at)
 })
})
function school(only){
 return hint('Use fones e escolha uma nota confortável. Faça o teste apenas com a sua voz. Pare se sentir desconforto.')+
 row(button('lowerNote','−'),'<b class="readout" id="goal">'+noteName(target)+'</b>',button('higherNote','＋'),button('reference','Ouvir nota'),button('startTest','Testar minha voz','primary'),button('storeRange','Guardar no perfil'))+
 '<div data-live class="readout" id="trainer"></div><div id="rangeProfile" class="assist"></div>'+
 (only?row(button('clearRange','Limpar teste'),button('learn','Mais exercícios')):'<details open><summary>Outras práticas</summary>'+row(button('timing','Treinar ritmo'),button('breath','Respiração'),button('perform','Interpretação'))+'<div id="lesson" class="assist"></div></details>')
}
function showRange(){
 let previous='';try{previous=localStorage.getItem('earth83.range')||''}catch{}
 $('rangeProfile').textContent=previous?'Último teste salvo neste navegador • '+previous:'Nenhum teste salvo. Registre apenas notas confortáveis.'
}
window.addEventListener('earthPitch',e=>{
 if(front.hidden||stage.hidden||!$('trainer')||!recording||$('listen').disabled)return
 const {n,c,hz}=e.detail
 if(!hz){$('trainer').textContent='Cante uma nota estável.';return}
 const diff=(n-target)*100+c
 $('trainer').textContent=noteName(n)+' • '+(Math.abs(diff)<20?'Muito bem, você atingiu a nota!':diff>0?'Desça até '+noteName(target):'Suba até '+noteName(target))
 if(Math.abs(c)<35){profile.push(n);if(profile.length>2000)profile.shift()}
})
for(const [k,delta] of [['lowerNote',-1],['higherNote',1]])bind(k,()=>{$('goal').textContent=noteName(target=Math.max(36,Math.min(84,target+delta)))})
bind('reference',()=>listenBuffer(synth([{n:target,at:0,d:1.6}],5)))
bind('startTest',()=>{quiet();$('practice').click();$('practice').scrollIntoView({block:'center'})})
bind('clearRange',()=>{profile=[];$('trainer').textContent='Comece outro teste.'})
bind('storeRange',()=>{
 const counts=profile.reduce((m,n)=>{m[n]=(m[n]||0)+1;return m},{})
 const notes=Object.keys(counts).map(Number).filter(n=>counts[n]>=5)
 if(!notes.length)throw Error('Sustente uma nota por um segundo no teste e pare o afinador antes de guardar.')
 localStorage.setItem('earth83.range',noteName(Math.min(...notes))+' a '+noteName(Math.max(...notes))+' • notas observadas, sem classificar sua voz')
 showRange()
})
bind('timing',()=>{listenBuffer(synth(Array.from({length:8},(_,i)=>({n:i%4===0?60:61,at:i*.65,d:.18})),3));$('lesson').textContent='Marque as oito batidas com a mão. Diga uma palavra em cada batida forte.'})
bind('breath',()=>{quiet();$('lesson').textContent='Inspire confortavelmente por 3 segundos.';let n=0;practiceTimer=setInterval(()=>{if(!$('lesson')||++n>=8){clearInterval(practiceTimer);if($('lesson'))$('lesson').textContent='Volte a respirar normalmente.'}else if(n>=3)$('lesson').textContent='Solte o ar suavemente, sem forçar. '+(8-n)},1000)})
bind('perform',()=>{$('lesson').textContent='Escolha um verso abaixo. Grave como se contasse um segredo. Silencie essa versão, grave com entusiasmo e compare as duas.'})
function localCommand(input){
 const text=input.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
 if(/desfaz/.test(text))return $('undo').click()
 if(/segunda voz/.test(text))return fixVoice(true)
 if(/afin/.test(text))return openVoiceLab('pitch');if(/ruido|chiado/.test(text))return openVoiceLab('noise')
 if(/gravar/.test(text))return go('sing')
 if(/letra/.test(text))return go('poem')
 needAudio()
 const change=/sem eco|tire o eco|tirar eco/.test(text)?{echo:0,room:0}:/aument|mais alt/.test(text)?{vol:Math.min(160,T().vol+10)}:/abaix|diminui/.test(text)?{vol:Math.max(0,T().vol-10)}:null
 if(!change)throw Error('Não reconheci esse pedido. Experimente um dos exemplos.')
 edit(()=>Object.assign(T(),change));say('Ajuste aplicado em '+T().name+'. Use Ouvir ou Desfazer.')
}
bind('execute',()=>localCommand(val('askLocal')))
for(let i=0;i<6;i++)bind('cmd'+i,()=>localCommand(panel.querySelector('[data-do=cmd'+i+']').textContent))
panel.onkeydown=e=>{if(e.key==='Enter'&&e.target.id==='askLocal')guarded(actions.execute)()}
$('experience').addEventListener('focus',()=>{if(!front.hidden&&$('experience').selectedIndex===2)$('experience').selectedIndex=0})
for(const id of ['take','practice','hear','saveSong','deep','mySongs','baseFile','cleanUp','writerMore'])$(id).addEventListener('click',quiet,true)
$('modal').addEventListener('close',()=>{if(!front.hidden&&stage.hidden)loadRecent()})
const gloss=[
['Correção de afinação','Pitch correction','Aproxima a nota que você cantou da nota desejada. Comece com pouco para preservar a interpretação.'],
['Acústica','Reverb','Simula os reflexos de uma sala. Quanto maior o ambiente, mais distante a voz parece.'],
['Equilíbrio de volume','Compressor','Diminui a diferença entre trechos fracos e fortes.'],
['Brilho e corpo','Equalização / EQ','Altera graves, médios e agudos sem mudar a nota cantada.'],
['Velocidade da batida','BPM','Número de batidas por minuto. Quanto maior, mais rápida a pulsação.'],
['Posição no som','Pan','Escolhe se uma parte soa à esquerda, no meio ou à direita.'],
['Sinal de entrada','Ganho','Amplifica o som de um trecho. Reduza se ele distorcer.'],
['Repetição','Loop','Toca várias vezes o trecho marcado entre A e B.'],
['Pista','Track','Uma camada da música. Você pode gravar voz e instrumentos separadamente.'],
['Trecho de áudio','Clipe','Um pedaço da gravação que você pode mover, cortar ou duplicar.'],
['Notas editáveis','MIDI','Guarda quais notas tocar, quando e por quanto tempo. Escolha um instrumento para ouvi-las.'],
['Sons de toque','Pads','Botões que disparam sons para você criar ritmos.'],
['Mudanças ao longo da música','Automação','Marque pontos para variar o volume durante uma pista.'],
['Transição','Crossfade','Faz um trecho desaparecer enquanto o próximo começa.'],
['Volume percebido','LUFS','Ajuda a comparar o volume de duas músicas. Um número menos negativo costuma soar mais alto.'],
['Finalização','Master','Ajusta a música inteira antes de gerar o arquivo de áudio.']]
function glossary(){modal('O que significa?',gloss.map(([pt,en,def])=>'<details style="margin:12px 0"><summary style="cursor:pointer">'+pt+' · '+en+'</summary><p>'+def+'</p></details>').join(''))}
const helpStudio=document.createElement('button');helpStudio.textContent='ⓘ Entender os controles';helpStudio.onclick=glossary;returnBtn.after(helpStudio)
bind('glossary',glossary)
const glossaryBtn=document.createElement('button');glossaryBtn.innerHTML='ⓘ <span>Dicionário</span>';glossaryBtn.title='Dicionário';glossaryBtn.onclick=glossary;$('links').append(glossaryBtn)
const helpMap={volume:'Volume da parte selecionada',rec:'Grava uma pista sem apagar as anteriores.',play:'Toca a música a partir do cursor.',listen:'Mostra a nota que você canta sem gravar.',cut:'Corta o trecho escolhido na posição do cursor.',trim:'Conserva no trecho apenas a seleção entre A e B.',A:'Define o início da seleção.',B:'Define o fim da seleção.',loop:gloss[7][2],bpm:gloss[4][2],snap:'Encaixa o trecho na divisão rítmica mais próxima.',meter:'Escolhe quantos tempos formam cada compasso.',backup:'Baixa uma cópia editável do projeto.',export:'Gera um arquivo de áudio para ouvir fora do estúdio.',scomp:gloss[2][2],sroom:gloss[1][2],span:gloss[5][2],amount:gloss[0][2],lufs:gloss[14][2],take:'Grava uma nova parte desde o início, ouvindo as partes ativas.',baseFile:'Escolhe um áudio deste dispositivo e o adiciona à música.',practice:'Escuta o microfone sem gravar e mostra a nota mais próxima.',cleanUp:'Compara tratamentos de volume e acústica para a parte escolhida.',saveSong:'Baixa as partes ativas juntas em um único arquivo WAV.',backStep:'Reverte a última alteração na música.',experience:'Guiado mostra instruções, Livre as recolhe e Profissional abre o estúdio com todos os controles.'}
function annotate(){for(const [k,v] of Object.entries(helpMap))if($(k))$(k).title=v}
annotate();new MutationObserver(annotate).observe($('tools'),{childList:true})

new MutationObserver(()=>{if(!front.hidden&&!stage.hidden&&!recording&&!preparing&&/erro|falha|impossível|não consegui|sem áudio|indisponível|incompatível|download|bloquead/i.test($('status').textContent))say($('status').textContent)}).observe($('status'),{childList:true})
let refBpm=null
function arrangementControls(){
 return '<details open><summary>Montar uma base em camadas</summary>'+hint('Use suas notas ou gere uma ideia instrumental. Cada instrumento entra em uma pista separada. Você pode silenciar, trocar volumes e desfazer.')+
 '<details><summary>Referência de estilo (opcional)</summary>'+
 hint('Diga um artista, banda ou música — ou cole um link do YouTube. Isso só lê o título público, nunca baixa áudio de terceiros: o resultado é uma estimativa de andamento e clima para orientar a sua própria composição, e os campos abaixo continuam livres para ajustar.')+
 '<label>Artista, banda ou música<input id="refText" type="text" maxlength="120" placeholder="ex.: Legião Urbana, bossa nova romântica"></label>'+
 '<label>ou link do YouTube<input id="refLink" type="url" maxlength="300" placeholder="https://www.youtube.com/watch?v=…"></label>'+
 row(button('refApply','Usar como referência'))+
 '<p class="assist" id="refNote" role="status"></p></details>'+
 row(choice('arrGenre',['Balada acústica','Pop','Rock','Eletrônica','Valsa']),choice('arrSize',['4 compassos','8 compassos','16 compassos'],1),choice('arrMood',['Maior • aberto','Menor • introspectivo']),button('arrangeNow','Montar base','primary'))+'</details>'
}
bind('refApply',async()=>{
 const link=val('refLink').trim(),text=val('refText').trim()
 if(!link&&!text)throw Error('Escreva um nome ou cole um link do YouTube.')
 $('refNote').textContent='Consultando…'
 const body=link?{mode:'youtube',url:link}:{mode:'text',text}
 const r=await fetch('/api/style-reference',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 const data=await r.json()
 if(!r.ok)throw Error(data.error||'Não foi possível consultar essa referência.')
 $('arrGenre').value=data.style;$('arrMood').value=data.mood;refBpm=data.bpm
 $('refNote').textContent=data.note+(data.source&&data.source.title?' Lido: "'+data.source.title+(data.source.author?'" · '+data.source.author:'"'):'')
})
bind('arrangeNow',async()=>{
 const style=num('arrGenre'),count=4*2**num('arrSize'),minor=num('arrMood'),beats=style===4?3:4
 const tempo=p.tracks.length?p.bpm:refBpm||[76,104,112,122,90][style],dt=60/tempo
 if(count*beats*dt>65)throw Error('Escolha menos compassos para manter a base em até 65 segundos.')
 const scale=minor?[0,2,3,5,7,8,10]:[0,2,4,5,7,9,11]
 const selected=pattern.filter(n=>n!==null)
 const pitch=i=>48+scale[i%7]+12*Math.floor(i/7)
 const layers=[[],[],[]],ids=[[1,6,9],[0,6,3],[2,6,3],[7,6,3],[8,6,0]][style]
 let prev=0
 for(let bar=0;bar<count;bar++){
 const options=[0,1,2,3,4,5].filter(n=>n!==prev)
 const degree=bar===0||bar===count-1?0:bar===count-2?4:options[Math.floor(Math.random()*options.length)]
 prev=degree
 const root=selected.length?48+selected[bar%selected.length]%12:pitch(degree)
 const triad=selected.length?[root,root+(minor?3:4),root+7]:[root,pitch(degree+2),pitch(degree+4)]
 const start=bar*beats*dt
 for(let b=0;b<beats;b++){
 const at=start+b*dt
 if(style===0||style===3){
 for(let i=0;i<2;i++)layers[0].push({n:triad[(2*b+i)%3]+(i?12:0),at:at+i*dt/2,d:dt*.75})
 }else if(b===0||style===4||b===2){
 triad.forEach((n,i)=>layers[0].push({n,at:at+i*.016,d:dt*(style===4?.76:1.5)}))
 }
 if(b===0||b===2&&beats===4)layers[1].push({n:root,at,d:dt*1.65})
 if(style===0||style===4){if(b>0)layers[2].push({n:triad[b%3]+12,at,d:dt*.72})}
 else{layers[2].push({n:b%2?61:60,at,d:.22});layers[2].push({n:62,at:at+dt*.5,d:.07})}
 }
 }
 quiet()
 await job('Montando sua base',async report=>{
 const rendered=[]
 for(let i=0;i<3;i++){report('Preparando '+patches[ids[i]]);await new Promise(r=>setTimeout(r,24));if(E.signal().aborted)throw Error('Criação cancelada.');const buf=synth(layers[i],ids[i],{gain:[.48,.38,.32][i]});rendered.push([patches[ids[i]],A.wav(buf),buf,0])}
 edit(()=>{if(!p.tracks.length){p.bpm=tempo;p.meter=beats+'/4'}for(const args of rendered)add(...args)});fit()
 })
 say('Base pronta em três pistas. Clique em Ouvir ou cante por cima usando fones.')
})

on('baseFile',()=>{$('home').click();$('import').click()})
$('verses').oninput=()=>{p.lyrics=val('verses');persist()}
$('songName').maxLength=120
$('songName').oninput=()=>{p.title=val('songName').trim()||'Sessão sem título';persist()}
on('expandText',()=>$('verses').classList.toggle('large'))
on('saveWords',()=>download(new Blob([p.lyrics],{type:'text/plain'}),p.title+'.txt'))
on('practice',()=>$('listen').click())
on('hear',()=>{if(!player)$('home').click();$('play').click()})
on('take',()=>{if(!recording){$('home').click();prefs.back=true}$('rec').click()})
on('backStep',()=>$('undo').click())
on('saveSong',async()=>{
 stop();locked=true
 try{const result=await A.render(p,0,A.end(p),-1,false);download(result.blob,p.title+'.wav');msg('Áudio pronto. Confira seus downloads.')}
 finally{locked=false}
})
const ribbon=$('ribbon'),ctx2=ribbon.getContext('2d')
function paint(){
 if(front.hidden)return
 $('saveHint').textContent=$('saved').textContent
 if(stage.hidden)return
 $('guide').querySelectorAll('button,select,input').forEach(el=>{if(!el.closest('[data-live]'))el.disabled=!!recording||preparing||locked});$('writerMore').disabled=!!recording||preparing||locked
 $('experience').disabled=$('fresh').disabled=!!recording||preparing||locked;const busy=!!recording||preparing||locked,tuning=!!recording&&!$('listen').disabled,hasSound=A.end(p)>0
 for(const id of ['deep','mySongs','goBack','front','baseFile','backStep','cleanUp','saveSong','hear'])$(id).disabled=busy
 $('parts').inert=busy
 $('take').disabled=$('rec').disabled||locked
 $('take').textContent=recording&&!tuning?'Parar':preparing?'Aguarde…':'Gravar'
 $('practice').disabled=$('listen').disabled||locked
 $('practice').textContent=tuning?'Parar afinador':'Afinador ao vivo'
 $('backStep').disabled=busy||!undo.length
 $('saveWords').disabled=!p.lyrics
 $('hear').disabled=$('saveSong').disabled=busy||!hasSound
 $('cleanUp').disabled=busy||!C();$('quickTune').disabled=$('quickNoise').disabled=busy||!C()
 $('hear').textContent=player?'Parar':'Ouvir'
 $('vocalCue').textContent=recording?($('pitchNote').textContent+'  '+$('frequency').textContent+'  '+$('instruction').textContent):player?'Ouvindo sua música':hasSound?'Vamos ouvir?':'Quando quiser, comece.'
 $('duration').textContent=tuning?'Teste sem gravar':recording||player?$('time').textContent:clock(A.end(p))
 const status=$('status').textContent
 $('helper').textContent=recording?(tuning?'Pare o teste antes de gravar.':'Gravando • Use fones para ouvir a base.'):/falha|não |permiss|erro|aguard|pronto|interromp|lendo|indisponível/i.test(status)?status:locked?'Preparando o áudio…':hasSound?'Use fones. Ao gravar, você ouvirá as partes ativas desde o início.':'Você pode cantar agora ou adicionar uma base antes de gravar.'
 const v=+$('vu').value,tt=(player||recording)?performance.now()/350:0
 ctx2.clearRect(0,0,960,190)
 for(let i=0;i<22;i++){
 ctx2.beginPath();ctx2.strokeStyle=i<11?'#d44325':'#423253';ctx2.lineWidth=1.5
 for(let x=0;x<=960;x+=3){
 const u=x/960*Math.PI
 ctx2.lineTo(x,95+Math.sin(u)**2*((i-11)*3+(30+50*v)*Math.sin(u*5+i*.12+tt)+10*Math.sin(u*11-tt)))
 }
 ctx2.stroke()
 }
}
new MutationObserver(updateRoom).observe($('sheet'),{childList:true})
setInterval(paint,95)
initMacControl();if(link)go('sing');else lobby()
