import {fork,spawn} from 'node:child_process'
import {once} from 'node:events'
import assert from 'node:assert/strict'
let service,bridge
try{
 const local='http://127.0.0.1:41981'
 const ready=await fetch(local+'/voz-local',{signal:AbortSignal.timeout(1800)}).then(r=>r.ok).catch(()=>false)
 if(!ready){
 service=spawn(process.execPath,['server.mjs'],{env:{...process.env,EARTH_PORT:'41981',EARTH_TEST:'1'},windowsHide:true})
 await once(service.stdout,'data')
 }
 bridge=fork('rede.mjs',[],{env:{...process.env,EARTH_REDE_TEST:'1'},windowsHide:true})
 const [{pin,origin}]=await once(bridge,'message')
 let cookie=''
 const req=(path,data,site=origin)=>fetch(origin+path,{method:data?'POST':'GET',headers:{origin:site,cookie,'content-type':'application/json'},body:data?JSON.stringify(data):undefined})
 assert.equal((await req('/state')).status,401)
 assert.equal((await req('/pair',{code:pin},'http://example.org')).status,403)
 let r=await req('/pair',{code:pin})
 assert.equal(r.status,200)
 cookie=r.headers.get('set-cookie').split(';')[0]
 assert.equal((await req('/pair',{code:pin})).status,403)
 assert.equal((await req('/perfil-roberto.npz')).status,404)
 const request={text:'We walk in the rain.',bpm:116,shift:0,seed:291}
 assert.equal((await req('/generate',request)).status,200)
 assert.equal((await req('/generate',request)).status,409)
 let state
 for(let i=0;i<180;i++){
 await new Promise(ok=>setTimeout(ok,2000))
 state=await (await req('/state')).json()
 if(state.state!=='run')break
 }
 assert.equal(state.state,'ok',state.error)
 const wav=Buffer.from(await (await req('/take.wav')).arrayBuffer())
 assert.equal(wav.toString('ascii',0,4),'RIFF')
 assert(wav.length>48000)
 const old=cookie;cookie=''
 assert.equal((await req('/take.wav')).status,401)
 cookie=old
 await req('/leave',{})
 assert.equal((await req('/take.wav')).status,401)
 console.log('OK • sessão privada, código único, bloqueio simultâneo, geração, retomada, WAV, desconexão',wav.length)
}finally{service?.kill();bridge?.kill()}

