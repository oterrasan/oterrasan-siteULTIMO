// Treina somente sobre atributos registrados antes do encerramento.
export function signals(d){
 return [Math.log1p(d.value),Number(!!d.contact),Number(!!d.client),Number(!!d.topic),d.pct/100]
}
function fit(rows){
 const xs=rows.map(d=>d.initialSignals)
 const mean=xs[0].map((_,i)=>xs.reduce((s,v)=>s+v[i],0)/xs.length)
 const sd=mean.map((m,i)=>Math.sqrt(xs.reduce((s,v)=>s+(v[i]-m)**2,0)/xs.length)||1)
 const scale=x=>[1,...x.map((v,i)=>Math.max(-4,Math.min(4,(v-mean[i])/sd[i])))]
 const matrix=xs.map(scale),w=matrix[0].map(()=>0)
 const predict=x=>1/(1+Math.exp(-x.reduce((s,v,i)=>s+v*w[i],0)))
 for(let epoch=0;epoch<150;epoch++){
  const grad=w.map(()=>0)
  matrix.forEach((x,i)=>{
   const e=predict(x)-Number(rows[i].stage==='Ganho')
   for(let j=0;j<w.length;j++)grad[j]+=e*x[j]
  })
  for(let j=0;j<w.length;j++)w[j]-=.25*(grad[j]/rows.length+(j ? .08*w[j] : 0))
 }
 return d=>predict(scale(d.initialSignals))
}
export function learn(deals){
 const valid=d=>Array.isArray(d.initialSignals)&&d.initialSignals.length===5&&d.initialSignals.every(Number.isFinite)
 const hist=deals.filter(d=>d.closed&&d.closedOn&&valid(d)).sort((a,b)=>a.closedOn.localeCompare(b.closedOn))
 const result={count:hist.length}
 if(hist.length<40)return result
 const boundary=hist[Math.floor(hist.length*.75)].closedOn
 const past=hist.filter(d=>d.closedOn<boundary),later=hist.slice(past.length)
 const wins=past.filter(d=>d.stage==='Ganho').length
 if(past.length<25||later.length<10||wins<5||past.length-wins<5)return result
 const model=fit(past)
 const loss=fn=>later.reduce((s,d)=>s+(fn(d)-Number(d.stage==='Ganho'))**2,0)/later.length
 result.tested=later.length
 if(loss(model)>=loss(()=>wins/past.length))return result
 const predict=fit(hist)
 return {...result,predict:d=>valid(d)?predict(d):null}
}
