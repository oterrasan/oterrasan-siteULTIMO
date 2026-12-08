const SOURCE = 'https://www.ovalorcapital.com.br/api/portal-posts?recentes=true&limit=300';
const categories = new Set(['economia','negocios','tecnologia','financas','industria']);
function normalize(data) {
  if (!Array.isArray(data.posts)) throw new Error('Invalid source');
  const counts=new Map();
  return data.posts.filter(p=>categories.has(p.categoria) && p.titulo && p.url && Number.isFinite(Date.parse(p.data))).sort((a,b)=>Date.parse(b.data)-Date.parse(a.data)).map(p=>{
    let url;try{url = new URL(p.url,'https://www.ovalorcapital.com.br');}catch{return null;}
    if(url.hostname!=='www.ovalorcapital.com.br' && url.hostname!=='ovalorcapital.com.br') return null;
    if(url.protocol!=='https:')return null;
    let image='';try{const u=new URL(p.imagem);if(u.protocol==='https:')image=u.href;}catch{}
    return {title:String(p.titulo).slice(0,300),url:url.href,image,category:p.categoria,date:p.data};
  }).filter(Boolean).filter(p=>{const count=counts.get(p.category)||0;if(count>=12)return false;counts.set(p.category,count+1);return true;});
}
async function handler(req,res) {
  if(req.method!=='GET'){res.statusCode=405;res.setHeader('Allow','GET');return res.end();}
  res.setHeader('Content-Type','application/json; charset=utf-8');
  try {
    const response=await fetch(SOURCE,{signal:AbortSignal.timeout(10000)});
    if(!response.ok)throw new Error('Source unavailable');
    const posts=normalize(await response.json());
    if(!posts.length)throw new Error('Empty source');
    res.setHeader('Cache-Control','public, s-maxage=300, stale-while-revalidate=600');
    res.end(JSON.stringify({posts,updatedAt:new Date().toISOString(),source:'O Valor Capital'}));
  }catch{res.statusCode=503;res.setHeader('Cache-Control','no-store');res.end(JSON.stringify({error:'Notícias temporariamente indisponíveis'}));}
}
module.exports=handler;
module.exports.normalize=normalize;
