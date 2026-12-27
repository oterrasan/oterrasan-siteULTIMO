import {spawn} from 'node:child_process'
import {homedir} from 'node:os'
import path from 'node:path'
import fs from 'node:fs'
import {fileURLToPath} from 'node:url'
const base=fileURLToPath(new URL('.',import.meta.url))
const root=path.resolve(base,'../../../../2026-12-21/code-eu-quero-iniciar-um-projeto/work')
const lib=path.join(root,'earth/local-voice')
const py=homedir()+'/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
let active=false,step=0
export function status(){return {active,step,ready:[py,path.join(base,'profile-excluded.npz'),path.join(lib,'sing.py'),...['frontend','dit','vocos'].map(s=>path.join(lib,'models',s+'.onnx'))].every(v=>fs.existsSync(v))}}
export async function render(req,res){
 const fail=(code,message)=>{if(!res.destroyed&&!res.writableEnded){res.writeHead(code,{'Content-Type':'text/plain; charset=utf-8'});res.end(message)}}
 if(active)return fail(409,'Já existe uma geração em andamento.')
 if(!status().ready)return fail(503,'Perfil ou motor local ausente.')
 const length=Number(req.headers['content-length'])
 if(!(length>0&&length<=2600000))return fail(413,'Reduza a guia para até 20 segundos.')
 active=true;step=0
 try{
 const chunks=[];for await(const x of req)chunks.push(x)
 const data=Buffer.concat(chunks)
 const p=spawn(py,['-B','-u','canto.py'],{cwd:base,windowsHide:true,env:{...process.env,PYTHONUTF8:'1',PYTHONPATH:[lib,path.join(root,'production-libs')].join(path.delimiter)}})
 const kill=()=>p.kill()
 res.once('close',kill)
 if(res.destroyed)kill()
 let log='';const waves=[]
 p.stdout.on('data',x=>waves.push(x))
 p.stderr.setEncoding('utf8')
 p.stderr.on('data',s=>{log=(log+s).slice(-2000);const m=log.trim().split('\n').pop().match(/^(\d+) /);if(m)step=+m[1]})
 const done=new Promise((resolve,reject)=>{p.once('error',reject);p.once('close',resolve)})
 p.stdin.on('error',()=>{});p.stdin.end(data)
 const code=await done
 res.off('close',kill)
 const wav=Buffer.concat(waves)
 if(code||wav.toString('ascii',0,4)!=='RIFF')return fail(422,log.match(/AVISO ([^\r\n]+)/)?.[1]||'O motor não conseguiu gerar esta tomada. Tente uma linha mais curta.')
 if(!res.destroyed){res.writeHead(200,{'Content-Type':'audio/wav','Cache-Control':'no-store','Content-Length':wav.length});res.end(wav)}
 }catch{fail(500,'Processamento local interrompido.')}finally{active=false;step=0}
}
