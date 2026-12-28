import http from 'node:http'
import https from 'node:https'
import {randomInt,randomBytes} from 'node:crypto'
import {networkInterfaces} from 'node:os'
import fs from 'node:fs'
import {fileURLToPath} from 'node:url'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const local=process.env.EARTH_REDE_TEST==='1'?'http://127.0.0.1:41981':'http://127.0.0.1:41839'
const test=process.env.EARTH_REDE_TEST==='1'
const privateIP=s=>/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(s)
const ips=Object.values(networkInterfaces()).flat().filter(x=>x.family==='IPv4'&&!x.internal&&privateIP(x.address))
const addr=test?'127.0.0.1':ips[0]?.address
if(!addr)throw Error('Conecte o Windows à rede privada da casa.')
const tls=!!(process.env.EARTH_CERT||process.env.EARTH_KEY)
const host=addr+':'+(test?41982:41840)
const origin=(tls?'https':'http')+'://'+host
let child
async function ping(){
 const r=await fetch(local+'/voz-local',{signal:AbortSignal.timeout(2500)})
 return (await r.json()).ready
}
if(!test){
 let ready=await ping().catch(()=>false)
 if(!ready){
  child=spawn(process.execPath,['server.mjs'],{env:{...process.env,EARTH_TEST:'1',EARTH_PORT:'41839'},stdio:['ignore','pipe','inherit'],windowsHide:true})
  await Promise.race([once(child.stdout,'data'),once(child,'exit')])
  if(!await ping().catch(()=>false))throw Error('Reabra o Earthsound com Canto e tente novamente.')
 }
}
const jobs=new Map(),failed=new Map(),sessions=new Map()
const rand=()=>randomBytes(24).toString('hex')
let pin,until,owner
function renew(){
 pin=String(randomInt(1000000000,10000000000));until=Date.now()+300000
 if(!test)console.log('\nAbra '+origin+' no Mac ou Android. Código de uso único (5 min): '+pin)
}
function forget(id){
 const entry=jobs.get(id)
 if(entry)entry.ctl.abort()
 jobs.delete(id);sessions.delete(id)
}
async function processJob(j,body){
 try{
 const res=await fetch(local+'/voz-local',{method:'POST',headers:{origin:local,'content-type':'application/json'},body,signal:j.ctl.signal})
 if(!res.ok)throw Error(await res.text())
 const wave=Buffer.from(await res.arrayBuffer())
 if(wave.toString('ascii',0,4)!=='RIFF')throw Error('Tomada incompleta.')
 j.wave=wave;j.state='ok'
 }catch(e){j.state='error';j.error=e.message==='fetch failed'?'Servidor de voz indisponível.':e.message}
 finally{if(owner===j)owner=null}
}
async function handle(q,r){
 const remote=q.socket.remoteAddress
 const send=(status,data='',type='text/plain; charset=utf-8')=>{r.writeHead(status,{'Content-Type':type});r.end(data)}
 const json=data=>send(200,JSON.stringify(data),'application/json')
 r.setHeader('Cache-Control','no-store')
 r.setHeader('Referrer-Policy','no-referrer')
 r.setHeader('X-Content-Type-Options','nosniff')
 r.setHeader('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; media-src 'self' blob:; style-src 'unsafe-inline' 'self'; form-action 'none'")
 if(q.headers.host!==host||(!test&&!privateIP(remote))||(q.headers.origin&&q.headers.origin!==origin))return send(403)
 const get=q.method==='GET'
 if(get&&q.url==='/')return send(200,fs.readFileSync('controle.html'),'text/html; charset=utf-8')
 if(get&&q.url==='/controle.js')return send(200,fs.readFileSync('controle.js'),'text/javascript')
 if(!get&&(q.method!=='POST'||q.headers.origin!==origin||q.headers['content-type']!=='application/json'))return send(403)
 const sid=(q.headers.cookie||'').match(/(?:^|; )earthPair=([a-f0-9]{48})(?:;|$)/)?.[1]
 const auth=sessions.has(sid)&&sessions.get(sid)>Date.now()
 if(!auth&&q.url!=='/pair')return send(401,'Conecte este aparelho com o código do Windows.')
 let data
 if(!get){
 const size=Number(q.headers['content-length'])
 if(!(size>0&&size<=(q.url==='/generate'?2600000:256)))return send(413,'Pedido grande demais.')
 const chunks=[];for await(const b of q)chunks.push(b)
 data=Buffer.concat(chunks)
 }
 if(!get&&q.url==='/pair'){
 const f=failed.get(remote)||{count:0,until:0}
 if(f.until<Date.now()){f.count=0;f.until=Date.now()+60000}
 if(++f.count>6)return send(429,'Aguarde um minuto.')
 failed.set(remote,f)
 if(Date.now()>until||JSON.parse(data).code!==pin)return send(403,'Código inválido ou expirado. Consulte a janela no Windows.')
 if(sessions.size>=6)return send(409,'Limite de aparelhos. Reinicie a conexão no Windows.')
 const id=rand()
 sessions.set(id,Date.now()+8*3600000)
 r.setHeader('Set-Cookie','earthPair='+id+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'+(tls?'; Secure':''))
 renew();return json({paired:true})
 }
 if(!get&&q.url==='/leave'){forget(sid);r.setHeader('Set-Cookie','earthPair=; Max-Age=0; Path=/; HttpOnly; SameSite=Strict');return json({})}
 if(!get&&q.url==='/generate'){
 if(owner)return send(409,'Há uma tomada em processamento. Aguarde.')
 const req=JSON.parse(data)
 if(typeof req.text!=='string'||req.text.length>250||!Number.isInteger(req.seed))return send(400,'Confira a letra.')
 const job={state:'run',ctl:new AbortController(),steps:req.quality?18:10}
 jobs.set(sid,job);owner=job
 processJob(job,data);return json({state:'run'})
 }
 const j=jobs.get(sid)
 if(get&&q.url==='/state'){
 const prog=j?.state==='run'?await fetch(local+'/voz-local').then(r=>r.json()).catch(()=>null):null
 return json({state:j?.state||'idle',error:j?.error,steps:j?.steps,step:prog?.step||0})
 }
 if(!get&&q.url==='/cancel'){if(j?.state==='run'){j.ctl.abort();jobs.delete(sid)}return json({})}
 if(get&&q.url==='/take.wav'&&j?.wave){
 const size=j.wave.length
 r.setHeader('Accept-Ranges','bytes')
 if(!q.headers.range){r.setHeader('Content-Length',size);return send(200,j.wave,'audio/wav')}
 const m=q.headers.range.match(/^bytes=(\d+)-(\d*)$/)
 if(!m||+m[1]>=size||(m[2]&&+m[2]<+m[1])){r.setHeader('Content-Range','bytes */'+size);return send(416)}
 const a=+m[1],b=m[2]?Math.min(size-1,+m[2]):size-1
 r.setHeader('Content-Range','bytes '+a+'-'+b+'/'+size)
 r.setHeader('Content-Length',b-a+1)
 return send(206,j.wave.subarray(a,b+1),'audio/wav')
}
 return send(404)
}
const listener=(q,r)=>handle(q,r).catch(()=>{if(!r.headersSent)r.writeHead(400);r.end('Pedido inválido.')})
const server=tls?https.createServer({cert:fs.readFileSync(process.env.EARTH_CERT),key:fs.readFileSync(process.env.EARTH_KEY)},listener):http.createServer(listener)
server.listen(test?41982:41840,addr,()=>{
 renew()
 if(test)process.send?.({pin,origin})
 else console.log('Use o próximo código para outro aparelho. Encerre com Ctrl+C.\n'+(tls?'HTTPS':'HTTP sem criptografia. Use apenas em Wi-Fi particular confiável.'))
})
setInterval(()=>{if(until<Date.now())renew();for(const [id,expiry] of sessions)if(expiry<Date.now())forget(id)},5000).unref()
process.on('exit',()=>child?.kill())
process.on('SIGINT',()=>process.exit(0))



