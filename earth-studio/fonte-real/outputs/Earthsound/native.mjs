import fs from 'node:fs'
import {spawn} from 'node:child_process'
import {homedir} from 'node:os'
import {fileURLToPath} from 'node:url'
const base=fileURLToPath(new URL('./motores',import.meta.url))
const ff=base+'/ffmpeg.exe'
const py=homedir()+'/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
const libs=base+'/libs'
export const support={audio:fs.existsSync(ff),split:fs.existsSync(py)&&fs.existsSync(libs+'/onnxruntime/capi/onnxruntime.dll')}
let busy=false,progress=''
export function progressText(){return progress}
function execute(exe,args,input,res){
 return new Promise((resolve,reject)=>{
 if(res.destroyed)return reject(Error('Interrompido'))
 const child=spawn(exe,args,{windowsHide:true,env:{...process.env,PYTHONPATH:libs,PYTHONDONTWRITEBYTECODE:'1'}})
 const chunks=[];let stderr=''
 const kill=()=>child.kill()
 res.once('close',kill)
 child.stdout.on('data',d=>chunks.push(d))
 child.stderr.on('data',d=>{
 stderr=(stderr+d).slice(-8000)
 if(exe===py){const m=String(d).match(/(\d+)\/(\d+) ([\d.]+)s/);if(m)progress=Math.round(100*m[1]/m[2])+'% · '+m[3]+' s'}
 })
 child.on('error',reject)
 child.once('close',code=>{
 res.off('close',kill)
 if(code)return reject(Error('Falha no motor local. '+stderr.slice(-220)))
 resolve({bytes:Buffer.concat(chunks),log:stderr})})
 child.stdin.on('error',()=>{});child.stdin.end(input)
 })
}
const codecs={mp3:['-c:a','libmp3lame','-b:a','320k','-f','mp3'],flac:['-c:a','flac','-sample_fmt','s32','-f','flac'],wav24:['-c:a','pcm_s24le','-f','wav'],float:['-c:a','pcm_f32le','-f','wav'],raw:['-f','f32le']}
export async function processAudio(req,res){
 if(busy){res.writeHead(409);return res.end('Já existe um processamento ativo.')}
 busy=true;progress='Preparando áudio…'
 try{
 const params=new URL(req.url,'http://localhost').searchParams,op=params.get('op')
 const number=(name,def,min,max)=>{const n=Number(params.get(name)??def);if(!Number.isFinite(n)||n<min||n>max)throw Error('Parâmetro fora da faixa.');return n}
 const size=Number(req.headers['content-length'])
 if(!Number.isInteger(size)||size<8||size%8||size>44100*8*(op==='split'?600:1800))throw Error('Tamanho de áudio inválido.')
 const chunks=[];for await(const b of req)chunks.push(b)
 const data=Buffer.concat(chunks)
 const send=bytes=>{if(!res.destroyed){res.writeHead(200,{'Content-Type':'application/octet-stream','Content-Length':bytes.length,'Cache-Control':'no-store'});res.end(bytes)}}
 if(op==='split'){
 const result=await execute(py,['-B','separar.py'],data,res)
 if(result.bytes.length!==data.length*4)throw Error('Separação incompleta.')
 return send(result.bytes)
 }
 const run=(input,filters,output)=>execute(ff,['-nostdin','-hide_banner','-nostats','-loglevel','info','-f','f32le','-ar','44100','-ac','2','-i','pipe:0',...(filters?['-af',filters]:[]),'-ar','44100',...output,'pipe:1'],input,res)
 const target=number('target',-14,-30,-7),ceiling=number('ceiling',-1.5,-6,-.3)
 const loud='loudnorm=I='+target+':LRA=11:TP='+ceiling+':print_format=json'
 async function measure(input){
 const {log}=await run(input,loud,['-f','null'])
 const record=JSON.parse(log.slice(log.lastIndexOf('{'),log.lastIndexOf('}')+1))
 return record
 }
 if(op==='meter')return send(Buffer.from(JSON.stringify(await measure(data))))
 const chain=[]
 if(op==='edit'){
 const tempo=number('tempo',1,.5,2),pitch=number('pitch',0,-12,12),nr=number('noise',0,0,36),de=number('deess',0,0,1)
 if(nr)chain.push('afftdn=nr='+nr+':nf=-42:tn=1')
 if(de)chain.push('deesser=i='+de+':m=0.5:f=0.5')
 if(params.get('clicks')==='1')chain.push('adeclick')
 if(pitch||tempo!==1)chain.push('rubberband=tempo='+tempo+':pitch='+2**(pitch/12)+':pitchq=quality:formant='+(params.get('preserve')==='1'?'preserved':'shifted'))
 const n=Math.round(size/8/tempo)
 chain.push('apad=whole_len='+n,'atrim=end_sample='+n)
 }else if(op==='master'){
 progress='Medindo LUFS e pico verdadeiro…'
 const s=await measure(data)
 const values=[s.input_i,s.input_tp,s.input_lra,s.input_thresh,s.target_offset].map(Number)
 if(!values.every(Number.isFinite))throw Error('Use um trecho mais longo com sinal audível.')
 const [i,tp,lra,threshold,offset]=values
 chain.push(loud+':linear=true:measured_I='+i+':measured_TP='+tp+':measured_LRA='+lra+':measured_thresh='+threshold+':offset='+offset,'aresample=44100','alimiter=limit='+10**(ceiling/20)+':level=0:latency=1')
 }else if(op!=='encode')throw Error('Operação desconhecida.')
 const type=params.get('format')||'raw'
 if(!Object.hasOwn(codecs,type))throw Error('Formato desconhecido.')
 progress='Processando a saída…'
 const {bytes}=await run(data,chain.join(','),codecs[type])
 if(type==='wav24'||type==='float'){
 bytes.writeUInt32LE(bytes.length-8,4)
 const k=bytes.indexOf('data',12)
 if(k>0)bytes.writeUInt32LE(bytes.length-k-8,k+4)
 }
 if(!bytes.length)throw Error('Saída vazia.')
 send(bytes)
 }catch(err){if(!res.destroyed){res.writeHead(400);res.end(err.message)}}
 finally{busy=false;progress=''}
}
