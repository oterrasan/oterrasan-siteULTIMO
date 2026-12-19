const feeds=['www.ovalorcapital.com.br'];
async function json(url){
 const r=await fetch(url,{signal:AbortSignal.timeout(5500),redirect:'error'});
 if(!r.ok)throw Error('source');
 return r.json()
}
async function read(host){
 const origin='https://'+host;
 const {posts}=await json(origin+'/api/portal-posts?recentes=true');
 return posts.flatMap(p=>{
  try{
   if(!p.url||!p.titulo)return [];
   const url=new URL(p.url,origin),date=String(p.published_at||p.data||'');
   if(url.origin!==origin||url.username||url.password||!Number.isFinite(Date.parse(date)))return [];
   return [{source:'O Valor Capital',url:url.href,title:String(p.titulo).slice(0,240),summary:String(p.resumo||p.comentario_fixado||'').slice(0,620),category:String(p.categoria||'Geral').slice(0,50),date:/T.*(Z|[+-]\d\d:\d\d)$/.test(date)?date:date+'Z',image:/^https:\/\/yntwvfcxjardzafdqanj\.supabase\.co\/storage\/v1\/object\/public\/post-images\//.test(p.imagem)?p.imagem:''}]
  }catch{return []}
 })
}
async function series(id,label){
 const [v]=await json('https://api.bcb.gov.br/dados/serie/bcdata.sgs.'+id+'/dados/ultimos/1?formato=json');
 return {label,value:Number(v.valor),source:'BCB SGS '+id+' · '+v.data}
}
async function gold(){
 const r=await fetch('https://query1.finance.yahoo.com/v8/finance/chart/GC%3DF?range=5d&interval=1d',{headers:{'User-Agent':'Mozilla/5.0'},signal:AbortSignal.timeout(4500)})
 const meta=(await r.json()).chart.result[0].meta
 if(!Number.isFinite(meta.regularMarketPrice)||meta.currency!=='USD')throw Error('gold')
 return {label:'Ouro',value:meta.regularMarketPrice,source:'Yahoo Finance · GC=F · USD/onça troy',timestamp:new Date(meta.regularMarketTime*1000).toISOString()}
}
async function btc(){
 const data=await json('https://api.coinbase.com/v2/prices/BTC-BRL/spot');
 return {label:'Bitcoin',value:Number(data.data.amount),source:'Coinbase · BRL'}
}
module.exports=async(req,res)=>{
 if(req.method!=='GET')return res.status(405).end();
 const extras=req.query?.indicators==='1';
 const jobs=extras?[series(192,'INCC'),series(189,'IGP-M'),btc(),gold()]:feeds.map(read);
 const result=await Promise.allSettled(jobs);
 const items=result.flatMap(x=>x.status==='fulfilled'?x.value:[]);
 res.setHeader('Cache-Control',items.length?'public, max-age=60, s-maxage=300, stale-while-revalidate=300':'no-store');
 res.status(items.length?200:503).json({items,updated:new Date().toISOString(),missing:result.flatMap((x,i)=>x.status==='rejected'||x.value?.length===0?[extras?['INCC','IGP-M','Bitcoin','Ouro'][i]:feeds[i]]:[])})
}
