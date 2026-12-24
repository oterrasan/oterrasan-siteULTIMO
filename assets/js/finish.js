(()=>{
  const menu=document.querySelector('#menu'), button=document.querySelector('.menu-toggle');
  if (!menu || !button) return;
  const close=()=>{menu.classList.remove('open');button.setAttribute('aria-expanded','false')};
  document.addEventListener('click',event=>{if(!button.contains(event.target)&&(!menu.contains(event.target)||event.target.closest('a'))) close()});
  document.addEventListener('focusin',event=>{if(!button.contains(event.target)&&!menu.contains(event.target)) close()});
  window.matchMedia('(max-width:900px)').addEventListener?.('change',close);
})();
(()=>{
  const options = document.querySelectorAll('[data-shot]');
  for(const button of options) button.addEventListener('click',()=>{
    options.forEach(item=>item.setAttribute('aria-pressed',String(item===button)));
    const image=document.querySelector('#tour-image');
    image.src='assets/images/jarvis-'+button.dataset.shot+'.webp';
    image.alt=button.querySelector('strong').textContent.slice(3).trim()+' — Jarvis CRM';
    document.querySelector('#tour-link').href=document.querySelector('#tour-zoom').href=image.src;
  });
  const open=document.querySelector('#live-open');
  if(!open)return;
  const panel=open.closest('.live-panel'),wrap=panel.closest('.media-feature'),slot=panel.querySelector('#live-window'),cover=open.parentElement,close=panel.querySelector('#live-close'),status=panel.querySelector('#live-status');
  let timeout;
  open.hidden=false;
  open.addEventListener('click',()=>{
    const frame=document.createElement('iframe');
    frame.title='Edição atual de O Valor Capital';
    frame.referrerPolicy='no-referrer';
    frame.setAttribute('sandbox','allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox');
    frame.src='https://www.ovalorcapital.com.br/';
    wrap.classList.add('is-live');
    close.hidden=false;
    status.textContent='Abrindo a edição atual…';
    timeout=setTimeout(()=>{status.textContent='Se a página demorar, abra o portal em nova aba.'},12000);
    frame.addEventListener('load',()=>{
      if(!frame.isConnected)return;
      clearTimeout(timeout);
      status.textContent='Se o portal não aparecer, abra em nova aba.';
    });
    slot.replaceChildren(frame);
    panel.scrollIntoView({block:'start'});
    close.focus({preventScroll:true});
  });
  close.addEventListener('click',()=>{
    clearTimeout(timeout);
    slot.replaceChildren(cover);
    wrap.classList.remove('is-live');
    close.hidden=true;
    status.textContent='Prévia do portal. Abra para navegar na edição atual.';
    open.focus();
  });
})();
