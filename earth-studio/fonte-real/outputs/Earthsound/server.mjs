import {status as voiceState,render as renderVoice} from './canto.mjs'
import http from 'node:http'
import {support,processAudio,progressText} from './native.mjs'
import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {spawn} from 'node:child_process'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const port=Number(process.env.EARTH_PORT||41835),host='127.0.0.1:'+port,url='http://'+host
const files=new Map(fs.readdirSync('web',{recursive:true}).filter(p=>fs.statSync('web/'+p).isFile()).map(p=>['/'+p.replaceAll('\\','/'),'web/'+p]))
for(const m of ['qwen.gguf','demucs.onnx'])files.set('/'+m,'modelos/'+m)
files.set('/','web/index.html')
const open=()=>{if(!process.env.EARTH_TEST&&process.platform==='win32')spawn('explorer.exe',[url])}
http.createServer((q,r)=>{
 if(q.headers.host===host && (!q.headers.origin||q.headers.origin===url)){
 if(q.method==='GET'&&q.url==='/voz-local'){r.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});return r.end(JSON.stringify(voiceState()))}
 if(q.method==='POST'&&q.url==='/voz-local'&&q.headers.origin===url&&q.headers['content-type']==='application/json')return renderVoice(q,r)
 if(q.method==='GET'&&q.url==='/app.mjs'){r.writeHead(200,{'Content-Type':'text/javascript','Cache-Control':'no-store','Cross-Origin-Resource-Policy':'same-origin'});return r.end(fs.readFileSync('web/app.mjs','utf8')+'\n'+fs.readFileSync('painel-voz.js','utf8'))}
 if(q.method==='GET'&&q.url==='/local'){r.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});return r.end(JSON.stringify({...support,progress:progressText()}))}
 if(q.method==='POST'&&q.url.startsWith('/process?')&&q.headers.origin===url&&q.headers['content-type']==='application/octet-stream')return processAudio(q,r)
 }
 if(q.url==='/favicon.ico'){r.writeHead(204);return r.end()} const p=files.get(q.url)
 if(q.headers.host!==host||!['GET','HEAD'].includes(q.method)||!p||!fs.existsSync(p)||(q.headers.origin&&q.headers.origin!==url)){r.writeHead(404);return r.end()}
 const type={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.wasm':'application/wasm','.json':'application/json'}
 r.writeHead(200,{'Content-Type':type[path.extname(p)]||'application/octet-stream','Content-Length':fs.statSync(p).size,'Cache-Control':'no-store','Cross-Origin-Resource-Policy':'same-origin','X-Frame-Options':'DENY','Content-Security-Policy':"default-src 'self'; media-src 'self' blob:; img-src 'self' data:; script-src 'self' 'wasm-unsafe-eval' blob:; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; connect-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'"})
 const s=fs.createReadStream(p);r.on('close',()=>s.destroy());s.pipe(r)
}).on('error',async e=>{if(e.code==='EADDRINUSE'&&(await (await fetch(url)).text()).includes('<title>Earthsound'))open();else throw e}).listen(port,'127.0.0.1',()=>{console.log('Earthsound   '+url+'   |   Mantenha aberto enquanto usa o estúdio.');open()})


