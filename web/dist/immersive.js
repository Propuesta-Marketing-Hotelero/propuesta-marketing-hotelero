/* Presentación visual: no lee ni modifica los datos o los modelos del laboratorio. */
(() => {
  'use strict';
  const root = document.documentElement;
  const media = window.matchMedia('(prefers-reduced-motion: reduce)');
  const compact = window.matchMedia('(max-height: 740px) and (max-width: 760px)');
  const story = document.querySelector('.hi-story');
  const scenes = [...document.querySelectorAll('.hi-hotel-scene, .hi-story')];
  const chapters = [...document.querySelectorAll('[data-hi-chapter]')];
  const panels = [...document.querySelectorAll('[data-hi-panel]')];
  const steps = [...document.querySelectorAll('[data-hi-step]')];
  const clamp = (n, min = 0, max = 1) => Math.min(max, Math.max(min, n));
  document.querySelectorAll('.hi-site[data-page="servicios"] .page-intro, .hi-site[data-page="servicios"] .services article, .hi-site[data-page="servicios"] .offer, .hi-site[data-page="servicios"] #solicitud .heading').forEach(element => element.setAttribute('data-hi-reveal', ''));
  let active = -1;
  let queued = false;
  let running = false;
  let observer;

  // El contenido está visible por defecto, también cuando JavaScript no está disponible.
  function chapter(index) {
    if (active === index) return;
    active = index;
    chapters.forEach((element, i) => { element.hidden = i !== index; });
    panels.forEach((element, i) => { element.hidden = i !== index; });
    steps.forEach((element, i) => element.setAttribute('aria-pressed', String(i === index)));
    story.dataset.phase = String(index);
  }

  function render() {
    queued = false;
    if (!running) return;
    const height = window.innerHeight;
    for (const scene of scenes) {
      const rect = scene.getBoundingClientRect();
      if (rect.bottom < 0 || rect.top > height) continue;
      if (scene === story) {
        const stickyTop = parseFloat(getComputedStyle(scene).getPropertyValue('--hi-sticky-top')) || 68;
        const distance = Math.max(1, rect.height - height + stickyTop);
        const progress = clamp((stickyTop - rect.top) / distance);
        scene.style.setProperty('--hi-progress', progress.toFixed(4));
        const local = progress * 3;
        scene.style.setProperty('--hi-tilt', `${-14 + Math.sin(progress * Math.PI * 2) * 7}deg`);
        scene.style.setProperty('--hi-lift', `${Math.sin(progress * Math.PI) * -30}px`);
        chapter(Math.min(2, Math.floor(local)));
      } else {
        const progress = clamp(-rect.top / Math.max(height, rect.height), -.4, 1);
        scene.style.setProperty('--hi-hero-scroll', progress.toFixed(4));
      }
    }
  }

  function requestRender() {
    if (!queued && running) { queued = true; requestAnimationFrame(render); }
  }

  function configure() {
    observer?.disconnect();
    window.removeEventListener('scroll', requestRender);
    window.removeEventListener('resize', requestRender);
    running = !media.matches && !compact.matches;
    root.classList.toggle('hi-motion', running);
    if (story) {
      active = -1;
      if (running) chapter(0);
      else {
        chapters.forEach(element => { element.hidden = false; });
        panels.forEach(element => { element.hidden = false; });
        steps.forEach(element => element.setAttribute('aria-pressed', 'false'));
      }
    }
    if (running && 'IntersectionObserver' in window) {
      observer = new IntersectionObserver(entries => {
        for (const entry of entries) if (entry.isIntersecting) {
          entry.target.classList.add('hi-revealed');
          observer.unobserve(entry.target);
        }
      }, { threshold: .12 });
      document.querySelectorAll('[data-hi-reveal]').forEach(element => observer.observe(element));
    } else document.querySelectorAll('[data-hi-reveal]').forEach(element => element.classList.add('hi-revealed'));
    if (running) {
      window.addEventListener('scroll', requestRender, { passive: true });
      window.addEventListener('resize', requestRender, { passive: true });
      requestRender();
    }
  }

  steps.forEach(button => button.addEventListener('click', () => {
    const index = Number(button.dataset.hiStep);
    if (!running) { chapters[index]?.scrollIntoView({ behavior: 'instant', block: 'center' }); return; }
    const stickyTop = parseFloat(getComputedStyle(story).getPropertyValue('--hi-sticky-top')) || 68;
    const rect = story.getBoundingClientRect();
    const distance = Math.max(1, rect.height - window.innerHeight + stickyTop);
    window.scrollTo({ top: window.scrollY + rect.top - stickyTop + ((index + .5) / 3) * distance, behavior: 'smooth' });
  }));

  // Menú de navegación accesible en pantallas pequeñas.
  const menu = document.querySelector('.hi-menu-toggle');
  const nav = document.querySelector('#hi-nav');
  const closeMenu = () => {
    menu?.setAttribute('aria-expanded', 'false');
    nav?.classList.remove('hi-nav-open');
  };
  menu?.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('hi-nav-open', open);
  });
  nav?.addEventListener('click', event => { if (event.target.closest('a')) closeMenu(); });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu?.getAttribute('aria-expanded') === 'true') { closeMenu(); menu.focus(); }
  });
  window.addEventListener('pageshow', requestRender);
  media.addEventListener?.('change', configure);
  compact.addEventListener?.('change', configure);
  configure();
})();
