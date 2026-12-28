import {buffers,blobs,decode} from './audio.mjs'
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
export const list=()=>read('projects')
export async function metadata(item){
 return new Promise((resolve,reject)=>{
 const tx=db.transaction('projects','readwrite')
 tx.oncomplete=resolve;tx.onabort=()=>reject(tx.error)
 tx.objectStore('projects').put(item,item.key)
 })
}
export const ids=p=>[...new Set([...p.tracks.flatMap(t=>t.clips.map(c=>c.id)),...p.pads.filter(Boolean).map(c=>c.id)])]
const written=new Set()
export async function save(p,key='draft'){
 const keys=ids(p).filter(id=>!written.has(id))
 await new Promise((resolve,reject)=>{
 const tx=db.transaction(['audio','projects'],'readwrite')
 tx.oncomplete=resolve;tx.onabort=()=>reject(tx.error)
 for(const id of keys)tx.objectStore('audio').put(blobs.get(id),id)
 tx.objectStore('projects').put({key,time:Date.now(),p},key)
 })
 keys.forEach(id=>written.add(id))
}
export function backup(p){
 const files=ids(p).map(k=>blobs.get(k))
 const head=new TextEncoder().encode(JSON.stringify({format:'earth-1',p,sizes:files.map(f=>f.size)}))
 return new Blob([new Uint32Array([head.length]),head,...files])
}
export async function load(key,file){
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
