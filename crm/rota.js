export function mapRoute(host,ordered,onSelect){
 const r=Math.PI/180
 const planar=ordered.map(pt=>[pt.lon*r,Math.asinh(Math.tan(Math.max(-85,Math.min(pt.lat,85))*r))])
 const edges=planar.reduce(([l,t,a,b],[x,y])=>[Math.min(l,x),Math.max(t,y),Math.max(a,x),Math.min(b,y)],[Infinity,-Infinity,-Infinity,Infinity])
 const [left,top,right,bottom]=edges
 const scale=Math.min(810/Math.max(.00001,right-left),284/Math.max(.00001,top-bottom))
 const coords=planar.map(([x,y])=>[440+(x-(left+right)/2)*scale,176+((top+bottom)/2-y)*scale])
 const legs=ordered.map((v,i)=>{
  if(!i)return 0
  const a=ordered[i-1]
  const h=Math.sin((a.lat-v.lat)*r/2)**2+Math.cos(a.lat*r)*Math.cos(v.lat*r)*Math.sin((a.lon-v.lon)*r/2)**2
  return 12742*Math.asin(Math.sqrt(Math.max(0,Math.min(h,1))))
 })
 const km=x=>x.toLocaleString('pt-BR',{maximumFractionDigits:1})+' km'
 host.innerHTML='<div class="route-chart"><div><b>Roteiro de visitas</b> · '+ordered.length+' pontos · '+km(legs.reduce((s,x)=>s+x,0))+' em linha reta</div><p>Posições relativas, sem trânsito ou vias. Selecione um ponto para identificar a visita.</p><svg viewBox="0 0 880 352" role="group" aria-label="Traçado das visitas"><defs><pattern width="40" height="40" patternUnits="userSpaceOnUse" id="rgrid"><path d="M40 0 H0 V40" fill="none" stroke="#d8e4e8"/></pattern></defs><rect width="880" height="352" fill="url(#rgrid)"/><polyline fill="none" stroke="#3b8093" stroke-width="2.5" stroke-dasharray="7 4" points="'+coords.map(c=>c.join(',')).join(' ')+'"/>'+coords.map(([x,y],i)=>'<g transform="translate('+x+' '+y+')" role="button" tabindex="0" aria-label="Parada '+(i+1)+'"><circle r="15" fill="'+(i?'#163858':'#006856')+'" stroke="white" stroke-width="2"/><text text-anchor="middle" y="5" fill="white" font-size="13">'+(i+1)+'</text></g>').join('')+'</svg><div><strong></strong><p></p><button type="button">Usar como saída</button></div></div>'
 const bottomBar=host.querySelector('.route-chart > div:last-child')
 function show(i){
  bottomBar.querySelector('strong').textContent=(i+1)+' · '+ordered[i].title
  bottomBar.querySelector('p').textContent=[ordered[i].contact,ordered[i].action,i?'Trecho de '+km(legs[i]):'Saída'].filter(Boolean).join(' · ')
  bottomBar.querySelector('button').onclick=()=>onSelect(ordered[i])
  bottomBar.querySelector('button').disabled=i===0
  host.querySelectorAll('circle').forEach((el,k)=>el.setAttribute('fill',k===i?'#046c5c':'#163858'))
 }
 host.querySelectorAll('g').forEach((el,i)=>{el.onclick=()=>show(i);el.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();show(i)}}})
 show(0)
 return legs.map(km)
}