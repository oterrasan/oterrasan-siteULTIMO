const areaButtons=document.querySelectorAll('.gt-row button'),artwork=document.querySelectorAll('.gt-art img');
areaButtons.forEach((button,index)=>{
button.addEventListener('click',()=>{
areaButtons.forEach((item,i)=>{
item.setAttribute('aria-expanded',String(i===index));
document.getElementById(item.getAttribute('aria-controls')).hidden=i!==index;
artwork[i].classList.toggle('visible',i===index);
});
const rect=button.getBoundingClientRect(),header=document.querySelector('header').offsetHeight;
if(rect.top<header||rect.bottom>innerHeight-80)button.scrollIntoView({block:'center'});
});
});
