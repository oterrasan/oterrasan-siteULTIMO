export async function share(root,text){
 const {seal}=await import('./protecao.js');
 const {token,code}=await seal(text);
 if(!root.isConnected)return;
 root.hidden=false;
 root.innerHTML='<p>Envie o link e o código por canais separados. Quem tiver ambos poderá ler esta cópia. Não há expiração nem revogação. Salve o código agora.</p><label>Link da proposta<input readonly></label><button type="button">Copiar link</button><label>Código de acesso<input readonly></label><button type="button">Copiar código</button>';
 const fields=root.querySelectorAll('input');
 fields[0].value=location.origin+'/crm/proposta.html#'+token;fields[1].value=code;
 root.querySelectorAll('button').forEach((b,i)=>b.onclick=async()=>{try{await navigator.clipboard.writeText(fields[i].value);b.textContent='Copiado'}catch{fields[i].select()}})
}