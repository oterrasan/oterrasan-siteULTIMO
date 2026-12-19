import {mapRoute} from './rota.js?v=1812-11'
import {agenda,calendar} from './agenda-ops.js?v=1812-10'
import {learn,signals} from './projecao.js?v=1812-5'
import {extendForm,workStatus} from './setores.js?v=1812-4'
const kinds={
 obra:['Obras','Fase atual','Local da obra','Comprador responsável','Orçamento','Início previsto','Fundação|Estrutura|Instalações|Acabamento|Entrega'],
 policy:['Apólices','Ramo','Seguradora','Número da apólice','Prêmio comissionável','Vencimento','Cotação|Vigente|Renovação|Encerrada'],
 contract:['Contratos','Objeto','Índice de reajuste','Número do contrato','Valor contratado','Reajuste ou vencimento','Em análise|Vigente|Renovação|Encerrado'],
 deal:['Negociações','Produto ou serviço','Local de entrega','Responsável pela decisão','Valor previsto','Decisão prevista','Prospecção|Diagnóstico|Proposta|Negociação|Ganho|Perdido'],
 visit:['Visitas','Assunto','Endereço','Contato no local','Valor potencial','Visita prevista','Agendada|Realizada|Cancelada']
}
const iso=d=>d.toISOString().slice(0,10)
export function shift(date,n){return iso(new Date(Date.parse(date+'T12:00:00Z')+n*86400000))}
export function score(d,today){
 if(d.closed)return 0
 const days=(Date.parse(d.date)-Date.parse(today))/86400000
 return Math.min(100,(d.due<=today?40:0)+(days<=7?30:days<=30?15:0)+(d.contact?10:0)+(d.value>0?10:0)+(d.client?10:0))
}
export function route(points,start){
 let p=start,rest=[...points],out=[]
 const rad=Math.PI/180
 while(rest.length){
  const dist=x=>Math.sin((x.lat-p.lat)*rad/2)**2+Math.cos(x.lat*rad)*Math.cos(p.lat*rad)*Math.sin((x.lon-p.lon)*rad/2)**2
  rest.sort((a,b)=>dist(a)-dist(b));p=rest.shift();out.push(p)
 }
 return out
}
export function fields(text){
 return {email:text.match(/[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}/)?.[0],phone:text.match(/(?:\+55\s*)?\(?\d{2}\)?[ -]?9?\d{4}[- ]?\d{4}\b/)?.[0],doc:text.match(/\b\d{2}\.?\d{3}\.?\d{3}\/?\d{4}-?\d{2}\b/)?.[0],date:text.match(/\b\d{2}\/\d{2}\/\d{4}\b/)?.[0]}
}
export async function operations(ctx,extra={}){
 const {$,val,E,api,btn,field,area,select,bind,access,money,day,localDay,persist,read,mount,open,say,alive,saveFile}=ctx
 const today=localDay(),go=(page,more)=>mount('operations',{page,client:extra.client,...more})
 const data={items:[]}
 let after=''
 do{
  const batch=await api('desk',{ops:2,after})
  if(!alive())return
  data.items.push(...batch.items)
  if(batch.next&&batch.next===after)throw Error('A leitura não avançou. Atualize a tela.')
  after=batch.next
 }while(after)
 data.items.sort((a,b)=>String(b.updated_at||'').localeCompare(String(a.updated_at||'')))
 if(!alive())return
 const items=data.items.filter(r=>r.status==='active'&&r.data.source==='ops-v1')
 const plans=items.filter(r=>Object.hasOwn(kinds,r.data.category))
 const ongoing=plans.filter(r=>!r.data.closed)
 const prefs=items.find(r=>r.data.category==='prefs'),settings=prefs?.data||{}
 const date=v=>new Date(v*1000).toLocaleString('pt-BR')
 const tabs={home:'Prioridades',...Object.fromEntries(Object.entries(kinds).map(([id,k])=>[id,k[0]])),money:'Metas e comissões',agenda:'Calendário',pages:'Portal do cliente',field:'Em campo',docs:'Leitura',art:'Artes',approval:'Aprovações',connect:'Integrações',config:'Regras e marca'}
 const page=extra.page||extra.item?.data.category||'home'
 const buttons=(obj,attr)=>Object.entries(obj).map(([id,s])=>'<button '+attr+'="'+id+'" aria-pressed="'+(id===page)+'">'+E(s)+'</button>').join('')
 $('#body').innerHTML='<div id="jo"><section><div><small></small><h2>'+E(tabs[page])+'</h2></div>'+btn('new','Novo negócio',true)+'</section><div class="jo-nav">'+buttons(tabs,'data-op')+'</div>'+(data.more?'<p>Recorte dos 500 itens mais recentes da Biblioteca. Os totais consideram somente esse recorte.</p>':'')+'<div id="opBody"></div><p id="opStatus" role="status"></p></div>'
 const host=$('#opBody'),view=h=>host.innerHTML=h,notice=m=>{$('#opStatus').textContent=m;say(m)}
 $('#jo small').textContent=settings.brand||'JARVIS  /  OPERAÇÕES'
 $('#jo').style.setProperty('--jo',['#126957','#2954a1','#77429c'].includes(settings.color)?settings.color:'#126957')
 $('#jo').querySelectorAll('[data-op]').forEach(b=>b.onclick=()=>go(b.dataset.op))
 bind('new',()=>edit('deal'))
 const metric=(name,value)=>'<div><small>'+E(name)+'</small><strong>'+E(value)+'</strong></div>'
 const grid=h=>'<div class="jo-grid">'+h+'</div>'
 const clean=s=>String(s).replace(/[\r\n]+/g,' ')
 const phase=d=>d.category==='obra'?['Verificar concreto, aço e fundações','Planejar formas e equipamentos','Confirmar materiais elétricos e hidráulicos','Revisar acabamentos e revestimentos','Conferir documentação e vistoria'][d.step]:d.category==='policy'?'Comparar coberturas, franquias e validade':d.category==='contract'?'Conferir cláusula de reajuste e renovação':d.category==='visit'?'Confirmar horário e local':'Combinar o próximo passo com o cliente'
 function showList(list){
  $('#opRows').innerHTML=list.map(({data:d},i)=>'<button class="jo-line" data-i="'+i+'"><span><b>'+E(d.title)+'</b><small>'+E([d.stage,d.owner,d.action,d.phases?.length?Math.round(workStatus(d.phases,today).percent)+'% executado · '+workStatus(d.phases,today).late.length+' em atraso':''].filter(Boolean).join(' · '))+'</small><span>'+E(money(d.value))+'</span><span class="'+(d.due&&d.due<=today?'jo-alert':'')+'">'+E(d.closed?'Encerrado':day(d.due))+'</span><b>'+score(d,today)+'/100</b></button>').join('')||'<p>Nenhum registro neste filtro. Crie um negócio ou escolha outra seção.</p>'
  $('#opRows').querySelectorAll('button').forEach(b=>b.onclick=()=>edit(list[b.dataset.i].data.category,list[b.dataset.i]))
 }
 function dashboard(){
  const home=page==='home',list=(home?ongoing:plans.filter(r=>r.data.category===page)).filter(r=>!extra.client||(r.data.client?.id===extra.client.id&&r.data.client?.base===extra.client.base))
  view((extra.client?'<p>Nova operação vinculada a <b>'+E(extra.client.name)+'</b>. Escolha uma categoria para cadastrar.</p>':'')+'<div class="jo-stats">'+metric('Em andamento',list.filter(r=>!r.data.closed).length)+metric('Contato até hoje',list.filter(r=>r.data.due&&r.data.due<=today).length)+metric('Próximos 7 dias',list.filter(r=>r.data.due>today&&r.data.due<=shift(today,7)).length)+'</div><div class="jd-bar">'+field('filter','Buscar na lista')+select('scope','Mostrar',['Todos','Até hoje','Próximos 7 dias','Encerrados'])+(home?'':btn('create','Adicionar · '+tabs[page],true))+btn('exportOps','Exportar CSV')+btn('excelOps','Baixar Excel')+btn('notify','Ativar alertas')+btn('jsonOps','Exportar JSON')+'</div><p>Prioridade de atendimento por prazo de contato (40), proximidade da data (30), decisor, valor e vínculo (10 cada). Não representa probabilidade de venda.</p><div id="opRows"></div>')
  let filtered=[]
  const draw=()=>{
   filtered=list.filter(({data:d})=>[true,d.due&&d.due<=today,d.due>today&&d.due<=shift(today,7),d.closed][$('#scope').selectedIndex]&&[d.title,d.ref,d.topic,d.owner,d.client?.name].join(' ').toLowerCase().includes(val('filter').toLowerCase())).sort((a,b)=>score(b.data,today)-score(a.data,today)||String(a.data.due).localeCompare(b.data.due))
   showList(filtered)
  }
  $('#scope').onchange=$('#filter').oninput=draw;draw();bind('create',()=>edit(page))
  bind('jsonOps',()=>saveFile('jarvis-operacoes.json',JSON.stringify({version:1,records:filtered.map(x=>x.data)},null,2),'application/json'))
  bind('notify',async()=>{
   if(!window.Notification||await Notification.requestPermission()!=='granted')throw Error('Notificações indisponíveis neste navegador.')
   localStorage.setItem('jarvis.alert.'+access().id,'on')
   if(alive())notice('Alertas ativados ao abrir a tela inicial. Para desativar, use as permissões do navegador.')
  })
  bind('excelOps',async()=>{const m=await import('./excel.js?v=1812-6');await m.exportBook('Operações',[['Registro','Etapa','Responsável','Valor','Próximo contato','Próxima ação'],...filtered.map(({data:d})=>[d.title,d.stage,d.owner,d.value,d.due,d.action])])})
  bind('exportOps',()=>saveFile('operacoes.csv','\ufeff'+[['Registro','Etapa','Responsável','Valor','Próximo contato','Próxima ação'],...filtered.map(({data:d})=>[d.title,d.stage,d.owner,d.value,d.due,d.action])].map(r=>r.map(x=>'"'+clean(x??'').replace(/^([\s]*[=@+\-])/,"'$1").replaceAll('"','""')+'"').join(';')).join('\r\n'),'text/csv'))
 }
 function edit(category,item){
  const k=kinds[category],old=item?.data||{},lead=old.lead??settings[category]??({policy:60,contract:30,obra:15,visit:1,deal:3}[category])
  let client=old.client||extra.client
  view('<h3>'+k[0]+'</h3>'+grid(field('label','Identificação',old.label||extra.name)+field('owner','Responsável',old.owner||access().name)+field('topic',k[1],old.topic)+select('step','Etapa',k[6].split('|'))+field('place',k[2],old.place)+field('ref',k[3],old.ref)+field('contact','Contato para decisão',old.contact||extra.contact)+field('value',k[4]+' (R$)',old.value,'number')+field('pct','Comissão (%)',old.pct??0,'number')+field('date',k[5],old.date,'date')+field('lead','Antecedência em dias',lead,'number')+field('due','Lembrete',old.due,'date'))+'<div class="jd-bar">'+field('client','Vincular empresa',client?.name)+btn('findClient','Buscar empresa')+btn('visitClient','Abrir ficha')+'</div><div id="options"></div>'+field('nextAction','Próxima ação',old.action)+area('details','Escopo, coberturas ou observações',old.text||extra.notes,4)+grid(field('lat','Latitude',old.lat??'','number')+field('lon','Longitude',old.lon??'','number'))+'<div class="jd-bar">'+btn('store','Salvar',true)+btn('backOps','Voltar')+btn('calendar','Calendário (.ics)')+btn('proposal','Preparar proposta')+btn('locate','Minha localização')+'</div><div id="opPreview"></div>')
  const root=$('#label'),live=()=>alive()&&root===$('#label')
  const extras=extendForm({host,category,old,E,today})
  $('#step').selectedIndex=old.step||0
  const closed=()=>['Ganho','Perdido','Encerrada','Encerrado','Realizada','Cancelada'].includes(val('step'))
  function suggest(){
   if(!val('date')||!Number.isInteger(+val('lead'))||+val('lead')<0||+val('lead')>3650)return
   $('#due').value=shift(val('date'),-Number(val('lead')))
  }
  $('#date').onchange=$('#lead').onchange=suggest
  const next=()=>{$('#due').disabled=closed();$('#nextAction').value=closed()?'':phase({category,step:$('#step').selectedIndex})}
  $('#step').onchange=next;if(!item)next();else $('#due').disabled=closed()
  $('#client').oninput=()=>{client=null;$('#options').innerHTML=''}
  bind('findClient',async()=>{
   const q=val('client');if(q.length<2)throw Error('Digite parte do nome da empresa.')
   const r=await api('consolidated',{list:'companies',q,package:access().scope})
   if(!live()||val('client')!==q)return
   $('#options').innerHTML=r.items.slice(0,8).map((v,i)=>btn('opPick'+i,[v.name||v.legal_name,v.city,v.uf].filter(Boolean).join(' · '))).join('')||'Nenhuma empresa encontrada.'
   r.items.slice(0,8).forEach((v,i)=>bind('opPick'+i,()=>{client={id:v.id,name:v.name||v.legal_name||v.id,base:v.origin_area};$('#client').value=client.name;$('#options').innerHTML=''}))
  })
  bind('visitClient',()=>{if(!client)throw Error('Vincule a empresa primeiro.');return open(client.base,'companies',client.id)})
  bind('locate',()=>navigator.geolocation.getCurrentPosition(p=>{if(live()){$('#lat').value=p.coords.latitude;$('#lon').value=p.coords.longitude}},()=>{if(live())notice('Localização indisponível. Informe as coordenadas manualmente.')}))
  const snapshot=()=>{
   const d={...extras(),category,type:'plan',source:'ops-v1',client,company:client?.id,step:$('#step').selectedIndex,stage:val('step'),closed:closed(),action:val('nextAction'),text:val('details')}
   for(const key of ['label','owner','topic','place','ref','contact','date','due'])d[key]=val(key)
   for(const key of ['lead','value','pct','lat','lon']){
    if($('#'+key).validity.badInput)throw Error('Confira os campos numéricos.')
    d[key]=val(key)===''&&['lat','lon'].includes(key)?null:Number(val(key))
   }
   if(!d.label||!d.date||!d.owner||(!d.closed&&!d.due)||val('client')&&!client)throw Error('Confira identificação, empresa, responsável e prazos.')
   if(d.date<'2000-01-01'||d.date>'9999-12-31'||!d.closed&&(d.due<'2000-01-01'||d.due>'9999-12-31')||d.value<0||d.value>1e12||d.pct<0||d.pct>100||!Number.isInteger(d.lead)||d.lead<0||d.lead>3650||Math.abs(d.lat)>90||Math.abs(d.lon)>180||(d.lat===null)!==(d.lon===null))throw Error('Confira valores, porcentagens, antecedência e coordenadas.')
   if(category==='deal'&&(old.initialSignals||!d.closed))d.initialSignals=old.initialSignals||signals(d)
   if(d.closed){d.due='';d.closedOn=old.closedOn||today}
   d.title=[d.label,client?.name,k[0]].filter(Boolean).join(' · ').slice(0,155)
   return d
  }
  bind('store',async()=>{const d=snapshot();item=await persist(d,item);if(live()){notice('Salvo na Biblioteca. '+(d.due?'Lembrete em '+day(d.due):'Sem lembrete pendente.'));$('#opPreview').textContent='Última gravação · '+new Date().toLocaleTimeString('pt-BR')}})
  bind('backOps',()=>go(category))
  bind('calendar',()=>{const d=snapshot();saveFile('jarvis.ics',calendar([{id:item?.id||crypto.randomUUID(),data:{...d,due:d.due||d.date}}]),'text/calendar')})
  bind('proposal',async()=>{const d=snapshot();item=await persist(d,item);if(live())go('pages',{title:'Proposta · '+d.label,message:['Proposta comercial',d.client?.name,d.topic,d.label,'Valor: '+money(d.value),k[5]+': '+day(d.date),'Condições de pagamento e validade a combinar.'].filter(Boolean).join('\n')})})
 }
 function moneyPanel(){
  const deals=plans.map(r=>r.data).filter(d=>d.category==='deal')
  view('<p>Somente negociações registradas em Operações. Previsão com base na taxa de fechamento histórica de cada responsável.</p>'+grid(field('month','Mês',today.slice(0,7),'month')+field('agent','Responsável (vazio para equipe)')+field('target','Meta em R$',0,'number'))+btn('saveGoal','Salvar meta')+'<div id="totals"></div>')
  const panel=document.createElement('div')
  host.append(panel)
  const goal=()=>items.find(r=>r.data.category==='goal'&&r.data.agent===val('agent')&&r.data.month===val('month'))
  function calc(){
   const arr=deals.filter(d=>!val('agent')||d.owner===val('agent')),closed=arr.filter(d=>d.closed&&d.closedOn<=today&&d.closedOn.slice(0,7)<=val('month')),wins=closed.filter(d=>d.stage==='Ganho'&&d.closedOn.startsWith(val('month')))
   const model=learn(closed)
   const sum=xs=>xs.reduce((a,d)=>a+d.value,0),total=sum(wins),fee=wins.reduce((a,d)=>a+d.value*d.pct/100,0)
   const pending=arr.filter(d=>!d.closed&&d.date.startsWith(val('month')))
   const forecast=pending.map(d=>{const history=closed.filter(v=>v.owner===d.owner);return history.length<5?null:d.value*history.filter(v=>v.stage==='Ganho').length/history.length})
   panel.innerHTML='<h3>Risco de perda de negociações</h3><p>'+model.count+' encerramentos com dados iniciais. '+(model.predict?'Modelo local comparado com a média em '+model.tested+' encerramentos posteriores. Estimativas experimentais.':model.tested?'A previsão não superou a média histórica. Estimativas individuais ocultas.':'Para testar o modelo são necessários pelo menos 40 encerramentos com datas distintas, ganhos e perdas. Sem estimativa individual por enquanto.')+'</p>'
   if(model.predict)panel.innerHTML+=pending.map(d=>({d,p:model.predict(d)})).filter(x=>x.p!==null).sort((a,b)=>a.p-b.p).map(({d,p})=>'<p>'+E(d.title)+' · risco estimado de perda '+Math.round((1-p)*100)+'%</p>').join('')
   $('#totals').innerHTML='<div class="jo-stats">'+metric('Negócios ganhos',money(total))+metric('Comissão prevista',money(fee))+metric('Recebido nas vendas ganhas',money(wins.reduce((a,d)=>a+(d.payments||[]).reduce((s,p)=>s+p.amount,0),0)))+metric('Falta para a meta',money(Math.max(0,+val('target')-total)))+metric('Em aberto',money(sum(pending)))+metric('Estimativa com ganhos',forecast.includes(null)?'Histórico insuficiente':money(total+forecast.reduce((a,b)=>a+b,0)))+'</div><p>A estimativa exige 5 encerramentos por responsável com negócios em aberto. A comissão usa a taxa de cada venda ganha.</p>'+wins.map(d=>'<p>'+E(d.title)+' · '+E(d.owner)+' · '+E(money(d.value*d.pct/100))+'</p>').join('')
  }
  $('#month').onchange=$('#agent').oninput=()=>{$('#target').value=goal()?.data.target||0;calc()}
  $('#target').oninput=calc;$('#month').onchange()
  bind('saveGoal',async()=>{if(!val('month')||!(+val('target')>0))throw Error('Informe mês e meta positiva.');await persist({type:'plan',source:'ops-v1',category:'goal',title:'Meta · '+val('month')+' · '+(val('agent')||'Equipe'),month:val('month'),agent:val('agent'),target:+val('target')},goal());if(alive())go('money')})
 }
 async function pages(){
  const r=await api('pages',{}, {op:'list'});if(!alive())return
  view('<p>Links válidos por 30 dias. Campanhas são abertas a quem tem o link. Propostas exigem também um código separado. Não inclua documentos pessoais ou informações sigilosas. O aceite registra uma declaração sem verificar identidade.</p>'+grid(select('mode','Finalidade',['Proposta com aceite simples','Página de campanha com formulário','Proposta com retorno de PDF assinado'])+field('ctaLabel','Botão da campanha','Solicitar contato')+field('headline','Título',extra.title))+area('message','Conteúdo que o visitante verá',extra.message,7)+btn('preview','Prévia')+btn('generate','Gerar link',true)+'<div id="previewOut"></div><div id="links"></div>')
  const list=()=>{$('#links').innerHTML='<h3>Links e respostas'+(r.more?' · 200 mais recentes':'')+'</h3>'+r.items.map((p,i)=>'<details><summary>'+E(p.title)+' · '+(p.revoked?'Revogado':p.expires*1000<Date.now()?'Expirado':p.views+' aberturas')+' · '+p.answers.length+' respostas</summary><p>Válido até '+date(p.expires)+(p.last?' · Última abertura '+date(p.last):'')+'</p><pre>'+E(p.message)+'</pre>'+p.answers.map((a,j)=>'<p>'+E(a.name)+' · '+E(a.email)+' · '+date(a.at)+' · '+E(a.note)+(a.accepted?' · Aceite registrado':'')+'</p>'+(a.file?btn('file'+i,'Baixar PDF recebido')+' <a href="https://validar.iti.gov.br/" target="_blank" rel="noopener noreferrer">Validar no ITI</a> '+(a.reviewed?'Conferido manualmente em '+date(a.reviewed):btn('checkDoc'+i,'Registrar conferência manual')):'')+btn('lead'+i+'x'+j,'Criar negociação')).join('')+(p.revoked?'':btn('off'+i,'Revogar link'))+'</details>').join('')
   r.items.forEach((p,i)=>{
    if(p.answers[0]?.file){
     bind('file'+i,async()=>{
      const result=await api('pages',{}, {op:'retrieve',id:p.id})
      const bytes=Uint8Array.from(atob(result.content),c=>c.charCodeAt(0))
      saveFile('recebido-'+p.id+'.pdf',bytes,'application/pdf')
     })
     bind('checkDoc'+i,async()=>{
      if(!confirm('Confirma que conferiu a validade da assinatura, a identidade do signatário e o conteúdo da proposta? A conferência é sua e ficará registrada.'))return
      await api('pages',{}, {op:'review',id:p.id,file:p.answers[0].file,confirmed:true})
      if(alive())go('pages')
     })
    }
    bind('off'+i,async()=>{if(!confirm('Desativar este link?'))return;await api('pages',{}, {op:'revoke',id:p.id});if(alive()){p.revoked=true;list()}})
    p.answers.forEach((a,j)=>bind('lead'+i+'x'+j,()=>go('deal',{create:true,name:p.title,contact:a.name+' · '+a.email,notes:a.note})))
   })}
  list()
  bind('preview',()=>{$('#previewOut').innerHTML='<h3>'+E(val('headline'))+'</h3><pre>'+E(val('message'))+'</pre>'})
  bind('generate',async()=>{
   const mode=['offer','form','signed'][$('#mode').selectedIndex],title=val('headline'),message=val('message')
   if(!title||!message)throw Error('Preencha título e conteúdo.')
   const p=await api('pages',{}, {op:'new',title,message,mode,theme:settings.color||'#126957',button:val('ctaLabel'),brand:settings.brand||''})
   if(!alive())return
   $('#previewOut').innerHTML=field('link','Copie agora. O link não será exibido novamente.',location.origin+'/crm/cliente.html#'+p.key)+btn('copyLink','Copiar link')+(p.code?field('pinOut','Código da proposta · envie separadamente',p.code):'')
   $('#link').readOnly=true;if(p.code)$('#pinOut').readOnly=true
   bind('copyLink',async()=>{await navigator.clipboard.writeText($('#link').value);notice('Link copiado.')})
   r.items.unshift({...p,title,message,mode,expires:Date.now()/1000+2592000,answers:[],views:0});list()
  })
 }
 function config(){
  view('<h3>Marca e lembretes automáticos</h3><p>A identidade vale para Operações, novas páginas e artes. Os prazos em dias valem para novos registros.</p>'+grid(field('brand','Nome da marca',settings.brand)+select('tone','Cor',['Esmeralda','Azul','Violeta'])+Object.entries(kinds).map(([id,k],i)=>field(id,k[0],settings[id]??[15,60,30,3,1][i],'number')).join(''))+btn('savePrefs','Salvar preferências',true))
  const colors=['#126957','#2954a1','#77429c'];$('#tone').selectedIndex=Math.max(0,colors.indexOf(settings.color))
  bind('savePrefs',async()=>{
   const d={type:'plan',title:'Configurações de Operações',category:'prefs',source:'ops-v1',brand:val('brand'),color:colors[$('#tone').selectedIndex]}
   if(d.brand.length>80)throw Error('Marca com até 80 caracteres.')
   for(const id in kinds){const n=+val(id);if(!Number.isInteger(n)||n<0||n>3650)throw Error('Use dias inteiros de 0 a 3650.');d[id]=n}
   await persist(d,prefs);if(alive())go('home')
  })
 }
 function visits(){
  const points=ongoing.map(r=>r.data).filter(d=>d.lat!=null&&d.lon!=null)
  view('<p>Escolha a origem. A sequência aproxima cada parada da anterior em linha reta. Abra o mapa para conferir o trajeto por ruas. Ao abrir, as coordenadas irão ao Google Maps.</p>'+select('origin','Saída',points.map(d=>d.title))+'<div id="plot"></div><div id="stops"></div><p>Cadastre coordenadas em Visitas, Obras ou Negociações.</p><a href="/crm/campo.html" target="_blank" rel="noopener">Abrir caderno para uso offline</a>')
  if(!points.length)return
  function draw(){
   const first=points[$('#origin').selectedIndex],ordered=[first,...route(points.filter(d=>d!==first),first)],pos=d=>d.lat+','+d.lon
   const legs=mapRoute($('#plot'),ordered,pt=>{$('#origin').selectedIndex=points.indexOf(pt);draw()})
   const link=(href,label)=>'<a target="_blank" rel="noopener noreferrer" href="'+href+'">'+E(label)+'</a>'
   let links=''
   for(let i=0;i<ordered.length-1;i+=4){
    const end=Math.min(i+4,ordered.length-1)
    links+='<p>'+link('https://www.google.com/maps/dir/?api=1&origin='+pos(ordered[i])+'&destination='+pos(ordered[end])+'&waypoints='+encodeURIComponent(ordered.slice(i+1,end).map(pos).join('|')),'Abrir trajeto · paradas '+(i+1)+' a '+(end+1))+'</p>'
   }
   $('#stops').innerHTML=links+ordered.map((d,i)=>'<p>'+(i+1)+'. '+link('https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(pos(d)),d.title)+(i?' · '+legs[i]:'')+'</p>').join('')
  }
  $('#origin').onchange=draw;draw()
 }
 function reader(){
  view('<p>Abra PDF (até 30 páginas), cartão, imagem ou texto de até 6 MB. Os componentes são baixados pela internet e o arquivo é processado no navegador. Revise a leitura.</p><input id="file" multiple type="file" accept=".txt,.csv,.pdf,image/*">'+area('raw','Texto para analisar','',6)+btn('parse','Extrair dados')+'<div id="detected"></div>')
  const jobs=[]
  $('#file').insertAdjacentHTML('afterend','<div id="jobs"></div>')
  let busy=false
  function show(i){$('#raw').value=jobs[i].text;$('#parse').click()}
  function report(){
   $('#jobs').innerHTML=jobs.map((j,i)=>'<p>'+E(j.f.name)+' · '+E(j.status)+(j.text?btn('see'+i,'Ver texto'):j.failed?btn('retry'+i,'Repetir'):'')+'</p>').join('')
   jobs.forEach((j,i)=>{bind('see'+i,()=>show(i));bind('retry'+i,()=>{j.failed=false;j.status='Na fila';return process()})})
  }
  async function process(){
   if(busy)return
   busy=true
   try{
    let j
    while(alive()&&(j=jobs.find(x=>!x.failed&&!x.text))){
     try{
      j.status='Lendo…';report()
      if(j.f.size>6000000)throw Error('Acima de 6 MB.')
      const {scan}=await import('./leitor.js?v=1812-2')
      const result=await scan(j.f,m=>{if(alive()){j.status=m;report()}})
      if(!result.trim())throw Error('Sem texto legível.')
      if(result.length>150000)throw Error('Separe o arquivo em partes menores.')
      j.text=result;j.status='Concluído'
      if(alive()&&!val('raw'))show(jobs.indexOf(j))
     }catch(e){j.status=e.message;j.failed=true}
     if(alive())report()
    }
    if(alive())notice('Fila processada. Revise o conteúdo antes de salvar.')
   }finally{busy=false}
  }
  $('#file').onchange=()=>{
   const files=Array.from($('#file').files)
   if(files.length+jobs.length>10)return notice('Até 10 arquivos por sessão. Reabra Leitura para começar outra fila.')
   jobs.push(...files.map(f=>({f,status:'Na fila'})));$('#file').value='';report();process()
  }
  $('#detected').insertAdjacentHTML('afterend','<div id="foundLinks"></div>')
  bind('parse',()=>{
   const links=[...new Set(val('raw').match(/https?:\/\/[^\s<>"']+/gi)||[])].slice(0,50)
   $('#foundLinks').innerHTML=links.length?'<h3>Links encontrados</h3>'+links.map(url=>'<p><a target="_blank" rel="noopener noreferrer" href="'+E(url)+'">'+E(url)+'</a></p>').join('')+btn('saveLinks','Guardar links na Biblioteca'):''
   bind('saveLinks',async()=>{await persist({type:'note',title:'Links · '+day(today),text:links.join('\n')});if(alive())notice('Links salvos.')})
   const r=fields(val('raw'));$('#detected').innerHTML=grid(field('mail','E-mail',r.email)+field('phone','Telefone',r.phone)+field('doc','CNPJ',r.doc)+field('when','Data',r.date))+btn('enrich','Consultar CNPJ')+btn('use','Preparar negociação')+area('co','Dados públicos','',3)+grid(field('personName','Nome do contato')+field('jobTitle','Cargo')+field('companyTerm','Buscar empresa para vincular'))+btn('matchCo','Localizar empresa')+'<div id="coChoices"></div>'
   bind('matchCo',async()=>{
    const q=val('companyTerm'),slot=$('#coChoices')
    if(q.length<2)throw Error('Digite parte do nome da empresa.')
    const result=await api('consolidated',{list:'companies',q,package:access().scope})
    if(!alive()||slot!==$('#coChoices')||q!==val('companyTerm'))return
    const choices=result.items.slice(0,8)
    slot.innerHTML=choices.map((v,i)=>btn('contactCo'+i,[v.name||v.legal_name,v.city,v.uf,'ID '+v.id].filter(Boolean).join(' · '))).join('')||'Sem resultados.'
    choices.forEach((v,i)=>bind('contactCo'+i,async()=>{
     if(q!==val('companyTerm'))throw Error('Refaça a busca após alterar a empresa.')
     const row={name:val('personName'),email:val('mail'),role:val('jobTitle'),phone:val('phone')}
     if(!row.name||!row.email)throw Error('Revise nome e e-mail.')
     if(!confirm('Cadastrar '+row.name+' ('+row.email+') em '+(v.name||v.legal_name)+' · ID '+v.id+'?'))return
     const saved=await api('desk_import',{base:v.origin_area},{company:v.id,rows:[row]})
     if(alive()&&slot===$('#coChoices')){slot.textContent=saved.inserted?'Contato vinculado.':'Contato já cadastrado.'}
    }))
   })
   bind('enrich',async()=>{
    const id=val('doc').replace(/\D/g,'');if(id.length!==14)throw Error('Confira os 14 dígitos do CNPJ.')
    const res=await fetch('https://brasilapi.com.br/api/cnpj/v1/'+id,{credentials:'omit',referrerPolicy:'no-referrer'})
    if(!res.ok)throw Error('Consulta indisponível.')
    const c=await res.json();if(alive())$('#co').value=[c.razao_social,c.nome_fantasia,c.municipio,c.uf,c.cnae_fiscal_descricao].filter(Boolean).join(' · ')
   })
   bind('use',()=>go('deal',{create:true,name:val('co').split(' · ')[0],contact:[val('mail'),val('phone')].filter(Boolean).join(' · '),notes:[val('doc'),val('when'),val('co')].join('\n')}))
  })
 }
 function approval(){
  const pending=items.filter(r=>r.data.category==='approval').sort((a,b)=>String(a.data.when||'z').localeCompare(b.data.when||'z'))
  const stages=['Rascunho','Em revisão','Aprovado','Concluído','Arquivado']
  function editor(item){
   const d=item?.data||extra
   view('<h3>Revisão editorial</h3>'+grid(field('subject','Assunto',d.subject)+select('channel','Canal',['Instagram','LinkedIn'])+field('when','Data e hora · Brasília',d.when,'datetime-local'))+area('copyText','Texto para publicação',d.text,7)+field('imgUrl','Endereço público da imagem JPEG · Instagram',d.photo,'url')+'<p>A aprovação cria um lembrete. O envio automático exige uma segunda confirmação específica para a conta.</p><div class="jd-bar">'+btn('saveDraft','Salvar rascunho')+btn('check','Pedir revisão')+(item&&d.state===1?btn('accept','Aprovar conteúdo',true):'')+(d.state===2?btn('sendNow','Revisar na rede',true)+btn('finish','Marcar como concluído'):'')+(item?btn('archive','Arquivar'):'')+btn('previous','Voltar')+'</div><div id="automation"></div><div id="trace"></div>')
   $('#channel').value=d.channel||'Instagram'
   $('#trace').innerHTML=(d.log||[]).map(l=>'<p>'+E(l)+'</p>').join('')
   const values=()=>({subject:val('subject'),channel:val('channel'),when:val('when'),photo:val('imgUrl'),text:val('copyText')})
   const unchanged=()=>Object.entries(values()).every(([k,v])=>d[k]===v)
   if(item&&d.state===2){
    const root=$('#automation'),ids=['saveDraft','check','sendNow','finish','archive']
    const lock=v=>ids.forEach(k=>{if($('#'+k))$('#'+k).disabled=v})
    const action=op=>api('scheduled',{}, {op,id:item.id})
    const refresh=async()=>{
     lock(true)
     let r
     try{r=await action('info')}catch{if(alive()&&root.isConnected)root.textContent='Não foi possível verificar a fila. Reabra para confirmar o estado.';return}
     if(!alive()||!root.isConnected)return
     const status={none:'Envio automático desligado.',cancelled:'Agendamento cancelado.',queued:'Na fila para '+(r.label||d.channel),sent:'Publicado pela automação.',check:'Confirme na rede antes de tentar novamente. Sem repetição automática.',processing:'Envio iniciado. Confira a rede antes de qualquer nova ação.'}
     const free=['none','cancelled'].includes(r.state)
     root.innerHTML='<p>'+E(status[r.state]||'Confira a fila.')+'</p>'+(free?'<p>Verificações previstas às 06h37, 12h37 e 18h37 de Brasília. Um envio por rodada, em ordem de data, até 24h depois do horário escolhido. Pode haver atraso.</p>'+btn('auto','Configurar publicação automática'):r.state==='queued'?btn('unschedule','Cancelar agendamento'):'')
     lock(!free)
     if(['sent','check'].includes(r.state)){$('#finish').disabled=false;$('#archive').disabled=false}
     bind('unschedule',async()=>{await action('cancel');await refresh()})
     bind('auto',async()=>{
      if(!unchanged())throw Error('Salve as alterações e aprove novamente.')
      const info=await api('social',{}, {op:'status'})
      if(!alive()||!root.isConnected)return
      const acc=info.accounts[d.channel.toLowerCase()]
      if(!acc?.connected)throw Error('Conecte a conta antes de agendar.')
      if(!unchanged()||!confirm('Autoriza publicar este conteúdo em '+acc.name+' no '+d.channel+' na próxima rodada após '+d.when.replace('T',' ')+' (Brasília)?\n\n'+d.text+(d.photo?'\n'+d.photo:'')))return
      lock(true)
      try{await api('scheduled',{}, {op:'schedule',id:item.id,rev:item.rev,label:acc.name,confirm:true})}finally{if(alive()&&root.isConnected)await refresh()}
     })
    }
    refresh()
   }
   async function move(state){
    const v=values()
    if(!v.text||!v.subject)throw Error('Preencha assunto e texto.')
    if(state===2&&(!v.when||!unchanged()))throw Error('Salve o horário e as alterações em revisão antes de aprovar.')
    if(state===3&&!unchanged())throw Error('Envie as mudanças para revisão.')
    if(v.photo&&!/^https:\/\//i.test(v.photo))throw Error('Use um endereço HTTPS.')
    const next={...v,type:'plan',source:'ops-v1',category:'approval',title:(stages[state]+' · '+v.channel+' · '+v.subject).slice(0,150),state,due:state===2?v.when.slice(0,10):'',log:[...(d.log||[]),new Date().toLocaleString('pt-BR')+' · '+access().name+' · '+stages[state]].slice(-30)}
    await persist(next,item);if(alive())go('approval')
   }
   ;['saveDraft','check','accept','finish','archive'].forEach((id,i)=>bind(id,()=>move(i)))
   bind('previous',()=>go('approval'))
   bind('sendNow',()=>{if(!unchanged())throw Error('Envie as mudanças para revisão.');mount('social',{network:d.channel,text:d.text,photo:d.photo})})
  }
  if(extra.item||extra.text)return editor(extra.item)
  view('<p>Fila editorial do titular. Revise o conteúdo e escolha o envio manual ou o agendamento com confirmação.</p>'+btn('newCopy','Criar conteúdo',true)+pending.map(({data:d},i)=>'<button class="jo-line" data-post="'+i+'"><b>'+E(d.subject)+'</b><span>'+E(stages[d.state])+'</span><span>'+E(d.when?new Date(d.when).toLocaleString('pt-BR'):'Sem data')+'</span><span>'+E(d.channel)+'</span></button>').join(''))
  bind('newCopy',()=>editor())
  host.querySelectorAll('[data-post]').forEach(b=>b.onclick=()=>editor(pending[b.dataset.post]))
 }
 function artwork(){
  view(grid('<div>'+field('brand','Marca',settings.brand)+area('headline','Título','',3)+area('desc','Texto curto','',4)+field('cta','Chamada')+btn('png','Baixar PNG',true)+btn('socialOps','Levar texto às redes')+btn('toQueue','Preparar revisão')+'</div><canvas width="1080" height="1080" style="width:100%;max-width:460px"></canvas>'))
  const canvas=$('canvas'),c=canvas.getContext('2d')
  function draw(){
   c.fillStyle='#0c1e36';c.fillRect(0,0,1080,1080);c.fillStyle=settings.color||'#126957';c.beginPath();c.arc(940,120,340,0,Math.PI*2);c.fill()
   c.strokeStyle='#ffffff25';c.lineWidth=2;for(let i=0;i<11;i++){c.beginPath();c.arc(955,90,380+i*23,0,Math.PI*2);c.stroke()}
   c.fillStyle='#fff';c.font='bold 34px system-ui';c.fillText(val('brand')||'JARVIS',74,106,925)
   const drawText=(s,y,size,count)=>{
    c.font=(size>50?'bold ':'')+size+'px system-ui'
    let line='',lines=[]
    for(const word of s.split(/\s+/)){if(line&&c.measureText(line+' '+word).width>914){lines.push(line);line=''}line=(line+' '+word).trim()}
    lines.push(line);lines.slice(0,count).forEach((l,i)=>c.fillText(l,74,y+i*size*1.23,915));return lines.length<=count
   }
   const a=drawText(val('headline'),330,78,3),b=drawText(val('desc'),665,40,5)
   c.fillStyle='#85ebd4';c.font='bold 35px system-ui';c.fillText(val('cta'),74,985,900)
   $('#png').disabled=!a||!b;$('#opStatus').textContent=a&&b?'':'Reduza o texto para caber na arte.'
  }
  host.oninput=draw;draw()
  bind('png',()=>{const a=document.createElement('a');a.href=canvas.toDataURL();a.download='arte.png';a.click()})
  bind('toQueue',()=>go('approval',{subject:val('headline'),text:[val('headline'),val('desc'),val('cta')].join('\n\n')}))
  bind('socialOps',()=>mount('social',{text:[val('headline'),val('desc'),val('cta')].join('\n\n')}))
 }
 if(extra.item&&Object.hasOwn(kinds,page))return edit(page,extra.item)
 if(extra.create)return edit(page)
 if(page==='connect'){const {connect}=await import('./integracoes.js?v=1812-7');if(alive())return connect({...ctx,items,view,notice,go})}
 if(page==='config')return config()
 if(page==='agenda')return agenda({api,go,view,btn,field,bind,E,items,today,saveFile,persist,notice,alive,day})
 if(page==='money')return moneyPanel()
 if(page==='pages')return pages()
 if(page==='field')return visits()
 if(page==='docs')return reader()
 if(page==='approval')return approval()
 if(page==='art')return artwork()
 dashboard()
}
