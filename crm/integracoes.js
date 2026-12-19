export async function connect({api,items,E,view,field,select,btn,notice,persist,go,bind,val,$,alive}){
 const call=(op,data={})=>api('integrations',{},{op,...data})
 const status=await call('status')
 if(!alive())return
 const kinds={deal:'Negociação',obra:'Obra',contract:'Contrato',policy:'Apólice',visit:'Visita'}
 const scopes={agenda:'Calendário privado',totals:'API de totais',inbound:'Receber contatos'}
 const rules=items.filter(r=>r.data.category==='rule')
 const base=location.origin+'/api/crm?action='
 view('<h3>Regras de acompanhamento</h3><p>Crie lembretes com base na data de cada operação aberta. A regra alcança os últimos sete dias e evita repetir o mesmo prazo. '+(status.automatic?'Servidor habilitado para execução agendada.':'A verificação ocorre ao abrir o painel do Jarvis ou ao executar as regras aqui.')+'</p><div class="jo-grid">'+select('target','Aplicar a',Object.values(kinds))+field('days','Dias antes da data (negativo para depois)',7,'number')+field('task','Lembrete')+'</div><div class="jd-bar">'+btn('saveRule','Ativar regra',true)+btn('runRules','Executar regras')+'</div><div id="rules"></div><h3>Conexões externas</h3><p>Cada chave tem uma finalidade e vale por 90 dias. Compartilhe apenas com o serviço autorizado. Não inclua a chave em mensagens ou relatórios.</p><div class="jo-grid">'+field('label','Identificação da conexão')+select('scope','Finalidade',Object.values(scopes))+'</div><p id="why"></p>'+btn('issue','Gerar acesso')+'<div id="issued"></div><div id="keys"></div>')
 $('#rules').innerHTML=rules.map(({data:d},i)=>'<p>'+E(kinds[d.target])+' · '+E(d.task)+' · '+Math.abs(d.days)+' dia(s) '+(d.days<0?'depois':'antes')+' '+btn('rule'+i,d.enabled?'Pausar':'Reativar')+'</p>').join('')
 rules.forEach((r,i)=>bind('rule'+i,async()=>{await persist({...r.data,enabled:!r.data.enabled},r);if(alive())go('connect')}))
 bind('saveRule',async()=>{
  const target=Object.keys(kinds)[$('#target').selectedIndex],days=Number(val('days')),task=val('task')
  if(!task||task.length>100||!val('days')||!Number.isInteger(days)||Math.abs(days)>365)throw Error('Informe até 100 caracteres e dias entre -365 e 365.')
  if(rules.some(r=>r.data.task===task&&r.data.target===target&&r.data.days===days))throw Error('Regra já cadastrada.')
  await persist({source:'ops-v1',type:'plan',category:'rule',title:'Regra · '+task,task,days,target,enabled:true})
  if(alive())go('connect')
 })
 bind('runRules',async()=>{const r=await call('rules');if(alive())notice(r.created+' novos lembretes · '+r.existing+' já registrados.'+(r.more?' Execute novamente para processar o restante.':''))})
 const scope=()=>Object.keys(scopes)[$('#scope').selectedIndex]
 $('#scope').onchange=()=>{
  $('#why').textContent={
   agenda:'Use o endereço secreto para assinar o calendário por URL no Google Agenda ou Outlook. Inclui datas e categorias sem nomes ou contatos. A atualização depende do aplicativo. Não há retorno de alterações para o CRM.',
   totals:'Consulta somente quantidades de operações com data por categoria, sem nomes. Use GET com Authorization: Bearer <chave>.',
   inbound:'Webhook de entrada. Use POST com Authorization: Bearer <chave> e JSON com external_id, name, email e note opcional. Cria um lembrete para revisão sem alterar o cadastro.'
  }[scope()]
 }
 $('#scope').onchange()
 function draw(){
  $('#keys').innerHTML=status.items.map((v,i)=>'<p>'+E(v.label)+' · '+E(scopes[v.scope])+' · '+(v.expires*1000<Date.now()?'Expirada':'Até '+new Date(v.expires*1000).toLocaleDateString('pt-BR'))+' '+btn('revoke'+i,'Revogar')+'</p>').join('')
  status.items.forEach((v,i)=>bind('revoke'+i,async()=>{
   if(!confirm('Desativar este acesso?'))return
   await call('revoke',{id:v.id});if(!alive())return
   status.items=status.items.filter(x=>x.id!==v.id);$('#issued').innerHTML='';draw()
  }))
 }
 draw()
 bind('issue',async()=>{
  const label=val('label'),s=scope()
  if(!label)throw Error('Dê um nome à conexão.')
  const v=await call('issue',{scope:s,label})
  if(!alive())return
  $('#issued').innerHTML=(s==='agenda'?'':field('endpoint','Endereço',base+s))+field('oneTime','Copie agora. Exibido apenas uma vez.',s==='agenda'?base+'agenda_feed&key='+v.key:v.key)+btn('copyToken','Copiar')+btn('hideToken','Ocultar')
  $('#oneTime').readOnly=true
  bind('copyToken',()=>navigator.clipboard.writeText($('#oneTime').value))
  bind('hideToken',()=>{$('#issued').innerHTML=''})
  status.items.unshift({label,scope:s,id:v.id,expires:v.expires});draw()
 })
}