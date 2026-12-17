const $=s=>document.querySelector(s), esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let user,bases={},base='',view='dashboard',offset=0,search='',stateFilter='',unlinkedOnly=false,current=null,records=[],userRows=[],renderSequence=0,recordOpenSequence=0,currentRecord=null,recordFilters={},ownerFilter='',reportRows=[],reportView='geral',agendaMode='list',agendaMonth=localDay().slice(0,7),groupFilterName='',returnTo=null,listScroll=null;
const names={dashboard:'Visão geral',companies:'Empresas',contacts:'Contatos',products:'Linhas de Produtos',proposals:'Propostas',tasks:'Agenda',notes:'Relatos e atendimentos',tickets:'Chamados',pipeline:'Funil comercial',market:'Mercado',productivity:'Produtividade',support:'Suporte',groups:'Grupos',reports:'Relatórios',users:'Usuários',settings:'Configurações',registry:'Cadastro'};
const money=v=>Number(v||0).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});
const num=v=>Number(v||0).toLocaleString('pt-BR');
function ownerDisplay(row){const date=String(row.owner_snapshot_at||'').slice(0,10).split('-').reverse().join('/');return esc(row.owner)+(row.owner_source==='archive'?'<br><small class="muted">Acervo de '+esc(date)+'</small>':'');}
async function api(action,params={},data,method='POST',signal){
 const url='/api/crm?'+new URLSearchParams({action,...(base?{base}:{}),...params});
 const r=await fetch(url,{signal,method:data===undefined?'GET':method,credentials:'same-origin',headers:data===undefined?{}:{'Content-Type':'application/json'},body:data===undefined?undefined:JSON.stringify(data)});
 const result=await r.json();if(!r.ok){if(r.status===401&&action!=='login')showLogin();throw Error(result.error||'Não foi possível concluir.');}return result;
}
function notice(text){$('#notice').textContent=text;$('#notice').hidden=false;setTimeout(()=>$('#notice').hidden=true,5000);}
function showLogin(){renderSequence++;$('#workspace').hidden=true;$('#login').hidden=false;}
function master(){return user?.role==='admin';}
function writable(){return user&&['admin','editor'].includes(user.role);}
function title(label,extra=''){return `<div class="titlebar"><span>${esc(label)}</span><span>${extra}</span></div>`;}
function table(headers,rows){return `<div class="table-wrap"><table><thead><tr>${headers.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.join('')||`<tr><td colspan="${headers.length}" class="empty">Nenhum registro encontrado.</td></tr>`}</tbody></table></div>`;}
function field(key,label,value='',type='text',wide=false){return `<label class="${wide?'wide':''}">${esc(label)}<input name="${esc(key)}" type="${type}" value="${esc(value)}" ${key==='name'||key==='title'?'required':''}></label>`;}
function modal(label,html){recordOpenSequence++;$('#modal-title').textContent=label;$('#modal-body').innerHTML=html;$('#modal').onclose=()=>{recordOpenSequence++;};$('#modal').showModal();}
function form(label,fields,save,afterSave){modal(label,`<form id="editor"><div class="fields">${fields}</div><p id="form-error" class="error body-pad" role="alert"></p><div class="actions"><button type="button" data-action="close">Cancelar</button><button type="submit">Salvar</button></div></form>`);const editor=$('#editor');
 editor.onsubmit=async e=>{
  e.preventDefault();
  if(editor.dataset.saving)return;
  const submit=e.submitter||editor.querySelector('[type=submit]');
  const values=Object.fromEntries(new FormData(editor));
  editor.dataset.saving='1';submit.disabled=true;
  try{
   const result=await save(values);
   if($('#editor')!==editor)return;
   $('#modal').close();
   if(afterSave){afterSave(result,values);return}
   notice('Salvo com sucesso.');await render();
  }catch(err){
   if($('#editor')===editor&&$('#modal').open)$('#form-error').textContent=err.message;
   else notice(err.message);
  }finally{delete editor.dataset.saving;submit.disabled=false}
 };
}
async function boot(){try{const s=await api('session');user=s.user;bases=s.bases;base=bases.construcompras?'construcompras':Object.keys(bases)[0]||'';$('#user-name').textContent=user.name;$('#today').textContent=new Date().toLocaleDateString('pt-BR',{day:'numeric',month:'long',year:'numeric'});$('#login').hidden=true;$('#workspace').hidden=false;try{const saved=localStorage.getItem('jarvis.area.'+user.id);if(Object.hasOwn(bases,saved))base=saved}catch{}buildMenu();const route=new URLSearchParams(location.hash.slice(1));if(bases[route.get('base')]&&['companies','contacts'].includes(route.get('entity'))&&route.get('id')){base=route.get('base');view=route.get('entity');buildMenu();await detail(route.get('id'));}else{openAgenda();await render();}}catch(e){showLogin();if(!e.message.includes('Entre para'))$('#login-status').textContent=e.message;}}
function buildMenu(){
 const items=['companies','contacts','products','proposals','market','tasks','productivity','tickets','support','reports','registry','users','groups','settings'];
 $('#menu').innerHTML=items.filter(k=>k!=='users'||master()).map(k=>{
 const channels=k==='support'&&supportChannelOptions(base).length?supportChannelOptions(base):[''];
 return channels.map(c=>{const active=view===k&&(!c||c===(recordFilters.canal||channels[0]));
 return '<button data-view="'+k+'" data-channel="'+c+'" '+(active?'class="active" aria-current="page"':'')+'>'+names[k]+(c?' '+c:'')+'</button>'}).join('')
 }).join('');
 $('#area-name').textContent=bases[base]||'Jarvis CRM';
}
async function render(){entityRoute();const request=++renderSequence;buildMenu();$('#content').innerHTML=title(names[view])+'<div class="body-pad" role="status">Carregando…</div>';try{
 if(view==='registry'){
 $('#content').innerHTML=title('Cadastro')+'<div class="toolbar">'+['companies','contacts','products','notes','pipeline','opportunities','competitors','dashboard'].map(k=>'<button data-view="'+k+'">'+names[k]+'</button>').join('')+'</div>';return;}
 if(view==='reports')return await showReports(request);
 if(view==='market')return showMarket();
 if(view==='pipeline')return await showPipeline(request);
 if(view==='groups')return await showGroups(request);
 if(view==='productivity')return await showProductivity(request);
 if(view==='dashboard'){const d=await api('dashboard',{today:localDay()}),mine={total:d.reminders?.today||0},late={total:d.reminders?.late||0};if(request!==renderSequence)return;const labels={companies:'Empresas importadas',contacts:'Contatos importados',company_contacts:'Vínculos importados'};$('#content').innerHTML=title(names[view])+`<div class="section-title">Minha agenda</div><div class="summary"><div>Tarefas para hoje<strong>${num(mine.total)}</strong><button type="button" data-my-agenda="today">Ver lista</button></div><div>Tarefas atrasadas<strong>${num(late.total)}</strong><button type="button" data-my-agenda="late">Ver lista</button></div></div><div class="section-title">Acervo</div><div class="summary">${d.imports.map(r=>`<div>${labels[r.source.split('/')[1]]}<strong>${num(r.rows_done)}</strong><small>${r.complete?'Importação concluída':'Importação em andamento'}</small></div>`).join('')}</div><div class="section-title">Atividade no Jarvis</div>`+table(['Área','Situação','Registros'],d.records.map(r=>`<tr><td>${esc(names[r.kind])}</td><td>${esc(r.status)}</td><td>${num(r.total)}</td></tr>`))+`<div class="body-pad muted">Os números de importação representam o acervo carregado. Novos cadastros aparecem nas listagens. ${esc(d.other_access)}</div>`;return;}
 if(view==='companies'||view==='contacts')return await listEntities(request);
 if(view==='products')return await productPanel(request);
 if(['proposals','tasks','notes','tickets','support','opportunities','competitors'].includes(view))return await listRecords(request);
 if(view==='users'){const d=await api('users');if(request!==renderSequence)return;userRows=d.items;$('#content').innerHTML=title('Usuários')+''+table(['Nome','Login','Perfil','Áreas','Situação','Acesso'],d.items.map(r=>`<tr><td>${esc(r.name)}</td><td>${esc(r.login)}</td><td>${esc(ROLE_LABELS[r.role]||r.role)}</td><td>${esc(r.role==='admin'?'Todas as áreas':(typeof r.bases==='string'?JSON.parse(r.bases):r.bases).map(b=>bases[b]||b).join(', '))}</td><td>${r.active?'Ativo':'Inativo'}</td><td>${r.id!==user.id?`<button data-user="${esc(r.id)}">Permissões</button><button data-reset-password="${esc(r.id)}">Redefinir senha</button>`:'Seu acesso'}</td></tr>`));return;}
 $('#content').innerHTML=title('Configurações')+`<div class="body-pad"><h3>Grupo Terrasan · Jarvis CRM</h3><p>Área selecionada: <b>${esc(bases[base])}</b></p><p>Seu perfil: <b>${esc(ROLE_LABELS[user.role]||user.role)}</b></p><p>${user.role==='admin'?'Como master, você edita a ficha de empresas e contatos compartilhados, consulta usuários e mescla cadastros duplicados.':user.role==='editor'?'Como editor, você cria e atualiza relatos, tarefas, propostas e demais registros desta área. A ficha de empresas e contatos é compartilhada entre áreas e sua edição é restrita ao master.':'Seu acesso é de consulta: você visualiza os cadastros e registros desta área, sem criar ou editar.'}</p><p>Dados separados por origem, sessão de acesso com duração de 8 horas e registro das alterações feitas no Jarvis.</p><p>As áreas compartilham empresas e contatos da mesma origem. Responsáveis, produtos e atendimentos são separados por área. A migração continua em andamento; vínculos ainda não conferidos aparecem como não identificados.</p><button data-action="area">Alterar área</button><button data-op="password">Alterar minha senha</button></div>`;
 if(user.role==='admin')await showAdminPanel(request);
 }catch(e){if(request!==renderSequence)return;$('#content').innerHTML=title(names[view])+`<div class="body-pad error">${esc(e.message)} <button data-action="retry">Tentar novamente</button></div>`;}}
let companyScope='clean';
function companyFilters(){return '<div class="company-filters" role="group" aria-label="Situação das empresas">'+[['clean','Lista limpa'],['review','Inativas e suspeitas'],['all','Ver todas']].map(([k,v])=>'<button type="button" data-scope="'+k+'" aria-pressed="'+(companyScope===k)+'">'+v+'</button>').join('')+'</div>'}
let contactLetter='';
function contactPager(d){
 const page=d.page||1,pages=d.total_pages||1,limit=d.limit||50;
 const step=(delta,label)=>'<button type="button" data-page-offset="'+((page-1+delta)*limit)+'" '+(page+delta<1||page+delta>pages?'disabled':'')+'>'+label+'</button>';
 return `<div class="pagination full-pagination contact-pager"><strong>Página ${num(page)} de ${num(pages)}</strong>
 <form data-page-form="true" data-page-limit="${limit}" data-page-company=""><label>Ir para <input name="page" type="number" min="1" max="${pages}" required value="${page}" aria-label="Ir para página"></label><button>Ir</button></form>
 ${step(-1,'Anterior')}${step(1,'Próxima')}</div>`;
}
function contactIndex(){
 const letters=['',...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'];
 return '<div class="contact-index" aria-label="Índice por empresa"><strong>Índice</strong>'+letters.map(l=>'<button class="link" data-letter="'+l+'" aria-pressed="'+(l===contactLetter)+'">'+(l||'Todas')+'</button>').join('')+'</div>';
}
async function listEntities(request){const iscompany=view==='companies';
 const d=await api(view,{q:search,offset,state:stateFilter,owner:ownerFilter,...(!iscompany?{grouped:1,letter:unlinkedOnly?'':contactLetter}:{scope:companyScope}),unlinked:!iscompany&&unlinkedOnly?1:0});if(request!==renderSequence)return;offset=d.offset;const pager=iscompany?paginationControls(d):contactPager(d);let body;if(iscompany){const rows=d.items.map(r=>`<tr><td><button class="link" data-id="${esc(r.id)}">${esc(r.legal_name||'—')}</button><small class="row-id">ID ${esc(r.id)}</small>${r.review_reason?'<small class="review-reason">Revisar · '+esc(r.review_reason)+'</small>':''}</td><td><button class="link" data-id="${esc(r.id)}">${esc((r.trade_name??r.name)||'—')}</button></td><td>${esc([r.city,r.state].filter(Boolean).join(' / '))}</td><td>${esc(r.phone)}</td><td>${ownerDisplay(r)}</td><td><button class="link" data-id="${esc(r.id)}">${num(r.contact_count||0)} contatos</button></td></tr>`);body=pager+table(['Empresa (razão social)','Nome fantasia','Cidade / UF','Telefone','Responsável','Contatos'],rows)+pager;}else{const groupsMap=new Map();for(const r of d.items){const comp=(r.companies||[])[0]||null;const key=comp?comp.id:'';if(!groupsMap.has(key))groupsMap.set(key,{id:comp?comp.id:'',name:comp?[comp.name,comp.state].filter(Boolean).join(' - '):'Sem empresa vinculada',contacts:[]});groupsMap.get(key).contacts.push(r);}const ordered=[...groupsMap.values()];const rows=[];for(const g of ordered){rows.push(`<tr class="group-header"><td colspan="5">${g.id?`<button class="link" data-linked="companies" data-linked-id="${esc(g.id)}">${esc(g.name)}</button>`:`<span class="muted">${esc(g.name)}</span>`}</td></tr>`);rows.push(...g.contacts.map(r=>`<tr><td><button class="link" data-id="${esc(r.id)}">${esc(r.name||'Nome não informado')}</button><small class="row-id">ID ${esc(r.id)}</small></td><td>${esc(r.role)||'—'}</td><td>${esc(r.phone)||'—'}</td><td>${esc(r.phone2)||'—'}</td><td>${esc(r.email)||'—'}</td></tr>`));}body=pager+contactIndex()+table(['Nome','Cargo','Telefone 1','Telefone 2','E-mail'],rows)+pager;}$('#content').innerHTML=title(names[view])+`<div class="toolbar">${master()?`<button data-action="new-entity">${iscompany?'Nova Empresa':'Novo'}</button>`:''}<button type="button" data-expand="filter">Buscar</button><form id="filter" ${search||stateFilter||ownerFilter||unlinkedOnly?'':'hidden'}><input name="q" aria-label="Buscar por nome ou parte do nome" placeholder="Nome, parte do nome ou ${iscompany?'razão social / CNPJ':'e-mail'}" value="${esc(search)}">${iscompany?`<input name="state" aria-label="UF" placeholder="UF" maxlength="2" size="3" value="${esc(stateFilter)}">`:`<label><input type="checkbox" name="unlinked" ${unlinkedOnly?'checked':''}> Sem empresa vinculada</label>`}<button>Buscar</button><button type="button" data-action="clear">Limpar</button></form>${iscompany?companyFilters():''}<strong class="result-total">${num(d.total)} ${iscompany?'empresas':'contatos'} encontrados</strong></div><div class="data-list ${iscompany?'companies-list':'contacts-list'}">`+body+'</div>';$('#filter').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);search=f.get('q');unlinkedOnly=f.has('unlinked');contactLetter='';stateFilter=f.get('state')||'';ownerFilter=f.get('owner')||'';offset=0;render();};}

const entityFields={companies:[['name','Nome fantasia'],['legal_name','Razão social'],['document','CNPJ'],['sector','Setor'],['city','Cidade'],['state','UF'],['phone','Telefone'],['email','E-mail']],contacts:[['name','Nome'],['role','Cargo'],['phone','Telefone'],['phone2','Telefone 2'],['email','E-mail']]};
const companyContactsTable=contacts=>{const hasLinkedin=contacts.some(p=>p.linkedin);const hasComercial=contacts.some(p=>p.contato_comercial);const hasValidacao=contacts.some(p=>p.validacao);const hasValidadoPor=contacts.some(p=>p.validado_por);const headers=['Nome','Cargo','E-mail','Telefone 1','Telefone 2',...(hasLinkedin?['LinkedIn']:[]),...(hasComercial?['Contato Comercial']:[]),...(hasValidacao?['Validação']:[]),...(hasValidadoPor?['Validado por']:[]),'Ações'];const rows=contacts.map(p=>'<tr><td><button class="link" data-linked="contacts" data-linked-id="'+esc(p.id)+'">'+esc(p.name||'Nome não informado')+'</button></td><td>'+(esc(p.role)||'—')+'</td><td>'+(esc(p.email)||'—')+'</td><td>'+(esc(p.phone)||'—')+'</td><td>'+(esc(p.phone2)||'—')+'</td>'+(hasLinkedin?'<td>'+(p.linkedin?'<a class="link" href="'+esc(p.linkedin)+'" target="_blank" rel="noopener noreferrer">Perfil</a>':'—')+'</td>':'')+(hasComercial?'<td>'+(esc(p.contato_comercial)||'—')+'</td>':'')+(hasValidacao?'<td>'+(esc(p.validacao)||'—')+'</td>':'')+(hasValidadoPor?'<td>'+(esc(p.validado_por)||'—')+'</td>':'')+'<td>'+(master()?'<button data-unlink-contact="'+esc(p.id)+'">Desvincular</button>':'—')+'</td></tr>');return table(headers,rows);};
function contactPanel(contacts){
 return '<div class="section-title">Contatos vinculados ('+num(contacts.length)+')</div>'+companyContactsTable(contacts);
}
function linkedContactSaved(company,area,request){
 return (result,values)=>{
  if(base!==area||view!=='companies'||current!==company||request!==renderSequence)return;
  const panel=$('#company-contacts');
  if(!panel||!result?.id){notice('Contato cadastrado. Atualize a ficha para rever a lista.');return}
  const contacts=[...(company.contacts||[]),{...values,id:result.id}];
  contacts.sort((a,b)=>(a.name||'').localeCompare(b.name||'','pt-BR'));
  company.contacts=contacts;
  panel.innerHTML=contactPanel(contacts);
  notice('Contato cadastrado com sucesso.');
 };
}
async function detail(id){const request=++renderSequence;const r=await api(view,{id});if(request!==renderSequence)return;current=r;historyQuery='';entityRoute(r.id);const company=view==='companies',d=r.details||{};
 const fields=pairs=>'<dl class="detail-grid">'+pairs.map(([label,value])=>'<dt>'+esc(label)+'</dt><dd>'+esc(value==null||value===''?'—':value)+'</dd>').join('')+'</dl>';
 const unique=v=>[...new Set(String(v||'').split(' | ').map(x=>x.trim()).filter(Boolean))].join(' · ');
 const address=[['Endereço',d.endereco||d.logradouro],['Número',d.numero],['Complemento',d.complemento],['Bairro',d.bairro],['Cidade',r.city],['UF',r.state],['CEP',d.cep]];
 const skip=new Set(['raw','raw_json','search_text','nome_fantasia','razao_social','cnpj','setor','cidade','uf','telefone_1','telefone_2','email_contato','responsavel','nome','cargo','email']);
 if(company)for(const k of ['endereco','logradouro','numero','complemento','bairro','cep','empresa_id_legado','origem','nome_lista','qtd_contatos_vinculados','url_ficha'])skip.add(k);
 const labels={telefone_2:'Telefone alternativo',site:'Site',linkedin:'LinkedIn',fvs:'FVS'};
 const more=Object.entries(d).filter(([k,v])=>!skip.has(k)&&typeof v!=='object'&&v!==''&&v!=null).map(([k,v])=>[labels[k]||k.replaceAll('_',' ').replace(/^./,x=>x.toUpperCase()),unique(v)]);
 const section=t=>'<div class="section-title">'+t+'</div>';
 const profile=company?section('Ficha da empresa')+fields([['Nome fantasia',r.name],['Responsável',r.owner],...(r.owner_source==='archive'?[['Responsável registrado em',String(r.owner_snapshot_at||'').slice(0,10).split('-').reverse().join('/')]]:[])])+section('Endereço')+fields(address.map(([k,v])=>[k,unique(v)]))+section('Dados cadastrais')+fields([['Razão social',r.legal_name],['CNPJ',r.document],['Setor',r.sector],['Telefone',r.phone],['E-mail',r.email],...more]):fields(entityFields.contacts.map(([k,l])=>[l,r[k]]))+(more.length?'<details class="body-pad"><summary>Informações adicionais do cadastro de origem</summary>'+fields(more)+'</details>':'');
  const linkedSection=company?'<div id="company-contacts">'+contactPanel(r.contacts||[])+'</div>':'<div class="section-title">Empresas vinculadas</div>'+table(['Empresa','Cidade','UF'],(r.companies||[]).map(p=>`<tr><td><button class="link" data-linked="companies" data-linked-id="${esc(p.id)}">${esc(p.name)}</button></td><td>${esc(p.city)}</td><td>${esc(p.state)}</td></tr>`));
 $('#content').innerHTML=title(r.name)+`<p class="record-id">ID do cadastro: <strong>${esc(r.id)}</strong></p><div class="toolbar"><button data-action="back">${company&&agendaReturn?'Voltar à agenda':(!company&&returnTo&&returnTo.view==='companies')?'Voltar à empresa':'Voltar à lista'}</button>${master()?'<button data-action="edit-entity">Editar cadastro</button>':''}${company?`<button data-doc-kind="companies" data-parent="${esc(r.id)}">Anexos da área</button>`:master()?`<button data-privacy="${esc(r.id)}">Privacidade</button>`:''}${view==='companies'&&master()?'<button data-op="merge-company">Mesclar empresas</button><button data-action="add-contact">Novo contato vinculado</button><button data-op="link-contact">Vincular contato existente</button>':''}${view==='companies'&&writable()?'<button data-related="proposals">Propostas</button><button data-related="tasks">Agenda</button><button data-related="tickets">Chamados</button>':''}</div>${profile}`;
 if(view==='companies'){
 $('#content').insertAdjacentHTML('beforeend',mergedProfiles(r.merged_companies));
 const historical=r.details?.raw?.relatos;
 if(historical&&typeof historical==='object'&&Object.keys(historical).length){
  $('#content').insertAdjacentHTML('beforeend','<details><summary class="section-title">Último relato preservado no acervo original</summary><p class="body-pad muted">Este é o último relato capturado, não o histórico completo. Sua classificação por área ainda precisa ser conferida. Visível somente ao master.</p><dl class="detail-grid">'+Object.entries(historical).map(([k,v])=>`<dt>${esc(k)}</dt><dd class="prewrap">${esc(typeof v==='object'?JSON.stringify(v):v)}</dd>`).join('')+'</dl></details>');
 }
 $('#content').insertAdjacentHTML('beforeend','<div class="section-title">Relatos e atendimentos desta área</div><div id="company-history"></div>');$('#content').insertAdjacentHTML('beforeend',linkedSection);await loadCompanyHistory(r.id,0);}else{$('#content').insertAdjacentHTML('beforeend',linkedSection);}}
const noteTitles=['Prospecção','Primeiro contato','Tentativa de contato','Retorno de contato','Apresentação comercial','Levantamento de necessidades','Reunião','Visita comercial','Envio de proposta','Acompanhamento de proposta','Negociação','Fechamento','Pós-venda','Atendimento ao cliente','Reativação de cliente','Observação interna'];
const noteOptions=noteTitles.map(t=>'<option>'+esc(t)+'</option>').join('');
const noteDate=v=>String(v||'').slice(0,10).replace(/^(\d{4})-(\d\d)-(\d\d)$/,'$3/$2/$1');
let historyFilters={},historyOffset=0,fullSerial=0;
function noteRows(rows){
 return rows.map(n=>`<details class="note-row">
 <summary><time>${esc(noteDate(n.operation?.activity_date||n.updated_at))}</time><b>${esc(n.title)}</b><span>${esc(n.assignee_name||'—')}</span><strong>${esc(n.status)}</strong></summary>
 <div class="note-content"><div class="prewrap">${esc(n.body||'Sem descrição')}</div>
 ${n.due_date?'<p>Prazo · '+esc(noteDate(n.due_date))+' '+esc(n.operation?.start_time)+'</p>':''}
 <button data-history-record="${esc(n.id)}">Abrir relato</button>
 <button data-note-edit="${esc(n.id)}">Editar</button>
 <button data-doc-kind="notes" data-parent="${esc(n.id)}">Anexos</button></div></details>`).join('')||'<p class="body-pad muted">Nenhum relato encontrado.</p>'
}
async function loadCompanyHistory(id,pageOffset=0,full=false){
 const area=base,serial=full?++fullSerial:++historySerial;
 const d=await api('records',{kind:'notes',company_id:id,history:'1',search_body:'1',page_size:full?25:3,offset:pageOffset,...(full?historyFilters:{})});
 if(area!==base||current?.id!==id||view!=='companies'||serial!==(full?fullSerial:historySerial))return;
 if(full){
  if(!$('#history-modal')?.open)return;
  historyOffset=d.offset;
  $('#history-results').innerHTML=noteRows(d.items)+paginationControls(d,id);
  $('#history-results').scrollTop=0;
 }else{
  const host=$('#company-history');if(!host)return;
  host.innerHTML=`<div class="note-bar"><button data-action="add-note">+ Novo relato</button><button class="all-notes" data-all-notes>Ver todos os relatos (${num(d.total||0)}) ↗</button></div>`+noteRows(d.items.slice(0,3));
 }
}
function historyPopup(){
 const h=$('#history-modal');historyFilters={};historyOffset=0;
 h.innerHTML=`<div class="dialog-head"><strong>Relatos · ${esc(current.name)}</strong><button type="button" data-history-close aria-label="Fechar histórico">×</button></div>
 <form id="history-filter" class="toolbar"><input name="q" placeholder="Palavra-chave" aria-label="Palavra-chave">
 <label>De <input name="from" type="date"></label><label>Até <input name="to" type="date"></label>
 <input name="author" placeholder="Responsável" aria-label="Responsável">
 <input list="note-titles" name="note_title" placeholder="Título exato" aria-label="Título exato"><datalist id="note-titles">${noteOptions}</datalist>
 <select name="status" aria-label="Situação"><option value="">Todas as situações</option>${recordStatuses.map(t=>'<option>'+esc(t)+'</option>').join('')}<option>Importado</option></select>
 <button>Buscar</button><button type="reset">Limpar</button><button type="button" data-action="add-note">+ Novo relato</button></form>
 <p id="history-error" class="error" role="alert"></p><div id="history-results">Carregando…</div>`;
 h.showModal();
 const form=$('#history-filter');
 function reload(filters){
  historyFilters=filters;$('#history-error').textContent='';
  loadCompanyHistory(current.id,0,true).catch(e=>{$('#history-error').textContent=e.message});
 }
 form.onsubmit=e=>{e.preventDefault();reload(Object.fromEntries(new FormData(form)))};
 form.onreset=()=>reload({});
 reload({});
}
async function noteEditor(data={},companyId){
 const area=base,req=renderSequence,seq=++recordOpenSequence,op=data.operation||{},id=data.company_id||companyId;
 const company=view==='companies'&&current?.id===id?current:await api('companies',{id});
 if(area!==base||req!==renderSequence||seq!==recordOpenSequence)return;
 const title=data.title||'',custom=title&&!noteTitles.includes(title);
 const contacts=(company.contacts||[]).map(c=>[c.id,c.name||c.email||'Sem nome']);
 if(op.contact_id&&!contacts.some(([k])=>k===op.contact_id))contacts.push([op.contact_id,data.operation_labels?.contact_id||'Contato anterior']);
 const due=String(data.due_date||'').replace(/^(\d\d)\/(\d\d)\/(\d{4})$/,'$3-$2-$1');
 modal((data.id?'Editar relato':'Novo relato')+' · '+company.name,`<form id="note-editor">
 <div class="fields"><label>Título<select required name="preset"><option value="">Selecione</option>${noteOptions}<option value="other">Outros…</option></select></label>
 ${statusField(data.status||'Em andamento')}
 <label class="wide" hidden id="custom-title">Título personalizado<input name="custom" maxlength="500" value="${esc(custom?title:'')}"></label>
 ${selectField('contact_method','Tipo de contato',['Telefonema','WhatsApp','E-mail','Reunião online','Visita','Tel + E-mail','Nenhum'].map(v=>[v,v]),op.contact_method)}
 ${field('activity_date','Data do atendimento',op.activity_date||String(data.updated_at||'').slice(0,10)||localDay(),'date')}
 <label>Responsável<input readonly value="${esc(data.operation_labels?.assignee_id||user.name)}"></label>
 ${selectField('contact_id','Contato da empresa',contacts,op.contact_id)}
 <label class="wide">Descrição<textarea name="body" rows="4" maxlength="20000">${esc(data.body)}</textarea></label>
 <label>Próximo agendamento<input type="date" name="due_date" value="${esc(due)}"></label>
 ${field('start_time','Horário',op.start_time||'','time')}
 <label class="wide">Anexo · PDF, Word, Excel, JPG ou PNG · até 1 MB<input type="file" name="attachment" accept=".pdf,.docx,.xlsx,.jpg,.jpeg,.png"></label>
 </div><p id="note-error" class="error" role="alert"></p><div class="actions"><button type="button" data-action="close">Cancelar</button><button>Salvar</button><button value="schedule">Salvar e agendar</button></div></form>`);
 const form=$('#note-editor'),f=form.elements;
 f.preset.value=custom?'other':title;
 f.preset.onchange=()=>{f.custom.required=f.preset.value==='other';$('#custom-title').hidden=!f.custom.required};
 f.preset.onchange();f.activity_date.required=true;
 form.onsubmit=async e=>{
  e.preventDefault();if(form.dataset.busy)return;
  const err=$('#note-error');err.textContent='';
  const schedule=e.submitter?.value==='schedule';
  if((schedule||f.status.value==='Agendado'||f.start_time.value)&&!f.due_date.value){err.textContent='Informe a data do agendamento.';f.due_date.focus();return}
  const values={title:f.preset.value==='other'?f.custom.value.trim():f.preset.value,status:schedule?'Agendado':f.status.value,body:f.body.value,due_date:f.due_date.value};
  if(!values.title){err.textContent='Informe o título.';return}
  const operation={contact_method:f.contact_method.value,contact_id:f.contact_id.value,activity_date:f.activity_date.value,start_time:f.start_time.value};
  if(!op.assignee_id||schedule)operation.assignee_id=user.id;
  const payload=data.id?{original:{},original_operation:{},operation:{}}:{...values,operation,company_id:id};
  if(data.id){
   for(const [k,v] of Object.entries(values))if(v!==(data[k]||'')){payload[k]=v;payload.original[k]=data[k]||''}
   for(const [k,v] of Object.entries(operation))if(v!==(op[k]||'')){payload.operation[k]=v;payload.original_operation[k]=op[k]||''}
   if(!Object.keys(payload.operation).length)delete payload.operation;
  }
  form.dataset.busy='1';const file=f.attachment.files[0];const dialog=$('#modal');
  const prevent=event=>event.preventDefault();dialog.addEventListener('cancel',prevent);
  const controls=[...form.querySelectorAll('button'),$('#close-modal')];controls.forEach(el=>el.disabled=true);
  try{
   if(file){
    if(file.size>1048576||!file.size)throw Error('Escolha um arquivo de até 1 MB.');
    const content=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=()=>reject(Error('Falha ao ler o anexo.'));reader.readAsDataURL(file)});
    payload.attachment={filename:file.name,content};
   }
   if(base!==area||!form.isConnected||!dialog.open)return;
   await api('records',{kind:'notes',...(data.id?{id:data.id}:{})},payload,data.id?'PATCH':'POST');
   dialog.close();notice('Relato salvo.');
   if(view==='companies'&&current?.id===id){
    await Promise.all([loadCompanyHistory(id),...($('#history-modal')?.open?[loadCompanyHistory(id,historyOffset,true)]:[])]).catch(()=>notice('Salvo. Atualize a ficha para rever a lista.'));
   }else await render();
  }catch(error){err.textContent=error.message}
  finally{dialog.removeEventListener('cancel',prevent);controls.forEach(el=>el.disabled=false);delete form.dataset.busy}
 };
}
document.addEventListener('click',async e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.allNotes!==undefined)historyPopup();
 if(b.dataset.historyClose!==undefined)$('#history-modal').close();
 if(b.dataset.noteEdit){
  const id=current?.id,area=base,seq=++recordOpenSequence;
  try{const data=await api('records',{kind:'notes',id:b.dataset.noteEdit});if(seq===recordOpenSequence&&area===base&&view==='companies'&&current?.id===id)await noteEditor(data,id)}
  catch(err){notice(err.message)}
 }
});


function editEntity(data={},kind=view,companyId=''){form(data.id?'Editar cadastro':kind==='companies'?'Nova Empresa':'Novo Contato',(kind==='companies'?'<label>Responsável<input readonly value="'+esc(user.name)+'"></label>':'')+entityFields[kind].map(([k,l])=>field(k,l,data[k]||'')).join(''),async values=>{if(!data.id){if(companyId)values.company_id=companyId;return api(kind,{},values,'POST');}const patch={};const original={};for(const [k] of entityFields[kind])if(values[k]!==(data[k]??'')){patch[k]=values[k];original[k]=data[k]??'';}if(Object.keys(original).length)patch.original=original;await api(kind,{id:data.id},patch,'PATCH');},kind==='contacts'&&!data.id&&companyId&&current?.id===companyId?linkedContactSaved(current,base,renderSequence):null);}
let productFocus='',productSearch='',productData=null;
const productArt={
 jarvis:'M4 4h16v11H9l-5 5z M8 8h8M8 11h5',
 valor:'M3 4h18v16H3zM6 8h12M6 12h4v4H6zM14 12h4m-4 4h4',
 brasil:'M2 12a10 10 0 1 0 20 0 10 10 0 1 0-20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20',
 comunicacao:'M3 5h13v10H8l-5 4zM19 9h2v12l-4-3h-6',
 midia:'M3 4h18v13H3zM9 21h6M10 8l5 3-5 3z',
 publicidade:'M3 10h4L19 4v15L7 14H3zM7 14l2 6h4l-2-5',
 noticias:'M4 4h13v16H4zM17 8h4v12h-4M8 8h5M8 12h5M8 16h3',
 conteudos:'M3 21l2-6L17 3l4 4L9 19zM14 6l4 4M13 21h8',
 infoprodutos:'M2 5q5-2 10 1 5-3 10-1v14q-5-2-10 1-5-3-10-1zM12 6v14',
 tecnologia:'M6 6h12v12H6zM9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4M10 10h4v4h-4z',
 automacao:'M4 11a8 8 0 0 1 14-5l2 3m-5 0h5V4M20 13A8 8 0 0 1 6 18l-2-3m5 0H4v5',
 ia:'M12 2q0 10 10 10-10 0-10 10 0-10-10-10 10 0 10-10M19 2v5m-2.5-2.5h5',
 web:'M2 4h20v16H2zM2 9h20M9 12l-3 3 3 2m6-5 3 3-3 2',
 sistemas:'M12 2l10 5-10 5L2 7zM2 12l10 5 10-5M2 17l10 5 10-5',
 lojas:'M3 8h18l-1 13H4zM8 10V6a4 4 0 0 1 8 0v4',
 saude:'M9 3h6v6h6v6h-6v6H9v-6H3V9h6z',
 protecao:'M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM8 12l3 3 5-6',
 rc:'M12 3v17M6 20h12M3 6h18M6 6l-4 8q4 4 8 0zM18 6l-4 8q4 4 8 0z',
 negocios:'M3 7h18v14H3zM8 7V3h8v4M3 12q9 4 18 0M12 13v3',
 obras:'M3 21h18M5 21V4h10v17M15 10h5v11M8 8h1m3 0h.2M8 12h1m3 0h.2M8 16h1m3 0h.2',
 consultoria:'M3 20h18M5 16v-4m6 4V9m6 7V6M3 8l6-4 4 1 7-3',
 other:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'
};
function productIcon(k){return '<svg viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(productArt[k]||productArt.other)+'"/></svg>'}
function drawCatalog(){
 const panel=$('#product-grid'),match=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 const items=productData.items.filter(p=>match(p.title).includes(match(productSearch.trim())));
 const sections=[['Destaques',['jarvis','valor','brasil']],['Comunicação e mídia',['comunicacao','midia','publicidade','noticias','conteudos','infoprodutos']],['Tecnologia',['tecnologia','automacao','ia','web','sistemas','lojas']],['Lions',['saude','protecao','rc']],['Negócios',['negocios','obras','consultoria']],['Outros produtos da área',['other']]];
 panel.innerHTML=sections.map(([label,keys],i)=>{
  const cards=items.filter(p=>keys.includes(p.key)).map(p=>'<button type="button" class="pc-card" data-product="'+esc(p.id)+'"><span class="pc-icon">'+productIcon(p.key)+'</span><span><b>'+esc(p.title)+'</b>'+(i===0?'<small>'+num(p.proposals)+' propostas · '+num(p.opportunities)+' oportunidades</small>':'')+'</span><span class="pc-arrow" aria-hidden="true">›</span></button>');
  return cards.length?'<section class="pc-set pc-'+i+'"><h3>'+label+'</h3><div>'+cards.join('')+'</div></section>':''
 }).join('')||'<p>Nenhum produto encontrado.</p>';
}
async function productPanel(request){
 const d=await api('product_catalog',{product:productFocus});
 if(request!==renderSequence)return;
 productData=d;
 const head=title(names.products)+'<div class="pc">';
 const p=d.items.find(r=>r.id===productFocus);
 if(!p){
  productFocus='';
  $('#content').innerHTML=head+'<div class="pc-top"><strong>Grupo Terrasan</strong><input type="search" id="product-query" aria-label="Buscar produto" placeholder="Buscar produto" value="'+esc(productSearch)+'">'+(writable()?'<button data-action="new-record">Novo produto</button>':'')+'</div><div id="product-grid"></div></div>';
  $('#product-query').oninput=e=>{productSearch=e.target.value;drawCatalog()};drawCatalog();return;
 }
 const controls=writable()?'<button data-sale="proposals">Nova proposta</button><button data-sale="opportunities">Nova oportunidade</button><button data-record="'+esc(p.id)+'" data-kind="products">Ficha do produto</button>':'';
 const metrics=[['Clientes',num(p.clients)],['Propostas',num(p.proposals)],['Oportunidades',num(p.opportunities)],['Valor contratado',money(p.contracted)]];
 const linked=d.linked.map(r=>'<tr><td>'+esc(r.company_name||'—')+'</td><td><button class="link" data-record="'+esc(r.id)+'" data-kind="'+esc(r.kind)+'">'+esc(r.title)+'</button></td><td>'+esc(r.kind==='proposals'?'Proposta':'Oportunidade')+'</td><td>'+esc(r.status)+'</td><td>'+esc(r.kind==='proposals'?money(r.amount):'—')+'</td></tr>');
 $('#content').innerHTML=head+'<div class="pc-top"><button data-catalog="back">‹ Todos os produtos</button>'+controls+'</div><h2>'+productIcon(p.key)+esc(p.title)+'</h2><p>'+esc(p.body||'')+'</p><div class="pc-metrics">'+metrics.map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('')+'</div><p class="muted">Clientes com contratação nesta área. O valor soma as propostas contratadas vinculadas ao produto.</p>'+(linked.length?table(['Empresa','Registro','Tipo','Situação','Valor'],linked):'<p class="body-pad">Nenhuma proposta ou oportunidade vinculada nesta área.</p>')+'</div>';
}

async function listRecords(request){if(view==='tasks'&&agendaMode==='calendar')return await showAgendaCalendar(request);const d=await api('records',{kind:view,q:search,offset,...recordFilters,...(view==='tasks'?{agenda:'1'}:{})});if(request!==renderSequence)return;records=d.items;offset=d.offset;const showAmount=['products','proposals'].includes(view);$('#content').innerHTML=title(view==='tasks'?agendaTitle():names[view])+(view==='tasks'?agendaShortcuts():'')+`<div class="toolbar record-tools">${view==="tasks"?'<button data-agenda="all">Todos</button><button data-agenda-view="calendar">Calendário</button>':''}${view==='tasks'?'':'<button type="button" data-expand="record-filter">Buscar</button>'}${view==='proposals'?'<button data-view="pipeline">Pipe-Line</button>':''}${returnTo?'<button data-action="back">Voltar à empresa</button>':''}${writable()?`<button data-action="new-record">${({products:"Novo",tickets:"Novo Chamado",tasks:"Nova tarefa"})[view]||"Novo registro"}</button>`:''}${view==='tickets'&&master()?'<button type="button" data-op="tickets-by-owner">Chamados por responsável (Master)</button>':''}<form id="record-filter" ${view==="tasks"||(!search&&!Object.keys(recordFilters).length)?"hidden":""}><input name="q" aria-label="Buscar no título" placeholder="Buscar no título" value="${esc(search)}">${recordFilterFields()}<button type="button" data-op="filter-operator" ${view==="tasks"?"hidden":""}>${recordFilters.assignee_id?'Responsável selecionado':'Todos os responsáveis'}</button><button type="button" data-op="export-page" ${view==="tasks"?"hidden":""}>Exportar esta página</button><button>Buscar</button><button type="button" data-action="clear">Limpar</button></form></div>`+(view==='tasks'&&!records.length?'<p class="body-pad muted">Nenhum compromisso para os filtros selecionados.</p>':table(['Título','Empresa',...(view==='tasks'?['Contato','Telefone']:[]),'Responsável','Situação','Prazo',...(showAmount?['Valor']:[])],records.map(r=>`<tr><td>${view==='tasks'&&r.company_id?`<button class="link" data-agenda-company="${esc(r.company_id)}">${esc(r.title)}</button> <button data-record="${esc(r.id)}" data-kind="${esc(r.kind)}">Detalhes</button>`:`<button class="link" data-record="${esc(r.id)}" data-kind="${esc(r.kind||view)}">${esc(r.title)}</button>`}</td><td>${r.company_id?`<button class="link" ${view==='tasks'?'data-agenda-company':'data-linked="companies" data-linked-id'}="${esc(r.company_id)}">${esc(r.company_name||r.company_id)}</button>`:'—'}</td>${view==='tasks'?`<td>${esc(r.contact_name||'—')}</td><td>${esc(r.phone||'—')}</td>`:''}<td>${esc(r.assignee_name||'—')}</td><td>${esc(r.status)}</td><td>${esc(r.due_date||'—')} ${esc(r.operation?.start_time||'')}</td>${showAmount?`<td>${r.kind==='products'&&r.status==='Importado'&&!Number(r.amount)?'Não informado':money(r.amount)}</td>`:''}</tr>`))+paginationControls(d));$('#record-filter').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);search=f.get('q');readRecordFilters(f);if(view==='tasks'){agendaLabel='Período definido';if(recordFilters.status)delete recordFilters.only_open;}offset=0;render();};}
function editRecord(data={},kind=view,companyId=''){if(!writable()){modal(data.title,`<div class="body-pad prewrap">${esc(data.body)}<p>${esc(data.status)}</p></div>`);return;}const due=String(data.due_date||'').replace(/^(\d{2})\/(\d{2})\/(\d{4})$/,'$3-$2-$1');const op=data.operation||{};const baselineOp={assignee_id:'',contact_id:'',product_id:''};const opDefaults={priority:'Normal',activity_date:localDay()};form(data.id?'Editar registro':'Novo registro',field('title','Título',data.title)+statusField(data.status)+field('due_date','Prazo',due,'date')+(['products','proposals'].includes(kind)?field('amount','Valor (R$)',data.amount||'0','number').replace('type="number"','type="number" min="0" step="0.01"'):'')+companyPicker(data.company_id||companyId,data.company_name||'')+operationFields(op,kind)+`<label class="wide">Descrição<textarea name="body" rows="6">${esc(data.body)}</textarea></label>`,async values=>{if(!data.id){if(op.product_id&&!values.op_product_id)throw Error('Selecione o produto antes de salvar.');values.operation=Object.fromEntries(operationKeys.map(k=>[k,values['op_'+k]||'']));await api('records',{kind},values,'POST');return;}const patch={};const original={};if(values.title!==(data.title??'')){patch.title=values.title;original.title=data.title??'';}if(values.status!==(data.status||'Aberto')){patch.status=values.status;original.status=data.status||'Aberto';}if(values.due_date!==due){patch.due_date=values.due_date;original.due_date=due;}if(['products','proposals'].includes(kind)&&Number(values.amount||0)!==Number(data.amount||0)){patch.amount=values.amount;original.amount=data.amount||0;}const baseCompany=data.company_id||companyId||'';if((values.company_id||'')!==baseCompany){patch.company_id=values.company_id;original.company_id=baseCompany;}if((values.body??'')!==(data.body??'')){patch.body=values.body;original.body=data.body??'';}const renderedOpKeys=new Set(['assignee_id','contact_id','priority',...(kind==='notes'?['contact_method','activity_date']:[]),...(kind==='tasks'?['start_time']:[]),...(kind==='support'?['canal']:[]),...(['proposals','opportunities'].includes(kind)?['product_id','stage','temperature','decision_date','probability','quantity','unit_price','competitor']:[])]);const opPatch={};const originalOperation={};for(const k of operationKeys){if(!renderedOpKeys.has(k))continue;const v=values['op_'+k]||'';const base=k in baselineOp?baselineOp[k]:(op[k]||opDefaults[k]||'');const changed=['probability','quantity','unit_price'].includes(k)?Number(v||0)!==Number(base||0):v!==base;if(changed){opPatch[k]=v;originalOperation[k]=base;}}if(Object.keys(opPatch).length){patch.operation=opPatch;patch.original_operation=originalOperation;}if(Object.keys(original).length)patch.original=original;await api('records',{id:data.id},patch,'PATCH');});loadOperationOptions(op,kind).then(()=>{baselineOp.assignee_id=$('#editor [name=op_assignee_id]')?.value||'';baselineOp.product_id=$('#editor [name=op_product_id]')?.value||'';baselineOp.contact_id=$('#editor [name=op_contact_id]')?.value||'';});}
async function openRecord(id,kind=view){const request=renderSequence,serial=++recordOpenSequence,requestedBase=base;const data=await api('records',{kind,id});if(request!==renderSequence||serial!==recordOpenSequence||base!==requestedBase)return;currentRecord=data;const source=data.source_details;const fields=source?.fields?.filter(f=>f.value)||[];modal(data.title,`<div class="body-pad"><p><strong>${esc(data.status)}</strong>${data.company_id?` · <button class="link" data-linked="companies" data-linked-id="${esc(data.company_id)}">${esc(data.company_name||data.company_id)}</button>`:''}</p>${operationSummary(data.operation,data.operation_labels)}${fields.length?`<dl class="detail-grid">${fields.map(f=>`<dt>${esc(f.label)}</dt><dd class="prewrap">${esc(f.value)}</dd>`).join('')}</dl>`:''}${source?.contacts?.length?'<h3>Contatos vinculados</h3>'+source.contacts.map(c=>`<p><button class="link" data-linked="contacts" data-linked-id="${esc(c.id)}">${esc(c.name)}</button> ${esc(c.role)}</p>`).join(''):''}${kind==='proposals'&&source?.full_detail_complete===false?'<p class="muted">'+(source?'Dados do relatório preservados. Anexos e informações exclusivas da ficha ainda estão em migração.':'Os detalhes desta proposta ainda estão sendo recuperados.')+'</p>':''}<details ${kind==='proposals'?'':'open'}><summary>Dados do registro</summary><div class="prewrap">${esc(data.body)}</div></details></div><div class="actions"><button data-action="close">Fechar</button>${kind==='notes'?`<button data-doc-kind="notes" data-parent="${esc(data.id)}">Anexos do relato</button>`:''}${kind==='proposals'?`<button data-doc-kind="proposals" data-parent="${esc(data.id)}">Anexos da proposta</button>`:''}${writable()?'<button data-edit-record="true">Editar registro</button><button data-record-state="Concluído">Concluir</button><button data-record-state="Aberto">Reabrir</button><button data-record-state="Arquivado">Arquivar</button>':''}</div>`);}
function chooseArea(){modal('Escolher área de trabalho',`<div class="body-pad">${Object.entries(bases).map(([k,n])=>`<button data-base="${k}">${n}</button>`).join(' ')}<p class="muted">Troque de área sem sair do CRM. Responsáveis e atividades ficam separados por operação. Os acervos preservam a origem dos dados.</p></div>`);}
const ROLE_LABELS={reader:'Consulta',editor:'Editor (registros da área)',admin:'Master — todas as áreas'};
function roleHelp(){return '<p class="wide muted role-help">Consulta: só visualiza. Editor: cria e edita relatos, tarefas, propostas e demais registros da área, mas não edita a ficha de empresas/contatos (cadastro compartilhado entre áreas) nem mescla cadastros — isso é só do Master. Master: acesso completo nesta área, inclusive cadastro de empresas/contatos e mesclagem.</p>';}
function newUser(){form('Novo usuário',field('name','Nome')+field('login','Login')+field('password','Senha inicial (mínimo 14 caracteres)','','password')+`<label>Perfil<select name="role">${['reader','editor','admin'].map(k=>`<option value="${k}">${ROLE_LABELS[k]}</option>`).join('')}</select></label>`+roleHelp()+Object.entries(bases).map(([k,n])=>`<label>${n}<select name="base_${k}"><option value="no">Não permitir</option><option value="yes">Permitir</option></select></label>`).join(''),async v=>{v.bases=Object.keys(bases).filter(b=>v['base_'+b]==='yes');await api('users',{},v);});}
function editUser(row){const allowed=typeof row.bases==='string'?JSON.parse(row.bases):row.bases;form('Permissões · '+row.name,`<label>Perfil<select name="role">${['reader','editor','admin'].map(k=>`<option value="${k}" ${row.role===k?'selected':''}>${ROLE_LABELS[k]}</option>`).join('')}</select></label><label>Situação<select name="active"><option value="true" ${row.active?'selected':''}>Ativo</option><option value="false" ${!row.active?'selected':''}>Inativo</option></select></label>`+roleHelp()+Object.entries(bases).map(([k,n])=>`<label>${esc(n)}<select name="base_${k}"><option value="no">Não permitir</option><option value="yes" ${allowed.includes(k)?'selected':''}>Permitir</option></select></label>`).join(''),async v=>{await api('users',{}, {id:row.id,role:v.role,active:v.active==='true',bases:Object.keys(bases).filter(k=>v['base_'+k]==='yes')},'PATCH');});}
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;try{
 if(b.dataset.expand){const form=document.getElementById(b.dataset.expand);form.hidden=b.dataset.period?false:!form.hidden;
 if(b.dataset.period){form.elements.from.value='';form.elements.to.value='';form.elements.date_field.value='due_date';form.elements.only_open.value=''}if(form.id==="record-filter"&&view==="tasks")form.closest(".record-tools").classList.toggle("expanded",!form.hidden);if(!form.hidden)form.querySelector(b.dataset.period?'input[name=from]':'input[name=q]')?.focus();return}
 if(b.dataset.print!==undefined){window.print();return}
 if(b.dataset.letter!==undefined){contactLetter=b.dataset.letter;unlinkedOnly=false;search='';offset=0;await render();return}
 if(b.dataset.scope){companyScope=b.dataset.scope;offset=0;await render();return}
 if(b.dataset.product||b.dataset.catalog){productFocus=b.dataset.product||'';await render();return}
 if(b.dataset.sale&&productFocus){editRecord({operation:{product_id:productFocus}},b.dataset.sale);return}
 if(b.dataset.view){productFocus='';productSearch='';companyScope='clean';contactLetter='';agendaReturn=null;agendaMode='list';groupFilterName='';returnTo=null;listScroll=null;view=b.dataset.view;offset=0;search='';stateFilter='';unlinkedOnly=false;ownerFilter='';recordFilters={};current=null;if(view==='tasks')openAgenda();if(b.dataset.channel)recordFilters.canal=b.dataset.channel;await render();}
 if(b.dataset.id){listScroll=window.scrollY;await detail(b.dataset.id);}
 if(b.dataset.agendaCompany){agendaReturn={offset,search,filters:{...recordFilters},scroll:window.scrollY,label:agendaLabel};returnTo=null;view='companies';buildMenu();await detail(b.dataset.agendaCompany);return}
 if(b.dataset.linked){$('#history-modal')?.close();$('#modal').close();if(current&&!returnTo)returnTo={view,id:current.id,scroll:window.scrollY};view=b.dataset.linked;buildMenu();await detail(b.dataset.linkedId);}
 if(b.dataset.pickCompany){$('#editor [name=company_id]').value=b.dataset.pickCompany;$('#company-selected').textContent=b.textContent;$('#company-results').innerHTML='';if($('#editor [name=op_contact_id]'))await loadContactOptions(b.dataset.pickCompany,'');}
 if(b.dataset.related){agendaMode='list';agendaLabel='';if(current)returnTo={view:'companies',id:current.id,scroll:window.scrollY};recordFilters={company_id:current.id};view=b.dataset.related;search='';offset=0;await render();}
 if(b.dataset.user)editUser(userRows.find(r=>r.id===b.dataset.user));
 if(b.dataset.record)await openRecord(b.dataset.record,b.dataset.kind||view);
 if(b.dataset.editRecord&&currentRecord){if(currentRecord.kind==='notes'&&currentRecord.company_id)await noteEditor(currentRecord);else editRecord(currentRecord,currentRecord.kind);}
 if(b.dataset.historyOffset!==undefined)await loadCompanyHistory(current.id,Number(b.dataset.historyOffset));
 if(b.dataset.base){productFocus='';productSearch='';companyScope='clean';contactLetter='';agendaReturn=null;base=b.dataset.base;try{localStorage.setItem('jarvis.area.'+user.id,base)}catch{}offset=0;search='';stateFilter='';unlinkedOnly=false;ownerFilter='';openAgenda();current=null;agendaMode='list';groupFilterName='';returnTo=null;listScroll=null;$('#modal').close();await render();}
 const a=b.dataset.action;if(a==='prev'){offset=Math.max(0,offset-50);await render();}if(a==='next'){offset+=50;await render();}if(a==='retry')await render();if(a==='back'){if(agendaReturn&&!returnTo&&view==='companies'){const a=agendaReturn;agendaReturn=null;current=null;view='tasks';recordFilters=a.filters;offset=a.offset;search=a.search;agendaLabel=a.label;await render();window.scrollTo(0,a.scroll);return}if(returnTo){const to=returnTo;returnTo=null;view=to.view;buildMenu();await detail(to.id);if(view===to.view&&current?.id===to.id)window.scrollTo(0,to.scroll||0);}else{const toScroll=listScroll;listScroll=null;const expectedView=view;await render();if(view===expectedView)window.scrollTo(0,toScroll||0);}}if(a==='clear'){contactLetter='';search='';stateFilter='';unlinkedOnly=false;ownerFilter='';recordFilters={};reportView='geral';offset=0;await render();}if(a==='new-entity')editEntity();if(a==='edit-entity')editEntity(current);if(a==='add-contact')editEntity({},'contacts',current.id);if(a==='add-note')await noteEditor({},current.id);if(a==='new-record')editRecord({},view,recordFilters.company_id||'');if(a==='find-company')await findCompany();if(a==='export-report')exportReport();if(a==='new-user')newUser();if(a==='area')chooseArea();if(a==='close')$('#modal').close();
 }catch(err){notice(err.message);}});
$('#login-form').onsubmit=async e=>{e.preventDefault();const b=e.submitter;b.disabled=true;$('#login-status').textContent='Entrando…';try{await api('login',{},Object.fromEntries(new FormData(e.target)));e.target.reset();$('#login-status').textContent='';await boot();}catch(err){$('#login-status').textContent=err.message;}finally{b.disabled=false;}};
$('#logout').onclick=async()=>{try{await api('logout',{},{});showLogin();}catch(e){notice(e.message);}};
$('#change-area').onclick=chooseArea;$('#close-modal').onclick=()=>$('#modal').close();
$('#global-search').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);agendaReturn=null;returnTo=null;current=null;contactLetter='';view=f.get('type');search=f.get('q');recordFilters={};stateFilter='';unlinkedOnly=false;ownerFilter='';offset=0;render();};

function supportChannelOptions(areaKey){const rdo=['marketing_online','sucesso_cliente','lojas_marketplace'];const cm=[...rdo,'rede_obras','construcompras','construmanager','facilities','construpoint'];if(rdo.includes(areaKey))return['CM','RDO'];if(cm.includes(areaKey))return['CM'];return[];}
function recordFilterFields(){return `${view==='support'?`<label>Canal<select name="canal"><option value="" ${!recordFilters.canal?'selected':''}>Todos</option>${supportChannelOptions(base).map(v=>`<option value="${v}" ${recordFilters.canal===v?'selected':''}>${v}</option>`).join('')}</select></label>`:''}<input type="hidden" name="native_only" value="${esc(recordFilters.native_only||'')}"><input type="hidden" name="stage" value="${esc(recordFilters.stage||'')}"><input type="hidden" name="temperature" value="${esc(recordFilters.temperature||'')}"><input type="hidden" name="assignee_id" value="${esc(recordFilters.assignee_id||'')}"><input type="hidden" name="only_open" value="${esc(recordFilters.only_open||'')}"><input name="status" aria-label="Situação" placeholder="Situação exata" value="${esc(recordFilters.status||'')}"><label>Data de <select name="date_field"><option value="updated_at" ${recordFilters.date_field!=='due_date'?'selected':''}>Registro / alteração</option><option value="due_date" ${recordFilters.date_field==='due_date'?'selected':''}>Prazo</option><option value="decision_date" ${recordFilters.date_field==='decision_date'?'selected':''}>Decisão comercial</option></select></label><label>De <input name="from" type="date" value="${esc(recordFilters.from||'')}"></label><label>Até <input name="to" type="date" value="${esc(recordFilters.to||'')}"></label>${recordFilters.company_id?`<input type="hidden" name="company_id" value="${esc(recordFilters.company_id)}"><span>Empresa ${esc(recordFilters.company_id)}</span>`:''}`;}
function readRecordFilters(f){recordFilters=Object.fromEntries(['status','date_field','from','to','company_id','assignee_id','only_open','stage','temperature','native_only','canal'].map(k=>[k,f.get(k)||'']).filter(([,v])=>v));}
const REPORT_VIEWS=[['geral','Geral (tipo e situação)'],['relatos_por_dia','Relatos por dia'],['empresas_sem_relatos','Empresas sem relatos'],['contatos_com_propostas','Contatos de empresas com propostas'],['descartados','Descartados']];
async function showReports(request){const paginated=['empresas_sem_relatos','contatos_com_propostas'].includes(reportView);const d=await api('reports',{...recordFilters,view:reportView,...(paginated?{offset}:{})});if(request!==renderSequence)return;reportRows=d.items;if(paginated)offset=d.offset;
 let body,note;
 if(reportView==='relatos_por_dia'){body=table(['Dia','Relatos'],d.items.map(r=>`<tr><td>${esc(r.day)}</td><td>${num(r.total)}</td></tr>`));}
 else if(reportView==='empresas_sem_relatos'){body=table(['Empresa','Cidade / UF'],d.items.map(r=>`<tr><td><button class="link" data-linked="companies" data-linked-id="${esc(r.id)}">${esc(r.name||'Nome não informado')}</button></td><td>${esc([r.city,r.state].filter(Boolean).join(' / ')||'—')}</td></tr>`))+paginationControls(d);note='Esta visão sempre considera toda a área atual (empresas visíveis sem nenhum relato registrado), sem filtro de período, situação ou responsável.';}
 else if(reportView==='contatos_com_propostas'){body=table(['Nome','Cargo','Telefone','E-mail'],d.items.map(r=>`<tr><td><button class="link" data-linked="contacts" data-linked-id="${esc(r.id)}">${esc(r.name||'Nome não informado')}</button></td><td>${esc(r.role)||'—'}</td><td>${esc(r.phone)||'—'}</td><td>${esc(r.email)||'—'}</td></tr>`))+paginationControls(d);note='Esta visão sempre considera toda a área atual (contatos vinculados a uma empresa que tem ao menos uma proposta -- o vínculo é com a empresa, não com a proposta diretamente), sem filtro de período, situação ou responsável.';}
 else{body=table(['Tipo','Situação','Quantidade','Valor das propostas'],d.items.map(r=>`<tr><td>${esc(names[r.kind]||r.kind)}</td><td>${esc(r.status)}</td><td>${num(r.total)}</td><td>${r.kind==='proposals'?money(r.proposal_amount):'—'}</td></tr>`));if(reportView==='descartados')note='Nesta visão, a situação é sempre "Descartado"; o campo Situação abaixo é ignorado.';}
 const showFilters=!paginated;
 $('#content').innerHTML=title('Relatórios')+`<form id="report-filter" class="toolbar"><label>Visão <select name="report_view">${REPORT_VIEWS.map(([k,l])=>`<option value="${k}" ${reportView===k?'selected':''}>${esc(l)}</option>`).join('')}</select></label>${showFilters?recordFilterFields():''}${showFilters?`<button type="button" data-op="filter-operator">${recordFilters.assignee_id?'Responsável selecionado':'Todos os responsáveis'}</button>`:''}<button>Aplicar</button><button type="button" data-action="clear">Limpar</button><button type="button" data-action="export-report">Exportar CSV</button></form><p class="body-pad muted">${esc(note||'Dados carregados nesta área. O período usa a data do registro/última alteração ou o prazo, conforme o filtro. Valores somados apenas nas propostas, conforme o cadastro; não representam faturamento.')}</p>`+body;
 $('#report-filter').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);reportView=f.get('report_view')||'geral';readRecordFilters(f);offset=0;render();};
}
function csvCell(v){let text=String(v??'');if(/^[\s]*[=+@-]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';}
function exportReport(){let rows;
 if(reportView==='relatos_por_dia')rows=[['Área','Dia','Relatos'],...reportRows.map(r=>[bases[base],r.day,r.total])];
 else if(reportView==='empresas_sem_relatos')rows=[['Área','Empresa','Cidade','UF'],...reportRows.map(r=>[bases[base],r.name||'',r.city||'',r.state||''])];
 else if(reportView==='contatos_com_propostas')rows=[['Área','Nome','Cargo','Telefone','E-mail'],...reportRows.map(r=>[bases[base],r.name||'',r.role||'',r.phone||'',r.email||''])];
 else rows=[['Área','Tipo','Situação','Quantidade','Valor das propostas'],...reportRows.map(r=>[bases[base],names[r.kind]||r.kind,r.status,r.total,r.kind==='proposals'?r.proposal_amount:''])];
 const url=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(r=>r.map(csvCell).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='jarvis-relatorio-'+base+'-'+reportView+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function companyPicker(id='',name=''){return `<label class="wide">Empresa vinculada<input type="hidden" name="company_id" value="${esc(id)}"><button type="button" data-op="clear-company">Remover vínculo</button><span id="company-selected">${esc(name|| (id?'Empresa '+id:'Sem empresa vinculada'))}</span></label><label class="wide">Localizar empresa por nome, razão social ou CNPJ<input id="company-search" autocomplete="off"><button type="button" data-action="find-company">Buscar empresa</button><span id="company-results"></span></label>`;}
async function findCompany(){const input=$('#company-search'),result=$('#company-results'),dialog=$('#editor'),selectedBase=base;if(!input.value.trim()){result.textContent='Informe o nome, parte do nome ou CNPJ.';return;}const q=input.value.trim();result.textContent='Buscando…';const d=await api('companies',{q});if(base!==selectedBase||$('#editor')!==dialog||$('#company-search')?.value.trim()!==q)return;result.innerHTML=d.items.map(c=>`<button type="button" data-pick-company="${esc(c.id)}">${esc(c.name||c.legal_name||c.id)} · ${esc(c.city||'')} / ${esc(c.state||'')} · ${esc(c.document||c.id)}</button>`).join('')||'Nenhuma empresa encontrada.';}

const operationKeys=['assignee_id','contact_id','product_id','priority','stage','probability','quantity','unit_price','start_time','competitor','contact_method','activity_date','temperature','decision_date','canal'];
Object.assign(names,{opportunities:'Oportunidades',competitors:'Concorrentes'});
const operationLabels={assignee_id:'Responsável',contact_id:'Contato da empresa',product_id:'Produto',priority:'Prioridade',stage:'Etapa',probability:'Chance (%)',quantity:'Quantidade',unit_price:'Preço unitário',start_time:'Horário',competitor:'Concorrente',contact_method:'Tipo de contato',activity_date:'Data do atendimento',temperature:'Temperatura',decision_date:'Data de decisão',canal:'Canal'};
const recordStatuses=['Aberto','Em andamento','Pendente','Agendado','Concluído','Cancelado','Arquivado','Contratado','Perdido','Descartado'];
function statusField(value){
 const options=new Set(recordStatuses);
 if(value)options.add(value);
 return '<label>Situação<select name="status" required>'+Array.from(options,v=>`<option ${v===(value||'Aberto')?'selected':''}>${esc(v)}</option>`).join('')+'</select></label>';
}
function selectField(name,label,options,value=''){return `<label>${esc(label)}<select name="${esc(name)}"><option value="">Não definido</option>${options.map(([id,text])=>`<option value="${esc(id)}" ${String(id)===String(value)?'selected':''}>${esc(text)}</option>`).join('')}</select></label>`;}
function operationFields(op,kind){return (kind==='notes'?selectField('op_contact_method','Tipo de contato',['WhatsApp','E-mail','Reunião online','Nenhum','Tel + E-mail','Telefonema','Visita'].map(v=>[v,v]),op.contact_method)+field('op_activity_date','Data do atendimento',op.activity_date||localDay(),'date'):'')+(kind==='support'&&supportChannelOptions(base).length?selectField('op_canal','Canal',supportChannelOptions(base).map(v=>[v,v]),op.canal):'')+selectField('op_assignee_id','Responsável',[],op.assignee_id)+selectField('op_contact_id','Contato da empresa',[],op.contact_id)+selectField('op_priority','Prioridade',['Baixa','Normal','Alta','Urgente'].map(x=>[x,x]),op.priority||'Normal')+(kind==='tasks'?field('op_start_time','Horário',op.start_time,'time'):'')+(['proposals','opportunities'].includes(kind)?selectField('op_product_id','Produto',[],op.product_id)+selectField('op_stage','Classificação comercial',Array.from(new Set(['Lead','Lead Qualificada','Oportunidade','Cliente','Ex-Cliente','HealthScore CCF','HealthScore RDO','NPS CCf','NPS RDO',op.stage].filter(Boolean))).map(v=>[v,v]),op.stage)+selectField('op_temperature','Temperatura',['Fria','Ignorada','Morna','Quente'].map(v=>[v,v]),op.temperature)+field('op_decision_date','Data de decisão',op.decision_date,'date')+field('op_probability','Probabilidade (%)',op.probability,'number')+field('op_quantity','Quantidade',op.quantity,'number')+field('op_unit_price','Preço unitário (R$)',op.unit_price,'number').replace('type="number"','type="number" step="0.01"')+field('op_competitor','Concorrente',op.competitor):'');}
function setOptions(name,items,selected){const el=$('#editor [name='+name+']');if(el)el.innerHTML='<option value="">Não definido</option>'+items.map(i=>`<option value="${esc(i.id)}" ${i.id===selected?'selected':''}>${esc(i.name||i.title)}</option>`).join('');}
async function loadOperationOptions(op,kind){const editor=$('#editor'),area=base;try{const [people,products]=await Promise.all([api('operators'),['proposals','opportunities'].includes(kind)?api('product_catalog',{options:1}):Promise.resolve({items:[]})]);if(editor!==$('#editor')||area!==base)return;setOptions('op_assignee_id',people.items,op.assignee_id);setOptions('op_product_id',products.items,op.product_id);await loadContactOptions($('#editor [name=company_id]').value,op.contact_id);}catch(e){if(editor===$('#editor'))$('#form-error').textContent=e.message;}}
async function loadContactOptions(id,selected){const editor=$('#editor'),area=base;setOptions('op_contact_id',[],'');if(!id)return;const company=await api('companies',{id});if(editor!==$('#editor')||area!==base||$('#editor [name=company_id]')?.value!==id)return;setOptions('op_contact_id',company.contacts||[],selected);}
function operationSummary(op,labels={}){if(!op)return '';const visible=['assignee_id','contact_id','product_id','priority','stage','probability','quantity','unit_price','start_time','competitor','contact_method','activity_date','temperature','decision_date','canal'];return '<dl class="detail-grid">'+visible.filter(k=>op[k]).map(k=>`<dt>${esc(operationLabels[k])}</dt><dd>${esc(labels[k]||op[k])}</dd>`).join('')+'</dl>';}
function showMarket(){$('#content').innerHTML=title('Mercado')+'<div class="toolbar"><button data-view="opportunities">Oportunidades</button><button data-view="competitors">Empresas Concorrentes</button></div><p class="body-pad">Registre oportunidades por empresa, acompanhe etapas e mantenha as informações dos concorrentes desta área.</p>';}
let groupsRows=[];
async function showGroups(request){const d=await api('groups');if(request!==renderSequence)return;groupsRows=d.items;$('#content').innerHTML=title('Grupos')+`<div class="toolbar">${master()?'<button data-op="new-group">Novo grupo</button>':''}</div><p class="body-pad muted">Grupos organizam as equipes desta área. As permissões de acesso são administradas em Usuários.</p>`+table(['Nome','Descrição','Integrantes','Situação'],d.items.map(g=>`<tr><td>${master()?`<button data-group="${esc(g.id)}">${esc(g.name)}</button>`:esc(g.name)}</td><td>${esc(g.description)}</td><td>${g.members.length}</td><td>${g.active?'Ativo':'Inativo'}</td></tr>`));}
async function editGroup(g={}){const area=base,request=renderSequence,d=await api('operators');if(area!==base||request!==renderSequence)return;form(g.id?'Editar grupo':'Novo grupo',field('name','Nome',g.name)+field('description','Descrição',g.description)+selectField('active','Situação',[['true','Ativo'],['false','Inativo']],String(g.active!==false&&g.active!==0))+d.items.map(u=>`<label>${esc(u.name)}<select name="member_${esc(u.id)}"><option value="no">Não incluir</option><option value="yes" ${(g.members||[]).includes(u.id)?'selected':''}>Incluir</option></select></label>`).join(''),async v=>{await api('groups',g.id?{id:g.id}:{},{name:v.name,description:v.description,active:v.active==='true',members:d.items.filter(u=>v['member_'+u.id]==='yes').map(u=>u.id)},g.id?'PATCH':'POST');});}
const MONTH_NAMES=['Janeiro','Fevereiro','Março','Abril','Maio','Junho','Julho','Agosto','Setembro','Outubro','Novembro','Dezembro'];
async function showProductivity(request){const d=await api('productivity',recordFilters);if(request!==renderSequence)return;const nowYear=Number(localDay().slice(0,4));const years=[];for(let y=nowYear+1;y>=nowYear-5;y--)years.push(y);
 $('#content').innerHTML=title('Produtividade')+`<form id="productivity-filter" class="toolbar"><label>Mês <select name="month_quick"><option value="">(ver De/Até)</option>${MONTH_NAMES.map((n,i)=>`<option value="${String(i+1).padStart(2,'0')}">${n}</option>`).join('')}</select></label><label>Ano <select name="year_quick"><option value="">—</option>${years.map(y=>`<option value="${y}">${y}</option>`).join('')}</select></label><label>De <input name="from" type="date" value="${esc(d.from)}"></label><label>Até <input name="to" type="date" value="${esc(d.to)}"></label><input type="hidden" name="assignee_id" value="${esc(recordFilters.assignee_id||'')}"><input type="hidden" name="group_id" value="${esc(recordFilters.group_id||'')}"><button type="button" data-op="filter-operator">${recordFilters.assignee_id?'Responsável selecionado':'Todos os responsáveis'}</button><button type="button" data-op="filter-team">${recordFilters.group_id?('Equipe: '+esc(groupFilterName||recordFilters.group_id)):'Todas as equipes'}</button><button>Listar</button><button type="button" data-print>Imprimir</button><button type="button" data-action="clear">Limpar</button></form><p class="body-pad muted">Mês/Ano preenchem De/Até automaticamente (ano sozinho = ano inteiro; mês sem ano usa o ano atual). Operação registrada no Jarvis. Propostas usam a data da última alteração; atendimentos usam a data informada no registro. As cargas históricas não entram nestas tabelas.</p><div class="section-title">Propostas por responsável e situação</div>`+table(['Responsável','Situação','Propostas','Valor'],(d.proposals||[]).map(r=>`<tr><td>${esc(r.name||'Não definido')}</td><td>${esc(r.status)}</td><td>${num(r.total)}</td><td>${money(r.amount)}</td></tr>`))+'<div class="section-title">Atendimentos por dia e tipo de contato</div>'+table(['Data','Responsável','Tipo','Atendimentos','Empresas distintas'],(d.contacts||[]).map(r=>`<tr><td>${esc(r.day)}</td><td>${esc(r.name||'Não definido')}</td><td>${esc(r.contact_method||'Não informado')}</td><td>${num(r.total)}</td><td>${num(r.companies)}</td></tr>`))+'<div class="section-title">Criações e alterações por operador</div>'+table(['Operador','Atividade','Ações'],d.items.map(r=>`<tr><td>${esc(r.name)}</td><td>${esc(names[r.kind]||r.kind)}</td><td>${num(r.total)}</td></tr>`));
 const applyMonthYear=()=>{const month=$('#productivity-filter [name="month_quick"]').value,year=$('#productivity-filter [name="year_quick"]').value;if(month&&year){const {from,to}=monthRange(year+'-'+month);$('#productivity-filter [name="from"]').value=from;$('#productivity-filter [name="to"]').value=to;}else if(!month&&year){$('#productivity-filter [name="from"]').value=year+'-01-01';$('#productivity-filter [name="to"]').value=year+'-12-31';}else if(month&&!year){const {from,to}=monthRange(nowYear+'-'+month);$('#productivity-filter [name="from"]').value=from;$('#productivity-filter [name="to"]').value=to;}};
 $('#productivity-filter [name="month_quick"]').onchange=applyMonthYear;$('#productivity-filter [name="year_quick"]').onchange=applyMonthYear;
 $('#productivity-filter').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);recordFilters=Object.fromEntries(['from','to','assignee_id','group_id'].map(k=>[k,f.get(k)||'']).filter(([,v])=>v));render();};
}
async function showAdminPanel(request){
 const [u,g]=await Promise.all([api('users'),api('groups')]);
 if(request!==renderSequence)return;
 const areaUsers={};
 for(const k of Object.keys(bases))areaUsers[k]={admin:0,editor:0,reader:0,active:0,inactive:0};
 for(const r of u.items){
  const allowed=r.role==='admin'?Object.keys(bases):(typeof r.bases==='string'?JSON.parse(r.bases):r.bases);
  for(const k of allowed){
   if(!areaUsers[k])continue;
   if(r.active)areaUsers[k][r.role]=(areaUsers[k][r.role]||0)+1;
   areaUsers[k][r.active?'active':'inactive']++;
  }
 }
 const roleTotals={admin:0,editor:0,reader:0};
 for(const r of u.items)roleTotals[r.role]=(roleTotals[r.role]||0)+1;
 const areaRows=Object.entries(bases).map(([k,n])=>{const a=areaUsers[k]||{admin:0,editor:0,reader:0,active:0,inactive:0};return `<tr><td>${esc(n)}</td><td>${num(a.active)}</td><td>${num(a.inactive)}</td><td>${num(a.admin)} master · ${num(a.editor)} editor · ${num(a.reader)} consulta</td></tr>`;});
 const teamRows=(g.items||[]).map(gr=>`<tr><td>${esc(gr.name)}</td><td>${num(gr.members.length)}</td><td>${gr.active?'Ativa':'Inativa'}</td></tr>`);
 $('#content').insertAdjacentHTML('beforeend',`<div class="section-title">Painel administrativo</div><p class="body-pad muted">Consulte as permissões por área e gerencie usuários e equipes.</p><div class="section-title">Visão de áreas</div>`+table(['Área','Usuários ativos','Usuários inativos','Perfis ativos'],areaRows)+`<div class="section-title">Perfis (todas as áreas)</div>`+table(['Perfil','Usuários'],[['admin','Master'],['editor','Editor'],['reader','Consulta']].map(([k,label])=>`<tr><td>${esc(label)}</td><td>${num(roleTotals[k]||0)}</td></tr>`))+`<div class="section-title">Equipes · ${esc(bases[base]||base)}</div><p class="body-pad muted">Mostrando as equipes da área selecionada no momento. Troque de área (acima) para ver as equipes de outra operação.</p>`+table(['Equipe','Integrantes','Situação'],teamRows)+`<div class="section-title">Atalhos de gestão</div><div class="toolbar"><button type="button" data-review-links>Revisar vínculos</button><button type="button" data-privacy="">Pedidos de privacidade</button><button type="button" data-duplicates="">Duplicidades por CNPJ</button><button type="button" data-view="users">Usuários</button><button type="button" data-view="groups">Gerenciar equipes</button></div>`);
}

function passwordForm(id=''){form(id?'Redefinir senha':'Alterar minha senha',(!id?field('current_password','Senha atual','','password'):'')+field('password','Nova senha (mínimo 14 caracteres)','','password')+field('confirmation','Confirmar nova senha','','password'),async v=>{if(v.password!==v.confirmation)throw Error('As senhas não conferem.');const result=await api('password',{}, {...v,...(id?{user_id:id}:{})});if(result.login_required){showLogin();$('#login-status').textContent='Senha alterada. Entre novamente.';}});}
function linkContact(){modal('Vincular contato existente',`<form id="contact-search" class="toolbar"><input name="q" required placeholder="Nome, parte do nome ou e-mail"><button>Buscar</button></form><div id="contact-results" class="body-pad"></div>`);const company=current.id,area=base;$('#contact-search').onsubmit=async e=>{e.preventDefault();const form=e.target;try{const d=await api('contacts',{q:new FormData(form).get('q')});if($('#contact-search')!==form||base!==area)return;$('#contact-results').innerHTML=d.items.map(p=>`<p><button data-link-contact="${esc(p.id)}" data-company="${esc(company)}">${esc(p.name)} · ${esc(p.email)}</button></p>`).join('')||'Nenhum contato encontrado.';}catch(e){notice(e.message);}};}
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;try{
 if(b.dataset.recordState&&currentRecord){const r=currentRecord;await api('records',{kind:r.kind,id:r.id},{status:b.dataset.recordState,original:{status:r.status}},'PATCH');$('#modal').close();if(view==='companies'&&current?.id===r.company_id&&r.kind==='notes'){await loadCompanyHistory(current.id);if($('#history-modal')?.open)await loadCompanyHistory(current.id,historyOffset,true)}else await render();notice('Situação atualizada.');}
 if(b.dataset.op==='password')passwordForm();
 if(b.dataset.resetPassword)passwordForm(b.dataset.resetPassword);
 if(b.dataset.op==='new-group')await editGroup();
 if(b.dataset.group)await editGroup(groupsRows.find(g=>g.id===b.dataset.group));
 if(b.dataset.op==='link-contact')linkContact();
 if(b.dataset.op==='clear-company'){$('#editor [name=company_id]').value='';$('#company-selected').textContent='Sem empresa vinculada';setOptions('op_contact_id',[],'');}
 if(b.dataset.linkContact){await api('contact_link',{}, {company_id:b.dataset.company,contact_id:b.dataset.linkContact});$('#modal').close();await detail(b.dataset.company);notice('Contato vinculado.');}
 if(b.dataset.unlinkContact){const company=current.id,contact=b.dataset.unlinkContact;modal('Desvincular contato',`<p class="body-pad">O contato continuará cadastrado. Apenas o vínculo com esta empresa será removido.</p><div class="actions"><button data-action="close">Cancelar</button><button data-confirm-unlink="${esc(contact)}" data-company="${esc(company)}">Desvincular</button></div>`);}
 if(b.dataset.confirmUnlink){await api('contact_link',{}, {company_id:b.dataset.company,contact_id:b.dataset.confirmUnlink,mode:'unlink'});$('#modal').close();await detail(b.dataset.company);notice('Vínculo removido; contato preservado.');}
 }catch(e){notice(e.message);}});

function localDay(date=new Date()){return [date.getFullYear(),String(date.getMonth()+1).padStart(2,'0'),String(date.getDate()).padStart(2,'0')].join('-');}
let agendaReturn=null;
let agendaLabel='';
function openAgenda(){
 view='tasks';agendaMode='list';search='';offset=0;returnTo=null;listScroll=null;current=null;
 recordFilters={assignee_id:user.id};setAgenda('late');
}
function setAgenda(mode){
 const relative=n=>{const d=new Date();d.setDate(d.getDate()+n);return localDay(d)};
 const owner=recordFilters.assignee_id;
 recordFilters={date_field:'due_date',...(owner?{assignee_id:owner}:{})};
 agendaLabel=({today:'Hoje',late:'Atrasos',future:'Futuros',all:'Todos'})[mode]||'';
 if(mode==='today')Object.assign(recordFilters,{from:localDay(),to:localDay(),only_open:'1'});
 if(mode==='late')Object.assign(recordFilters,{to:relative(-1),only_open:'1'});
 if(mode==='future')Object.assign(recordFilters,{from:relative(1),only_open:'1'});
}
function agendaTitle(){return recordFilters.company_id||!recordFilters.date_field?'Agenda':'Agenda - '+(agendaLabel||'Período definido')}
function agendaShortcuts(){return '<div class="agenda-bar"><button data-agenda="today">Hoje</button><button data-agenda="late">Atrasos</button><button data-agenda="future">Futuros</button><button data-expand="record-filter" data-period="1">Definir Período</button><select id="agenda-owner" aria-label="Responsável"><option value="'+esc(user.id)+'" '+(recordFilters.assignee_id?'selected':'')+'>'+esc(user.name)+'</option><option value="" '+(!recordFilters.assignee_id?'selected':'')+'>Todos</option></select><button data-expand="record-filter">Filtros</button></div><div class="agenda-actions"><button data-op="export-page" title="Exportar página em CSV para Excel">Exportar Excel</button></div>'}
document.addEventListener('change',e=>{if(e.target.id==='agenda-owner'){recordFilters.assignee_id=e.target.value;offset=0;render()}});
function monthLabel(month){const [y,m]=month.split('-').map(Number);return new Date(y,m-1,1).toLocaleDateString('pt-BR',{month:'long',year:'numeric'});}
function shiftMonth(month,delta){const [y,m]=month.split('-').map(Number);const d=new Date(y,m-1+delta,1);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0');}
function monthRange(month){const [y,m]=month.split('-').map(Number);const first=new Date(y,m-1,1);const last=new Date(y,m,0);return {from:localDay(first),to:localDay(last),first};}
async function fetchMonthTasks(month,request){
 const {from,to}=monthRange(month);const byDay={};let offset=0;
 const base_params={...recordFilters,kind:'tasks',agenda:'1',date_field:'due_date',from,to,page_size:50,...(recordFilters.assignee_id?{assignee_id:recordFilters.assignee_id}:{}),...(recordFilters.status?{status:recordFilters.status}:{}),...(search?{q:search}:{})};
 while(true){
  const d=await api('records',{...base_params,offset});
  if(request!==renderSequence)return null;
  for(const r of d.items){const day=String(r.due_date||'').slice(0,10).replace(/^(\d{2})\/(\d{2})\/(\d{4})$/,'$3-$2-$1');if(day)(byDay[day]=byDay[day]||[]).push(r);}
  if(!d.has_more)break;
  if(d.offset+d.limit<=offset)throw Error('A agenda mudou. Atualize a página.');
  offset=d.offset+d.limit;
 }
 return byDay;
}
async function showAgendaCalendar(request){
 const byDay=await fetchMonthTasks(agendaMonth,request);if(byDay===null)return;
 const {first}=monthRange(agendaMonth);const startWeekday=first.getDay();const daysInMonth=new Date(first.getFullYear(),first.getMonth()+1,0).getDate();const todayStr=localDay();
 const weekLabels=['Dom','Seg','Ter','Qua','Qui','Sex','Sáb'];
 let cells='';
 for(let i=0;i<startWeekday;i++)cells+='<div class="cal-cell cal-empty"></div>';
 for(let day=1;day<=daysInMonth;day++){
  const dateStr=agendaMonth+'-'+String(day).padStart(2,'0');const items=byDay[dateStr]||[];const isToday=dateStr===todayStr;
  cells+=`<button type="button" class="cal-cell ${isToday?'cal-today':''} ${items.length?'cal-has':''}" data-cal-day="${dateStr}"><strong>${day}</strong>${items.length?`<small>${items.length} compromisso${items.length>1?'s':''}</small>`:''}${items.slice(0,2).map(it=>`<span class="cal-item">${esc(String(it.title||'').slice(0,28))}</span>`).join('')}${items.length>2?`<span class="cal-more">+${items.length-2}</span>`:''}</button>`;
 }
 $('#content').innerHTML=title(names.tasks)+'<div class="toolbar"><button data-agenda-view="list">Lista</button><button data-agenda="late">Atrasos</button></div>'+`<div class="cal-nav"><button type="button" data-cal-move="-1">◂ Mês anterior</button><strong>${esc(monthLabel(agendaMonth))}</strong><button type="button" data-cal-move="1">Mês seguinte ▸</button><button type="button" data-cal-move="0">Hoje</button></div><div class="cal-grid cal-head">${weekLabels.map(w=>`<div>${w}</div>`).join('')}</div><div class="cal-grid">${cells}</div>`;
}
document.addEventListener('click',async e=>{
 const toggle=e.target.closest('[data-agenda-view]');
 if(toggle){if(toggle.dataset.agendaView==='calendar'){const {from,to,date_field,only_open,...rest}=recordFilters;recordFilters=rest;}agendaMode=toggle.dataset.agendaView;offset=0;await render();return;}
 const nav=e.target.closest('[data-cal-move]');
 if(nav){const delta=Number(nav.dataset.calMove);agendaMonth=delta===0?localDay().slice(0,7):shiftMonth(agendaMonth,delta);await render();return;}
 const day=e.target.closest('[data-cal-day]');
 if(day){agendaLabel=day.dataset.calDay;recordFilters={...recordFilters,date_field:'due_date',from:day.dataset.calDay,to:day.dataset.calDay};agendaMode='list';offset=0;await render();}
});
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;try{
 if(b.dataset.agenda){returnTo=null;current=null;agendaReturn=null;agendaMode='list';setAgenda(b.dataset.agenda);search='';offset=0;await render();}
 if(b.dataset.myAgenda){openAgenda();setAgenda(b.dataset.myAgenda);await render();}
 if(b.dataset.op==='filter-operator'){const area=base,sequence=renderSequence,d=await api('operators');if(area!==base||sequence!==renderSequence)return;modal('Filtrar por responsável','<div class="body-pad"><button data-filter-operator="">Todos os responsáveis</button>'+d.items.map(u=>`<button data-filter-operator="${esc(u.id)}">${esc(u.name)}</button>`).join(' ')+'</div>');}
 if(b.dataset.filterOperator!==undefined){recordFilters.assignee_id=b.dataset.filterOperator;recordFilters.group_id='';groupFilterName='';offset=0;$('#modal').close();await render();}
 if(b.dataset.op==='filter-team'){const area=base,sequence=renderSequence,d=await api('groups');if(area!==base||sequence!==renderSequence)return;const active=d.items.filter(g=>g.active);modal('Filtrar por equipe','<div class="body-pad"><button data-filter-team="" data-filter-team-name="">Todas as equipes</button>'+active.map(g=>`<button data-filter-team="${esc(g.id)}" data-filter-team-name="${esc(g.name)}">${esc(g.name)}</button>`).join(' ')+(active.length?'':'<p class="muted">Nenhuma equipe ativa cadastrada nesta área. Cadastre em Grupos.</p>')+'</div>');}
 if(b.dataset.filterTeam!==undefined){recordFilters.group_id=b.dataset.filterTeam;recordFilters.assignee_id='';groupFilterName=b.dataset.filterTeamName||'';offset=0;$('#modal').close();await render();}
 if(b.dataset.op==='export-page'){const rows=[['Título','Empresa','Responsável','Situação','Prazo','Horário','Valor'],...records.map(r=>[r.title,r.company_name,r.assignee_name,r.status,r.due_date,r.operation?.start_time,['proposals','products'].includes(r.kind)?r.amount:''])];const url=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(r=>r.map(csvCell).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='jarvis-'+view+'-pagina-'+(Math.floor(offset/50)+1)+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 if(b.dataset.op==='tickets-by-owner'){const sequence=renderSequence,area=base,d=await api('tickets_by_owner');if(area!==base||sequence!==renderSequence)return;modal('Chamados por responsável (Master)','<div class="body-pad"><p class="muted">Chamados registrados no Jarvis, por responsável (ou criador, quando o responsável não foi definido) e situação. Cargas históricas sem operação registrada não entram nesta tabela.</p>'+table(['Responsável','Situação','Chamados'],d.items.map(r=>`<tr><td>${esc(r.name)}</td><td>${esc(r.status)}</td><td>${num(r.total)}</td></tr>`))+'</div>');}
}catch(e){notice(e.message);}});
let pipelineRows=[];
async function showPipeline(request){const d=await api('pipeline',recordFilters);if(request!==renderSequence)return;pipelineRows=d.items;$('#content').innerHTML=title('Funil comercial')+`<form id="pipeline-filter" class="toolbar"><label>Decisão a partir de <input type="date" name="from" value="${esc(recordFilters.from||'')}"></label><label>Até <input type="date" name="to" value="${esc(recordFilters.to||'')}"></label><input type="hidden" name="date_field" value="decision_date"><input type="hidden" name="assignee_id" value="${esc(recordFilters.assignee_id||'')}">${selectField('temperature','Temperatura',['Fria','Ignorada','Morna','Quente'].map(v=>[v,v]),recordFilters.temperature)}<button type="button" data-op="filter-operator">${recordFilters.assignee_id?'Responsável selecionado':'Todos os responsáveis'}</button><button>Aplicar</button><button type="button" data-action="clear">Limpar</button></form><p class="body-pad muted">Propostas cadastradas ou atualizadas no Jarvis. Selecione uma classificação para abrir as propostas correspondentes.</p>`+table(['Classificação','Temperatura','Situação','Propostas','Valor'],d.items.map((r,i)=>`<tr><td><button data-pipeline-row="${i}">${esc(r.stage)}</button></td><td>${esc(r.temperature)}</td><td>${esc(r.status)}</td><td>${num(r.total)}</td><td>${money(r.amount)}</td></tr>`));$('#pipeline-filter').onsubmit=e=>{e.preventDefault();recordFilters=Object.fromEntries(new FormData(e.target));render();};}
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(b?.dataset.pipelineRow===undefined)return;const row=pipelineRows[Number(b.dataset.pipelineRow)];if(!row)return;recordFilters={...recordFilters,status:row.status,native_only:'1',stage:row.stage==='Não classificada'?'__empty__':row.stage,temperature:row.temperature==='Não definida'?'__empty__':row.temperature};view='proposals';offset=0;search='';await render();});
let suggestionState={serial:0,timer:null,controller:null,input:null,popup:null,items:[],index:-1,context:null};
function suggestionContext(input){
 if(input.id==='company-search')return {mode:'company-picker',action:'companies',kind:'companies',params:{}};
 if(input.name!=='q')return null;
 if(input.closest('#global-search')){const kind=$('#global-search [name=type]').value;return {mode:'open',kind,action:kind==='proposals'?'records':kind,params:kind==='proposals'?{kind}:{}};}
 if(input.closest('#filter')&&['companies','contacts'].includes(view))return {mode:'open',kind:view,action:view,params:{state:stateFilter,owner:ownerFilter,unlinked:view==='contacts'&&unlinkedOnly?1:0}};
 if(input.closest('#record-filter'))return {mode:'open',kind:view,action:'records',params:{...recordFilters,kind:view}};
 if(input.closest('#contact-search'))return {mode:'contact-link',kind:'contacts',action:'contacts',company_id:current?.id,params:{}};
 return null;
}
function closeSuggestions(){const s=suggestionState;s.serial++;clearTimeout(s.timer);s.controller?.abort();s.controller=null;s.popup?.remove();s.popup=null;s.items=[];s.index=-1;if(s.input){s.input.setAttribute('aria-expanded','false');s.input.removeAttribute('aria-activedescendant');s.input.removeAttribute('aria-controls');}s.input=null;s.context=null;}
function suggestionIsCurrent(serial,input,query,area,request){return suggestionState.serial===serial&&input.isConnected&&input.value.trim()===query&&base===area&&renderSequence===request;}
function drawSuggestions(input,html){const s=suggestionState;s.popup?.remove();const popup=document.createElement('div');popup.className='autocomplete-results';popup.id='jarvis-autocomplete';popup.setAttribute('role','listbox');popup.setAttribute('aria-label','Sugestões de busca');popup.innerHTML=html;(input.closest('dialog')||document.body).appendChild(popup);const r=input.getBoundingClientRect();const width=Math.min(Math.max(r.width,360),window.innerWidth-20);popup.style.width=width+'px';popup.style.left=Math.max(10,Math.min(r.left,window.innerWidth-width-10))+'px';popup.style.top=Math.max(10,Math.min(r.bottom+4,window.innerHeight-260))+'px';s.popup=popup;input.setAttribute('role','combobox');input.setAttribute('aria-autocomplete','list');input.setAttribute('aria-expanded','true');input.setAttribute('aria-controls',popup.id);}
async function requestSuggestions(serial,input,context,query,area,request){const s=suggestionState;if(!suggestionIsCurrent(serial,input,query,area,request))return;s.controller=new AbortController();drawSuggestions(input,'<div class="autocomplete-message" role="status">Buscando…</div>');try{const result=await api(context.action,{...context.params,q:query,suggest:'1'},undefined,'GET',s.controller.signal);if(!suggestionIsCurrent(serial,input,query,area,request))return;s.items=result.items;s.index=-1;drawSuggestions(input,result.items.map((r,i)=>`<button type="button" role="option" aria-selected="false" id="suggestion-${i}" data-suggestion-index="${i}"><strong>${esc(r.name||r.title||'Sem nome')}</strong><small>${esc([r.legal_name&&r.legal_name!==r.name?r.legal_name:'',r.city,r.state,r.document||r.email||r.company_name,context.kind==='companies'?((r.contact_count||0)+' contatos vinculados · Cadastro '+r.id):''].filter(Boolean).join(' · '))}</small></button>`).join('')+(result.items.length?'':'<div class="autocomplete-message" role="status">Nenhum resultado nesta área.</div>')+(context.mode==='open'?'<button type="button" class="autocomplete-all" data-suggestion-all="true">Ver todos os resultados</button>':''));}catch(e){if(e.name==='AbortError'||!suggestionIsCurrent(serial,input,query,area,request))return;drawSuggestions(input,'<div class="autocomplete-message" role="status">'+esc(e.message)+'</div>');}}
function queueSuggestions(input){const context=suggestionContext(input);if(!context)return;closeSuggestions();input.setAttribute('autocomplete','off');const query=input.value.trim();if(query.length<2)return;const s=suggestionState;s.input=input;s.context=context;const serial=s.serial,area=base,request=renderSequence;s.timer=setTimeout(()=>requestSuggestions(serial,input,context,query,area,request),350);}
async function chooseSuggestion(index){const s=suggestionState,row=s.items[index],context=s.context;if(!row||!context)return;closeSuggestions();if(context.mode==='company-picker'){$('#editor [name=company_id]').value=row.id;$('#company-selected').textContent=row.name;$('#company-search').value=row.name;$('#company-results').innerHTML='';if($('#editor [name=op_contact_id]'))await loadContactOptions(row.id,'');return;}if(context.mode==='contact-link'){await api('contact_link',{}, {company_id:context.company_id,contact_id:row.id});$('#modal').close();await detail(context.company_id);notice('Contato vinculado.');return;}contactLetter='';view=context.kind;offset=0;search='';stateFilter='';unlinkedOnly=false;ownerFilter='';recordFilters={};current=null;if(['companies','contacts'].includes(view)){buildMenu();await detail(row.id);}else{await render();await openRecord(row.id);}}
document.addEventListener('input',e=>{if(e.target.matches('input'))queueSuggestions(e.target);});
document.addEventListener('change',e=>{if(e.target.matches('#global-search [name=type]'))queueSuggestions($('#global-search [name=q]'));});
document.addEventListener('submit',()=>closeSuggestions(),true);
document.addEventListener('keydown',async e=>{const s=suggestionState;if(e.target!==s.input||!s.popup)return;try{if(e.key==='Escape'){e.preventDefault();closeSuggestions();return;}if(e.key==='Tab'){closeSuggestions();return;}if(['ArrowDown','ArrowUp'].includes(e.key)&&s.items.length){e.preventDefault();s.index=(s.index+(e.key==='ArrowDown'?1:-1)+s.items.length)%s.items.length;s.popup.querySelectorAll('[data-suggestion-index]').forEach((el,i)=>{el.setAttribute('aria-selected',String(i===s.index));if(i===s.index)el.scrollIntoView({block:'nearest'});});s.input.setAttribute('aria-activedescendant','suggestion-'+s.index);}if(e.key==='Enter'&&s.index>=0){e.preventDefault();await chooseSuggestion(s.index);}}catch(error){notice(error.message);}});
document.addEventListener('click',async e=>{const item=e.target.closest('[data-suggestion-index]'),all=e.target.closest('[data-suggestion-all]');try{if(item){await chooseSuggestion(Number(item.dataset.suggestionIndex));return;}if(all){const input=suggestionState.input;closeSuggestions();input?.form?.requestSubmit();return;}if(e.target!==suggestionState.input&&!suggestionState.popup?.contains(e.target))closeSuggestions();}catch(error){notice(error.message);}});
document.addEventListener('scroll',e=>{if(suggestionState.popup&&!suggestionState.popup.contains(e.target))closeSuggestions();},true);
if(typeof window!=='undefined')window.addEventListener('resize',closeSuggestions);

function entityRoute(id=''){if(typeof history==='undefined'||typeof location==='undefined')return;history.replaceState(null,'',location.pathname+location.search+(id?'#'+new URLSearchParams({base,entity:view,id}):''));}
let mergePreview=null,historyQuery='',historySerial=0;
function mergedProfiles(items){if(!items?.length)return '';return '<div class="section-title">Cadastros incorporados</div>'+items.map(m=>`<details class="body-pad"><summary>${esc(m.name)} · ID ${esc(m.id)}</summary><p>Dados preservados da ficha incorporada.</p><dl class="detail-grid">${Object.entries({...m.details,...Object.fromEntries(Object.entries(m).filter(([k])=>k!=='details'))}).filter(([k,v])=>!['raw','raw_json'].includes(k)&&v!==null&&v!==''&&typeof v!=='object').map(([k,v])=>`<dt>${esc(k.replaceAll('_',' '))}</dt><dd>${esc(v)}</dd>`).join('')}</dl></details>`).join('');}
function mergeCompaniesForm(sourceId='',targetId=current?.id||''){mergePreview=null;modal('Mesclar empresas',`<form id="merge-form"><div class="fields">${field('source_id','ID da ficha que será incorporada',sourceId)}${field('target_id','ID da ficha principal',targetId)}</div><p class="body-pad">A ficha principal reunirá contatos e atividades das duas empresas. O efeito vale para todas as áreas que compartilham estes cadastros. As fichas originais serão preservadas.</p><div class="actions"><button type="button" data-action="close">Cancelar</button><button>Ver prévia</button></div><p class="error body-pad" id="merge-error" role="alert"></p></form>`);$('#merge-form').onsubmit=async e=>{e.preventDefault();const button=e.submitter;button.disabled=true;try{const d=await api('merge_companies',Object.fromEntries(new FormData(e.target)));mergePreview=d;showMergePreview(d);}catch(error){$('#merge-error').textContent=error.message;}finally{button.disabled=false;}};}
function showMergePreview(d){const labels={name:'Nome',legal_name:'Razão social',document:'CNPJ',phone:'Telefone',email:'E-mail',city:'Cidade',state:'UF',owner:'Responsável',sector:'Setor'};modal('Confirmar mesclagem',`<div class="body-pad"><p><strong>Ficha principal:</strong> ${esc(d.target.name)} · ID ${esc(d.target.id)}</p><p><strong>Será incorporada:</strong> ${esc(d.source.name)} · ID ${esc(d.source.id)}</p><p><strong>${num(d.contacts)} contatos distintos</strong> na ficha unificada. Um contato com o mesmo ID aparecerá uma única vez.</p><p>Áreas afetadas: ${d.affected_areas.map(esc).join(', ')}.</p>${table(['Área','Tipo','Registros'],d.records.map(r=>`<tr><td>${esc(bases[r.base]||r.base)}</td><td>${esc(names[r.kind]||r.kind)}</td><td>${num(r.total)}</td></tr>`))}<p>Campos vazios da ficha principal serão preenchidos. Em divergências, os dados da principal serão mantidos; os demais continuarão disponíveis em “Cadastros incorporados”.</p>${d.conflicts.length?table(['Campo','Mantido na principal','Preservado na incorporada'],d.conflicts.map(r=>`<tr><td>${esc(labels[r.field]||r.field)}</td><td>${esc(r.target)}</td><td>${esc(r.source)}</td></tr>`)):''}${d.owner_conflicts.length?table(['Área','Responsável mantido','Responsável da incorporada'],d.owner_conflicts.map(r=>`<tr><td>${esc(r.area)}</td><td>${esc(r.target)}</td><td>${esc(r.source)}</td></tr>`)):''}<label class="merge-confirm"><input id="merge-confirm" type="checkbox"> Confirmo que estes cadastros devem ser reunidos nesta ficha principal.</label><p id="merge-error" class="error" role="alert"></p></div><div class="actions"><button data-op="merge-company">Voltar</button><button id="merge-execute" disabled>Confirmar mesclagem</button></div>`);$('#merge-confirm').onchange=e=>$('#merge-execute').disabled=!e.target.checked;$('#merge-execute').onclick=async e=>{e.target.disabled=true;try{const result=await api('merge_companies',{}, {source_id:d.source.id,target_id:d.target.id,token:d.token,confirmed:true});$('#modal').close();view='companies';await detail(result.id);notice('Empresas reunidas. Dados originais preservados.');}catch(error){$('#merge-error').textContent=error.message;e.target.disabled=false;}};}
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;try{if(b.dataset.op==='merge-company')mergeCompaniesForm();if(b.dataset.historyRecord)await openRecord(b.dataset.historyRecord,'notes');}catch(error){notice(error.message);}});


function paginationControls(d,companyId=''){const limit=d.limit||50,page=d.page||Math.floor((d.offset||0)/limit)+1,pages=d.total_pages||1,total=d.total??d.items.length;const button=(label,p,disabled)=>`<button type="button" data-page-offset="${(p-1)*limit}" data-page-company="${esc(companyId)}" ${disabled?'disabled':''}>${label}</button>`;return `<div class="pagination full-pagination">${button('Primeira',1,page<=1)}${button('Anterior',page-1,page<=1)}<strong>Página ${num(page)} de ${num(pages)}</strong>${button('Próxima',page+1,page>=pages)}${button('Última',pages,page>=pages)}<form data-page-form="true" data-page-limit="${limit}" data-page-company="${esc(companyId)}"><label>Ir para página <input name="page" type="number" min="1" max="${pages}" value="${page}" required aria-label="Ir para página"></label><button type="submit">Ir</button></form><span>Registros ${d.items.length?(d.offset||0)+1:0}–${(d.offset||0)+d.items.length} de ${num(total)}</span></div>`;}
async function navigatePage(nextOffset,companyId=''){if(companyId)await loadCompanyHistory(companyId,nextOffset,true);else{offset=nextOffset;const contacts=view==='contacts';await render();if(contacts&&view==='contacts')window.scrollTo(0,0);}}
document.addEventListener('click',async e=>{const b=e.target.closest('[data-page-offset]');if(!b)return;try{await navigatePage(Number(b.dataset.pageOffset),b.dataset.pageCompany);}catch(error){notice(error.message);}});
document.addEventListener('submit',async e=>{if(!e.target.matches('[data-page-form]'))return;e.preventDefault();const form=e.target;const page=Number(new FormData(form).get('page'));if(!Number.isInteger(page)||page<1)return;try{await navigatePage((page-1)*Number(form.dataset.pageLimit),form.dataset.pageCompany);}catch(error){notice(error.message);}});

async function reviewLinks(){
 const area=base,serial=++recordOpenSequence;
 const d=await api('suggested_links');
 if(area!==base||serial!==recordOpenSequence)return;
 const profile=(kind,id,name,phone,email)=>`<a target="_blank" rel="noopener" href="#${esc(new URLSearchParams({base:area,entity:kind,id}).toString())}">${esc(name||'Nome não informado')} · ${esc(id)}</a><br>${esc(phone||'')}<br>${esc(email||'')}`;
 modal('Revisar vínculos · '+num(d.items.length),'<div class="body-pad"><p>Sugestões do acervo original. Abra as fichas para conferir os dados atuais. Se confirmar a relação, use Vincular contato existente na ficha da empresa.</p><div class="data-list">'+table(['Contato','Possível empresa','Indícios no acervo'],d.items.map(r=>`<tr><td>${profile('contacts',r.contact_id,r.contact_name,r.phone,r.email)}</td><td>${profile('companies',r.company_id,r.company_name,r.company_phone,r.company_email)}</td><td>${r.evidence==='both'?'Telefone e domínio':'Telefone ou domínio'}</td></tr>`))+'</div></div>');
}
document.addEventListener('click',e=>{if(e.target.closest('[data-review-links]'))reviewLinks().catch(err=>notice(err.message))});
async function showFiles(kind,parent){
 const params={kind,parent},area=base,serial=++recordOpenSequence;
 const d=await api('documents',params);
 if(area!==base||serial!==recordOpenSequence)return;
 modal(kind==='notes'?'Anexos do relato':'Anexos da área · '+bases[base],'<div class="body-pad">'+
 (writable()?'<form id="upload-doc" class="toolbar"><input type="file" required accept=".pdf,.jpg,.jpeg,.png'+(kind==='notes'?',.docx,.xlsx':'')+'" aria-label="Selecionar arquivo"><button>Anexar</button></form><p>PDF, JPG, PNG'+(kind==='notes' ? ', DOCX, XLSX' : '')+' · até 1 MB por arquivo. Visível aos usuários desta área.</p>':'')+
 (d.available!=null?'<p>Espaço disponível para anexos no CRM: '+(d.available/1048576).toFixed(2)+' MB de 50 MB.</p>':'')+
 '<p id="file-info" role="status"></p>'+table(['Arquivo','Tamanho','Data'],d.items.map(f=>`<tr><td><button class="link" data-file-id="${esc(f.id)}">${esc(f.filename)}</button></td><td>${Math.ceil(f.bytes_n/1024)} KB</td><td>${esc(String(f.created_at).slice(0,10))}</td></tr>`))+'</div>');
 const info=$('#file-info'),form=$('#upload-doc');
 if(form)form.onsubmit=async e=>{
  e.preventDefault();const f=form.querySelector('input').files[0];if(!f||base!==area)return;
  if(f.size>1048576||!f.size){info.textContent='Escolha um arquivo de até 1 MB.';return;}
  const btn=form.querySelector('button');btn.disabled=true;info.textContent='Enviando…';
  try{
   const content=await new Promise((ok,fail)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result.split(',')[1]);reader.onerror=()=>fail(new Error('Falha de leitura.'));reader.readAsDataURL(f)});
   if(base!==area||!info.isConnected||!$('#modal').open)return;
   await api('documents',params,{filename:f.name,content});
   if(base===area&&info.isConnected&&$('#modal').open)await showFiles(kind,parent);
  }catch(err){info.textContent=err.message}finally{btn.disabled=false}
 };
 for(const b of document.querySelectorAll('[data-file-id]'))b.onclick=async()=>{
  try{const file=await api('documents',{...params,id:b.dataset.fileId});
   if(base!==area||!info.isConnected||!$('#modal').open)return;
   const a=document.createElement('a');a.download=file.filename;a.href=URL.createObjectURL(new Blob([Uint8Array.from(atob(file.content),c=>c.charCodeAt(0))],{type:'application/octet-stream'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
  }catch(err){info.textContent=err.message}
 };
}
async function showDuplicates(pageOffset=0){
 const area=base,serial=++recordOpenSequence,d=await api('document_duplicates',{offset:pageOffset});
 if(area!==base||serial!==recordOpenSequence)return;
 const groups=d.items.map(g=>`<div class="section-title">CNPJ ${esc(g.document)} · ${num(g.companies.length)} fichas</div>`+table(['Empresa','Contatos','Ficha'],g.companies.map(c=>`<tr><td>${esc(c.name||'Nome não informado')}<br><small class="row-id">ID ${esc(c.id)}</small></td><td>${num(c.contact_count)}</td><td><button class="link" data-linked="companies" data-linked-id="${esc(c.id)}">Abrir ficha</button> <button data-dup-merge="${esc(c.id)}">Mesclar nesta</button></td></tr>`))).join('')||'<p class="body-pad">Nenhuma duplicidade encontrada nesta página.</p>';
 modal('Possíveis duplicidades por CNPJ',`<div class="body-pad"><p>Fichas da base compartilhada com o mesmo CNPJ (dígitos verificadores conferidos). Nada é mesclado automaticamente: use "Mesclar nesta" para abrir a prévia já existente, com confirmação manual.</p>`+groups+`<p class="muted">Página ${num(d.page)} de ${num(d.total_pages)} · ${num(d.total)} grupo(s) no total.</p><form id="dup-jump" class="toolbar"><label>Ir para página <input type="number" min="1" max="${d.total_pages}" required value="${d.page}"></label><button>Ir</button></form><div class="actions">${d.offset>0?`<button type="button" data-dup-page="${esc(d.offset-d.limit)}">Página anterior</button>`:''}${d.offset+d.limit<d.total?`<button type="button" data-dup-page="${esc(d.offset+d.limit)}">Próxima página</button>`:''}<button type="button" data-action="close">Fechar</button></div></div>`);
 $('#dup-jump').onsubmit=e=>{e.preventDefault();showDuplicates((Number(e.target.querySelector('input').value)-1)*d.limit).catch(err=>notice(err.message))};
 for(const b of document.querySelectorAll('[data-dup-merge]'))b.onclick=()=>{$('#modal').close();mergeCompaniesForm('',b.dataset.dupMerge);};
 for(const b of document.querySelectorAll('[data-dup-page]'))b.onclick=()=>showDuplicates(Number(b.dataset.dupPage)).catch(err=>notice(err.message));
}
async function showPrivacy(contact=''){
 const area=base,serial=++recordOpenSequence,d=await api('privacy');
 if(area!==base||serial!==recordOpenSequence)return;
 modal('Pedidos de privacidade',`<div class="body-pad"><p>Pedidos da base compartilhada. Confirme a identidade do solicitante antes de atender. Atualizar a situação não altera o cadastro nem interrompe campanhas.</p>${contact?`<form id="privacy-request" class="toolbar">Contato ${esc(contact)} <select aria-label="Tipo de pedido"><option>Acesso</option><option>Correção</option><option>Exclusão</option><option>Interromper contato</option></select><button>Registrar pedido</button></form>`:''}<p id="request-info" role="status"></p>`+
 table(['Contato','Pedido','Recebido','Situação','Ação'],d.items.filter(r=>!contact||String(r.contact_id)===String(contact)).map(r=>`<tr><td>${esc(r.name||r.contact_id)}</td><td>${esc(r.request_type)}</td><td>${esc(String(r.created_at).slice(0,10))}</td><td>${esc(r.status)}</td><td><button data-request-id="${esc(r.id)}" data-current="${esc(r.status)}">${r.status==='Recebido'?'Analisar':r.status==='Em análise'?'Concluir':'Reabrir'}</button></td></tr>`))+'</div>');
 const info=$('#request-info'),save=async(params,data,method)=>{
  try{await api('privacy',params,data,method);if(area===base&&info.isConnected&&$('#modal').open)await showPrivacy(contact)}catch(e){info.textContent=e.message}
 };
 if(contact)$('#privacy-request').onsubmit=e=>{e.preventDefault();save({},{contact_id:contact,request_type:e.target.querySelector('select').value},'POST')};
 for(const b of document.querySelectorAll('[data-request-id]'))b.onclick=()=>save({id:b.dataset.requestId},{status:{Recebido:'Em análise','Em análise':'Concluído','Concluído':'Recebido'}[b.dataset.current]},'PATCH');
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-doc-kind],[data-privacy],[data-duplicates]');if(!b)return;
 (b.dataset.docKind?showFiles(b.dataset.docKind,b.dataset.parent):b.dataset.duplicates!==undefined?showDuplicates():showPrivacy(b.dataset.privacy)).catch(err=>notice(err.message));
});

boot();

