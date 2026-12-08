/* Wall-clock rotation, decoded images and a visible countdown. */
document.querySelectorAll('.portal-showcase').forEach(root=>{
  const slides=[...root.querySelectorAll('.showcase-slide')];
  const dots=[...root.querySelectorAll('[data-slide]')];
  const pause=root.querySelector('[data-pause]');
  const status=root.querySelector('.showcase-status');
  const progress=root.querySelector('.showcase-progress span');
  const duration=10000,ready=slides.map(()=>false);
  let index=0,paused=window.matchMedia('(prefers-reduced-motion: reduce)').matches,started=false,frame=0,watchdog=0,last=performance.now(),elapsed=0;
  root.querySelector('.showcase-controls').hidden=false;
  function render(){
    slides.forEach((slide,i)=>{slide.hidden=i!==index});
    dots.forEach((dot,i)=>dot.setAttribute('aria-pressed',String(i===index)));
    status.textContent=`${String(index+1).padStart(2,'0')} / ${String(slides.length).padStart(2,'0')} · ${paused?'Apresentação pausada':'Troca automática a cada 10 segundos'}`;
    pause.textContent=paused?'Reproduzir':'Pausar';
    pause.setAttribute('aria-label',paused?'Reproduzir apresentação':'Pausar apresentação');
    pause.setAttribute('aria-pressed',String(paused));
    root.dataset.currentSlide=String(index+1);root.dataset.playing=String(started&&!paused);
  }
  function choose(next){
    next=(next+slides.length)%slides.length;
    if(!ready[next])return false;
    index=next;elapsed=0;last=performance.now();progress.style.transform='scaleX(0)';render();return true;
  }
  function tick(){
    const now=performance.now();
    if(started&&!paused){elapsed+=now-last;if(elapsed>=duration){for(let step=1;step<slides.length;step++){if(choose(index+step))break}}progress.style.transform=`scaleX(${Math.min(elapsed/duration,1)})`;}
    last=now;
  }
  function animate(){tick();frame=requestAnimationFrame(animate)}
  function run(){cancelAnimationFrame(frame);clearInterval(watchdog);last=performance.now();frame=requestAnimationFrame(animate);watchdog=setInterval(tick,250)}
  slides.forEach((slide,i)=>{
    const img=slide.querySelector('img');img.loading='eager';
    const loaded=async()=>{try{await img.decode()}catch{}ready[i]=img.complete&&img.naturalWidth>0;if(!started&&ready[0]){started=true;choose(0);run()}};
    img.addEventListener('load',loaded,{once:true});
    if(img.complete)loaded();
  });
  root.querySelector('[data-prev]').addEventListener('click',()=>choose(index-1));
  root.querySelector('[data-next]').addEventListener('click',()=>choose(index+1));
  dots.forEach((dot,i)=>dot.addEventListener('click',()=>choose(i)));
  pause.addEventListener('click',()=>{paused=!paused;last=performance.now();render()});
  document.addEventListener('visibilitychange',()=>{last=performance.now();if(!document.hidden&&started)run()});
  window.addEventListener('pageshow',()=>{if(started)run()});
  window.addEventListener('pagehide',()=>{cancelAnimationFrame(frame);clearInterval(watchdog)});
  render();
});
