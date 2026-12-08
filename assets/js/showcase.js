/* Automatic, continuous six-screen showcase. Only an explicit pause stops it. */
document.querySelectorAll('.portal-showcase').forEach(root=>{
  const slides=[...root.querySelectorAll('.showcase-slide')];
  const dots=[...root.querySelectorAll('[data-slide]')];
  const pause=root.querySelector('[data-pause]'),status=root.querySelector('.showcase-status');
  let index=0,paused=false,timer=null;
  root.querySelector('.showcase-controls').hidden=false;
  slides.forEach(slide=>{slide.querySelector('img').loading='eager'});
  function show(next){index=(next+slides.length)%slides.length;slides.forEach((slide,i)=>{slide.hidden=i!==index});dots.forEach((dot,i)=>dot.setAttribute('aria-pressed',String(i===index)));status.textContent=`Tela ${index+1} de ${slides.length}: ${slides[index].querySelector('img').alt.replace('Captura da página: ','')}`;root.dataset.currentSlide=String(index+1)}
  function sync(){clearInterval(timer);pause.textContent=paused?'Reproduzir':'Pausar';pause.setAttribute('aria-label',paused?'Reproduzir apresentação':'Pausar apresentação');pause.setAttribute('aria-pressed',String(paused));root.dataset.playing=String(!paused);if(!paused)timer=setInterval(()=>show(index+1),10000)}
  root.querySelector('[data-prev]').addEventListener('click',()=>{show(index-1);sync()});
  root.querySelector('[data-next]').addEventListener('click',()=>{show(index+1);sync()});
  dots.forEach((dot,i)=>dot.addEventListener('click',()=>{show(i);sync()}));
  pause.addEventListener('click',()=>{paused=!paused;sync()});
  show(0);sync();
});
