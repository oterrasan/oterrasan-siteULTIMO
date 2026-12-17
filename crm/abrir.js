import {unseal} from './protecao.js';
const form=document.querySelector('form'),out=document.querySelector('article'),printBtn=document.querySelector('button[hidden]');
form.onsubmit=async e=>{
 e.preventDefault();
 try{out.textContent=await unseal(location.hash.slice(1),form.querySelector('input').value.trim());form.reset();form.hidden=true;printBtn.hidden=false}
 catch{out.textContent='Confira se o link está completo e se o código está correto.'}
};
printBtn.onclick=()=>window.print();