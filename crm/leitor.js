// Fetch only pinned runtime assets. File contents stay in this browser.
const paths={"pdf":"pdfjs-dist@5.6.205/build/pdf.min.mjs","pdfworker":"pdfjs-dist@5.6.205/build/pdf.worker.min.mjs","ocr":"tesseract.js@7.0.0/dist/tesseract.min.js","worker":"tesseract.js@7.0.0/dist/worker.min.js","core":"tesseract.js-core@7.0.0/tesseract-core-lstm.wasm.js","por":"@tesseract.js-data/por@1.0.0/4.0.0_best_int/por.traineddata.gz"},hash={"core":"7vX4svjiDhUGgLIK2uxKYLq6/uOtvoqUWDyB/uRuhoA=","ocr":"AAwn2c0N72Vfd7NscqOJwKsTeTqjHLTXqrVtCcCvvH4=","pdf":"IiECDqUIR53MEiHzbycxZWM5IwCXxpuh94gCgywK1oU=","pdfworker":"UaL9HqR/GpsIFOZeDDNsc5xUlXeV7ndOj5PLgegCjdE=","por":"2s68E4bdqvg4n4EJQjbMoNaQiXzeaT1Iy9qogchuK0w=","worker":"V2t99+M5PhN+UYSTV8mttT/nrBu2m/oGzz1hUg8YLG0="}
const cache=new Map()
async function asset(k){
 if(cache.has(k))return cache.get(k)
 let error
 for(let i=0;i<3;i++){
  try{
   const r=await fetch('https://cdn.jsdelivr.net/npm/'+paths[k],{credentials:'omit',referrerPolicy:'no-referrer',integrity:'sha256-'+hash[k],signal:AbortSignal.timeout(30000)})
   if(!r.ok)throw Error('Componente de leitura indisponível.')
   const data=await r.arrayBuffer()
   const value=k==='por'?new Uint8Array(data):URL.createObjectURL(new Blob([data],{type:'text/javascript'}))+'#module.js'
   cache.set(k,value);return value
  }catch(e){error=e;await new Promise(r=>setTimeout(r,500*(i+1)))}
 }
 throw error
}
async function ocr(){
 const [lib,workerPath,corePath,data]=await Promise.all(['ocr','worker','core','por'].map(asset))
 if(!window.Tesseract)await import(lib)
 const lang=URL.createObjectURL(new Blob([data]))
 const bootstrap=URL.createObjectURL(new Blob(['const nativeFetch=self.fetch.bind(self);self.fetch=(url,...args)=>nativeFetch(String(url).endsWith("/por.traineddata.gz")?'+JSON.stringify(lang)+':url,...args);importScripts('+JSON.stringify(workerPath)+');'],{type:'text/javascript'}))
 try{return await window.Tesseract.createWorker('por',1,{workerPath:bootstrap,corePath,workerBlobURL:false,cacheMethod:'none',langPath:location.origin+'/crm/dicionario',errorHandler:()=>{}})}
 finally{URL.revokeObjectURL(lang);URL.revokeObjectURL(bootstrap)}
}
export async function scan(file,report){
 let worker,loading
 const recognize=async image=>{
  worker??=await ocr()
  return (await worker.recognize(image)).data.text
 }
 try{
  if(file.type.startsWith('image/')){
   report('Lendo imagem em português…')
   const bitmap=await createImageBitmap(file)
   try{
    const canvas=document.createElement('canvas'),ratio=Math.min(1,2600/Math.max(bitmap.width,bitmap.height))
    canvas.width=bitmap.width*ratio;canvas.height=bitmap.height*ratio
    canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height)
    return await recognize(canvas)
   }finally{bitmap.close()}
  }
  if(!/\.pdf$/i.test(file.name)&&file.type!=='application/pdf')return file.text()
  const [lib,url]=await Promise.all(['pdf','pdfworker'].map(asset))
  const pdf=await import(lib);pdf.GlobalWorkerOptions.workerSrc=url
  loading=pdf.getDocument({data:await file.arrayBuffer(),isEvalSupported:false,useSystemFonts:true,enableXfa:false,maxImageSize:12000000})
  const doc=await loading.promise
  if(doc.numPages>30)throw Error('Separe o PDF em grupos de até 30 páginas.')
  let out=''
  for(let i=1;i<=doc.numPages;i++){
   report('Lendo página '+i+' de '+doc.numPages+'…')
   const page=await doc.getPage(i),content=await page.getTextContent()
   let text=content.items.map(x=>(x.str||'')+(x.hasEOL?'\n':' ')).join('')
   if(!text.trim()){
    const dims=page.getViewport({scale:1}),canvas=document.createElement('canvas')
    const viewport=page.getViewport({scale:Math.min(2.25,2400/Math.max(dims.width,dims.height))})
    canvas.width=viewport.width;canvas.height=viewport.height
    await page.render({canvasContext:canvas.getContext('2d'),viewport}).promise
    text=await recognize(canvas)
   }
   out+=text+'\n';page.cleanup()
  }
  return out
 }finally{if(worker)await worker.terminate();if(loading)await loading.destroy()}
}
