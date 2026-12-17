function pack(a){return btoa(String.fromCharCode(...a)).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'')}
function unpack(s){if(!/^[A-Za-z0-9_-]{1,8000}$/.test(s))throw Error('Formato inválido');return Uint8Array.from(atob(s.replaceAll('-','+').replaceAll('_','/')),x=>x.charCodeAt(0))}
export async function seal(text){
 const bytes=new TextEncoder().encode(text);
 if(!text.trim()||bytes.length>4800)throw Error('Para o link, use um texto entre 1 e 4.800 bytes. Para documentos maiores, use PDF.');
 const key=await crypto.subtle.generateKey({name:'AES-GCM',length:256},true,['encrypt']);
 const iv=crypto.getRandomValues(new Uint8Array(12));
 const data=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,bytes);
 return {token:pack(iv)+'.'+pack(new Uint8Array(data)),code:pack(new Uint8Array(await crypto.subtle.exportKey('raw',key)))}
}
export async function unseal(token,code){
 const [nonce,cipher,...extra]=token.split('.');
 if(extra.length||code.length!==43)throw Error('Formato inválido');
 const key=await crypto.subtle.importKey('raw',unpack(code),'AES-GCM',false,['decrypt']);
 return new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:unpack(nonce)},key,unpack(cipher)))
}
