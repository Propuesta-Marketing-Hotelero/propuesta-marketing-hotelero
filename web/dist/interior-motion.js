/* Efectos decorativos independientes de los modelos, los datos y los formularios. */
(() => {
  'use strict';
  const body = document.body;
  if (!body.classList.contains('hi-interior-animations')) return;
  const main = document.querySelector('main');
  if (!main) return;
  const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  const running = new Set();
  const pending = new Set();
  let seen = new WeakSet();
  let intersection;
  let queued = false;
  let enabled = false;
  let lastInput = -Infinity;
  let sequence = 0;

  const selector = [
    '.page-intro > .eyebrow', '.page-intro > h1', '.page-intro > p',
    '.workspace > .workspace-head', '.workspace .grid > .panel',
    '.workspace .kpis > .kpi', '.workspace .profile-title',
    '.workspace .secondary.panel', '.workspace .notice',
    '.hi-site[data-page="servicios"] .process article',
    '.hi-site[data-page="servicios"] #solicitud .panel',
    '#content > .kpis > .kpi', '#content > .grid > .panel',
    '#content > .grid.secondary > .panel',
    '#content .market-intro', '#content .market-facts',
    '#content .market-card', '#content .market-cross',
    '#content .market-layout > .panel',
    '#content .reco-result-title', '#content .reco-offer',
    '#content .reco-campaign'
  ].join(',');

  function isProtected(element) {
    const selected = document.querySelector('.tabs [data-tab][aria-selected="true"]');
    return ['demanda', 'prevision'].includes(selected?.dataset.tab) && Boolean(element.closest('#content'));
  }

  function isEditing(element) {
    const active = document.activeElement;
    return performance.now() - lastInput < 450 ||
      (active && active.matches('input, select, textarea, [contenteditable="true"]') && element.contains(active));
  }

  function play(element, delay = 0) {
    if (!enabled || !element.isConnected || isProtected(element) || isEditing(element)) return;
    // No se oculta contenido ni se mantienen transformaciones al finalizar.
    const animation = element.animate([
      { opacity: .58, transform: 'translate3d(0, 14px, 0)' },
      { opacity: 1, transform: 'translate3d(0, 0, 0)' }
    ], { duration: 520, delay, easing: 'cubic-bezier(.2,.7,.25,1)', fill: 'backwards' });
    running.add(animation);
    animation.finished.then(() => running.delete(animation), () => running.delete(animation));
  }

  function register(element) {
    if (seen.has(element) || isProtected(element)) return;
    seen.add(element);
    // La portada de Servicios ya tiene sus propios revelados; evitamos duplicarlos.
    if (element.closest('[data-hi-reveal]') || isEditing(element)) return;
    if (intersection) { pending.add(element); intersection.observe(element); }
    else play(element);
  }

  function scan() {
    queued = false;
    if (!enabled) return;
    const content = document.getElementById('content');
    if (content) {
      const protectedTab = isProtected(content);
      content.classList.toggle('hi-animated-zone', !protectedTab);
      // Si cambia de pestaña, retiramos los elementos que ya no están en pantalla.
      for (const element of pending) {
        if (!element.isConnected || isProtected(element)) {
          intersection?.unobserve(element);
          pending.delete(element);
        }
      }
    }
    main.querySelectorAll(selector).forEach(register);
    main.querySelectorAll('.process article, .reco-offer, .workspace .panel').forEach(element => {
      if (isProtected(element)) return;
      const hasControls = element.querySelector('input, select, textarea, button, a, table, svg, [role="img"]');
      element.classList.toggle('hi-depth-surface', finePointer.matches && !hasControls);
    });
  }

  function schedule() {
    if (!queued && enabled) { queued = true; requestAnimationFrame(scan); }
  }

  function configure() {
    intersection?.disconnect();
    pending.clear();
    for (const animation of running) animation.cancel();
    running.clear();
    enabled = !preference.matches && typeof Element.prototype.animate === 'function';
    body.classList.toggle('hi-interior-live', enabled);
    seen = new WeakSet();
    sequence = 0;
    intersection = undefined;
    if (enabled && 'IntersectionObserver' in window) {
      intersection = new IntersectionObserver(entries => {
        for (const entry of entries) if (entry.isIntersecting) {
          intersection.unobserve(entry.target);
          pending.delete(entry.target);
          play(entry.target, (sequence++ % 4) * 35);
        }
      }, { threshold: .08 });
    }
    scan();
  }

  // Los cambios de filtros y sliders conservan su respuesta inmediata.
  const inputActivity = () => {
    lastInput = performance.now();
    for (const animation of running) animation.cancel();
  };
  document.addEventListener('input', inputActivity, { passive: true, capture: true });
  document.addEventListener('change', inputActivity, { passive: true, capture: true });
  document.addEventListener('focusin', event => {
    if (event.target.matches('input, select, textarea, button, a')) {
      for (const animation of running) animation.cancel();
    }
  });
  if ('MutationObserver' in window) {
    new MutationObserver(records => {
      if (records.some(record => record.addedNodes.length)) schedule();
    }).observe(main, { childList: true, subtree: true });
  }
  preference.addEventListener?.('change', configure);
  finePointer.addEventListener?.('change', schedule);
  window.addEventListener('pageshow', schedule);
  configure();
})();
