(()=>{
const grid=document.querySelector('.brief-grid'),status=document.querySelector('.compact-news .news-status');
if(!grid)return;
const cats={economia:'Economia',negocios:'Negócios',tecnologia:'Tecnologia',financas:'Finanças',industria:'Indústria'};
const fmt=new Intl.DateTimeFormat('pt-BR',{timeZone:'America/Sao_Paulo',day:'2-digit',month:'2-digit'});
const date=s=>new Date(/^\d{4}-\d\d-\d\dT[\d:.]+$/.test(s)?s+'-03:00':s);
function show(data){
let used=new Set(),frag=document.createDocumentFragment();
for(let item of [...data.posts].sort((a,b)=>date(b.date)-date(a.date))){
if(used.size>=16)break;
if(!item.title||!/^https:\/\/(www\.)?ovalorcapital\.com\.br\//i.test(item.url)||used.has(item.url)||!Number.isFinite(+date(item.date))||date(item.date)>new Date())continue;
used.add(item.url);
let link=document.createElement('a');link.href=item.url;link.target='_blank';link.rel='noopener noreferrer';link.title=item.title;
let img=document.createElement('img');img.width=76;img.height=76;img.alt='';img.loading='lazy';img.decoding='async';
img.onerror=()=>{img.onerror=null;img.src='assets/images/gt-media.webp'};
img.src=/^https:\/\//.test(item.image)?item.image:'assets/images/gt-media.webp';
let text=document.createElement('div'),label=document.createElement('span'),headline=document.createElement('h3');
label.textContent=(cats[item.category]||'Notícias')+'  ·  '+fmt.format(date(item.date));headline.textContent=item.title;
text.append(label,headline);link.append(img,text);frag.append(link);
}
if(!used.size)throw Error();
grid.replaceChildren(frag);status.hidden=true;
}
async function load(){
try{
const r=await fetch('/api/group-news',{signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error();show(await r.json())
}catch{
if(!grid.children.length){try{show(await (await fetch('assets/data/news-snapshot.json')).json())}catch{}}
status.hidden=false;status.textContent=grid.children.length?'Seleção salva. A atualização está temporariamente indisponível.':'Consulte todas as notícias pelo link acima.';
}}
load();if(location.protocol!=='file:')setInterval(()=>{if(!document.hidden)load()},300000);
})();
