const page='/crm/campo.html',version='jarvis-field-2'
self.addEventListener('install',e=>e.waitUntil((async()=>{
 const cache=await caches.open(version)
 await cache.add(new Request(page,{cache:'reload',credentials:'omit'}))
 await self.skipWaiting()
})()))
self.addEventListener('activate',e=>e.waitUntil((async()=>{await caches.delete('jarvis-field-1');await self.clients.claim()})()))
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url)
 if(e.request.mode!=='navigate'||u.origin!==location.origin||u.pathname!==page||e.request.method!=='GET')return
 e.respondWith((async()=>{
  const cache=await caches.open(version)
  try{
   const res=await fetch(page,{credentials:'omit',cache:'no-cache'})
   if(res.ok&&!res.redirected&&res.headers.get('Content-Type')?.includes('text/html')){await cache.put(page,res.clone());return res}
  }catch{}
  return (await cache.match(page))||Response.error()
 })())
})
