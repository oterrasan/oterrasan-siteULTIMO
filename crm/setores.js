export function workStatus(rows,today){
 const total=rows.reduce((s,x)=>s+x.weight,0)
 return {total,percent:total?rows.reduce((s,x)=>s+x.weight*x.done,0)/total:0,late:rows.filter(x=>x.end&&x.end<today&&x.done<100)}
}
export function extendForm({host,category,old,E,today}){
 const sections=[]
 const box=document.createElement('div')
 box.className='js-sector'
 host.querySelector('#details').closest('label').after(box)
 const num=(id,label,max=1e12)=>[id,label,'number',max]
 function table(key,title,fields,help){
  const panel=document.createElement('section')
  panel.innerHTML='<h3>'+title+'</h3><p>'+help+'</p><div class="js-lines"></div><button type="button" data-add="'+key+'">+ Adicionar</button><output aria-live="polite"></output>'
  box.append(panel)
  const lines=panel.querySelector('.js-lines'),out=panel.querySelector('output')
  function add(obj={}){
   if(lines.children.length>=60){out.textContent='Limite de 60 linhas por seção.';return}
   const row=document.createElement('div')
   row.className='js-part'
   row.innerHTML=fields.map(([k,l,t='text',max])=>'<label>'+l+'<input data-key="'+k+'" type="'+t+'" maxlength="160" '+(max?'min="0" max="'+max+'" step="0.01"':'')+' value="'+E(obj[k]??'')+'"></label>').join('')+'<button type="button" aria-label="Remover linha">Remover</button>'
   row.querySelector('button').onclick=()=>{if([...row.querySelectorAll('input')].some(el=>el.value)&&!confirm('Remover esta linha ao salvar?'))return;row.remove();preview()}
   lines.append(row);preview()
  }
  function read(){
   const rows=[]
   for(const row of lines.children){
    const inputs=[...row.querySelectorAll('input')]
    if(inputs.some(el=>!el.validity.valid))throw Error(title+' · confira os valores.')
    if(!inputs.some(el=>el.value.trim()))continue
    if(inputs.some(el=>!el.value.trim()))throw Error(title+' · complete ou remova a linha incompleta.')
    const d=Object.fromEntries(inputs.map(el=>[el.dataset.key,el.type==='number'?el.valueAsNumber:el.value.trim()]))
    if(d.start&&d.start>d.end)throw Error('A etapa deve terminar após o início.')
    rows.push(d)
   }
   if(key==='beneficiaries'&&rows.length&&Math.abs(rows.reduce((s,x)=>s+x.share,0)-100)>.001)throw Error('A distribuição entre os beneficiários deve somar 100%.')
   return rows
  }
  function preview(){
   try{
    const rows=read()
    if(key==='phases'&&rows.length){
     const v=workStatus(rows,today)
     out.textContent='Avanço físico ponderado · '+v.percent.toFixed(1).replace('.',',')+'% · '+v.late.length+' em atraso'+(v.late.length?' · '+v.late.map(x=>x.name).join(', '):'')
    }else if(key==='payments')out.textContent='Recebido · '+rows.reduce((s,x)=>s+x.amount,0).toLocaleString('pt-BR',{style:'currency',currency:'BRL'})
    else out.textContent=rows.length?rows.length+' registro(s)':''
   }catch(e){out.textContent=e.message}
  }
  lines.oninput=preview
  panel.querySelector('[data-add]').onclick=()=>add()
  for(const r of old[key]||[])add(r)
  sections.push(()=>{const rows=read();if(key==='phases'&&rows.some(r=>r.weight<=0))throw Error('Use peso maior que zero em cada etapa.');return {[key]:rows}})
 }
 if(category==='obra')table('phases','Cronograma físico',[['name','Etapa'],['start','Início','date'],['end','Fim previsto','date'],num('weight','Peso relativo'),num('done','Concluído (%)',100)],'Use o mesmo peso para etapas de igual importância. As datas vencidas ficam em destaque no resumo.')
 if(category==='policy'){
  table('coverage','Coberturas',[['name','Cobertura'],num('limit','Limite (R$)'),num('deductible','Franquia (R$)')],'Informe zero para uma cobertura sem franquia.')
  table('beneficiaries','Beneficiários',[['name','Nome ou referência'],num('share','Participação (%)',100)],'Quando aplicável, distribua 100%. Evite dados de identificação desnecessários.')
 }
 if(category==='contract')table('adjustments','Reajustes',[['name','Referência do índice'],['date','Vigência','date'],num('rate','Aumento (%)',1000)],'Os percentuais informados são aplicados em sequência sobre o valor base. O valor original é preservado.')
 if(category!=='visit')table('payments','Recebimentos de comissão',[['date','Recebido em','date'],num('amount','Valor (R$)')],'Registre os pagamentos já recebidos. Estes valores não alteram o faturamento.')
 const total=document.createElement('output');box.append(total)
 function readAll(){
  const v=Object.assign({},...sections.map(s=>s()))
  const base=Number(host.querySelector('#value').value)
  const current=(v.adjustments||[]).filter(a=>a.date<=today).reduce((s,a)=>s*(1+a.rate/100),base)
  if(current>1e12)throw Error('Confira os reajustes do contrato.')
  const paid=(v.payments||[]).reduce((s,p)=>s+p.amount,0),expected=current*Number(host.querySelector('#pct').value)/100
  const br=x=>x.toLocaleString('pt-BR',{style:'currency',currency:'BRL'})
  total.textContent=category==='visit'?'':(category==='contract'?'Valor vigente '+br(current)+' · ':'')+'Comissão '+br(expected)+' · Saldo '+br(expected-paid)
  return v
 }
 function refresh(){try{readAll()}catch(e){total.textContent=e.message}}
 box.oninput=refresh;box.onclick=refresh
 for(const id of ['value','pct'])host.querySelector('#'+id).addEventListener('input',refresh)
 refresh()
 return readAll
}
