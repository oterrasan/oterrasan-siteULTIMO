const q=new URLSearchParams(location.search),state=q.get('state')||'',code=q.get('code'),p=document.querySelector('p')
history.replaceState(null,'',location.pathname)
try{
 if(!code||!state)throw Error('Autorização cancelada. Nenhum evento foi enviado.')
 const s=await fetch('/api/crm?action=session',{cache:'no-store'}),user=await s.json()
 if(!user.bases)throw Error('Sessão encerrada. Entre novamente no Jarvis.')
 const r=await fetch('/api/crm?action=calendar&base='+encodeURIComponent(Object.keys(user.bases)[0]),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'callback',provider:state.split('.')[0],state,code})})
 const result=await r.json()
 if(!r.ok)throw Error(result.error)
 p.textContent='Conta vinculada. Volte a Operações e abra Calendário. Nenhum evento foi enviado.'
}catch(e){p.textContent=e.message}