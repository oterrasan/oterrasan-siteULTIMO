/* Static first slide remains usable without JavaScript. */
document.querySelectorAll('.portal-showcase').forEach(root=>{
  const slides=[...root.querySelectorAll('.showcase-slide')];
  const dots=[...root.querySelectorAll('[data-slide]')];
  const pause=root.querySelector('[data-pause]'),status=root.querySelector('.showcase-status');
  const motion=matchMedia('(prefers-reduced-motion: reduce)');
  let index=0,paused=motion.matches,timer=null,hovered=false,inView=false;
  root.querySelector('.showcase-controls').hidden=false;
  const sync=()=>{clearInterval(timer);timer=null;pause.textContent=paused?'Reproduzir':'Pausar';pause.setAttribute('aria-label',paused?'Reproduzir apresentação':'Pausar apresentação');pause.setAttribute('aria-pressed',String(paused));if(inView&&!paused&&!hovered&&!root.contains(document.activeElement)&&!document.hidden)timer=setInterval(()=>show(index+1),6000)};
  function show(next){index=(next+slides.length)%slides.length;slides.forEach((slide,i)=>{slide.hidden=i!==index});dots.forEach((dot,i)=>dot.setAttribute('aria-pressed',String(i===index)));status.textContent=`Tela ${index+1} de ${slides.length}: ${slides[index].querySelector('img').alt.replace('Captura da página: ','')}`;}
  function select(next){status.setAttribute('aria-live','polite');show(next);sync()}
  root.querySelector('[data-prev]').addEventListener('click',()=>select(index-1));
  root.querySelector('[data-next]').addEventListener('click',()=>select(index+1));
  dots.forEach((dot,i)=>dot.addEventListener('click',()=>select(i)));
  pause.addEventListener('click',()=>{paused=!paused;sync()});
  root.addEventListener('mouseenter',()=>{hovered=true;sync()});
  root.addEventListener('mouseleave',()=>{hovered=false;status.setAttribute('aria-live','off');sync()});
  root.addEventListener('focusin',sync);
  root.addEventListener('focusout',()=>setTimeout(()=>{status.setAttribute('aria-live','off');sync()},0));
  document.addEventListener('visibilitychange',sync);
  motion.addEventListener('change',()=>{paused=motion.matches;sync()});
  new IntersectionObserver(entries=>{inView=entries[0].isIntersecting;if(inView)slides.forEach(slide=>{slide.querySelector('img').loading='eager'});sync()},{threshold:.2}).observe(root);
  sync();
});
