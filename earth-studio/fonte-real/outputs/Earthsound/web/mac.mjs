// Observa somente novos áudios na pasta escolhida. Nenhuma escrita no disco.
export function macBridge({decode,insert,ready,cursor,clock,notify,show,download}){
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
