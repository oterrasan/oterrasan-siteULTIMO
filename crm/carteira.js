const profiles=[
 ['Construtora','Obra e contratação','Início da obra','Valor do contrato','Custo estimado',[
 ['Escopo','Confirmar projeto, medidas e responsável técnico',30],
 ['Orçamento','Validar custos, prazo e itens fora do escopo',21],
 ['Contratação','Alinhar a minuta e o cronograma com o cliente',14],
 ['Mobilização','Conferir equipe e acesso ao canteiro',3]]],
 ['Incorporadora','Empreendimento','Lançamento','Vendas previstas','Custo estimado',[
 ['Terreno','Conferir documentação e condições da área',120],
 ['Viabilidade','Revisar custos, demanda e preço por unidade',90],
 ['Preparação','Confirmar aprovações e materiais de venda',45],
 ['Lançamento','Reunir parceiros e revisar a tabela de unidades',7]]],
 ['Imobiliária','Imóvel e cliente','Visita ou assinatura','Valor do imóvel','Comissão (%)',[
 ['Perfil','Confirmar localização, orçamento e forma de pagamento',7],
 ['Visita','Confirmar horário e acesso ao imóvel',1],
 ['Proposta','Revisar valor, entrada e condições da oferta',3],
 ['Contrato','Conferir documentos e agendar assinatura',2]]],
 ['Fornecedor','Obra, produto ou serviço','Entrega na obra','Valor da venda','Custo com frete',[
 ['Mapeamento','Identificar fase da obra e responsável pelas compras',45],
 ['Especificação','Confirmar medidas, quantidade e requisitos técnicos',30],
 ['Cotação','Verificar validade do preço, frete e prazo de entrega',15],
 ['Pedido','Obter número do pedido e confirmar a descarga',5]]],
 ['Seguros','Cliente e ramo do seguro','Vencimento da apólice','Prêmio comissionável','Comissão (%)',[
 ['Renovação','Confirmar alterações no risco e nas coberturas',45],
 ['Cotação','Solicitar cotações com coberturas equivalentes',30],
 ['Comparação','Apresentar franquias, limites e condições ao cliente',15],
 ['Emissão','Confirmar aceite e acompanhar a emissão da apólice',5]]],
 ['Outros setores','Nome do negócio','Decisão prevista','Valor da venda','Custo estimado',[
 ['Diagnóstico','Entender a necessidade e quem decide',21],
 ['Proposta','Enviar escopo, condições e prazo',14],
 ['Negociação','Resolver dúvidas e combinar o próximo contato',7],
 ['Decisão','Confirmar aceite e início do atendimento',1]]]
]
export function beforeDate(date,days){
 if(!date)return ''
 const t=new Date(date+'T12:00:00Z')
 t.setUTCDate(t.getUTCDate()-days)
 return t.toISOString().slice(0,10)
}
export function estimate(price,cost,commission){
 if(!price.trim()||!cost.trim())return null
 const parse=v=>/^([0-9]+|[0-9]{1,3}(\.\d{3})+)(,\d{1,2})?$/.test(v)?Number(v.replaceAll('.','').replace(',','.')):NaN
 const a=parse(price),b=parse(cost)
 if(!(a>0&&a<=1e12&&b>=0&&b<=(commission?100:1e12)))throw Error('Confira os valores. Use vírgula nos centavos e comissão entre 0 e 100%.')
 return commission?a*b/100:a-b
}
export function portfolio({$,val,E,api,btn,field,area,bind,access,money,day,localDay,persist,read,mount,open,say,alive},extra={}){
 const cards=profiles.map(([label,desc,,,cost,steps],i)=>`<button type="button" data-sector="${i}"><span>0${i+1}</span><strong>${label}</strong><small>${steps[0][0]} → ${steps.at(-1)[0]}</small></button>`).join('')
 const title='<div class="jp-head"><div><small>COMERCIAL</small><h2>Carteira de negócios</h2></div>'
 const shell=html=>{$('#body').innerHTML='<div class="jp">'+html+'</div>';say('')}
 const choices=()=>{$('.jp').querySelectorAll('[data-sector]').forEach(b=>b.onclick=()=>edit(+b.dataset.sector))}
 async function board(){
  shell(title+btn('newPlan','Novo negócio',true)+'</div><div id="plans">Carregando negócios…</div><section id="choices" hidden><h3>Escolha o roteiro para começar</h3><div class="jp-cards">'+cards+'</div></section>')
  choices()
  bind('newPlan',()=>{$('#choices').hidden=false;$('#choices').scrollIntoView({block:'nearest'})})
  const root=$('#plans'),data=await api('desk')
  if(!alive()||root!==$('#plans'))return
  const all=data.items.filter(r=>r.status==='active'&&r.data.source==='portfolio-v1')
  if(!all.length)$('#choices').hidden=false
  const priorities=[['Atrasados',r=>r.data.due&&r.data.due<localDay()],['Hoje',r=>r.data.due===localDay()],['Próximos',r=>r.data.due>localDay()]]
  root.innerHTML=(all.length?'<div class="jp-priorities">'+priorities.map(([name,test],i)=>'<button data-priority="'+i+'"><strong>'+all.filter(test).length+'</strong> '+name+'</button>').join('')+'</div>':'')+'<p>Organize prazos e simule resultados sem alterar propostas ou faturamento.'+(data.more?' Exibindo os 500 itens mais recentes da biblioteca.':'')+'</p>'+(all.length?'<div class="jd-bar">'+field('filter','Buscar negócio ou empresa')+'<label>Exibir<select id="mode"><option>Em andamento</option><option>Até hoje ('+all.filter(r=>r.data.due&&r.data.due<=localDay()).length+')</option><option>Encerrados</option><option>Todos</option><option>Atrasados</option><option>Hoje</option><option>Próximos</option></select></label></div><div id="pipeline"></div>':'')
  if(!all.length)return
  function draw(){
   const mode=$('#mode').selectedIndex
   const list=all.filter(({data:d})=>[!!d.due,d.due&&d.due<=localDay(),!d.due,true,...priorities.map(([,test])=>test({data:d}))][mode]&&d.title.toLowerCase().includes(val('filter').toLowerCase())).sort((a,b)=>(a.data.due||'z').localeCompare(b.data.due||'z'))
   $('#pipeline').innerHTML=list.map(({data:d},i)=>`<button class="jp-row" data-row="${i}"><b>${E(d.title)}</b><span class="${d.due&&d.due<localDay()?'jp-late':''}">${d.due?(d.due<localDay()?'Atrasado · ':d.due===localDay()?'Hoje · ':'')+day(d.due):'Encerrado'} →</span></button>`).join('')||'<p>Nenhum negócio neste filtro.</p>'
   $('#pipeline').querySelectorAll('button').forEach(b=>b.onclick=async()=>{try{const r=await read(list[b.dataset.row].id);if(alive()&&root===$('#plans'))edit(r.data.sector,r)}catch(e){if(alive())say(e.message)}})
  }
  root.querySelectorAll('[data-priority]').forEach(b=>b.onclick=()=>{$('#mode').selectedIndex=4+Number(b.dataset.priority);draw()})
  $('#filter').oninput=$('#mode').onchange=draw;draw()
 }
 function edit(i,item){
  const [label,desc,target,price,cost,steps]=profiles[i],old=item?.data||{},commission=cost.includes('%')
  let client=old.client||extra.client,seq=0
  shell(title+btn('back','Voltar à carteira')+'</div><div class="jp-grid"><section><h3>'+label+'</h3>'+field('deal',desc,old.deal)+'<div class="jd-bar">'+field('lookup','Empresa vinculada (opcional)',client?.name)+btn('lookupBtn','Buscar')+'</div><div id="matches"></div><div id="linked"></div><label>Etapa<select id="stage">'+steps.map(([t])=>'<option>'+t+'</option>').join('')+'<option>Ganho</option><option>Perdido</option></select></label><div class="jd-bar">'+field('target',target,old.target,'date')+field('due','Próximo contato',old.due,'date')+'</div><p id="hint"></p>'+field('action','Próxima ação',old.action)+area('notes','Observações',old.notes,3)+'</section><aside><h3>Simulação</h3>'+field('amount',price+' (R$)',old.amount)+field('cost',cost+(commission?'':' (R$)'),old.cost)+'<output id="result" aria-live="polite"></output><h3>Mensagem sugerida</h3>'+area('msgDraft','Edite antes de copiar',old.message,5)+btn('suggest','Sugerir texto')+btn('copy','Copiar')+'</aside></div><div class="jp-foot">'+btn('savePlan','Salvar negócio',true)+'<span role="status" id="saved"></span></div>')
  const root=$('#deal'),live=()=>alive()&&root===$('#deal')
  let dirty=false
  const mark=()=>{dirty=true;$('#saved').textContent='Alterações pendentes'}
  $('.jp-grid').addEventListener('input',mark)
  const leave=()=>!dirty||confirm('Sair sem salvar as alterações?')
  const stage=$('#stage');stage.selectedIndex=old.stage??0
  const linked=()=>{$('#linked').innerHTML=client?btn('profile','Abrir ficha · '+client.name)+btn('unlink','Desvincular'):'Sem vínculo'
   bind('profile',()=>leave()&&open(client.base,'companies',client.id))
   bind('unlink',()=>{mark();client=null;$('#lookup').value='';linked()})}
  linked()
  $('#lookup').oninput=()=>{seq++;$('#matches').innerHTML='';client=null;linked()}
  bind('lookupBtn',async()=>{
   const q=val('lookup'),id=++seq;if(q.length<2)throw Error('Informe ao menos duas letras.')
   const d=await api('consolidated',{list:'companies',q,package:access().scope})
   if(!live()||id!==seq)return
   $('#matches').innerHTML=d.items.slice(0,6).map((r,k)=>btn('pick'+k,[r.name||r.legal_name,r.city,r.uf].filter(Boolean).join(' · '))).join('')||'Nenhuma empresa encontrada.'
   d.items.slice(0,6).forEach((r,k)=>bind('pick'+k,()=>{mark();client={id:r.id,base:r.origin_area,name:r.name||r.legal_name||r.id};$('#lookup').value=client.name;$('#matches').innerHTML='';linked()}))
  })
  function update(reset){
   const step=steps[stage.selectedIndex]
   $('#due').disabled=$('#action').disabled=!step
   $('#hint').textContent=step?'Sugestão de contato com '+step[2]+' dias de antecedência. Ajuste a data se precisar.':'Negócio encerrado. Sem lembrete pendente.'
   if(!step){$('#due').value=$('#action').value='';return}
   if(reset){$('#action').value=step[1];$('#due').value=beforeDate(val('target'),step[2])||localDay()}
   if(val('due')&&val('due')<localDay())$('#hint').textContent='O prazo já passou. Confirme quando retomar o contato.'
  }
  stage.onchange=()=>update(true)
  $('#target').onchange=()=>{const action=val('action');update(true);if(action&&!$('#action').disabled)$('#action').value=action}
  $('#due').onchange=()=>update(false);update(!item)
  function calc(){
   const value=estimate(val('amount'),val('cost'),commission)
   $('#result').textContent=value===null?'Preencha os dois valores para simular.':(commission?'Comissão estimada':'Saldo após o custo informado')+' · '+money(value)
  }
  $('#amount').oninput=$('#cost').oninput=()=>{try{calc()}catch(e){$('#result').textContent=e.message}};calc()
  bind('suggest',()=>{
   if(!val('deal')||!val('action'))throw Error('Preencha o negócio e a próxima ação.')
   if(val('msgDraft')&&!confirm('Substituir o texto atual?'))return
   mark();$('#msgDraft').value='Olá! Podemos conversar sobre '+val('deal')+'? Gostaria de '+val('action').replace(/^./,c=>c.toLowerCase())+'. Qual horário funciona para você?'
  })
  bind('copy',async()=>{if(!val('msgDraft'))throw Error('Crie a mensagem antes de copiar.');await navigator.clipboard.writeText(val('msgDraft'));if(live())say('Mensagem copiada.')})
  bind('back',()=>leave()&&mount('portfolio'))
  bind('savePlan',async()=>{
   const deal=val('deal'),due=val('due'),action=val('action')
   if(!deal||(!$('#due').disabled&&(!due||!action)))throw Error('Informe o negócio, a próxima ação e o prazo.')
   if(val('lookup')&&!client)throw Error('Selecione uma empresa na busca ou limpe o campo.')
   if(!!val('amount')!==!!val('cost'))throw Error('Complete a simulação ou deixe os dois valores vazios.')
   if((due&&(due<'2000-01-01'||due>'9999-12-31'))||val('target').length>10)throw Error('Confira as datas.')
   calc()
   const title=[deal,client?.name,label,stage.value].filter(Boolean).join(' · ')
   const data={type:'plan',source:'portfolio-v1',title,sector:i,stage:stage.selectedIndex,deal,due,action,client,company:client?.id,target:val('target'),notes:val('notes'),amount:val('amount'),cost:val('cost'),message:val('msgDraft'),text:[action,val('notes')].filter(Boolean).join('\n')}
   dirty=false;item=await persist(data,item).catch(e=>{dirty=true;throw e})
   if(live()&&!dirty){$('#saved').textContent=due?'Salvo · próximo contato em '+day(due):'Negócio encerrado';say('Negócio salvo na carteira.')}
  })
 }
 if(extra.item)edit(extra.item.data.sector,extra.item)
 else if(extra.client){shell(title+btn('back','Ver carteira')+'</div><h3>'+E(extra.client.name)+'</h3><div class="jp-cards">'+cards+'</div>');choices();bind('back',()=>mount('portfolio'))}
 else return board()
}
