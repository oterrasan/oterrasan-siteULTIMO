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
  ctx.strokeStyle='hsla('+(12+7*(y+1))+',88%,'+(44-y*12)+'%,'+(.63-y*.24)+')'
  ctx.lineWidth=1.65
  ctx.stroke()
}
ctx.rotate(.27)
for(let i=-138;i<=138;i++){
  let h=(5+Math.pow(Math.sin(i*23.4),4)*125)*Math.exp(-Math.pow(i/84,2))
  ctx.fillStyle='rgba(34,49,85,.82)'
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
      const login=await request('login',{login:$('user').value.trim(),password:$('password').value,remember:$('remember').checked?'yes':'no'})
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
    let activeModule=module,expression
    try{
      const edit=await import('/earth-studio/expressao-192.js')
      activeModule=await edit.upgrade(module)
      expression=edit
    }catch{console.warn('Expressão vocal indisponível. Afinador anterior preservado.')}
    try{activeModule=(await import('/earth-studio/instrumentos-194.js')).upgrade(activeModule)}catch{console.warn('Instrumentos indisponíveis nesta versão.')}
    const url=URL.createObjectURL(new Blob([activeModule],{type:'text/javascript'}))
    try{
      const studio=await import(url)
      $('gate').reset()
      await studio.iniciar()
      for(const host of [document.querySelector('#garden .topline'),document.querySelector('body > header')]){
        if(!host)continue
        const exit=document.createElement('button')
        exit.textContent='Sair'
        exit.title='Encerrar Earthsound e Jarvis neste navegador'
        exit.onclick=async()=>{
          if($('rec')?.disabled||$('rec')?.textContent.includes('Encerrar'))return alert('Encerre a gravação ou o afinador antes de sair.')
          if(!confirm('Encerrar o acesso ao Earthsound e ao Jarvis neste navegador? Os projetos locais serão mantidos.'))return
          exit.disabled=true
          try{
            const r=await request('logout',{})
            if(!r.ok&&r.status!==401)throw Error()
            location.replace('/earth-studio/')
          }catch{exit.disabled=false;alert('Não foi possível encerrar a sessão. Tente de novo.')}
        }
        host.append(exit)
      }
      try{(await import('/earth-studio/referencias-191.js')).mount()}catch{console.warn('Laboratório vocal indisponível nesta sessão.')}
      expression?.label()
      try{(await import('/earth-studio/inicio-193.js?v=194')).mount()}catch{console.warn('Tela inicial padrão mantida.')}
    }finally{URL.revokeObjectURL(url)}
  }catch{
    if($('msg'))$('msg').textContent='Não foi possível abrir o estúdio. Recarregue para tentar novamente.';else document.body.textContent='Não foi possível iniciar o Earthsound. Verifique o armazenamento do navegador e recarregue.'
  }finally{if($('open'))$('open').disabled=false}
}
$('gate').onsubmit=e=>{e.preventDefault();if(!$('open').disabled)enter(true)}
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
enter(false)
