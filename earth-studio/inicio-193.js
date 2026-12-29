export function mount(){
 const home=document.querySelector('#lobby'),resume=home?.querySelector('#resumeSong')
 if(!resume||home.dataset.version)return
 home.dataset.version='194'
 const style=document.createElement('style')
 style.textContent=CSS
 document.head.append(style)
 const art=home.querySelector('#landscape')
 let lines=''
 for(let j=0;j<50;j++){
  const q=j/49,pts=[]
  for(let i=0;i<=240;i++){
   const x=i/240, y=90+Math.pow(Math.sin(Math.PI*x),1.35)*(68*Math.sin(13*x+2.9*q)*Math.cos(3*x-1.4)+19*Math.cos(25*x-4*q)+18*(q-.5))
   pts.push((x*560).toFixed(1)+','+y.toFixed(2))
  }
  lines+='<polyline points="'+pts.join(' ')+'"/>'
 }
 art.innerHTML='<svg viewBox="0 0 560 180" preserveAspectRatio="none" fill="none" stroke="url(#esInk)" stroke-width="1" aria-hidden="true"><defs><linearGradient id="esInk"><stop stop-color="#94c2ff" stop-opacity="0"/><stop offset=".32" stop-color="#599dff" stop-opacity=".55"/><stop offset=".62" stop-color="#1845bd" stop-opacity=".88"/><stop offset="1" stop-color="#85cbff" stop-opacity=".1"/></linearGradient></defs>'+lines+'</svg>'
 const heading=home.querySelector('h1'),kicker=home.querySelector('.kicker')
 function update(){
  const active=!resume.hidden
  const name=resume.textContent.replace(/^Continuar\s*•\s*/,'').replace(/\s*→$/,'')
  heading.textContent=active?name:'Estúdio de áudio'
  heading.title=heading.textContent
  kicker.textContent=(active?'PROJETO ATUAL':'EARTH 83')+'    /    ESTÚDIO 1.9.4'
  if(active)resume.setAttribute('aria-label','Continuar projeto '+name)
 }
 new MutationObserver(update).observe(resume,{attributes:true,attributeFilter:['hidden'],childList:true,characterData:true,subtree:true})
 update()
 const labels=[['Composição','Voz e afinação','Produção'],[
 ['Nova composição','Comece com uma ideia, letra ou melodia.'],['Minha voz','Use uma gravação como ponto de partida.'],['Vozes de guia','Experimente timbres sintéticos.'],['Letras','Escreva, revise e traduza versos.'],
 ['Gravação','Cante sozinho ou sobre uma base.'],['Treino vocal','Pratique ouvido, ritmo e interpretação.'],['Afinador','Ajuste notas, vibrato e sustentação.'],['Limpeza de voz','Reduza o ruído de fundo.'],
 ['Instrumentos','Ouça notas, compassos e pistas.'],['Edição','Corte e organize os trechos.'],['Separação de pistas','Isole voz, bateria, baixo e instrumentos.'],['Masterização','Compare a mixagem com o original.']]]
 home.querySelectorAll('.group h2').forEach((el,i)=>el.textContent=labels[0][i])
 home.querySelectorAll('.tile').forEach((el,i)=>{
  if(!labels[1][i])return
  el.querySelector('strong').textContent=labels[1][i][0]
  el.querySelector('small').textContent=labels[1][i][1]
 })
}
const CSS=`
#garden{--blue:#174fca;--text:#13233d;--line:#dfe6ef;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;color:var(--text);max-width:1640px;padding:0 clamp(18px,3vw,54px);background:white}
#garden #lobby .voiceShortcuts button:not([data-do=sing]),#garden .topline #deep,#garden #links .current,#garden .topline #fresh{color:#1649ae!important}
#garden :focus-visible{outline:3px solid #729eff;outline-offset:2px}
#garden .topline{gap:12px;min-height:74px;padding:13px 0;border-color:var(--line);flex-wrap:wrap}
#garden .topline button,#garden .topline select,#garden .topline #macDashboard{font-weight:600;line-height:1.35;font-family:inherit;font-size:13px;border:0;background:white;color:var(--text);border-radius:7px;padding:10px 9px;white-space:nowrap}
#garden .topline #front{font-size:22px;letter-spacing:-.9px;font-weight:750;gap:10px;padding-left:0;width:auto;flex:none}
#front svg circle{fill:var(--blue)}
#garden .topline #deep,#garden .topline #macDashboard,#garden .topline select{border:1px solid #d5dfed}
#garden .topline #macDashboard.macOK{color:#087458}
#garden .topline button:hover,#garden .rail button:hover{background:#eff5ff;color:var(--blue)}
#garden .rail{border-color:var(--line);padding-top:24px}
#garden .rail button,#garden .rail #fold{color:#485b73;font-weight:550;line-height:1.35;border-radius:7px}
#garden #links .current{box-shadow:none;background:#eaf2ff;color:var(--blue);font-weight:700}
#garden .pages{min-width:0}
#garden #lobby .banner{min-height:0;padding:clamp(26px,4vh,50px) 0 30px;border-bottom:1px solid var(--line);margin:0 0 28px;isolation:isolate}
#garden #lobby #landscape{display:flex;position:absolute;right:0;top:0;height:100%;width:46%;max-width:none;z-index:-1;overflow:hidden}
#garden #landscape svg{width:100%;height:100%;max-height:210px}
#garden #lobby .kicker{font-weight:700;line-height:1.5;font-family:inherit;font-size:11px;letter-spacing:1.6px;color:var(--blue);white-space:pre-wrap}
#garden #lobby h1{font:700 clamp(34px,3.1vw,52px)/1.14 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;letter-spacing:-.044em;color:#10203a;max-width:61%;margin:10px 0 18px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#garden #lobby .voiceShortcuts{gap:8px;display:flex;flex-wrap:wrap;margin:0;max-width:75%}
#garden #lobby .voiceShortcuts button,#garden #lobby #last button{padding:11px 14px;font:600 13px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;background:#fff;border:1px solid #d2ddea;color:#203552;border-radius:7px;box-shadow:0 2px 3px #17284a06}
#garden #lobby .voiceShortcuts button:hover,#garden #lobby #last button:hover{border-color:#86abef;background:#eff5ff;color:#1049ba}
#garden #lobby .voiceShortcuts [data-do=sing]{background:#174fca;color:#fff;border-color:#174fca}
#garden #lobby .voiceShortcuts [data-do=sing]:before{content:'';display:inline-block;width:8px;height:8px;background:white;border-radius:50%;margin-right:8px}
#garden #last{margin:0;gap:10px}
#garden #lobby #last button{margin-top:12px;padding:6px 0;box-shadow:none;background:transparent;color:#174fca;border:0}
#garden #last:has(#resumeSong[hidden]):has(#recent:empty){display:none}
#garden #last #resumeSong:not([hidden]){font-size:0}
#garden #last #resumeSong:before{content:'Continuar projeto  →';font-size:14px}
#garden #board{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:clamp(18px,2.6vw,48px)}
#garden #board .group h2{font:650 20px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;letter-spacing:-.55px;margin:0 0 10px;color:#142640}
#garden #board .tile{display:grid;grid-template-columns:32px minmax(0,1fr);align-items:center;background:white;border:none;border-top:1px solid var(--line);border-radius:0;box-shadow:none;min-height:84px;gap:12px;padding:14px 3px;margin:0;color:var(--text)}
#garden #board .tile i{width:32px;height:32px;background:#eff5ff;color:#2356b4;border-radius:8px;margin:0}
#garden #board .tile svg{width:19px;height:19px}
#garden #board .tile strong{font-size:15px;margin:0 0 4px;letter-spacing:-.2px;font-weight:650}
#garden #board .tile small{color:#4d5e76;font-size:13px;line-height:1.4}
#garden #board .tile:hover{background:#f6f9ff;color:#164dbf}
#garden #board .tile:hover i{background:#1853ce;color:white}
#garden .bottomline{border-color:var(--line);color:#53647b}
#garden #room h2,#garden #vocalCue{font-family:inherit;font-weight:650;color:#142640}
#modal #voiceLab .hot{background:#174fca}
@media(max-width:1150px){#garden .topline{gap:6px}#garden #board .tile{min-height:100px}#garden #lobby .voiceShortcuts{max-width:90%}}
@media(max-width:860px){#garden .rail{padding:7px 0}#garden .topline{justify-content:flex-start}#garden #board .tile{grid-template-columns:24px 1fr;gap:7px;padding:12px 0}#garden #board .tile i{width:24px;height:28px}#garden #lobby #landscape{width:40%;height:100px}}
@media(max-width:720px){#garden #board{grid-template-columns:1fr;gap:24px}#garden #board .tile{min-height:70px;grid-template-columns:34px 1fr;gap:10px}#garden #board .tile i{width:32px;height:32px}#garden #lobby .voiceShortcuts{max-width:none;display:grid;grid-template-columns:1fr 1fr}#garden #lobby .voiceShortcuts button{padding:10px 4px;white-space:normal}#garden #lobby h1{max-width:100%;font-size:31px}#garden #lobby #landscape{display:none}#garden .topline #front{width:100%;font-size:21px}#garden .topline .spacer{display:none}#garden .topline button,#garden .topline #macDashboard,#garden .topline select{padding:8px 6px;font-size:12px;flex:auto}#garden #last{max-width:100%}#garden #lobby .banner{padding:22px 0}}
`
