const $ = id => document.getElementById(id)
const canvas = $('orb')
const ctx = canvas.getContext('2d')
ctx.translate(600,545)
ctx.rotate(-.27)
for(let j=-85;j<=85;j++){
  const y=j/86, radius=Math.sqrt(1-y*y)
  ctx.beginPath()
  for(let i=-130;i<=130;i++){
    const x=i/130, z=Math.sqrt(1-x*x)
    const wave=Math.sin(x*9+y*7+z*4)*Math.cos(y*8-z*5)+.42*Math.sin(x*21-y*17)
    ctx.lineTo(x*395*radius, y*394+radius*z*(54*wave+80*y))
  }
  ctx.strokeStyle='hsla('+(85+42*(y+1))+',88%,'+(62-y*19)+'%,'+(.63-y*.24)+')'
  ctx.lineWidth=1.65
  ctx.stroke()
}
ctx.rotate(.27)
for(let i=-138;i<=138;i++){
  let h=(5+Math.pow(Math.sin(i*23.4),4)*125)*Math.exp(-Math.pow(i/84,2))
  ctx.fillStyle='rgba(217,255,188,.82)'
  ctx.fillRect(i*4,-h/2,1.7,h)
}
$('show').onclick=()=>{
  const hide=$('password').type==='text'
  $('password').type=hide?'password':'text'
  $('show').textContent=hide?'Mostrar':'Ocultar'
}
async function request(action,body){
  const options={credentials:'same-origin',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(20000)}
  if(body)Object.assign(options,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  return fetch('/api/crm?action='+action,options)
}
async function enter(submit){
  $('open').disabled=true
  $('msg').textContent=submit?'Entrando…':'Conferindo sessão…'
  try{
    if(submit){
      const login=await request('login',{login:$('user').value.trim(),password:$('password').value})
      $('password').value=''
      if(login.status===401){$('msg').textContent='Login ou senha incorretos.';return}
      if(login.status===429){$('msg').textContent='Muitas tentativas. Aguarde 15 minutos.';return}
      if(!login.ok)throw Error()
    }
    const response=await request('earth_studio')
    if(response.status===401){$('msg').textContent=submit?'Sessão indisponível. Verifique se os cookies estão ativados.':'';return}
    if(response.status===403){$('msg').textContent='Acesso exclusivo do titular.';return}
    if(!response.ok)throw Error()
    const {module}=await response.json()
    if(typeof module!=='string')throw Error()
    const url=URL.createObjectURL(new Blob([module],{type:'text/javascript'}))
    try{
      const studio=await import(url)
      $('gate').reset()
      await studio.iniciar()
      conectarVocal(studio)
    }finally{URL.revokeObjectURL(url)}
  }catch{
    if($('msg'))$('msg').textContent='Não foi possível abrir o estúdio. Recarregue para tentar novamente.'
  }finally{if($('open'))$('open').disabled=false}
}
$('gate').onsubmit=e=>{e.preventDefault();if(!$('open').disabled)enter(true)}
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
enter(false)

function conectarVocal(studio) {
  if (typeof studio.abrirSessaoVocal !== 'function') return
  const button = document.createElement('button')
  button.textContent = 'Sessão vocal'
  button.type = 'button'
  button.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:9999;background:#b7f492;color:#101710;border:0;border-radius:20px;padding:12px 18px;cursor:pointer'
  const dialog = document.createElement('dialog')
  dialog.style.cssText = 'background:#0d1212;width:min(1040px,95vw);padding:0;border:0;max-height:92vh'
  const close = document.createElement('button')
  close.textContent = 'Voltar ao estúdio'
  close.type = 'button'
  close.style.cssText = 'background:#182222;color:white;border:0;padding:14px;cursor:pointer'
  const host = document.createElement('div')
  let session
  dialog.append(close,host)
  document.body.append(button,dialog)
  button.onclick = () => {
    session ??= studio.abrirSessaoVocal(host)
    dialog.showModal()
  }
  dialog.addEventListener('cancel',e=>e.preventDefault())
  close.onclick = () => {
    if(host.shadowRoot?.getElementById('rec')?.textContent.includes('Encerrar')) return alert('Encerre a gravação antes de voltar.')
    host.shadowRoot?.querySelectorAll('audio').forEach(a=>a.pause())
    dialog.close()
  }
  window.addEventListener('pagehide',()=>{session?.close();dialog.remove();button.remove()},{once:true})
}
