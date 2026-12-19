const dayAfter=v=>new Date(Date.parse(v+'T12:00:00Z')+86400000).toISOString().slice(0,10)
const compact=v=>v.replaceAll('-','')
function fold(line){
 let out='',len=0
 for(const c of line){
  const size=new TextEncoder().encode(c).length
  if(len+size>74){out+='\r\n ';len=1}
  out+=c;len+=size
 }
 return out
}
export function calendar(rows){
 const stamp=new Date().toISOString().slice(0,19).replace(/[-:]/g,'')+'Z'
 const lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Jarvis//Agenda BR//PT','CALSCALE:GREGORIAN']
 for(const {id,data:d} of rows){
  const date=d.due
  if(!date||!/^\d{4}-\d\d-\d\d$/.test(date))continue
  const title=d.title.replace(/[\r\n]/g,' ').replace(/([\\;,])/g,'\\$1')
  lines.push('BEGIN:VEVENT','UID:'+id+'@jarvis','DTSTAMP:'+stamp,'DTSTART;VALUE=DATE:'+compact(date),'DTEND;VALUE=DATE:'+compact(dayAfter(date)),'SUMMARY:'+title,'END:VEVENT')
 }
 return [...lines,'END:VCALENDAR',''].map(fold).join('\r\n')
}
export function parseEvents(raw){
 const records=[],text=raw.replace(/\r?\n[ \t]/g,'').replace(/\r/g,'')
 let skipped=0
 for(const r of text.split(/^BEGIN:VEVENT$/m).slice(1)){
  const body=r.split(/^END:VEVENT$/m)[0].split(/^BEGIN:VALARM$/m)[0]
  const title=body.match(/^SUMMARY(?:;[^:\n]*)?:(.+)$/m)?.[1].replace(/\\([,;\\])/g,'$1').replace(/\\n/gi,' ').trim()
  const start=body.match(/^DTSTART(?:;VALUE=DATE)?:(\d{4})(\d\d)(\d\d)$/m)
  if(!start||!title||/^(RRULE|RDATE|RECURRENCE-ID|EXDATE)[:;]|^STATUS:CANCELLED/m.test(body)){skipped++;continue}
  const due=start.slice(1).join('-')
  if(due<'2000-01-01'||due>'9999-12-30'||!Number.isFinite(Date.parse(due))||new Date(due).toISOString().slice(0,10)!==due){skipped++;continue}
  records.push({due,title:title.slice(0,150)})
 }
 return {records,skipped}
}
export function agenda({api,go,view,btn,field,bind,E,items,today,saveFile,persist,notice,alive,day}){
 const scheduled=items.filter(x=>x.data.due).sort((a,b)=>a.data.due.localeCompare(b.data.due))
 view('<h3>Calendário de Operações</h3><p>Exporte os lembretes como eventos de dia inteiro. A troca de arquivos é manual e não atualiza a outra agenda automaticamente. Evite importar o mesmo arquivo duas vezes no calendário externo.</p><div class="jd-bar">'+field('fromDate','De',today,'date')+field('toDate','Até','','date')+btn('saveIcs','Baixar calendário',true)+'</div><div id="calDays"></div><h3>Importar lembretes</h3><p>Arquivo .ics com eventos avulsos de dia inteiro. Eventos com horário, recorrências e cancelamentos serão ignorados. Confira cada evento antes de adicionar.</p><input type="file" id="calendarInput" accept=".ics,text/calendar"><div id="toImport"></div>')
 const q=id=>document.querySelector('#jo #'+id)
 const link=document.createElement('section')
 link.style.display='block'
 q('calDays').before(link)
 const request=(op,provider,data={})=>api('calendar',{}, {op,provider,...data})
 request('status','').then(res=>{
  if(!alive()||!res.providers)return
  const options=scheduled.filter(r=>['deal','policy','visit','contract','obra','agenda'].includes(r.data.category))
  link.innerHTML='<h3>Contas conectadas</h3><p>Selecione um compromisso para enviar o título e a data ou recuperar uma mudança de data. A assinatura por endereço fica em Integrações.</p><label>Compromisso<select id="syncItem">'+options.map(r=>'<option>'+E(r.data.title)+' · '+day(r.data.due)+'</option>').join('')+'</select></label>'
  for(const [key,name] of [['google','Google Agenda'],['microsoft','Outlook']]){
   const cfg=res.providers[key]
   link.innerHTML+='<div class="jd-bar"><b>'+name+'</b>'+(cfg.linked?btn(key+'Push','Enviar ou atualizar')+btn(key+'Pull','Trazer data')+btn(key+'Stop','Desconectar'):cfg.ready?btn(key+'Start','Conectar'):'<span>Aplicativo pendente de configuração</span>')+'</div>'
  }
  for(const [key,name] of [['google','Google Agenda'],['microsoft','Outlook']]){
   bind(key+'Start',async()=>{const result=await request('start',key);if(alive())location.assign(result.url)})
   bind(key+'Stop',async()=>{if(confirm('Desconectar o Jarvis? Os eventos já enviados permanecem na agenda.')){await request('disconnect',key);if(alive())go('agenda')}})
   for(const op of ['Push','Pull'])bind(key+op,async()=>{
    const row=options[q('syncItem').selectedIndex]
    if(!row)throw Error('Escolha um compromisso.')
    const params={id:row.id,rev:row.rev,confirmed:true}
    if(op==='Push'&&!confirm('Enviar ou substituir o título e a data em '+name+'? '+row.data.title+' · '+day(row.data.due)))return
    const r=await request(op.toLowerCase(),key,params)
    if(!alive())return
    if(r.preview){
     if(!confirm('Alterar o lembrete do Jarvis para '+day(r.preview)+'?'))return
     await request('pull',key,{...params,acceptDate:r.preview})
     if(alive())go('agenda')
    }else notice('Evento atualizado em '+name+'.')
   })
  }
 }).catch(e=>{if(alive())link.textContent=e.message})
 const filter=()=>scheduled.filter(x=>(!q('fromDate').value||x.data.due>=q('fromDate').value)&&(!q('toDate').value||x.data.due<=q('toDate').value))
 const refresh=()=>{
  const rows=filter()
  q('calDays').innerHTML='<b>'+rows.length+' lembrete(s)</b>'+rows.slice(0,40).map(x=>'<p>'+day(x.data.due)+' · '+E(x.data.title)+'</p>').join('')+(rows.length>40?'<p>O arquivo inclui todos os resultados do filtro.</p>':'')
 }
 q('fromDate').onchange=q('toDate').onchange=refresh;refresh()
 bind('saveIcs',()=>{if(!filter().length)throw Error('Sem lembretes no intervalo.');saveFile('jarvis.ics',calendar(filter()),'text/calendar')})
 q('calendarInput').onchange=async()=>{
  const file=q('calendarInput').files[0]
  if(!file)return
  if(file.size>2000000)return notice('Limite de 2 MB.')
  const {records,skipped}=parseEvents(await file.text())
  if(!alive())return
  const seen=new Set(scheduled.map(r=>r.data.due+r.data.title))
  const ready=records.filter(r=>{const k=r.due+r.title;if(seen.has(k))return false;seen.add(k);return true})
  if(ready.length>100)return notice('Divida o arquivo em até 100 eventos novos.')
  q('toImport').innerHTML='<p>'+ready.length+' novo(s) · '+skipped+' ignorado(s) · '+(records.length-ready.length)+' repetido(s)</p>'+ready.map((r,i)=>'<p>'+day(r.due)+' · '+E(r.title)+' '+btn('event'+i,'Adicionar')+'</p>').join('')
  ready.forEach((r,i)=>bind('event'+i,async()=>{
   const d={...r,type:'reminder',source:'ops-v1',category:'agenda',text:'Importado de calendário'}
   const item=await persist(d)
   if(!alive())return
   scheduled.push(item);scheduled.sort((a,b)=>a.data.due.localeCompare(b.data.due));q('event'+i)?.replaceWith('Adicionado');refresh()
  }))
 }
}
