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
  const hide=$('key').type==='text'
  $('key').type=hide?'password':'text'
  $('show').textContent=hide?'Mostrar':'Ocultar'
}
$('gate').onsubmit=async e=>{
  e.preventDefault()
  $('open').disabled=true
  const raw=$('key').value.trim()
  $('msg').textContent='Verificando acesso…'
  let plain
  try{
    const r=await fetch('/earth-studio/sessao.bin',{cache:'no-store',credentials:'omit'})
    if(!r.ok) throw Error()
    const bytes=new Uint8Array(await r.arrayBuffer())
    const key=await crypto.subtle.importKey('raw',Uint8Array.from(atob(raw.replaceAll('-','+').replaceAll('_','/')),c=>c.charCodeAt(0)),'AES-GCM',false,['decrypt'])
    plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(0,12)},key,bytes.slice(12))
  }catch(err){
    $('msg').textContent=err.name==='OperationError'||err.name==='DataError'||err.name==='InvalidCharacterError'?'Chave inválida. Confira a cópia.':'Não foi possível abrir a prévia. Recarregue a página.'
    $('open').disabled=false
    return
  }
  const url=URL.createObjectURL(new Blob([plain],{type:'text/javascript'}))
  try{
    const {iniciar}=await import(url)
    $('key').value=''
    iniciar()
  }finally{URL.revokeObjectURL(url)}
}
