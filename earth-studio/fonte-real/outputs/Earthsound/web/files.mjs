// Arquivo ZIP sem compressão. Nomes UTF-8, entradas em memória.
export async function zip(files){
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
export function transcribe(periods,rate){
 const notes=[];let last
 for(let i=0;i<periods.length;i++){
 if(!periods[i])continue
 const pitch=Math.round(69+12*Math.log2(rate/periods[i]/440))
 if(last&&last.pitch===pitch&&i-last.to<=3)last.to=i+1
 else{last={pitch,from:i,to:i+1};notes.push(last)}
 }
 return notes.filter(n=>n.to-n.from>=7)
}
export function midi(notes,bpm){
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
