// Leitor SMF 0 e 1. Conserva eventos não musicais e controladores na reexportação.
export function parse(bytes){
 const dv=new DataView(bytes),raw=new Uint8Array(bytes)
 let i=0
 const int=()=>{i+=4;return dv.getUint32(i-4)},short=()=>{i+=2;return dv.getUint16(i-2)}
 const check=ok=>{if(!ok)throw Error('Arquivo MIDI truncado ou formato não compatível. Use SMF 0 ou 1 em pulsos por semínima.')}
 const vlq=()=>{let v=0;for(let j=0;j<4;j++){const b=dv.getUint8(i++);v=128*v+(b&127);if(b<128)return v}check(false)}
 check(int()===0x4d546864)
 const len=int(),format=short(),count=short(),ppq=short()
 check(len>=6&&format<=1&&count>0&&count<=256&&ppq>0&&ppq<32768)
 i=len+8
 const tracks=[],notes=[]
 for(let track=0;track<count;track++){
 check(int()===0x4d54726b)
 const length=int(),end=i+length,events=[],waiting=new Map()
 check(end<=raw.length)
 let tick=0,status=0
 while(i<end){
 tick+=vlq()
 const start=i
 if(raw[i]>=128)status=raw[i++]
 check(status>=128)
 if(status>=240){
 check([240,247,255].includes(status))
 const meta=status===255?raw[i++]:-1
 const n=vlq();i+=n;check(i<=end)
 if(meta!==47)events.push({tick,d:Array.from(raw.subarray(start,i))})
 status=0;continue
 }
 const kind=status>>4,channel=status&15,a=raw[i++],b=kind===12||kind===13?null:raw[i++]
 check(i<=end&&a<128&&b<128)
 const id=128*channel+a
 if(kind===9&&b){
 const note={track,channel,pitch:a,velocity:b,tick,end:tick+1}
 notes.push(note)
 if(!waiting.has(id))waiting.set(id,[])
 waiting.get(id).push(note)
 }else if(kind===8||kind===9){
 const note=waiting.get(id)?.shift()
 if(note){note.end=Math.max(note.tick+1,tick);note.release=b}
 }else events.push({tick,d:b===null?[status,a]:[status,a,b]})
 check(notes.length<=50000&&events.length<=100000)
 }
 tracks.push({events,tick})
 }
 if(!notes.length)throw Error('O arquivo não contém notas.')
 return {ppq,tracks,format,notes}
}
export function encode(song){
 const header=[77,84,104,100,0,0,0,6,0,song.format,song.tracks.length>>8,song.tracks.length&255,song.ppq>>8,song.ppq&255]
 const chunks=[Uint8Array.from(header)]
 song.tracks.forEach((track,t)=>{
 const events=track.events.slice()
 for(const n of song.notes)if(n.track===t){
 events.push({tick:n.tick,order:2,d:[144+n.channel,n.pitch,n.velocity]},{tick:n.end,order:1,d:[128+n.channel,n.pitch,n.release||0]})
 }
 events.sort((a,b)=>a.tick-b.tick||(a.order||0)-(b.order||0))
 let now=0
 const data=[]
 function put(t,d){
 let delta=t-now;now=t
 if(delta>268435455)throw Error('Intervalo entre eventos muito longo.')
 const seq=[delta&127]
 while(delta>>=7)seq.unshift(128|(delta&127))
 data.push(...seq);for(const v of d)data.push(v)
 }
 for(const e of events)put(e.tick,e.d)
 put(Math.max(now,track.tick),[255,47,0])
 const n=data.length
 chunks.push(Uint8Array.from([77,84,114,107,n>>>24,n>>>16,n>>>8,n]),Uint8Array.from(data))
 })
 return new Blob(chunks,{type:'audio/midi'})
}
export function panel({p,edit,download,$,on,change,num,val,esc}){
 const s=p.midiData
 $('tools').innerHTML='<div class="row"><button class="hot" id="importMidi">Abrir MIDI</button><input type="file" hidden id="midiFile" accept=".mid,.midi">'+(s?'<button id="saveMidi">Exportar MIDI</button><b>'+esc(s.name)+'</b> · '+s.notes.length+' notas · '+s.ppq+' PPQ':'<small>Importe notas de uma gravação MIDI ou use Edição → Transcrever clipe.</small>')+'</div>'
 on('importMidi',()=>$('midiFile').click())
 change('midiFile',async()=>{const f=$('midiFile').files[0];if(!f)return
 if(f.size>2000000)throw Error('Limite de 2 MB para MIDI.')
 const song=parse(await f.arrayBuffer())
 edit(()=>p.midiData={...song,name:f.name,index:0})})
 if(!s)return
 on('saveMidi',()=>download(encode(s),s.name.replace(/\.midi?$/i,'')+'-editado.mid'))
 if(!s.notes.length)return
 const box=$('tools')
 box.insertAdjacentHTML('beforeend','<div class="row"><label>Pista <select id="mTrack"></select></label><label>Grade <select id="mGrid"><option value="4">1/16</option><option value="2">1/8</option><option value="3">Tercina</option><option value="1">1/4</option></select></label><button id="qNotes">Quantizar pista</button><button id="downNote">−1 semitom</button><button id="upNote">+1 semitom</button></div><div class="scrollbox" id="piano"><canvas id="pianoRoll"></canvas></div><div id="notePanel" class="row"></div><small>Selecione um bloco e edite os pulsos, a altura e a intensidade. O MIDI é salvo no projeto e exportado em arquivo separado, sem renderização de instrumento.</small>')
 const track=$('mTrack')
 for(const t of new Set(s.notes.map(n=>n.track)))track.add(new Option('Pista '+(t+1),t))
 if(!s.notes[s.index])s.index=0
 track.value=s.notes[s.index].track
 const list=()=>s.notes.filter(n=>n.track===num('mTrack'))
 const canvas=$('pianoRoll'),ctx=canvas.getContext('2d')
 function show(){
 const notes=list(),sel=s.notes[s.index],top=Math.min(127,Math.max(...notes.map(n=>n.pitch))+2),bottom=Math.max(0,Math.min(...notes.map(n=>n.pitch))-2)
 const beats=Math.max(...notes.map(n=>n.end))/s.ppq,unit=Math.min(58,8100/(beats+1)),scale=unit/s.ppq
 canvas.width=Math.min(8192,Math.max(700,Math.ceil((beats+1)*unit+50)));canvas.height=16*(top-bottom+1)
 ctx.font='11px monospace'
 for(let k=bottom;k<=top;k++){
 const y=(top-k)*16
 ctx.fillStyle=[1,3,6,8,10].includes(k%12)?'#10151d':'#1b2530';ctx.fillRect(0,y,canvas.width,15)
 ctx.fillStyle='#b9ccd6';ctx.fillText(['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][k%12]+(Math.floor(k/12)-1),4,y+12)
 }
 for(let k=0;k<=beats+1;k+=Math.max(1,Math.ceil(5/unit))){
 ctx.fillStyle=k%4?'#2c3841':'#46545d';ctx.fillRect(40+k*unit,0,1,canvas.height)}
 for(const n of notes){
 ctx.fillStyle=n===sel?'#ffe2a3':'#62dbb9';ctx.globalAlpha=n===sel?1:.35+n.velocity/200
 ctx.fillRect(40+n.tick*scale,1+(top-n.pitch)*16,Math.max(2,(n.end-n.tick)*scale),13)}
 ctx.globalAlpha=1
 canvas.onclick=e=>{
 const k=top-Math.floor(e.offsetY/16),tick=(e.offsetX-40)/scale
 const n=notes.find(n=>n.pitch===k&&n.tick<=tick&&Math.max(n.end,n.tick+2/scale)>=tick)
 if(n){s.index=s.notes.indexOf(n);show()}}
 $('notePanel').innerHTML=[['mStart','Início',sel.tick],['mLen','Duração',sel.end-sel.tick],['mNote','Altura',sel.pitch],['mVel','Intensidade',sel.velocity]].map(([k,label,v])=>'<label>'+label+' <input id="'+k+'" type="number" value="'+v+'"></label>').join('')+'<button id="editMidi">Aplicar</button><button id="delMidi">Remover nota</button>'
 on('editMidi',()=>edit(()=>{
 const get=(id,a,b)=>Math.min(b,Math.max(a,Math.round(num(id))))
 sel.tick=get('mStart',0,100000000);sel.end=sel.tick+get('mLen',1,10000000);sel.pitch=get('mNote',0,127);sel.velocity=get('mVel',1,127)}))
 on('delMidi',()=>edit(()=>s.notes.splice(s.index,1)))
 }
 track.onchange=()=>{s.index=s.notes.indexOf(list()[0]);show()}
 for(const [id,delta] of [['downNote',-1],['upNote',1]])on(id,()=>edit(()=>{for(const n of list())n.pitch=Math.max(0,Math.min(127,n.pitch+delta))}))
 on('qNotes',()=>edit(()=>{const step=s.ppq/num('mGrid');for(const n of list()){const t=Math.round(step*Math.round(n.tick/step));n.end+=t-n.tick;n.tick=t}}))
 show()
}
