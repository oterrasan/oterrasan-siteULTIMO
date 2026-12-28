import http from 'node:http'
import {fork} from 'node:child_process'
import {once} from 'node:events'
import assert from 'node:assert/strict'
const api=http.createServer((q,r)=>{q.resume();r.end(Buffer.from('RIFFtest'))}).listen(41981,'127.0.0.1')
const bridge=fork('rede.mjs',[],{env:{...process.env,EARTH_REDE_TEST:'1'},windowsHide:true})
try{
const [{origin,pin}]=await once(bridge,'message')
const headers={origin,'content-type':'application/json'}
const post=(path,data)=>fetch(origin+path,{headers,method:'POST',body:JSON.stringify(data)})
headers.cookie=(await post('/pair',{code:pin})).headers.get('set-cookie').split(';')[0]
await post('/generate',{text:'test',seed:2})
for(let i=0;i<30;i++){const s=await (await fetch(origin+'/state',{headers})).json();if(s.state==='ok')break;await new Promise(done=>setTimeout(done,60))}
let res=await fetch(origin+'/take.wav',{headers:{...headers,range:'bytes=0-1'}})
assert.equal(res.status,206);assert.equal(await res.text(),'RI')
assert.equal((await fetch(origin+'/take.wav',{headers:{...headers,range:'bytes=11-'}})).status,416)
console.log('OK • leitura parcial de áudio e intervalo inválido')
}finally{bridge.kill();api.close()}
