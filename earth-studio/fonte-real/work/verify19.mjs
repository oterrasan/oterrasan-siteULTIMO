export async function iniciar(){
document.title="Earthsound · EARTH 83";document.head.querySelector("link[rel=stylesheet]").remove();const theme=document.createElement("style");theme.textContent="*{box-sizing:border-box}body{--bg:#ffffff;--line:#d8dfeb;--mint:#ab361f;background:var(--bg);color:#24324b;margin:0;font:14px/1.45 system-ui,sans-serif;color-scheme:light}header,section,nav,footer,.row{display:flex;align-items:center;flex-wrap:wrap;gap:7px}header,footer{background:#ffffff;padding:13px 20px}header,section,nav{border-bottom:1px solid var(--line)}strong{font-size:20px;letter-spacing:-.8px;margin-right:20px}i,output,b{color:var(--mint)}i{font:26px system-ui;vertical-align:-2px}button,select,input,textarea{border:1px solid #d8dfeb;background:#ffffff;border-radius:6px;color:inherit;font:inherit;padding:7px 10px;min-width:0;max-width:100%}input,textarea{background:#ffffff}button,select{cursor:pointer;font-size:13px;font-weight:550}button:hover,button.on{color:var(--mint);border-color:var(--mint)}button:disabled{opacity:.4;cursor:auto}.hot,.hot:hover{background:var(--mint);color:#ffffff;border-color:transparent}#rec,.red{color:#ab361f}#title{width:220px}input[type=number]{width:76px;padding:5px}input[type=range]{vertical-align:middle;padding:0;width:108px}input{accent-color:var(--mint)}textarea{width:100%;resize:vertical}section{padding:9px 14px;background:#ffffff}label,small,footer,p{color:#52617b;font-size:13px}output{font:18px monospace;margin:0 12px}.fill{flex:1}main{display:grid;grid-template-columns:minmax(0,1fr) 274px}aside{padding:18px;background:#ffffff;border-left:1px solid var(--line)}aside label{display:flex;align-items:center;justify-content:space-between;margin:12px 0}aside input[type=range]{width:118px}h2{font-size:17px;margin:0 0 12px}h3{font-size:12px;letter-spacing:1.5px;text-transform:uppercase;color:#52617b;margin:18px 0 10px}#scroll{overflow:auto;height:clamp(290px,40vh,650px);position:relative}#sheet{position:relative;min-height:100%}.lane{height:84px;border-bottom:1px solid var(--line);position:relative;background:repeating-linear-gradient(90deg,transparent 0 calc(var(--unit) - 1px),#ffffff calc(var(--unit) - 1px) var(--unit));background-position-x:174px}.head{background:#ffffff;position:sticky;left:0;z-index:4;height:100%;width:174px;padding:10px;border-right:1px solid #d8dfeb;border-left:3px solid var(--c)}.head div,.clip{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.head button{padding:2px 8px;margin:7px 3px 0 0}.active{background:#d8dfeb}.clip{position:absolute;top:4px;height:75px;background:color-mix(in srgb,var(--c) 19%,#ffffff);border-radius:5px;border:1px solid var(--c);cursor:grab;color:var(--c);font-size:12px;padding:3px 5px;touch-action:none;user-select:none}.selected{outline:2px solid white;z-index:2}.clip canvas{position:absolute;bottom:1px;left:0;width:100%;height:50px}.ruler{height:38px;position:sticky;top:0;z-index:5;background:#ffffff;cursor:crosshair}.ruler span{position:absolute;font:11px monospace;color:#52617b;top:3px}.ruler b{position:absolute;top:16px;white-space:nowrap;font-size:12px}#needle,#range{position:absolute;top:0;bottom:0;pointer-events:none;z-index:3;background:#24324b;width:1px}#range{background:#62e3bd0c;border-inline:1px dashed #ab361f70;z-index:0}.empty{position:sticky;left:0;text-align:center;padding:55px 10px;width:var(--screen);color:#52617b}.empty h2{color:#24324b;font-size:22px}#region,#tools{padding:12px 16px}nav{gap:0;padding:0 10px;background:#ffffff}nav button{border:0;border-radius:0;background:none;color:#52617b;padding:12px}nav button.on{box-shadow:inset 0 -2px var(--mint)}.row{margin:6px 0}dialog{border:1px solid #d8dfeb;background:#ffffff;color:inherit;border-radius:14px;width:min(90vw,660px);padding:24px}dialog::backdrop{background:#04070cbb}#close{float:right}footer{border-top:1px solid var(--line);position:sticky;bottom:0;z-index:7;font-size:12px}#status{max-width:82%;color:var(--mint);overflow-wrap:anywhere}#pulse{width:10px;height:10px;border-radius:50%;background:#d8dfeb}.pads{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.pads button{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.scrollbox{overflow:auto;max-height:240px}.grid{display:grid;grid-template-columns:120px repeat(16,28px);gap:3px;align-items:center}.grid button{padding:4px;min-height:26px}.grid button.on{background:var(--mint);color:#ffffff}.grid button:nth-child(17n+2){border-color:#52617b}hr{border:0;border-top:1px solid var(--line)}@media(max-width:920px){main{display:block}aside{border-top:1px solid var(--line)}header,section{padding:7px}button{padding:6px}aside input[type=range]{width:50%}#title{width:155px}}\n\n.desk{display:flex;overflow:auto;gap:8px;padding-bottom:10px}.strip{flex:0 0 135px;background:#ffffff;border-radius:8px;padding:10px;border-top:3px solid #587a99}.strip.bus{border-color:#68418a;background:#ffffff}.strip.current{border-color:#ab361f}.strip label,.strip meter,.strip select,.stripname{display:block;margin:5px 0;width:114px}.stripname{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.strip small{float:right;color:#ab361f}.strip button{margin-right:4px}.strip input{margin:7px 0}#pianoRoll{cursor:pointer}#piano{border:1px solid var(--line)}nav button{padding:10px 9px}\nbody>section{position:sticky;top:0;z-index:8}html{scroll-padding-block:75px}#results .row{border-bottom:1px solid var(--line);padding:8px 0}#results select{max-width:170px}#results button:first-child{color:#774610}#scroll{height:clamp(260px,33vh,470px)}@media(max-width:800px){body>section{position:static}}\n\n#tools a{color:#ab361f;text-underline-offset:4px}\n@media(max-width:760px){\n body{overflow-x:hidden}article,aside,main,section,header,#tools{min-width:0;max-width:100%}\n header{gap:5px}header strong{font-size:17px;margin-right:3px}header #title{flex:1;min-width:100px}header .fill{display:none}header button{padding:8px 6px;font-size:12px}\n body>section{position:sticky;top:0;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:5px;z-index:8}\n body>section #rec{grid-row:1;grid-column:1/4;min-height:44px;background:#45212c;border-color:#b75567;font-size:16px}\n body>section #play{grid-row:1;grid-column:4/7;font-size:16px;min-height:44px}\n #time{grid-column:1/3;grid-row:2;margin:0;text-align:center;font-size:16px}\n #macOpen{grid-column:3/5;grid-row:2}#vu{grid-column:5/7;grid-row:2;width:100%}\n body>section .fill,body>section #pulse,body>section label:has(#click){display:none}\n body>section label:has(#bpm){grid-column:span 2}body>section label:has(#loop),body>section label:has(#snap){grid-column:span 3}\n body>section label{font-size:12px}#bpm{width:53px}#meter{padding:5px 1px}\n #scroll{height:225px}#region,#tools{padding:8px}#tabs{display:flex;overflow:auto;flex-wrap:nowrap;padding:0}#tabs button{white-space:nowrap;min-height:44px}\n #status{max-width:100%;font-size:12px}footer{font-size:0;padding:9px}input,textarea{font-size:16px}\n #tools button,#edits button{min-height:40px}#tools .row{row-gap:8px}#tools select{max-width:100%}\n #lower{scroll-margin-top:195px}\n #tabs button{flex:0 0 auto;padding:10px 14px;min-width:max-content}\n body:not(.mac-device) #macOpen{display:none}\n body:not(.mac-device) #vu{grid-column:3/7}\n #scroll .empty{padding:40px 10px}\n #status{overflow-wrap:anywhere}footer{padding:10px 8px;gap:0}\n #edits button,#tools button{overflow-wrap:anywhere}\n}\n\n#tunerPanel:not([hidden]){background:#ffffff;display:flex;align-items:center;justify-content:center;gap:5vw;padding:12px;border-bottom:1px solid #d8dfeb}\n#pitchNote{font-size:32px;font-weight:700;color:var(--mint);line-height:1.2}\n.dial{text-align:center;width:min(420px,45vw)}\n#scale{height:8px;border-radius:6px;position:relative;background:linear-gradient(90deg,#aa8250,#506675 44%,#ab361f 45% 55%,#506675 56%,#aa8250);margin:10px 0 5px}\n#pin{position:absolute;width:4px;height:18px;top:-5px;background:white;box-shadow:0 0 5px black;transform:translateX(-50%);transition:left .08s}\n.ends{display:flex;justify-content:space-between}\n#frequency{min-width:135px;font-variant-numeric:tabular-nums}\n#listen{border-color:#418478;color:#ab361f}\n.simple main{display:block}\n.simple aside:not(:has(video:not([hidden]))),.simple .advanced,.simple #pulse,.simple #region,.simple #edits,.simple #blank,.simple #mark,.simple #backup,.simple #meter{display:none}\n.simple.editing #edits{display:flex}.simple.editing #region{display:block}\n.simple #tabs{display:flex;flex-wrap:wrap;gap:4px;padding:6px 10px}\n.simple #tabs button{padding:10px;font-size:14px}\n#allTools{margin:4px 0 4px auto;border-color:#407269;color:#ab361f}\n.simple #rec{background:#ffffff;border-color:#a64459}\n.simple #tools{max-width:1050px;margin:auto}\n.simple #scroll{height:clamp(208px,32vh,500px)}\n.simple #tools .row{gap:12px}\n.simple #tools label{font-size:14px;color:#24324b}\n.simple #tools p{line-height:1.6}\n.simple:not(.mac-device) #macOpen{display:none}\n@media(max-width:760px){\n body>section #listen{grid-row:2;grid-column:3/5;min-height:40px}\n body>section #macOpen{grid-row:2;grid-column:5/7}\n body:not(.mac-device)>section #vu{grid-column:5/7}\n .mac-device #vu{grid-row:3;grid-column:4/7}\n #tunerPanel:not([hidden]){display:grid;grid-template-columns:auto auto;gap:5px 12px}\n .dial{grid-column:1/3;grid-row:2;width:88vw}\n #pitchNote{font-size:23px}\n .simple #tabs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));padding:5px}\n .simple #tabs button,.simple #allTools{font-size:13px;min-width:0;width:100%;padding:6px;white-space:normal;min-height:40px}\n .simple #scroll{height:175px}.simple #scroll .empty{padding:15px 8px}\n .simple #tools .row{gap:8px}\n .simple header #saved{font-size:11px}\n .simple #import{flex:auto}\n}\n\n.noTracks #needle,.noTracks #range{display:none}\n#tools summary{cursor:pointer;color:var(--mint);margin:12px 0}\n.simple #tools p:first-child{margin-top:0}\n@media(max-width:760px){.simple #tabs button{font-size:12px}.simple #scroll .empty h2{font-size:19px}}\n";document.head.append(theme);document.body.innerHTML="<header><strong><svg viewBox=\"0 0 40 40\" width=\"35\" height=\"35\"><circle cx=\"20\" cy=\"20\" r=\"20\" fill=\"#e95638\"/><path d=\"M8 20h4m2-6v12m4-17v22m4-18v14m4-11v8m3-4h3\" stroke=\"white\" stroke-width=\"2.4\" stroke-linecap=\"round\"/></svg> Earthsound</strong><input aria-label=\"Nome do projeto\" id=\"title\" maxlength=\"120\"><small id=\"saved\">Local</small><span class=\"fill\"></span><button id=\"mode\">Modo completo</button><button id=\"versions\">Projetos</button><button id=\"save\">Salvar versão</button><button id=\"backup\">Baixar projeto</button><button class=\"hot\" id=\"export\">Salvar áudio ↗</button></header>\n<section><button id=\"undo\" title=\"Desfazer Ctrl Z\">↶</button><button id=\"redo\" title=\"Refazer Ctrl Y\">↷</button><button id=\"home\" title=\"Voltar ao início\">|◀</button><button class=\"hot\" id=\"play\">▶ Ouvir</button><button id=\"rec\">● Gravar</button><button id=\"listen\">Afinador ao vivo</button><button id=\"fastNoise\">Limpar ruído</button><button id=\"fastTune\">Afinar gravação</button><button id=\"macOpen\">Microfone do Mac</button><output id=\"time\">00:00.00</output><label>BPM <input id=\"bpm\" type=\"number\" min=\"30\" max=\"300\"></label><select aria-label=\"Compasso\" id=\"meter\"><option>4/4</option><option>3/4</option><option>6/8</option><option>5/4</option></select><label><input id=\"snap\" type=\"checkbox\"> Grade</label><label><input id=\"loop\" type=\"checkbox\"> Loop</label><label><input id=\"click\" type=\"checkbox\"> Pulso visual</label><div id=\"pulse\"></div><span class=\"fill\"></span><meter id=\"vu\" min=\"0\" max=\"1\" high=\".91\" optimum=\".4\"></meter></section>\n<div id=\"tunerPanel\" hidden><div><small id=\"sourceHint\"></small><div id=\"pitchNote\">—</div></div><div class=\"dial\"><b id=\"instruction\">Cante uma nota ou toque uma corda</b><div id=\"scale\"><span id=\"pin\"></span></div><div class=\"ends\"><small>Grave</small><small>No tom</small><small>Agudo</small></div></div><small id=\"frequency\"></small></div>\n<main><article><section><button class=\"hot\" id=\"import\">＋ Adicionar áudio</button><button id=\"blank\">＋ Nova pista</button><button id=\"mark\">⚑ Marcador</button><span class=\"fill\"></span><label>Zoom <input type=\"range\" min=\"2\" max=\"180\" value=\"18\" id=\"zoom\"></label><button id=\"fit\">Ajustar</button></section>\n<div id=\"scroll\"><div id=\"sheet\"></div></div>\n<section id=\"edits\"><button id=\"cut\">Dividir</button><button id=\"trim\">Manter trecho A–B</button><button id=\"dup\">Duplicar</button><button id=\"reverse\">Inverter</button><button id=\"remove\">Excluir trecho</button><span class=\"fill\"></span><button id=\"A\">A</button><input type=\"number\" id=\"start\" min=\"0\" step=\".01\" aria-label=\"Início em segundos\"><button id=\"B\">B</button><input type=\"number\" min=\"0\" step=\".01\" id=\"end\" aria-label=\"Fim em segundos\"></section>\n<div id=\"region\"></div><div id=\"lower\"><nav id=\"tabs\"></nav><div id=\"tools\"></div></div></article>\n<aside><video id=\"video\" hidden muted playsinline style=\"width:100%\"></video><div id=\"inspector\"></div></aside></main>\n\n<footer><span id=\"status\" role=\"status\">Clique em Gravar para começar ou use o Afinador para testar sua voz.</span><span class=\"fill\"></span>EARTH 83　 /　 WEB 1.9</footer>\n<dialog id=\"modal\"><button id=\"close\">Fechar ×</button><div id=\"body\"></div></dialog>\n<input type=\"file\" multiple hidden id=\"audio\"><input type=\"file\" hidden id=\"restore\" accept=\".earth\">";
const engineAssets={"ffJS":["@ffmpeg/core@0.12.10/dist/esm/ffmpeg-core.js","Z6SPEWRfhUOfP95PIRkELBazdLkQIGt6eiTzQuKNyuM="],"ffWASM":["@ffmpeg/core@0.12.10/dist/esm/ffmpeg-core.wasm","n1eUelvVMNjwDFs/LLKjSS+qfl2CMxU0LWqGVtCmt7c="],"rbJS":["rubberband-wasm@3.3.0/dist/index.esm.js","muLG4Jz99QKyiJkiWntA8ufUNL3fD8dvpSq3CWv/+io="],"rbWASM":["rubberband-wasm@3.3.0/dist/rubberband.wasm","SW2IC0tYXir7Z75Wz44U8U2OHJEfcyrwvmC4JvB8BNw="]};
const E=await (async()=>{
class ImportError extends Error {}
function verifyAudio(ok){
  if(!ok)throw new ImportError('Cabeçalho inválido ou áudio incompleto. Confira se o arquivo foi copiado inteiro.')
}
function tag(v,p){
  return String.fromCharCode(v.getUint8(p),v.getUint8(p+1),v.getUint8(p+2),v.getUint8(p+3))
}
function* chunks(v,start,end,le){
  for(let p=start;p+8<=end;){
    const size=v.getUint32(p+4,le), stop=p+8+size
    verifyAudio(stop<=end)
    yield {id:tag(v,p),data:p+8,end:stop,size}
    p=stop+(size&1)
  }
}
function waveFile(ch,rate,bits,format,bytes){
  verifyAudio(ch>=1&&ch<=32&&rate>=1000&&rate<=768000&&bytes.length>0)
  const stride=ch*bits/8
  verifyAudio(Number.isInteger(stride)&&stride>0&&bytes.length%stride===0)
  const header=new DataView(new ArrayBuffer(44))
  header.setUint32(0,0x52494646)
  header.setUint32(4,36+bytes.length+(bytes.length&1),true)
  header.setUint32(8,0x57415645)
  header.setUint32(12,0x666d7420)
  header.setUint32(16,16,true)
  header.setUint16(20,format,true)
  header.setUint16(22,ch,true)
  header.setUint32(24,rate,true)
  header.setUint32(28,rate*stride,true)
  header.setUint16(32,stride,true)
  header.setUint16(34,bits,true)
  header.setUint32(36,0x64617461)
  header.setUint32(40,bytes.length,true)
  return new Blob([header,bytes,new Uint8Array(bytes.length&1)],{type:'audio/wav'})
}
function expandLaw(byte,alaw){
  const u=byte^(alaw?85:255), exponent=(u>>4)&7, mantissa=u&15
  if(alaw){
    const magnitude=exponent?((mantissa*16+264)<<(exponent-1)):mantissa*16+8
    return u&128?magnitude:-magnitude
  }
  const magnitude=((mantissa*8+132)<<exponent)-132
  return u&128?-magnitude:magnitude
}
function decodeIma4(v,start,length,ch){
  // Apple IMA4 uses one 34-byte packet per channel for each 64-frame group.
  verifyAudio(length>0&&length%(34*ch)===0)
  const steps=[7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767]
  const changes=[-1,-1,-1,-1,2,4,6,8]
  const out=new Uint8Array(length/34*128), pcm=new DataView(out.buffer)
  for(let c=0;c<ch;c++){
    let sample=0,index=-1,frame=0
    for(let p=start+c*34;p<start+length;p+=34*ch){
      const head=v.getInt16(p), predictor=head&~127
      verifyAudio((head&127)<=88)
      if(index!==(head&127)||Math.abs(sample-predictor)>127)sample=predictor
      index=head&127
      for(let j=0;j<64;j++){
        const n=(v.getUint8(p+2+(j>>1))>>((j&1)*4))&15, step=steps[index]
        const delta=(step>>3)+(n&1?step>>2:0)+(n&2?step>>1:0)+(n&4?step:0)
        sample=Math.max(-32768,Math.min(32767,sample+(n&8?-delta:delta)))
        index=Math.min(88,Math.max(0,index+changes[n&7]))
        pcm.setInt16((frame++*ch+c)*2,sample,true)
      }
    }
  }
  return out
}
function readAiff(v,end,kind){
  let common,sound
  for(const part of chunks(v,12,end,false)){
    if(part.id==='COMM')common=part
    if(part.id==='SSND')sound=part
  }
  verifyAudio(common?.size>=(kind==='AIFC'?22:18)&&sound?.size>=8)
  const p=common.data,ch=v.getUint16(p),frames=v.getUint32(p+2),bits=v.getUint16(p+6)
  const rate=Math.round((v.getUint32(p+10)+v.getUint32(p+14)/2**32)*2**(v.getUint16(p+8)-16383-31))
  const start=sound.data+8+v.getUint32(sound.data),length=sound.end-start
  verifyAudio(ch>0&&ch<=32&&rate>=1000&&rate<=768000&&length>0)
  const codec=kind==='AIFC'?tag(v,p+18).toLowerCase():'none'
  if(codec==='ima4')return waveFile(ch,rate,16,1,decodeIma4(v,start,length,ch))
  const law=['ulaw','alaw'].includes(codec),float=['fl32','fl64'].includes(codec)
  if(!law&&!float&&!['none','twos','sowt','in24','in32','raw '].includes(codec))
    throw new ImportError('Compressão '+kind+' não suportada ('+codec+'). Exporte a faixa em WAV PCM.')
  const width=law?1:float?Number(codec.slice(2))/8:Math.ceil(bits/8)
  verifyAudio(width>=1&&width<=(float?8:4))
  const count=frames?frames*ch:Math.floor(length/(width*ch))*ch
  verifyAudio(count>0&&count*width<=length)
  const outWidth=law?2:float?4:width
  const bytes=new Uint8Array(count*outWidth),dst=new DataView(bytes.buffer)
  for(let i=0,pos=start;i<count;i++,pos+=width){
    if(law)dst.setInt16(i*2,expandLaw(v.getUint8(pos),codec==='alaw'),true)
    else if(float)dst.setFloat32(i*4,width===4?v.getFloat32(pos):v.getFloat64(pos),true)
    else if(width===1)bytes[i]=v.getUint8(pos)^(codec==='raw '?0:128)
    else for(let k=0;k<width;k++)bytes[i*width+k]=v.getUint8(pos+(codec==='sowt'?k:width-1-k))
  }
  return waveFile(ch,rate,outWidth*8,float?3:1,bytes)
}
function readAvi(v,end){
  let track=0,stream,fmt,movie
  for(const part of chunks(v,12,end,true)){
    if(part.id!=='LIST'||part.size<4)continue
    const type=tag(v,part.data)
    if(type==='movi')movie=part
    if(type!=='hdrl')continue
    for(const list of chunks(v,part.data+4,part.end,true)){
      if(list.id!=='LIST'||list.size<4||tag(v,list.data)!=='strl')continue
      let isAudio=false,format
      for(const item of chunks(v,list.data+4,list.end,true)){
        if(item.id==='strh'&&item.size>=4)isAudio=tag(v,item.data)==='auds'
        if(item.id==='strf')format=item
      }
      if(isAudio&&!stream){stream=String(track).padStart(2,'0')+'wb';fmt=format}
      track++
    }
  }
  if(!stream)throw new ImportError('Este AVI não contém uma faixa de áudio.')
  verifyAudio(movie&&fmt?.size>=16)
  const p=fmt.data,ch=v.getUint16(p+2,true),rate=v.getUint32(p+4,true),bits=v.getUint16(p+14,true)
  let codec=v.getUint16(p,true)
  if(codec===65534&&fmt.size>=40)codec=v.getUint16(p+24,true)
  function* packets(list,nested){
    for(const item of chunks(v,list.data+4,list.end,true)){
      if(item.id===stream&&item.size)yield item
      if(!nested&&item.id==='LIST'&&item.size>=4&&tag(v,item.data)==='rec ')yield* packets(item,true)
    }
  }
  let length=0
  for(const item of packets(movie,false))length+=item.size
  if(!length)throw new ImportError('A faixa de áudio deste AVI está vazia.')
  const bytes=new Uint8Array(length)
  let offset=0
  for(const item of packets(movie,false)){
    bytes.set(new Uint8Array(v.buffer,item.data,item.size),offset)
    offset+=item.size
  }
  if(codec===85)return new Blob([bytes],{type:'audio/mpeg'})
  if((codec===1&&[8,16,24,32].includes(bits))||(codec===3&&bits===32))return waveFile(ch,rate,bits,codec,bytes)
  throw new ImportError('AVI com áudio não suportado (código '+codec+'). Use uma faixa PCM ou MP3.')
}
function prepareVoice(buffer,original){
  const v=new DataView(buffer)
  if(v.byteLength<12)throw new ImportError('O arquivo está vazio ou incompleto.')
  const head=tag(v,0),kind=tag(v,8)
  const avi=head==='RIFF'&&kind==='AVI ',aiff=head==='FORM'&&['AIFF','AIFC'].includes(kind)
  if(!aiff&&!avi)return {play:original,kind:head==='RIFF'&&kind==='WAVE'?'WAV':''}
  const end=8+v.getUint32(4,avi)
  verifyAudio(end>=12&&end<=v.byteLength)
  return {play:avi?readAvi(v,end):readAiff(v,end,kind),kind:kind.trim()}
}
function encodeWav(data,rate){
  const bytes=new Uint8Array(data[0].length*data.length*2),view=new DataView(bytes.buffer)
  for(let c=0;c<data.length;c++){
    const x=data[c]
    for(let i=0;i<x.length;i++)view.setInt16(2*(data.length*i+c),Math.max(-32768,Math.min(32767,Math.round(x[i]*32767))),true)
  }
  return waveFile(data.length,rate,16,1,bytes)
}
// Move frases inteiras nas pausas. A posição dos ataques internos permanece a do cantor.
function alignPhrases(data,bpm,rate){
  const hop=Math.round(rate*.01),levels=[]
  let peak=0
  for(let i=0;i<data.length;i+=hop){
    let sum=0
    for(let j=i;j<Math.min(data.length,i+hop);j++)sum+=data[j]**2
    const rms=Math.sqrt(sum/hop)
    levels.push(rms)
    peak=Math.max(peak,rms)
  }
  const threshold=peak*.047,steps=[]
  let last=-1
  for(let i=0;i<levels.length;i++){
    if(levels[i]<=threshold)continue
    if(last<0||i-last>=25)steps.push(i)
    last=i
  }
  const grid=rate*30/bpm
  const changes=steps.map((i,j)=>{
    const pos=i*hop,cut=j===0?0:pos-4*hop
    const shift=Math.round(Math.max(-.065*rate,Math.min(.065*rate,Math.round(pos/grid)*grid-pos)))
    return {cut,shift:Math.max(shift,-pos)}
  })
  if(!changes.length)return 0
  const out=new Float32Array(data.length)
  // Interpolação do deslocamento só nas pausas que delimitam frases.
  let previous=changes[0].shift,start=0
  for(let k=1;k<=changes.length;k++){
    const stop=changes[k]?.cut??data.length
    const target=changes[k]?.shift??previous
    const transition=Math.round(.16*rate)
    for(let i=start;i<stop;i++){
      const alpha=Math.max(0,1-(stop-i)/transition)
      const src=i-previous-(target-previous)*alpha
      const lo=Math.floor(src),frac=src-lo
      out[i]=(data[lo]||0)*(1-frac)+(data[lo+1]||0)*frac
    }
    previous=target
    start=stop
  }
  data.set(out)
  return changes.filter(c=>c.shift!==0).length
}

const enginePath='/assets/earth-engines/'
async function separateEngine({model,left,right,base},progress){
  const ort=await import(base+'ort.mjs')
  ort.env.wasm.numThreads=1
  ort.env.wasm.wasmPaths=base
  const {DemucsProcessor}=await import(base+'demucs/index.js')
  const dsp=new DemucsProcessor({ort,sessionOptions:{executionProviders:['wasm']},onProgress:p=>progress(Math.min(98,Math.round(95*p.currentSegment/Math.ceil(left.length/257985))))})
  await dsp.loadModel(await model.arrayBuffer())
  progress(3)
  const data=await dsp.separate(left,right)
  return ['vocals','drums','bass','other'].map(k=>[data[k].left,data[k].right])
}
let languageModel,taskController
async function inferText(file,task,question,update){
  if(!languageModel){
    const {Wllama}=await import(location.origin+enginePath+'wllama.js')
    const llm=new Wllama({'single-thread/wllama.wasm':location.origin+enginePath+'wllama.wasm'})
    try{
      await llm.loadModel([file],{n_ctx:1536,n_threads:1,n_batch:128})
      languageModel=llm
    }catch(e){await llm.exit().catch(()=>{});throw e}
  }
  const clean=s=>s.replaceAll(/<\|.*?\|>/g,'').slice(-1400)
  const prompt='<|im_start|>system\n'+task+' Responda em português brasileiro.<|im_end|>\n<|im_start|>user\n'+clean(question)+'<|im_end|>\n<|im_start|>assistant\n'
  if(taskController?.signal.aborted)throw Error('Operação cancelada.')
  const reply=await languageModel.createCompletion(prompt,{abortSignal:taskController?.signal,nPredict:200,sampling:{temp:.74,top_k:35,top_p:.91,penalty_repeat:1.12},stopTokens:[151645,151643],onNewToken:(_id,_piece,text)=>update(text)})
  if(taskController?.signal.aborted)throw Error('Operação cancelada.')
  if(!reply.trim())throw Error('Sem resposta do modelo. Tente uma descrição mais curta.')
  return reply.trim()
}
function runEngine(fn,data,notify){
  const code='const run='+fn.toString()+'; self.onmessage=async({data})=>{try{const result=await run(data,progress=>postMessage({progress}));postMessage({result})}catch(e){postMessage({error:e.message})}}'
  const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}))
  const worker=new Worker(url,{type:'module'})
  URL.revokeObjectURL(url)
  return new Promise((resolve,reject)=>{
    const signal=taskController?.signal
    const cancel=()=>finish('Operação cancelada.')
    if(signal?.aborted)return cancel()
    signal?.addEventListener('abort',cancel,{once:true})
    function finish(error,result){
      signal?.removeEventListener('abort',cancel)
      worker.terminate()
      if(error)reject(new Error(error))
      else resolve(result)
    }
    worker.onmessage=({data})=>{
      if(data.progress!==undefined)notify(data.progress)
      else finish(data.error,data.result)
    }
    worker.onerror=e=>finish(e.message||'O navegador interrompeu o processamento.')
    worker.postMessage(data)
  })
}
// Análise por diferença normalizada (YIN) em sinal reduzido, síntese no sinal original.
function vocalEngine({samples:x,rate,amount,third,root,minor,clean,space,analysisOnly,plan,dry},progress){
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
    const delta=plan?(plan[f]<0?0:clamp(plan[f]-center,-3,3)):clamp(target-center,-1.05,1.05)*amount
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
      smoothed+=(1-Math.exp(-period/(rate*.022)))*(change-smoothed)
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
  const main=amount?psola(tune,false):x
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
    for(let i=0;i<n;i++)peak=Math.max(peak,Math.abs(main[i]))
    if(peak>.995)for(let i=0;i<n;i++)main[i]*=.995/peak
  }
  if(backing)polish(backing)
  pitches.sort((a,b)=>a-b)
  return {main,backing,voiced:Math.round(voiced/frames*100),cents:Math.round(100*shift/(voiced||1)),median:pitches[pitches.length>>1]||0}
}
{encodeWav, alignPhrases, runEngine, vocalEngine, separateEngine, inferText, enginePath};
function signal(){return taskController?.signal}
function begin(){taskController=new AbortController()}
function cancel(){taskController?.abort()}


return {prepareVoice,encodeWav,alignPhrases,runEngine,vocalEngine,separateEngine,inferText,enginePath,begin,cancel,signal}})();
const {prepareVoice,encodeWav}=E;
const A=await (async()=>{

const rate=44100, buffers=new Map(), blobs=new Map()
const Context=window.AudioContext||window.webkitAudioContext
const ctx=(()=>{try{return new Context({sampleRate:rate})}catch{return new Context()}})()
async function decode(blob){
 const {play}=prepareVoice(await blob.arrayBuffer(),blob)
 return ctx.decodeAudioData(await play.arrayBuffer())
}
function floatWav(b){
 const n=b.numberOfChannels,arr=Array.from({length:n},(_,i)=>b.getChannelData(i)),data=new Float32Array(n*b.length)
 for(let i=0;i<b.length;i++)for(let j=0;j<n;j++)data[i*n+j]=arr[j][i]
 const h=new DataView(new ArrayBuffer(44))
 for(const [off,t] of [[0,'RIFF'],[8,'WAVEfmt '],[36,'data']])for(let i=0;i<t.length;i++)h.setUint8(off+i,t.charCodeAt(i))
 for(const [off,v] of [[4,36+data.byteLength],[16,16],[24,rate],[28,rate*4*n],[40,data.byteLength]])h.setUint32(off,v,true)
 for(const [off,v] of [[20,3],[22,n],[32,n*4],[34,32]])h.setUint16(off,v,true)
 return new Blob([h,data],{type:'audio/wav'})
}
function wav(b){return encodeWav(Array.from({length:b.numberOfChannels},(_,i)=>b.getChannelData(i)),rate)}
function make(data){
 const b=ctx.createBuffer(data.length,data[0].length,rate)
 data.forEach((d,i)=>b.copyToChannel(d,i));return b
}
function slice(c){
 const b=buffers.get(c.id),a=Math.round(c.off*rate),n=Math.round(c.len*c.speed*rate)
 return Array.from({length:Math.min(2,b.numberOfChannels)},(_,i)=>{
 const x=b.getChannelData(i).slice(a,a+n);return c.rev?x.reverse():x})
}
function section(c,l,r){
 const a=Math.max(l,c.at),z=Math.min(r,c.at+c.len)
 if(z-a<.001)return null
 return {...c,at:a,len:z-a,off:c.off+(c.rev?c.at+c.len-z:a-c.at)*c.speed,fi:Math.max(0,c.fi-(a-c.at)),fo:Math.max(0,c.fo-(c.at+c.len-z))}
}
const end=p=>Math.max(0,...p.tracks.flatMap(t=>t.clips.map(c=>c.at+c.len)))
function track(name){return {name,vol:85,pan:0,bass:0,mid:0,treble:0,hp:0,comp:0,echo:0,room:0,auto:[],clips:[]}}
const clip=(id,name,at)=>({id,name,at,off:0,len:buffers.get(id).duration,speed:1,rev:false,fi:0,fo:0,gain:100})
function gain(ac,v){const g=ac.createGain();g.gain.value=v;return g}
function eq(ac,node,type,f,v){
 const e=ac.createBiquadFilter();e.type=type;e.frequency.value=f;e.gain.value=v;node.connect(e);return e
}
function compressor(ac,node,amount){
 const e=ac.createDynamicsCompressor(); e.threshold.value=-amount;e.ratio.value=4;e.attack.value=.008;e.release.value=.19;node.connect(e);return e
}
function automation(param,points,from,to,now){
 if(!points.length)return
 const value=t=>{
 const b=points.findIndex(p=>p[0]>=t)
 if(b<0)return points.at(-1)[1]
 if(!b)return points[0][1]
 const [x,y]=points[b-1],[u,v]=points[b];return y+(v-y)*(t-x)/(u-x)}
 param.setValueAtTime(value(from)/100,now)
 for(const [t,v] of points)if(t>from&&t<to)param.linearRampToValueAtTime(v/100,now+t-from)
 param.linearRampToValueAtTime(value(to)/100,now+to-from)
}
function schedule(ac,p,from,to,now,dest,only=-1){
 const master=gain(ac,p.master/100),solo=p.tracks.some(t=>t.solo),nodes=[],stops=[]
 let out=master
 if(p.color)out=eq(ac,out,'highshelf',3600,p.color)
 if(p.compress)out=compressor(ac,out,15)
 out.connect(dest)
 function monitor(vol,pan){
 const tap=ac.createAnalyser();tap.fftSize=512;pan.connect(tap)
 return {vol,pan,tap,data:new Float32Array(512)}
 }
 const buses=only>=0?[]:Array.from({length:4},(_,i)=>{
 const settings=p.groups?.[i]||{vol:100,pan:0}
 const vol=gain(ac,settings.vol/100),pan=ac.createStereoPanner();pan.pan.value=settings.pan/100
 const fx=settings.comp?compressor(ac,vol,settings.comp):vol
 fx.connect(pan).connect(master)
 return monitor(vol,pan)
 })
 p.tracks.forEach((t,i)=>{
 if(only>=0?i!==only:t.mute||solo&&!t.solo)return
 const input=gain(ac,1),vol=gain(ac,t.vol/100),pan=ac.createStereoPanner(),auto=gain(ac,1)
 nodes[i]=monitor(vol,pan);pan.pan.value=t.pan/100
 let fx=input
 if(!t.bypass){
 if(t.hp)fx=eq(ac,fx,'highpass',t.hp,0)
 for(const [k,f,type] of [['bass',150,'lowshelf'],['mid',1200,'peaking'],['treble',5600,'highshelf']])if(t[k])fx=eq(ac,fx,type,f,t[k])
 if(t.comp)fx=compressor(ac,fx,t.comp)
 for(const [delay,v] of [[30/p.bpm,t.echo],[60/p.bpm,t.echo*.5],[.031,t.room],[.047,t.room*.7],[.082,t.room*.5],[.113,t.room*.3]])if(v){
 const d=ac.createDelay(3);d.delayTime.value=delay;fx.connect(d).connect(gain(ac,v/100)).connect(vol)}
 }
 fx.connect(vol).connect(auto).connect(pan).connect(buses[t.group-1]?.vol||master)
 automation(auto.gain,t.auto,from,to,now)
 for(const c of t.clips){
 const s=section(c,from,to);if(!s)continue
 const src=ac.createBufferSource(),g=gain(ac,1),start=now+s.at-from
 src.buffer=s.rev?make(slice(s)):buffers.get(c.id);src.playbackRate.value=c.speed
 const amp=x=>c.gain/100*Math.max(0,Math.min(1,c.fi?x/c.fi:1,c.fo?(c.len-x)/c.fo:1))
 const a=s.at-c.at,b=a+s.len
 g.gain.setValueAtTime(amp(a),start)
 for(const x of [c.fi,c.len-c.fo,c.len*c.fi/(c.fi+c.fo)].sort((x,y)=>x-y))if(x>a&&x<b)g.gain.linearRampToValueAtTime(amp(x),start+x-a)
 g.gain.linearRampToValueAtTime(amp(b),start+s.len)
 src.connect(g).connect(input);src.start(start,s.rev?0:s.off);src.stop(start+s.len);stops.push(src)
 }
 })
 return {nodes,buses,stop(){master.disconnect();for(const s of stops)s.stop()}}
}
async function render(p,a,b,only,normalize){
 if(!(b>a)||b-a>1800)throw Error('Escolha um intervalo de até 30 minutos.')
 const ac=new OfflineAudioContext(2,Math.ceil(rate*(b-a)),rate)
 schedule(ac,p,a,b,0,ac.destination,only)
 const buf=await ac.startRendering(),channels=[buf.getChannelData(0),buf.getChannelData(1)]
 let peak=0,sum=0
 for(const x of channels)for(let i=0;i<x.length;i++){peak=Math.max(peak,Math.abs(x[i]));sum+=x[i]*x[i]}
 if(!peak)throw Error('Saída silenciosa. Verifique as pistas e o intervalo.')
 const k=normalize?.89125/peak:1
 if(normalize)for(const x of channels)for(let i=0;i<x.length;i++)x[i]*=k
 const db=v=>(20*Math.log10(v)).toFixed(1)
 return {channels,get blob(){return wav(buf)},report:'Pico '+db(peak*k)+' dBFS · RMS '+db(k*Math.sqrt(sum/(2*buf.length)))+' dBFS'+(peak*k>1?' · Há saturação. Reduza o master.':'')}
}

return {rate,buffers,blobs,ctx,decode,wav,floatWav,make,slice,section,end,track,clip,schedule,render}})();
const {buffers,blobs,decode}=A;
const DB=await (async()=>{

const db=await new Promise((resolve,reject)=>{
 const r=indexedDB.open('earthsound-83',1)
 r.onupgradeneeded=()=>{for(const k of ['audio','projects'])r.result.createObjectStore(k)}
 r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)
})
function read(k,id){
 return new Promise((resolve,reject)=>{
 const s=db.transaction(k).objectStore(k),r=id?s.get(id):s.getAll()
 r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)
 })
}
const list=()=>read('projects')
async function metadata(item){
 return new Promise((resolve,reject)=>{
 const tx=db.transaction('projects','readwrite')
 tx.oncomplete=resolve;tx.onabort=()=>reject(tx.error)
 tx.objectStore('projects').put(item,item.key)
 })
}
const ids=p=>[...new Set([...p.tracks.flatMap(t=>t.clips.map(c=>c.id)),...p.pads.filter(Boolean).map(c=>c.id)])]
const written=new Set()
async function save(p,key='draft'){
 const keys=ids(p).filter(id=>!written.has(id))
 await new Promise((resolve,reject)=>{
 const tx=db.transaction(['audio','projects'],'readwrite')
 tx.oncomplete=resolve;tx.onabort=()=>reject(tx.error)
 for(const id of keys)tx.objectStore('audio').put(blobs.get(id),id)
 tx.objectStore('projects').put({key,time:Date.now(),p},key)
 })
 keys.forEach(id=>written.add(id))
}
function backup(p){
 const files=ids(p).map(k=>blobs.get(k))
 const head=new TextEncoder().encode(JSON.stringify({format:'earth-1',p,sizes:files.map(f=>f.size)}))
 return new Blob([new Uint32Array([head.length]),head,...files])
}
async function load(key,file){
 let p,pos=0,sizes
 if(file){
 const n=new DataView(await file.slice(0,4).arrayBuffer()).getUint32(0,true)
 if(n>16000000)throw Error('Cabeçalho inválido.')
 pos=n+4;const h=JSON.parse(await file.slice(4,pos).text())
 if(h.format!=='earth-1'||h.sizes.reduce((s,v)=>s+v,pos)!==file.size)throw Error('Backup incompleto ou incompatível.')
 p=h.p;sizes=h.sizes
 }else p=(await read('projects',key))?.p
 if(!p)return null
 const map=new Map()
 for(const id of ids(p)){
 if(file){const f=file.slice(pos,pos+=sizes.shift()),newId=crypto.randomUUID()
 buffers.set(newId,await decode(f));blobs.set(newId,f);map.set(id,newId)}
 else if(!buffers.has(id)){
 const f=await read('audio',id);if(!f)throw Error('Áudio local indisponível. Restaure o backup.')
 buffers.set(id,await decode(f));blobs.set(id,f);written.add(id)}
 }
 for(const c of [...p.tracks.flatMap(t=>t.clips),...p.pads.filter(Boolean)]){
 if(file)c.id=map.get(c.id)
 if(!(c.len>0&&c.speed>0&&c.at>=0&&c.off>=-.0001&&c.off+c.len*c.speed<=buffers.get(c.id).duration+.001))throw Error('Trecho inválido.')
 }
 return p
}

return {list,ids,save,backup,load,metadata}})();
const F=await (async()=>{
// Arquivo ZIP sem compressão. Nomes UTF-8, entradas em memória.
async function zip(files){
 const table=Uint32Array.from({length:256},(_,i)=>{
 for(let j=0;j<8;j++)i=i&1?0xedb88320^(i>>>1):i>>>1
 return i>>>0})
 const chunks=[],dir=[];let offset=0,size=0
 for(const [name,blob] of files){
 const bytes=new Uint8Array(await blob.arrayBuffer()),n=new TextEncoder().encode(name)
 let x=-1;for(const b of bytes)x=table[(x^b)&255]^(x>>>8)
 const l=new DataView(new ArrayBuffer(30)),d=new DataView(new ArrayBuffer(46))
 l.setUint32(0,0x04034b50,true);l.setUint16(4,20,true);l.setUint16(6,2048,true);l.setUint16(12,33,true)
 l.setUint32(14,~x,true);l.setUint32(18,bytes.length,true);l.setUint32(22,bytes.length,true);l.setUint16(26,n.length,true)
 d.setUint32(0,0x02014b50,true);d.setUint16(4,20,true);new Uint8Array(d.buffer,6,26).set(new Uint8Array(l.buffer,4));d.setUint32(42,offset,true)
 chunks.push(l,n,blob);dir.push(d,n);size+=46+n.length;offset+=30+n.length+blob.size
 if(offset+size>4000000000)throw Error('Exporte pistas isoladas. ZIP acima de 4 GB.')
 }
 const e=new DataView(new ArrayBuffer(22));e.setUint32(0,0x06054b50,true);e.setUint16(8,files.length,true);e.setUint16(10,files.length,true);e.setUint32(12,size,true);e.setUint32(16,offset,true)
 return new Blob([...chunks,...dir,e],{type:'application/zip'})
}
// Transcrição monofônica. Os eventos vêm dos períodos medidos na gravação.
function transcribe(periods,rate){
 const notes=[];let last
 for(let i=0;i<periods.length;i++){
 if(!periods[i])continue
 const pitch=Math.round(69+12*Math.log2(rate/periods[i]/440))
 if(last&&last.pitch===pitch&&i-last.to<=3)last.to=i+1
 else{last={pitch,from:i,to:i+1};notes.push(last)}
 }
 return notes.filter(n=>n.to-n.from>=7)
}
function midi(notes,bpm){
 const tempo=Math.round(60000000/bpm),data=[0,255,81,3,tempo>>16,(tempo>>8)&255,tempo&255]
 let time=0
 function stamp(frame){
 const tick=Math.max(time,Math.round(frame*bpm*480/6000));let v=tick-time;time=tick
 const a=[v&127];while(v>>=7)a.unshift(128|(v&127));data.push(...a)
 }
 for(const n of notes){stamp(n.from);data.push(144,n.pitch,88);stamp(n.to);data.push(128,n.pitch,0)}
 data.push(0,255,47,0);const k=data.length
 return new Blob([Uint8Array.from([77,84,104,100,0,0,0,6,0,0,0,1,1,224,77,84,114,107,k>>>24,k>>>16,k>>>8,k]),Uint8Array.from(data)],{type:'audio/midi'})
}

return {zip,transcribe,midi}})();
const {zip,transcribe,midi}=F;
const Mac=await (async()=>{
// Observa somente novos áudios na pasta escolhida. Nenhuma escrita no disco.
function macBridge({decode,insert,ready,cursor,clock,notify,show,download}){
 let folder=null,timer,epoch=0,position=0,last='',busy=false,selected=false
 const known=new Map(),pending=new Map()
 const supported=typeof window.showDirectoryPicker==='function'
 const types=/\.(aifc?|aiff|caf|wav|wave|m4a|mp4|mp3|flac|ogg|webm|aac)$/i
 const byId=id=>document.getElementById(id)
 function status(text){
 last=text
 const output=byId('macStatus');if(output)output.textContent=text
 const label=byId('macOpen');if(label)label.textContent=folder?'Mac • conectado':'Microfone do Mac'
 }
 function disconnect(t='Pasta desconectada.'){
 epoch++;clearInterval(timer);folder=null;known.clear();pending.clear();selected=false
 status(t);refresh()
 }
 function refresh(){
 if(!byId('macStatus'))return
 byId('macDisconnect').disabled=!folder
 byId('macFolder').disabled=!supported||!!folder
 byId('macAt').textContent=clock(position)
 byId('macDir').textContent=folder?folder.name:'Nenhuma pasta conectada'
 }
 function arm(){
 position=cursor();selected=true;refresh()
 status('Entrada marcada em '+clock(position)+'. Use fones para ouvir a base enquanto grava.')
 }
 async function put(file,id,at){
 if(!types.test(file.name)||!file.size||file.size>350*1024*1024)throw Error('Use um áudio de até 350 MB.')
 const blob=file.slice(0,file.size,file.type)
 // Materializa uma cópia antes de guardar no IndexedDB, independente da origem.
 const copy=new Blob([await blob.arrayBuffer()],{type:file.type})
 const decoded=await decode(copy)
 if(id!==epoch)return false
 if(!ready())throw Error('Aguarde o fim da operação e tente importar novamente.')
 let peak=0
 for(let channel=0;channel<decoded.numberOfChannels;channel++){
 const samples=decoded.getChannelData(channel)
 for(let i=0;i<samples.length;i++)peak=Math.max(peak,Math.abs(samples[i]))
 }
 if(id!==epoch)return false
 const text=file.name+' · '+clock(decoded.duration)+' · início '+clock(at)+(peak<.00001?' · Atenção, sem sinal audível.':peak>=.999?' · Confira possível saturação.':' · Pico '+(20*Math.log10(peak)).toFixed(1)+' dBFS')
 last=text;insert(file.name,copy,decoded,at);status(text);notify(text);return true
 }
 async function scan(id){
 if(id!==epoch||busy||!ready()||!folder)return
 busy=true
 try{
 const present=new Set()
 for await(const [name,handle] of folder.entries()){
 if(id!==epoch)return
 if(handle.kind!=='file'||name.startsWith('.')||!types.test(name))continue
 present.add(name)
 let file
 try{file=await handle.getFile()}catch{continue}
 if(id!==epoch)return
 const key=file.size+'-'+file.lastModified
 if(known.get(name)===key||!file.size)continue
 let item=pending.get(name)
 if(!item||item.key!==key){
 pending.set(name,{key,at:position,since:Date.now(),tries:0})
 status('Aguardando o fim da gravação de '+name+'…');continue
 }
 if(Date.now()-item.since<2500||!ready())continue
 try{
 if(await put(file,id,item.at)){known.set(name,key);pending.delete(name)}
 }catch(e){
 if(id!==epoch)return
 if(++item.tries>=3){
 known.set(name,key);pending.delete(name)
 status('Não consegui ler '+name+'. Use Escolher tomada ou exporte em WAV.')
 notify(last)
 }else item.since=Date.now()
 }
 }
 if(id===epoch)for(const name of pending.keys())if(!present.has(name))pending.delete(name)
 }catch(e){
 if(id===epoch)disconnect('A pasta não está mais acessível. Conecte novamente ou escolha a tomada.')
 }finally{busy=false}
 }
 async function connect(){
 if(!supported||folder)return
 const id=++epoch
 try{
 const dir=await window.showDirectoryPicker({mode:'read',id:'earthsound-tomadas'})
 if(id!==epoch)return
 if(!confirm('Acompanhar os áudios novos e alterados de “'+dir.name+'” nesta sessão? Escolha uma pasta exclusiva para suas tomadas.'))return
 known.clear()
 for await(const [name,h] of dir.entries()){
 if(id!==epoch)return
 if(h.kind==='file'&&types.test(name)&&!name.startsWith('.')){
 const f=await h.getFile();if(id!==epoch)return
 known.set(name,f.size+'-'+f.lastModified)
 }
 }
 if(id!==epoch)return
 folder=dir;if(!selected)position=cursor()
 status('Aguardando novas tomadas. Os arquivos já existentes foram ignorados.')
 refresh();timer=setInterval(()=>scan(id),1300)
 }catch(e){if(id===epoch)disconnect(e.name==='AbortError'?'Seleção cancelada.':'Não foi possível abrir a pasta. Use Escolher tomada.')}
 }
 function render(){
 if(!selected&&!folder)position=cursor()
 const el=byId('tools')
 el.innerHTML='<div class="row"><button id="macPanel">Microfone do Mac</button></div><p>Use o conector nesta mesma aba. Instale apenas uma vez pelo botão acima. Para gravar, clique em Gravar. Use fones para ouvir a base.</p><details><summary>Conector anterior</summary><p>Se o atalho novo não abrir, use a cópia já autorizada de Earthsound-Mac.command. Esse modo abre outra aba.</p><a href="https://www.grupoterrasan.com.br/earth-studio/Earthsound-Mac.zip" download>Baixar versão anterior</a></details><hr><div class="row"><b>Voz pelo QuickTime</b><span class="fill"></span><small id="macDir"></small></div>'+
 '<p>1. Crie uma pasta exclusiva para as tomadas no Mac. Conecte a pasta antes de gravar. O estúdio só lê os áudios novos ou alterados enquanto esta aba estiver aberta.</p>'+
 '<div class="row"><button class="hot" id="macFolder">Conectar pasta</button><button id="macDisconnect">Desconectar</button><button id="macPick">Escolher tomada</button><input hidden type="file" accept="audio/*,.aifc,.aiff,.aif,.m4a,.wav" id="macInput"></div>'+
 '<p>2. Posicione o cursor e marque a entrada. No QuickTime Player, escolha Arquivo → Nova Gravação de Áudio, selecione o microfone e grave. Use fones para ouvir a base.</p>'+
 '<div class="row"><button id="macMark">Marcar entrada no cursor</button><b id="macAt"></b><label>Ajuste em ms <input id="macMs" type="number" min="-600000" max="600000" step="10" value="0"></label><button id="macShift">Ajustar entrada</button></div>'+
 '<p>3. Pare no QuickTime e salve com um nome novo na pasta conectada. Para gravar pelo Terminal ou outro aplicativo, salve o WAV na mesma pasta. Ajuste o sincronismo arrastando o clipe.</p>'+
 '<p id="macStatus" role="status"></p><small id="macTip"></small>'+
 '<details><summary>Atalho opcional para o QuickTime</summary><p>Abra o arquivo no Editor de Scripts do Mac e pressione ⌘R. Na primeira vez escolha Mostrar pasta e conecte Música → Earthsound acima. Execute de novo, autorize o controle do QuickTime se solicitado e escolha Gravar. Ao parar, o atalho tenta salvar em M4A. Confira a pista antes de fechar o original.</p><button id="macScript">Baixar atalho do Mac</button></details>'
 byId('macScript').onclick=()=>download(new Blob([quickTimeScript],{type:'text/plain;charset=utf-8'}),'Gravar no Mac.applescript')
 byId('macTip').textContent=supported?'Ao trocar de projeto ou fechar esta aba, a conexão termina. O áudio original fica no Mac.':'Este navegador não acompanha pastas. Use Escolher tomada ou arraste o arquivo para a sessão.'
 byId('macFolder').onclick=connect
 byId('macDisconnect').onclick=()=>disconnect()
 byId('macMark').onclick=arm
 byId('macShift').onclick=()=>{const delta=Number(byId('macMs').value)||0;position=Math.max(0,Math.min(7200,position+Math.min(600000,Math.max(-600000,delta))/1000));selected=true;byId('macMs').value='0';refresh();status('Próximas tomadas em '+clock(position)+'.')}
 byId('macPick').onclick=()=>byId('macInput').click()
 byId('macInput').onchange=async e=>{
 const f=e.target.files[0];e.target.value=''
 if(!f)return
 if(busy||!ready()){status('Aguarde o processamento atual e tente outra vez.');return}
 const id=epoch;busy=true
 try{
 if(await put(f,id,position)&&folder){known.set(f.name,f.size+'-'+f.lastModified);pending.delete(f.name)}
 }catch(e){if(id===epoch)status('Não consegui abrir a tomada. Exporte em WAV, AIFF ou M4A e tente de novo.')}
 finally{busy=false}
 }
 status(last||'A gravação é controlada pelo aplicativo no Mac.');refresh()
 }
 function open(error){
 if(error)last='Use o conector ao vivo ou o QuickTime.'
 show()
 byId('lower').scrollIntoView({block:'nearest'})
 }
 window.addEventListener('pagehide',()=>disconnect())
 return {open,render,disconnect,scan:()=>scan(epoch)}
}

const quickTimeScript="-- Earthsound • gravador opcional para o Editor de Scripts do Mac.\n-- Usa o QuickTime Player. Não altera permissões e não envia arquivos pela rede.\nset takesFolder to (POSIX path of (path to music folder)) & \"Earthsound/\"\ndo shell script \"/bin/mkdir -p \" & quoted form of takesFolder\nset targetPath to takesFolder & \"Voz-\" & (do shell script \"/bin/date +%Y%m%d-%H%M%S\") & \"-\" & (random number from 1000 to 9999) & \".m4a\"\n\ndisplay dialog \"Conecte a pasta Música → Earthsound no estúdio antes de iniciar. Use fones. O QuickTime gravará pelo microfone selecionado nele.\" buttons {\"Cancelar\", \"Mostrar pasta\", \"Continuar\"} default button \"Continuar\" cancel button \"Cancelar\" with title \"Earthsound\"\nif button returned of result is \"Mostrar pasta\" then\n    tell application \"Finder\" to open (POSIX file takesFolder as alias)\n    return\nend if\n\ntell application \"QuickTime Player\"\n    activate\n    if (count of documents) is not 0 then\n        display dialog \"Para não mexer em outro áudio, salve e feche os documentos do QuickTime e execute o atalho de novo.\" buttons {\"OK\"} default button \"OK\"\n        return\n    end if\n    set takeWindow to new audio recording\nend tell\n\ntell application \"QuickTime Player\"\n    display dialog \"Confira o microfone no QuickTime. Ao clicar em Gravar, use o botão Parar e salvar desta janela para finalizar.\" buttons {\"Cancelar\", \"Gravar\"} default button \"Gravar\" cancel button \"Cancelar\" with title \"Earthsound • pronto\"\n    start takeWindow\nend tell\ntry\n    tell application \"QuickTime Player\"\n        with timeout of 660 seconds\n            display dialog \"Gravação em andamento. Não abra outro arquivo no QuickTime. A tomada termina automaticamente após dez minutos.\" buttons {\"Parar e salvar\"} default button \"Parar e salvar\" giving up after 600 with title \"Earthsound • gravando\"\n        end timeout\n    end tell\non error\n    try\n        tell application \"QuickTime Player\" to stop takeWindow\n    end try\n    display dialog \"Confira a tomada no QuickTime e salve manualmente na pasta Música → Earthsound.\" buttons {\"OK\"}\n    return\nend try\n\ntry\n    tell application \"QuickTime Player\" to stop takeWindow\n    delay 1\n    tell application \"QuickTime Player\"\n        if (count of documents) is not 1 then error \"Confira o documento de gravação.\"\n        set recordedTake to front document\n    end tell\n    set fileHandle to open for access (POSIX file targetPath) with write permission\n    close access fileHandle\n    tell application \"QuickTime Player\"\n        with timeout of 600 seconds\n            export recordedTake in (POSIX file targetPath) using settings preset \"Audio Only\"\n        end timeout\n    end tell\n    do shell script \"/usr/bin/test -s \" & quoted form of targetPath\n    display dialog \"Tomada salva em Música → Earthsound. Confira a pista no estúdio. O original permanece aberto no QuickTime.\" buttons {\"OK\"} default button \"OK\" with title \"Earthsound\"\non error\n    display dialog \"O QuickTime não confirmou a exportação automática. Verifique se a gravação parou e salve o original com outro nome na pasta Música → Earthsound.\" buttons {\"OK\"} default button \"OK\" with title \"Earthsound\"\nend try\n"

return {macBridge}})();
const {macBridge}=Mac;
const Capture=await (async()=>{
// Captação PCM no relógio do dispositivo de áudio.
const source=`class Recorder extends AudioWorkletProcessor {
 constructor(){
 super();this.active=false;this.port.onmessage=e=>{
 if(e.data==='start')this.active=true
 if(e.data==='stop'){this.active=false;this.flush();this.port.postMessage(null)}
 }
 this.left=new Float32Array(4096);this.right=new Float32Array(4096);this.n=0
 }
 flush(){
 if(!this.n)return
 const x=this.left.slice(0,this.n),y=this.right.slice(0,this.n)
 this.port.postMessage([x,y],[x.buffer,y.buffer]);this.n=0
 }
 process(inputs){
 if(!this.active||!inputs[0][0])return true
 const [a,b=a]=inputs[0]
 for(let j=0;j<a.length;j++){
 this.left[this.n]=a[j];this.right[this.n++]=b[j]
 if(this.n===this.left.length)this.flush()
 }
 return true
 }
}
registerProcessor('earth-capture',Recorder)`
let init
async function pcm(ctx,src){
 if(!init){
 const url=URL.createObjectURL(new Blob([source],{type:'text/javascript'}))
 init=ctx.audioWorklet.addModule(url).finally(()=>URL.revokeObjectURL(url))}
 await init
 const node=new AudioWorkletNode(ctx,'earth-capture')
 const silent=ctx.createGain();silent.gain.value=0
 const blocks=[]
 src.connect(node).connect(silent).connect(ctx.destination)
 let frames=0
 const api={state:'inactive',start(){api.state='recording';node.port.postMessage('start')},stop(){api.state='inactive';node.port.postMessage('stop')}}
 node.port.onmessage=e=>{
 if(e.data){
 blocks.push(e.data);frames+=e.data[0].length
 if(frames>=ctx.sampleRate*600&&api.state==='recording')api.stop()
 return
 }
 node.disconnect();silent.disconnect();node.port.close()
 api.audio=[new Float32Array(frames),new Float32Array(frames)]
 let pos=0
 for(const [a,b] of blocks){api.audio[0].set(a,pos);api.audio[1].set(b,pos);pos+=a.length}
 blocks.length=0;api.onstop()
 }
 return api
}
function tuner(ctx,src,display){
 const tap=ctx.createAnalyser();tap.fftSize=ctx.sampleRate>58000?8192:4096;src.connect(tap)
 const wave=new Float32Array(tap.fftSize),stride=Math.max(1,Math.round(ctx.sampleRate/12000)),rate=ctx.sampleRate/stride
 const hi=Math.ceil(rate/52),lo=Math.floor(rate/1050),diff=new Float64Array(hi+2),win=Math.ceil(rate*.042)
 const x=new Float32Array(win+hi+2),recent=[]
 let begin=ctx.currentTime
 const timer=setInterval(()=>{
  tap.getFloatTimeDomainData(wave)
  let peak=0,dc=0
  for(let i=0;i<x.length;i++){
   let sum=0
   for(let j=0;j<stride;j++)sum+=wave[wave.length-(x.length-i)*stride+j]
   x[i]=sum/stride;dc+=x[i]
  }
  dc/=x.length
  for(let i=0;i<x.length;i++){x[i]-=dc;peak=Math.max(peak,Math.abs(x[i]))}
  let hz=0,sum=0,best=0
  if(peak>.0025)for(let lag=1;lag<=hi+1;lag++){
   let d=0
   for(let j=0;j<win;j++)d+=(x[j]-x[j+lag])**2
   sum+=d;diff[lag]=sum?lag*d/sum:1
   const k=lag-1
   if(k<lo||diff[k]>.24||diff[k]>diff[k+1]||diff[k]>=diff[k-1])continue
   if(!best||diff[k]<diff[best]*.38)best=k
   if(diff[best]<.055)break
  }
  if(best){
   const k=best,a=diff[k-1]/(k-1),b=diff[k]/k,d=diff[k+1]/(k+1)
   hz=rate/(k+.5*(a-d)/(a+d-2*b||1))
   if(recent.length&&Math.abs(Math.log2(hz/recent[recent.length-1]))>.07)recent.length=0
   recent.push(hz);if(recent.length>3)recent.shift()
   if(recent.length===3)hz=recent.slice().sort((a,b)=>a-b)[1]
  }else recent.length=0
  const m=hz?69+12*Math.log2(hz/440):0,n=Math.round(m),c=Math.round(100*(m-n))
  const name=hz?['Dó','Dó♯','Ré','Ré♯','Mi','Fá','Fá♯','Sol','Sol♯','Lá','Lá♯','Si'][n%12]+(Math.floor(n/12)-1)+' · '+hz.toFixed(1)+' Hz · '+(c>0?'+':'')+c+' cents':'Aguardando nota estável'
  display(ctx.currentTime-begin,name,peak,hz,c,n)
 },60)
 return ()=>{clearInterval(timer);src.disconnect(tap)}
}

function legacyPCM(ctx,src){
 const proc=ctx.createScriptProcessor(2048,1,1),chunks=[]
 let frames=0
 const rec={state:'inactive',start(){rec.state='recording';src.connect(proc);proc.connect(ctx.destination)},stop(){
 if(rec.state!=='recording')return
 rec.state='inactive';src.disconnect(proc);proc.disconnect();proc.onaudioprocess=null
 const x=new Float32Array(frames);let off=0
 for(const data of chunks){x.set(data,off);off+=data.length}
 rec.audio=[x];rec.onstop()
 }}
 proc.onaudioprocess=e=>{if(rec.state!=='recording')return;const block=e.inputBuffer.getChannelData(0).slice();frames+=block.length;chunks.push(block)}
 return rec
}

return {pcm,tuner,legacyPCM}})();
const Notes=await (async()=>{
// Leitor SMF 0 e 1. Conserva eventos não musicais e controladores na reexportação.
function parse(bytes){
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
function encode(song){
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
function panel({p,edit,download,$,on,change,num,val,esc}){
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

return {parse,encode,panel}})();
const Studio=await (async()=>{
function stereo(left,right=left){
 const x=new Float32Array(2*left.length)
 for(let i=0;i<left.length;i++){x[i*2]=left[i];x[i*2+1]=right[i]}
 return x
}
function channels(x){
 const l=new Float32Array(x.length/2),r=new Float32Array(l.length)
 for(let i=0;i<l.length;i++){l[i]=x[2*i];r[i]=x[2*i+1]}
 return [l,r]
}
const local={audio:true,split:false}
const binaries=new Map()
async function ensureAsset(key,signal,report){
 if(binaries.has(key))return
 const [path,hash]=engineAssets[key]
 for(const base of ['https://cdn.jsdelivr.net/npm/','https://unpkg.com/']){
 try{
 const r=await fetch(base+path,{credentials:'omit',referrerPolicy:'no-referrer',signal,cache:'force-cache'})
 if(!r.ok)continue
 const reader=r.body.getReader(),chunks=[]
 let size=0
 for(;;){const {done,value}=await reader.read();if(done)break
 chunks.push(value);size+=value.length
 if(size>34000000)throw Error('Componente muito grande.')
 if(key==='ffWASM')report('Baixando motor de áudio · '+Math.round(100*size/32232419)+'%')}
 const file=new Blob(chunks)
 const digest=await crypto.subtle.digest('SHA-256',await file.arrayBuffer())
 if(btoa(String.fromCharCode(...new Uint8Array(digest)))!==hash)continue
 binaries.set(key,file);return
 }catch(e){if(signal.aborted)throw e}
 }
 throw Error('Falha ao obter o componente '+key+'. Confira a conexão.')
}
async function processLocal(op,body,params,signal,report){
 const keys=['ffJS','ffWASM']
 if(op==='edit'&&(params.tempo!==1||params.pitch))keys.push('rbJS','rbWASM')
 await Promise.all(keys.map(k=>ensureAsset(k,signal,report)))
 const url=URL.createObjectURL(new Blob(['('+audioWorker.toString()+')()'],{type:'text/javascript'}))
 const worker=new Worker(url,{type:'module'})
 try{
 return await new Promise((resolve,reject)=>{
 const cancel=()=>reject(Error('Processamento cancelado.'))
 if(signal.aborted)return cancel()
 signal.addEventListener('abort',cancel,{once:true})
 worker.onerror=e=>reject(Error(e.message||'Falha ao iniciar processamento no navegador.'))
 worker.onmessage=({data})=>{
 if(data.status)return report(data.status)
 signal.removeEventListener('abort',cancel)
 if(data.error)reject(Error(data.error))
 else resolve(data.result)
 }
 worker.postMessage({op,body,params,assets:Object.fromEntries(binaries)})
 })
 }finally{worker.terminate();URL.revokeObjectURL(url)}
}
function audioWorker(){
 self.onmessage=async({data:{op,body,params:p,assets}})=>{
 const status=status=>postMessage({status})
 try{
 const get=key=>assets[key].arrayBuffer()
 async function load(name){
 const [js,wasm]=await Promise.all([get(name+'JS'),get(name+'WASM')])
 const url=URL.createObjectURL(new Blob([js],{type:'text/javascript'}))
 try{return [await import(url),wasm]}finally{URL.revokeObjectURL(url)}
 }
 const range=(key,min,max,d)=>{const v=Number(p[key]??d);if(!Number.isFinite(v)||v<min||v>max)throw Error('Confira o campo '+key);return v}
 const tempo=range('tempo',.5,2,1),pitch=range('pitch',-12,12,0)
 if(op==='edit'&&(tempo!==1||pitch)){
 status('Carregando Rubber Band…')
 const [mod,bin]=await load('rb')
 const rb=await mod.RubberBandInterface.initialize(await WebAssembly.compile(bin))
 const state=rb.rubberband_new(44100,2,33554432|268435456|65536|(p.preserve?16777216:0),1/tempo,2**(pitch/12))
 const frames=body.length/2,N=4096,ptr=rb.malloc(8),channels=[rb.malloc(N*4),rb.malloc(N*4)]
 channels.forEach((v,i)=>rb.memWritePtr(ptr+4*i,v))
 rb.rubberband_set_expected_input_duration(state,frames)
 rb.rubberband_set_max_process_size(state,N)
 const buf=[new Float32Array(N),new Float32Array(N)],out=new Float32Array(2*Math.round(frames/tempo))
 let pos=0
 for(let pass=0;pass<2;pass++)for(let a=0;a<frames;a+=N){
 const n=Math.min(N,frames-a),last=Number(a+n===frames)
 if(a%(N*32)===0)status('Ajustando tempo e altura · '+Math.round(50*(pass+a/frames))+'%')
 for(let i=0;i<n;i++){buf[0][i]=body[2*(a+i)];buf[1][i]=body[2*(a+i)+1]}
 channels.forEach((v,i)=>rb.memWrite(v,buf[i]))
 if(!pass){rb.rubberband_study(state,ptr,n,last);continue}
 rb.rubberband_process(state,ptr,n,last)
 let avail
 while((avail=rb.rubberband_available(state))>0){
 const k=rb.rubberband_retrieve(state,ptr,Math.min(avail,N));if(!k)break
 const left=rb.memReadF32(channels[0],k),right=rb.memReadF32(channels[1],k)
 for(let i=0;i<k;i++){out[pos++]=left[i];out[pos++]=right[i]}
 }
 }
 rb.rubberband_delete(state)
 if(!pos)throw Error('O ajuste de tempo não retornou áudio.')
 body=out
 }
 status('Preparando processamento de áudio…')
 const [mod,wasmBinary]=await load('ff')
 const ff=await mod.default({wasmBinary})
 const target=range('target',-30,-7,-14),ceiling=range('ceiling',-6,-.3,-1.5)
 const loud='loudnorm=I='+target+':LRA=11:TP='+ceiling+':print_format=json'
 let log=''
 ff.setLogger(({message})=>{log=(log+'\n'+message).slice(-4000)})
 ff.FS.writeFile('audio.pcm',new Uint8Array(body.buffer,body.byteOffset,body.byteLength))
 function execute(filter,args){
 log='';ff.reset()
 const ret=ff.exec('-hide_banner','-nostats','-f','f32le','-ar','44100','-ac','2','-i','audio.pcm',...(filter?['-af',filter]:[]),'-ar','44100',...args,'saida')
 if(ret!==0)throw Error('Falha ao processar o áudio. '+log.slice(-240))
 }
 const chain=[]
 if(op==='meter'||op==='master'){
 status('Medindo LUFS e pico verdadeiro…')
 execute(loud,['-f','null'])
 const s=JSON.parse(log.slice(log.lastIndexOf('{'),log.lastIndexOf('}')+1))
 if(op==='meter')return postMessage({result:s})
 const vals=[s.input_i,s.input_tp,s.input_lra,s.input_thresh,s.target_offset].map(Number)
 if(!vals.every(Number.isFinite))throw Error('Escolha um trecho mais longo com sinal audível.')
 const [i,tp,lra,th,offset]=vals
 chain.push(loud+':linear=true:measured_I='+i+':measured_TP='+tp+':measured_LRA='+lra+':measured_thresh='+th+':offset='+offset,'aresample=44100','alimiter=level=0:latency=1:limit='+10**(ceiling/20))
 }
 if(op==='edit'){
 if(p.noise)chain.push('afftdn=nr='+range('noise',.01,36,0)+':nf=-42:tn=1')
 if(p.deess)chain.push('deesser=i='+range('deess',0,1,0)+':m=0.5:f=0.5')
 if(p.clicks)chain.push('adeclick')
 chain.push('apad=whole_len='+body.length/2,'atrim=end_sample='+body.length/2)
 }
 const types={mp3:['-c:a','libmp3lame','-b:a','320k','-f','mp3'],flac:['-c:a','flac','-sample_fmt','s32','-f','flac'],wav24:['-c:a','pcm_s24le','-f','wav'],raw:['-f','f32le']}
 status('Finalizando áudio…')
 execute(chain.join(','),types[p.format||'raw'])
 const bytes=ff.FS.readFile('saida')
 if(!bytes.length)throw Error('Saída sem áudio.')
 if(p.format)return postMessage({result:new Blob([bytes])})
 const result=new Float32Array(bytes.buffer)
 postMessage({result},[result.buffer])
 }catch(e){postMessage({error:e.message||'O navegador interrompeu o processamento.'})}
 }
}

function formatMeter(m){return m.input_i+' LUFS integrados · '+m.input_tp+' dBTP · faixa dinâmica '+m.input_lra+' LU'}
function form(){
 return '<div class="row"><label>Andamento × <input id="tempoRatio" type="number" min="0.5" max="2" step="0.01" value="1"></label><label>Semitons <input id="pitchShift" type="number" min="-12" max="12" step="0.01" value="0"></label><label><input type="checkbox" id="preserve" checked> Preservar formantes</label></div><div class="row"><label>Redução de ruído (dB) <input id="noise" min="0" max="36" type="number" value="0"></label><label>Sibilância % <input id="deess" min="0" max="100" type="number" value="0"></label><label><input type="checkbox" id="clicks"> Remover estalos</label></div><div class="row"><button class="hot" id="applyStudio">Processar em nova pista</button><button id="fitAB">Ajustar duração para A–B</button></div><p>O resultado começa na posição do clipe. A pista de origem fica silenciada. Para preservar o tom, mantenha Semitons em 0. Use uma cópia com velocidade 1.</p>'
}
function delivery(){
 return '<hr><h3>Finalização · EBU R128</h3><div class="row"><label>Alvo LUFS <input id="lufs" type="number" min="-30" max="-7" value="-14"></label><label>Teto dBTP <input type="number" id="ceiling" min="-6" max="-0.3" step=".1" value="-1.5"></label><button id="analyze">Medir LUFS</button><button class="hot" id="finalize">Criar master em nova pista</button></div><p id="ebureport">Mede a mixagem inteira. O alvo é ajustável. O limitador pode reduzir o nível final para controlar os picos.</p>'
}

return {local,stereo,channels,processLocal,formatMeter,form,delivery}})();







const $=id=>document.getElementById(id),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const val=id=>$(id).value,num=id=>+val(id),msg=s=>$('status').textContent=s,uid=()=>crypto.randomUUID?.()||Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
const act=fn=>async e=>{try{await fn(e)}catch(err){console.error(err);msg(err.message);if($('feedback'))$('feedback').textContent=err.message;if($('modal').open)$('modal').close()}}
const on=(id,fn)=>$(id).onclick=act(fn),change=(id,fn)=>$(id).onchange=act(fn)
const catalog=[
  "It's Now",
  "Restore My Power",
  "I Believed",
  "Nobody's Around",
  "Welcome to the Real World",
  "Under the Same Sky",
  "The Bridge",
  "Light, Air, Ground",
  "Blue Light Reflects on My Face",
  "Aura",
  "Only 15",
  "Again, Yesterday",
  "Everything Is Here Today",
  "In a World So Lost",
  "Comfortable Unknown",
  "Useful Idiots",
  "I Feel, I Think, I Hear, I Want",
  "Unbreakable",
  "Still Alive",
  "Tonight",
  "Crystal Blue",
  "Infinite",
  "Yesterday I Would Have Turned Eighteen",
  "Maybe, Red",
  "Heaven's Door",
  "Flowers and Portraits",
  "Turning to Chaos",
  "Life",
  "Life Goes On",
  "Fire and Faith",
  "Mistakes and Soul",
  "Cold, Floor",
  "Aeon",
  "River on the Ground",
  "One More Time",
  "The Photo"
]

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
window.onkeydown=act(e=>{if(document.body.classList.contains('atelier'))return;if($('modal').open||locked||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return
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
 stop();locked=true;E.begin();modal(label,'<p id="progress">Processando neste dispositivo…</p>');$('close').textContent='Cancelar'
 const cancel=()=>E.cancel();$('modal').addEventListener('cancel',cancel);$('close').onclick=cancel
 try{await fn(x=>$('progress').textContent=typeof x==='number'?x+'%':x)}
 finally{locked=false;$('modal').removeEventListener('cancel',cancel);$('modal').close();$('close').textContent='Fechar ×';on('close',()=>$('modal').close())}
}
const prefs={root:-1,amount:85,minor:false,clean:false,third:false,space:false,align:false,pcm:true,monitor:false,metronome:false,back:true,delay:0,count:0}
function field(id,label){return '<label><input id="'+id+'" type="checkbox" '+(prefs[id]?'checked':'')+'> '+label+'</label>'}
function bindPrefs(){for(const id in prefs)if($(id))change(id,()=>prefs[id]=$(id).type==='checkbox'?$(id).checked:num(id))}
async function model(name){
 const text=name==='qwen.gguf',size=text?491400032:180534758
 const hash=text?'74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db':'e5e425c17683f163a472462eb5f5a4ffcd11c31858d57fbd0833b012d8b88077'
 const path=text?'Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf':'timcsy/demucs-web-onnx/resolve/92e33df61cfc9eb820272aaa62d2ef6dcf4d950d/htdemucs_embedded.onnx'
 const url='https://huggingface.co/'+path+'?download=true'
 const cache=await caches.open('earthsound-models-v1').catch(()=>null)
 let blob=await cache?.match(url).then(r=>r?.blob())
 const cached=!!blob
 const progress=$('progress')
 if(!blob){
 progress.textContent='Baixando '+(text?'Qwen · 491 MB':'Demucs · 181 MB')+'…'
 const r=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal:E.signal()})
 if(!r.ok)throw Error('Modelo indisponível no provedor. Tente novamente mais tarde.')
 const reader=r.body.getReader(),chunks=[];let total=0
 for(;;){const {done,value}=await reader.read();if(done)break
 total+=value.length;if(total>size)throw Error('Tamanho de modelo inesperado.')
 chunks.push(value);progress.textContent='Baixando '+name+' · '+Math.round(100*total/size)+'%'}
 blob=new Blob(chunks)
 }
 progress.textContent='Verificando modelo…'
 const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),n=>n.toString(16).padStart(2,'0')).join('')
 if(blob.size!==size||digest!==hash){await cache?.delete(url);throw Error('Arquivo de modelo inválido. Tente novamente.')}
 if(cache&&!cached)await cache.put(url,new Response(blob)).catch(()=>{})
 progress.textContent='Carregando modelo…'
 return new File([blob],name)
}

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
 showNote(hz,c,n);window.dispatchEvent(new CustomEvent('earthPitch',{detail:{hz,c,n}}));if(listenOnly){$('vu').value=peak;msg('Afinador ligado. Para gravar, pare o afinador primeiro.');return}
 const db=(20*Math.log10(Math.max(peak,.00001))).toFixed(1)
 if(!player){$('vu').value=peak;$('time').textContent=clock(elapsed)}
 msg((peak>=.995?'⚠ Pico alto · ':'● ')+clock(elapsed)+' · '+(viaMac?'Mac ao vivo':typeof MediaRecorder==='function'&&rec instanceof MediaRecorder?'Formato do navegador':'PCM 32 float')+' · '+db+' dBFS · '+name)
 })
 }catch(e){if(viaMac)link.send('stop');reset();throw e}
}
window.addEventListener('pagehide',()=>{if(recording?.state==='recording')recording.stop()})

function writer(){
 $('tools').innerHTML='<div class="row"><select id="catalog"><option value="">Catálogo EARTH 83 · 36 títulos</option>'+catalog.map(x=>'<option>'+esc(x)+'</option>').join('')+'</select><button id="useTitle">Usar título</button><button id="txt">Baixar TXT</button></div><textarea id="lyrics" rows="6" placeholder="Sua letra original"></textarea><textarea id="brief" rows="2" placeholder="Tema da letra ou pergunta sobre a sessão"></textarea><div class="row"><button id="write">Rascunho local</button><button id="ask">Consultar assistente</button><button id="insert">Acrescentar à letra</button></div><textarea id="draft" rows="4" placeholder="Resposta do Qwen no navegador, sujeita a erros. A letra acima fica preservada."></textarea>'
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


{const skin=document.createElement('style');skin.textContent="body.atelier{color-scheme:light;background:#ffffff;color:#232332}\n.atelier>header,.atelier>main,.atelier>section,.atelier>footer,.atelier #tunerPanel:not([hidden]){display:none}\nbody.atelier dialog{color:#fff;color-scheme:dark}\n#garden,#garden *{box-sizing:border-box}\n#garden{font:16px/1.4 \"Segoe UI\",sans-serif;min-height:100vh;display:flex;flex-direction:column;max-width:1750px;margin:auto;padding:0 6vw}\n#garden[hidden],#garden [hidden]{display:none}\n#garden button,#garden input,#garden textarea{background:none;border:0;border-radius:0;font:inherit;color:inherit;padding:0;transition:color .2s}\n#garden button{font-size:14px;font-weight:600}\n#garden button:hover{color:#bc401e}\n#garden :focus-visible{outline:2px solid #ca452c;outline-offset:3px}\n#garden .topline,#garden .bottomline{display:flex;align-items:center;gap:24px;padding:24px 0;border-bottom:1px solid #d8dfeb}\n#garden #front{display:flex;gap:9px;align-items:center;font-size:23px;letter-spacing:-1.3px;font-weight:750}\n#garden .spacer{flex:1}\n#garden .outline{border:1px solid #bcb8b3;padding:10px 17px;border-radius:28px}\n#garden .bottomline{justify-content:space-between;border:0;border-top:1px solid #d8dfeb;font-size:12px;color:#645f5d;padding:16px 0}\n#lobby{flex:1;display:flex;align-items:center;position:relative;isolation:isolate}\n#landscape{position:absolute;right:0;width:57%;z-index:-1;pointer-events:none}\n#landscape svg{display:block;width:100%}\n#garden .intro{padding:5vh 0;width:43%}\n#garden .kicker{font-size:11px;letter-spacing:2.3px;font-weight:750;color:#8c422c}\n#garden h1{font:normal clamp(48px,5.3vw,96px)/1 Georgia,serif;letter-spacing:-.055em;margin:24px 0 36px}\n#garden em{color:#c4472a}\n#garden .choices{width:94%;max-width:465px}\n#garden .choices button{width:100%;border-top:1px solid #d8dfeb;padding:16px 50px 16px 0;text-align:left;display:block;position:relative}\n#garden .choices button:after{content:'↗';position:absolute;right:2px;top:50%;transform:translateY(-50%);font-size:20px;width:38px;height:38px;line-height:38px;text-align:center;background:#f5f7fb;border-radius:100%}\n#garden .choices #sing:after,#garden .choices button:hover:after{background:#dd4729;color:white}\n#garden .choices span{font-size:21px;letter-spacing:-.65px;display:block}\n#garden .choices small{color:#655f5d;font-weight:400;font-size:14px}\n#garden #resumeSong{margin-top:12px;color:#a73519;overflow-wrap:anywhere}\n#room{flex:1}\n#garden .workspace{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:5vw;padding:5vh 0}\n#garden #songName{display:block;width:100%;font:36px Georgia;letter-spacing:-1px;margin:18px 0 4px}\n#saveHint,#helper{color:#675e54;font-size:13px;overflow-wrap:anywhere}\n#garden .canvas{text-align:center;padding:20px 0;border-block:1px solid #d8dfeb;margin:22px 0}\n#ribbon{width:100%;height:100px}\n#duration{font-variant-numeric:tabular-nums;font-size:14px}\n#vocalCue{font:26px Georgia;min-height:36px}\n#garden #transport{justify-content:center;gap:24px;margin:15px 0}\n#garden #transport button{min-width:65px}\n#garden #take,#garden #saveSong{background:#c93e20;color:white;padding:14px 25px;border-radius:50px;font-size:17px}\n#garden #saveSong{background:#242336;padding:11px 17px;font-size:14px;margin-left:auto}\n#garden .toolbar{gap:18px}\n#garden .book{display:flex;flex-direction:column;border-left:1px solid #d8dfeb;padding-left:4vw}\n#garden #verses{flex:1;min-height:315px;margin:20px 0;resize:vertical;font:22px/1.65 Georgia;background:repeating-linear-gradient(transparent 0 calc(1.65em - 1px),#d8dfeb calc(1.65em - 1px) 1.65em)}\n#garden #verses.large{font-size:31px}\n#garden #saveWords{align-self:start}\n#garden #parts>div{display:grid;grid-template-columns:1fr 30% 80px;align-items:center;gap:10px;padding:12px 0;border-bottom:1px solid #d8dfeb}\n#parts span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n#garden #parts input{accent-color:#c4472a;width:100%}\n#garden #parts button{font-size:13px}\n#garden button:disabled{opacity:.4;cursor:default}\n#outStudio{background:#ffcf9e;color:#222}\n@media(max-width:800px){\n#garden{padding:0 5vw}#garden .topline{gap:10px;padding:17px 0;flex-wrap:wrap}\n#garden #front{font-size:18px;gap:4px}#front svg{width:25px}\n#garden .topline button{font-size:12px}#garden .outline{padding:7px 9px}\n#garden .intro{width:100%;padding:24px 0}\n#garden .choices{width:100%;max-width:none}\n#garden h1{font-size:clamp(35px,7vw,50px);margin-bottom:40px}\n#landscape{width:41%;top:52px;right:-3%}\n#garden .choices span{font-size:19px}\n#garden .choices small{font-size:13px}\n#garden .workspace{display:block;padding:18px 0}\n#garden .book{border:0;border-top:1px solid #d8dfeb;padding:20px 0;margin-top:20px}\n#garden .toolbar{gap:12px}#garden #songName{font-size:26px}\n#garden #transport{gap:12px}#garden #take{font-size:15px;padding:12px 16px}\n#garden .bottomline{font-size:11px}\n}\n@media(max-width:450px){#garden #mySongs{order:3;width:100%;text-align:right}#garden .intro{padding-top:30px}#garden h1{font-size:9vw;margin-bottom:50px}#garden .kicker{font-size:10px}#garden .bottomline span{max-width:48%}}\n\n#garden{padding:0 3.6vw;background:#ffffff;color:#232333;max-width:1700px}\nbody.atelier{background:#ffffff}\n#garden .topline{padding:16px 0;gap:20px}\n#garden .shell{display:grid;grid-template-columns:172px minmax(0,1fr);flex:1}\n#garden .rail{border-right:1px solid #d8dfeb;padding:27px 14px 0 0}\n#garden .rail button{display:flex;gap:10px;align-items:center;padding:12px 9px;margin-bottom:3px;width:100%;font-size:14px;color:#4b4650;border-radius:10px;text-align:left}\n#garden .rail button:hover,#garden .rail .current{color:#a73721;background:#f5f7fb}\n#garden .rail #fold{font-size:12px;color:#7c706c;margin-bottom:15px}\n#garden .pages{padding:0 0 30px 3vw}\n#garden .shell.folded{grid-template-columns:60px minmax(0,1fr)}\n.folded #links span{display:none}\n#garden #lobby{display:block}\n.banner{position:relative;padding:34px 0 22px;min-height:162px;isolation:isolate}\n#landscape{width:30%;max-width:310px;height:100%;top:0;display:flex;align-items:center;justify-content:center;overflow:hidden}\n#landscape svg{height:132%;width:100%}\n#garden h1{font-size:clamp(36px,3.65vw,68px);margin:12px 0 4px;max-width:72%}\n#garden #last,#garden #recent{display:flex;gap:16px;align-items:center;flex-wrap:wrap}\n#garden #last{max-width:72%;margin-top:12px}\n#garden #last button{font-size:13px;max-width:245px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0}\n#board{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.4vw}\n#garden h2{font:normal 25px Georgia;letter-spacing:-.7px;margin:0 0 14px}\n#garden .group{--ink:#ae4027;--wash:#f5f7fb}\n#garden .group:nth-child(2){--ink:#30405c;--wash:#f5f7fb}\n#garden .group:nth-child(3){--ink:#615080;--wash:#ece7f6}\n#garden .tile{display:grid;grid-template-columns:38px 1fr;align-items:center;text-align:left;gap:12px;width:100%;background:#ffffff;border:1px solid #d8dfeb;box-shadow:0 2px 3px #42240304;border-radius:15px;padding:14px;margin:0 0 11px;min-height:105px}\n#garden .tile:hover{border-color:var(--ink);color:var(--ink);box-shadow:0 5px 15px #4224030c}\n#garden .tile strong{display:block;font-size:16px;letter-spacing:-.35px;line-height:1.24;margin:0 0 5px}\n#garden .tile small{display:block;line-height:1.38;font-weight:400;color:#625d60;font-size:13px}\n#garden .tile i{display:grid;place-items:center;width:38px;height:38px;background:var(--wash);color:var(--ink);border-radius:50%}\n#garden select,#garden #guide input:not([type=range]){padding:9px 10px;border-radius:10px;background:#ffffff;border:1px solid #d8dfeb;font-size:14px}\n#garden #guide{padding-top:25px}\n#garden #guide h2{font-size:31px;margin:4px 0 6px}\n#garden #guide p,#garden .assist{margin:6px 0 14px;color:#645f5d;font-size:15px}\n#garden #guide button,#garden #parts button:not(.selectTrack){padding:9px 13px;border-radius:10px;border:1px solid #d8dfeb;background:#ffffff;font-size:14px}\n#garden #guide button:hover,#garden #guide .chosen{border-color:#c4472a;color:#a4391e}\n#garden #guide button.primary{background:#293042;color:white;border-color:#293042}\n#garden #guide button.info{padding:0 5px;border:0;font-size:18px;background:none}\n#garden #guide .keys button{min-height:52px}\n#garden #guide #sequence{min-height:20px;color:#913d28;font-size:14px}\n#garden #guide label{color:#524f4b;font-size:14px}\n#garden #guide input[type=range]{accent-color:#ca482a}\n#garden #guide .palette{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}\n#garden #guide .palette button{display:flex;gap:8px;align-items:center}\n#garden #guide .palette svg{color:#ae4226}\n#garden #guide .palette small{color:#6b6261;font-size:12px}\n#garden #guide details{margin:10px 0;font-size:14px}\n#garden #guide summary{cursor:pointer;color:#974429}\n#garden .workspace{padding:18px 0;gap:3vw}\n#garden .book{padding-left:3vw}\n#garden #parts .selectTrack{text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n#garden #feedback:not(:empty),#garden #explain:not(:empty){background:#d8dfeb;padding:10px 14px;font-size:14px;border-radius:9px;margin-top:10px;overflow-wrap:anywhere}\n#garden #feedback:empty{display:none}\n#garden #parts button:not(.selectTrack){padding:6px}\n#garden #writerMore{text-align:left;color:#a33821}\n#garden .free .assist{display:none}\n#garden #guide #askLocal{flex:1;min-width:170px}\n#garden .topline #fresh{color:#a53922}\n#garden .group h2{color:var(--ink)}\n#garden #guide .readout{font-size:15px;color:#30405c}\n.atelier dialog{background:#ffffff!important;color:#202334!important;color-scheme:light!important}\n.atelier dialog button,.atelier dialog input,.atelier dialog select{background:#ffffff;color:#283446;border-color:#d8dfeb}\n.atelier dialog p,.atelier dialog label,.atelier dialog small{color:#625d60}\n.atelier dialog #results select{max-width:150px}\n.atelier dialog #results button:first-child{color:#9c4823}\n@media(max-width:1150px){\n#garden .shell{grid-template-columns:60px minmax(0,1fr)}#garden #links span{display:none}\n#garden .rail #fold{font-size:0}#garden .rail #fold:after{content:'☰';font-size:18px}\n#garden .shell.folded{grid-template-columns:158px minmax(0,1fr)}#garden .folded #links span{display:block}\n#garden .tile{padding:10px;gap:8px;min-height:118px}#garden .tile strong{font-size:15px}\n}\n@media(max-width:860px){\n#garden .shell,#garden .shell.folded{display:block}#garden .pages{padding-left:0}\n#garden .rail{border:0;border-bottom:1px solid #d8dfeb;padding:6px 0}\n#links{display:flex;overflow:auto}#garden .rail #fold{display:none}#garden #links span{display:block}\n#garden .rail button{flex:none;width:auto;font-size:13px;white-space:nowrap;gap:6px;margin:0;padding:8px}\n#garden .topline{gap:12px;justify-content:space-between}\n#garden .topline #mySongs{display:none}#garden .topline #fresh{order:4}\n#garden .workspace{display:block}\n#garden .group h2{font-size:21px}\n#garden .tile{display:block;min-height:158px}#garden .tile i{margin-bottom:8px}\n}\n@media(max-width:680px){\n#board{display:block}\n#garden .tile{display:grid;min-height:76px;gap:12px;margin-bottom:8px}\n#garden .tile i{margin:0}\n#garden .group h2{margin:20px 0 12px}\n#garden h1{font-size:35px;max-width:68%}\n#garden .banner{padding:24px 0 0;min-height:0}\n#landscape{width:37%;right:0;top:18px;height:105px}\n#garden .topline{gap:8px}#garden .topline .spacer{display:none}\n#garden #experience{font-size:12px;padding:7px 4px}\n#garden .topline #fresh{order:0}\n#garden .kicker{letter-spacing:1px;font-size:9px}\n#garden .topline #front{width:55%}\n#garden #last{max-width:none}\n#garden #guide h2{font-size:26px}\n#garden #guide .row button{min-height:42px}\n#garden .topline .outline{font-size:12px}\n}\n#garden #lobby[hidden],#garden #room[hidden]{display:none}\n#garden #landscape svg{height:111%}\n#garden #guide .info{width:28px;min-height:28px}\n#garden #guide .readout{margin:7px 0}\n#garden #guide #askLocal{width:100%}\n#garden #guide b{color:#30405c}\n#garden #guide #sequence{overflow-wrap:anywhere}\n#garden #guide .row{gap:9px}\n#garden #guide .support{font-size:13px;border:0;color:#9d371f;background:none;padding:5px 0}\n#garden #parts .selectTrack{padding:10px 0}\n#garden .rail button svg{flex:none}\n#garden .book{min-width:0}\n#garden #saveWords{margin-top:5px}\n#garden .topline select:disabled{opacity:.5}\n@media(max-width:680px){#garden .topline #front{width:49%}#garden #landscape svg{height:100%}#garden #guide button{font-size:13px}#garden #guide .keys{gap:4px}#garden #guide .keys button{padding:8px}#garden .canvas #transport{flex-wrap:wrap}#garden .topline{flex-wrap:wrap}.workspace>div{min-width:0}}\n\n#garden #macDashboard,#garden #macTransport,#macPanel{border:1px solid #b44525;color:#983b20;background:#ffffff;border-radius:24px;padding:10px 14px;font-weight:650}\n#garden #macDashboard.macOK,#garden #macTransport.macOK,#macPanel.macOK{background:#f5f7fb;color:#30405c;border-color:#79b294}\n#garden #macState{font-size:13px;color:#30405c;margin-bottom:8px}\n#macStatus15{font-weight:600}#getMic15{color:#75dfc1}body.atelier #getMic15{color:#30405c}\n#modal details summary{cursor:pointer}\n#garden .topline{flex-wrap:wrap}\n@media(max-width:760px){#garden #transport #macTransport{flex-basis:100%;min-height:43px}#garden #macDashboard{flex:1 1 150px}#garden .topline #front{width:auto}}\n\n#garden #parts>div{grid-template-columns:minmax(0,1fr) minmax(70px,24%) 80px 70px}\n#garden #parts button.deletePart:not(.selectTrack){color:#a93122;background:#ffffff;border:1px solid #e7b5a6;min-height:38px}\n#garden #parts button.deletePart:not(.selectTrack):hover{background:#a93122;color:white}\n@media(max-width:1040px){\n #garden #parts>div{grid-template-columns:minmax(0,1fr) 80px 70px;gap:5px 10px}\n #garden #parts .selectTrack{grid-column:1/-1;white-space:normal;overflow-wrap:anywhere;padding:5px 0}\n #garden #parts button:not(.selectTrack){min-height:44px}\n}\n\nhtml,body,body.atelier,body.atelier dialog,body dialog{background:#fff;color:#20263c;color-scheme:light}\nbody{--line:#dbe0ea;--mint:#b13722;font:15px/1.5 'Segoe UI',system-ui,sans-serif}\nbody>header,body>footer,body>section,body>main,body>main article,body>main aside,#tabs,#tools,#edits,#region,#scroll,#sheet,.head,#garden,#garden .rail,#garden .pages,#garden .book,#garden #verses,#garden .canvas,#tunerPanel:not([hidden]),#modal,#body{background:#fff;color:#20263c}\nbody>header{padding:16px 2vw;border-bottom:1px solid var(--line)}\nbody>header strong{letter-spacing:-.6px;font-size:21px}\nbody>header input{min-width:100px;max-width:100%}\nbody button,body input,body select,body textarea{background:#fff;border-color:#cdd4e0;color:#232b43;accent-color:#bd4028}\nbody button{border-radius:8px;min-height:35px}\nbody button:hover,body button.on,#garden .toolbar button:hover{color:#ad331f;border-color:#c44026}\nbody button:focus-visible,body select:focus-visible{outline:3px solid #2458b5;outline-offset:3px}\nbody button.hot,body button.hot:hover,body #play,body #labApply,#garden #guide .primary,#garden #guide .primary:hover,#garden #take,body #rec{background:#b83d26;color:white;border-color:#b83d26}\nbody #outStudio,body #fastNoise,body #fastTune,#garden #deep,#garden #quickNoise,#garden #quickTune{background:#fff;color:#a0301d;border:1px solid #cc553c;font-weight:650}\n#garden .topline{flex-wrap:wrap}\n#garden #transport,#garden .toolbar{flex-wrap:wrap;gap:10px}\n#garden .toolbar button{border:1px solid #d5dae4;padding:8px 12px;border-radius:8px}\n#garden #practice,#garden #hear{border:1px solid #aeb8ca;border-radius:8px;background:#fff;color:#283654;padding:8px 14px}\n#garden #vocalCue,#pitchNote,#frequency,#instruction,#garden #feedback{color:#263654;font-variant-numeric:tabular-nums}\n#garden #vocalCue{font-size:clamp(16px,1.5vw,23px)}\n#garden .group i,#garden .group button,#garden #links button,#garden .banner,#garden #macTransport{background-color:#fff}\n#garden #links .current{box-shadow:inset 3px 0 #bb432a}\n#garden #macTransport,#garden #macTransport *{color:#273857}\n#garden #macTransport button{background:#fff}\nbody #tunerPanel:not([hidden]){border-block:1px solid #d4dae5}\nbody #scale{background:linear-gradient(90deg,#c04627,#f4c292 42%,#2859b0 45% 55%,#f4c292 58%,#c04627)}\nbody #pin{background:#1a203a}\nbody .clip{color:#20263c}\nbody #modal{max-width:min(96vw,950px);border:1px solid #d4dbe7;border-radius:18px;box-shadow:0 20px 80px #14274826;padding:clamp(16px,3vw,32px)}\nbody #modal::backdrop{background:#18234055}\n#voiceLab{width:min(540px,76vw);max-width:100%;overflow-wrap:anywhere}\n#voiceLab output{color:#a8311e;font-weight:650}\n#voiceLab input[type=range]{display:block;width:100%;padding:0;min-height:32px}\n#voiceLab .labDepth{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:14px;margin:20px 0}\n#voiceLab .row{gap:10px;margin:14px 0}\n#labMessage{min-height:2em;color:#344a72}\n@media(max-width:760px){\nbody>section #listen,body>section #fastNoise,body>section #fastTune{grid-column:span 2;white-space:normal;font-size:12px;padding:6px 3px}\nbody>section #rec{background:#b83d26;border-color:#b83d26}\n#garden #transport button,#garden .toolbar button{font-size:14px}\n#garden #transport{gap:7px}\n#voiceLab .labDepth{gap:6px}\nbody #tunerPanel:not([hidden]){flex-wrap:wrap;gap:10px;padding:12px}\n}\n\n\nbody>header strong{display:inline-flex;align-items:center;gap:9px;margin-right:6px}\nbody>header strong svg{width:30px;height:30px}\n#garden .voiceShortcuts{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 8px}\n#garden .voiceShortcuts button,#garden #guide button.primary{border:1px solid #bc4329;border-radius:9px;padding:9px 17px;background:#fff;color:#a6341f;font-weight:650}\n#garden .voiceShortcuts button:first-child,#garden #guide button.primary,#garden .voiceShortcuts button:hover{background:#b93d24;color:#fff}\n#garden #extraMix{margin-top:16px;padding-bottom:10px}\n#garden #extraMix summary{color:#304369;cursor:pointer;font-weight:600}\n#garden #extraMix[open] summary{margin-bottom:16px}\n#garden #extraMix[open] .row{margin-block:8px}\n#garden .banner{padding-bottom:20px}\nbody #tunerPanel #frequency{min-width:15ch}\n#modal #voiceLab .hot{background:#b83d26;color:white}\n#modal #voiceLab .hot:hover{background:#9c321f}\n@media(max-width:680px){\n #garden .voiceShortcuts{gap:6px;margin-top:24px}\n #garden .voiceShortcuts button{font-size:13px;padding:9px}\n body>header strong{font-size:17px}\n body>header #title{max-width:37vw}\n}\n";document.head.append(skin);document.body.insertAdjacentHTML('afterbegin',"<div id=\"garden\">\n<div class=\"topline\"><button id=\"front\"><svg viewBox=\"0 0 40 40\" width=\"35\" height=\"35\"><circle cx=\"20\" cy=\"20\" r=\"20\" fill=\"#e95638\"/><path d=\"M8 20h4m2-6v12m4-17v22m4-18v14m4-11v8m3-4h3\" stroke=\"white\" stroke-width=\"2.4\" stroke-linecap=\"round\"/></svg>Earthsound</button><div class=\"spacer\"></div><button id=\"mySongs\">Minhas músicas</button><button id=\"fresh\">＋ Nova música</button><select id=\"experience\" aria-label=\"Modo de uso\"><option>Guiado</option><option>Livre</option><option>Profissional</option></select><button class=\"outline\" id=\"deep\">Estúdio completo ↗</button></div>\n<div class=\"shell\">\n<div class=\"rail\"><button id=\"fold\" aria-expanded=\"true\" aria-label=\"Recolher menu\">☰ &nbsp; Menu</button><div id=\"links\"></div></div>\n<div class=\"pages\">\n<div id=\"lobby\">\n<div class=\"banner\"><div id=\"landscape\" aria-hidden=\"true\"></div><div class=\"kicker\">EARTH 83 &nbsp; / &nbsp; ATELIÊ DE MÚSICA</div>\n<h1>Seu estúdio <em>de música</em></h1><div class=\"voiceShortcuts\"><button data-do=\"sing\">Gravar voz</button><button data-do=\"clean\">Limpar ruído</button><button data-do=\"tune\">Afinador</button></div><div id=\"last\"><button id=\"resumeSong\" hidden></button><div id=\"recent\"></div></div></div>\n<div id=\"board\"></div>\n</div>\n<div id=\"room\" hidden><div id=\"guide\"></div><div id=\"feedback\" role=\"status\"></div>\n<div class=\"workspace\"><div><button id=\"goBack\">← Início</button>\n<input id=\"songName\" aria-label=\"Nome da música\" placeholder=\"Dê um nome à sua música\">\n<div id=\"saveHint\"></div>\n<div class=\"canvas\">\n<canvas id=\"ribbon\" height=\"190\" width=\"960\"></canvas>\n<div id=\"vocalCue\"></div><div id=\"duration\"></div>\n<div class=\"row\" id=\"transport\"><button id=\"practice\">Afinador</button><button id=\"take\">Gravar</button><button id=\"hear\">Ouvir</button></div>\n<div id=\"helper\"></div>\n</div>\n<div class=\"row toolbar\"><button id=\"baseFile\">＋ Trazer áudio</button><button id=\"backStep\">Desfazer</button><button id=\"quickNoise\">Limpar ruído</button><button id=\"quickTune\">Afinar gravação</button><button id=\"cleanUp\">Volume e acústica</button><button id=\"saveSong\">Baixar música</button></div>\n<div id=\"parts\"></div></div>\n<div class=\"book\"><div class=\"row\"><div class=\"kicker\">MINHA LETRA</div><div class=\"spacer\"></div><button id=\"expandText\" aria-label=\"Alternar tamanho da letra\">Aa</button></div>\n<textarea id=\"verses\" aria-label=\"Minha letra\" placeholder=\"Escreva um verso ou cole a letra aqui para acompanhar enquanto canta…\"></textarea>\n<button id=\"writerMore\">Letras e assistente de escrita ↗</button><br><button id=\"saveWords\">Baixar letra ↓</button></div></div>\n</div>\n</div></div><div class=\"bottomline\"><span>Earthsound &nbsp; / &nbsp; Ateliê privado</span><span>Salvamento neste navegador</span></div>\n</div>\n<button id=\"outStudio\" hidden>← Voltar ao ateliê</button>\n");}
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
{
 const host=document.createElement('dialog')
 host.style.cssText='background:#fff;color:#132f49;width:min(94vw,720px);max-height:91vh;overflow:auto;padding:0;border:1px solid #d5e1ec;border-radius:18px;box-shadow:0 16px 90px #132f493d'
 document.body.append(host)

 const inner=document.createElement('div')
 host.append(inner)
 const shadow=inner.attachShadow({mode:'open'})
 shadow.innerHTML="<style>\n*{box-sizing:border-box}:host{display:block;background:white;color:#132f49;font:16px/1.5 system-ui,-apple-system,sans-serif;margin:0}main,header{max-width:760px;margin:auto;padding:20px clamp(15px,4vw,36px)}header{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #dbe3ec}b{font-size:21px;letter-spacing:-.8px}b:before{content:'≋';color:white;background:#cd4624;border-radius:50%;display:inline-block;text-align:center;width:32px;line-height:32px;margin-right:10px}small,p{color:#4d6477}small{display:block;font-size:14px}h1{line-height:1.12;font-size:clamp(26px,5vw,36px);margin:12px 0}p{margin:8px 0 18px}button,input,textarea,select,a{border:1px solid #b2c3d4;border-radius:10px;min-height:48px;font:inherit;padding:11px 13px;color:inherit;background:white;width:100%;max-width:100%;min-width:0}button,a{font-weight:650;cursor:pointer;text-align:center;text-decoration:none}a{display:block}button:disabled{opacity:.6}header button{width:auto;font-size:14px;border:0}label{display:block;margin:13px 0 6px;font-weight:600}.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px}.cols>*{min-width:0}.go{background:#133d66;color:white;border:0;margin-top:16px}textarea{resize:vertical;min-height:108px}input#code{letter-spacing:3px;font-size:20px}audio,progress{width:100%;margin:12px 0;accent-color:#cb4225}#msg{margin:14px 0;color:#983617;font-weight:600;overflow-wrap:anywhere}.tag{color:#a83d21;font-size:12px;font-weight:bold;letter-spacing:2px}fieldset{border:0;margin:0;padding:0;min-width:0}[hidden]{display:none!important}#listen{padding:12px 16px;background:#f1f6fa;border-radius:12px}#file{font-size:14px}#notice{margin:20px 0} @media(max-width:345px){.cols{display:block}}\n</style><header><b>Earthsound</b><button id=\"leave\" hidden>Fechar ×</button></header>\n<main><div class=\"tag\">EARTH 83 &nbsp; / &nbsp; CANTO</div>\n<section id=\"panel\"><h1>Minha voz</h1><small>Síntese experimental · WEB 1.9</small><small id=\"connection\">Verificando o Windows…</small><button id=\"refresh\">Verificar conexão</button><small></small>\n<fieldset id=\"controls\">\n<label for=\"words\">Letra em inglês</label><textarea id=\"words\" maxlength=\"250\" placeholder=\"Uma frase por linha\" spellcheck=\"false\"></textarea>\n<small>Até 32 sílabas e 20 segundos por tomada.</small>\n<label for=\"mode\">Melodia</label><select id=\"mode\"><option value=\"auto\">Criar a partir da letra</option><option value=\"guide\">Seguir uma guia vocal</option></select>\n<div id=\"guide\" hidden><label for=\"file\">Guia cantada sem instrumentos</label><input type=\"file\" id=\"file\" accept=\"audio/*,.wav,.m4a,.mp3,.aiff\"><small>Use a mesma letra da guia. Prefira WAV ou M4A de 0,5 a 20 segundos. O encaixe é aproximado.</small></div>\n<div class=\"cols\"><div><label for=\"bpm\">Andamento</label><input id=\"bpm\" type=\"number\" min=\"60\" max=\"160\" value=\"96\" inputmode=\"numeric\"><small>60 a 160 BPM</small></div>\n<div><label for=\"shift\">Tom</label><select id=\"shift\"></select><small>Semitons</small></div></div>\n<label for=\"quality\">Processamento</label><select id=\"quality\"><option value=\"10\">Rápido · 10 etapas</option><option value=\"18\">Detalhado · 18 etapas</option></select>\n<button class=\"go\" id=\"create\">Gerar canto</button></fieldset>\n<progress id=\"progress\" hidden></progress><button id=\"cancel\" hidden>Cancelar geração</button></section>\n<div id=\"msg\" role=\"status\"></div><section id=\"listen\" hidden><strong>Última tomada</strong><audio id=\"player\" controls preload=\"metadata\"></audio><a id=\"save\" download=\"Earthsound.wav\" >Salvar WAV</a><button class=\"go\" id=\"insert\">Adicionar ao projeto</button><button id=\"forget\">Retirar do portal</button><small>Salve antes de gerar uma nova tomada.</small></section>\n<small id=\"notice\"></small></main>"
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


}


}
