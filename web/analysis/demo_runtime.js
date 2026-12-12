/* Navegación local de la demostración completa, sin salir a la web publicada. */
(() => {
  'use strict';
  const files = JSON.parse(document.getElementById('hi-files').textContent);
  const base = 'https://hotel-intelligence.preview/';
  const allowed = new Set(['index.html', 'servicios.html', 'dashboard.html', 'clientes.html', 'campanas.html', 'recuperacion.html']);
  let current = new URL('index.html', base);
  let frame = document.getElementById('hi-app');

  function resolve(target) { return new URL(target, current); }
  function asset(target) {
    const url = resolve(target);
    return url.origin === new URL(base).origin ? files[url.pathname.slice(1)] : null;
  }
  function bytes(record) {
    if (record.encoding !== 'base64') return record.body;
    const text = atob(record.body);
    return Uint8Array.from(text, character => character.charCodeAt(0));
  }
  function download(target) {
    const record = asset(target);
    if (!record) return;
    const url = URL.createObjectURL(new Blob([bytes(record)], { type: record.mime }));
    const link = document.createElement('a');
    link.href = url;
    link.download = resolve(target).pathname.split('/').pop();
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  }
  function fetchAsset(target) {
    const record = asset(target);
    return Promise.resolve(record
      ? new Response(bytes(record), { status: 200, headers: { 'Content-Type': record.mime } })
      : new Response('Archivo no incluido', { status: 404 }));
  }
  function readRoute() {
    return location.hash.startsWith('#/') ? location.hash.slice(2) : 'index.html';
  }
  function render(route) {
    const url = new URL(route, base);
    if (!allowed.has(url.pathname.slice(1))) return;
    current = url;
    const page = files[url.pathname.slice(1)];
    const doc = new DOMParser().parseFromString(page.body, 'text/html');
    doc.querySelectorAll('link[rel="stylesheet"]').forEach(link => {
      const record = asset(link.getAttribute('href'));
      if (!record) return;
      const style = doc.createElement('style');
      style.textContent = record.body;
      link.replaceWith(style);
    });
    doc.querySelectorAll('script[src]').forEach(script => {
      const src = script.getAttribute('src');
      if (src.startsWith('analytics.js')) { script.remove(); return; }
      const record = asset(src);
      if (!record) { script.remove(); return; }
      script.removeAttribute('src');
      script.removeAttribute('defer');
      script.removeAttribute('async');
      script.textContent = record.body
        .replace(/\b(?:window\.)?location\.search\b/g, 'window.HI_PREVIEW_ROUTE.search')
        .replace(/\b(?:window\.)?location\.pathname\b/g, 'window.HI_PREVIEW_ROUTE.pathname');
    });
    const setup = doc.createElement('script');
    setup.textContent = `
      window.HI_PREVIEW_ROUTE = ${JSON.stringify({search:url.search, pathname:url.pathname})};
      window.fetch = input => window.parent.HotelPreview.fetchAsset(typeof input === 'string' ? input : input.url);
      document.addEventListener('click', event => {
        const link = event.target.closest('a[href]');
        if (!link || event.defaultPrevented || event.button > 0) return;
        const href = link.getAttribute('href');
        if (!href || /^(blob:|data:|mailto:|tel:)/i.test(href)) return;
        if (href.startsWith('#')) {
          const element = document.getElementById(decodeURIComponent(href.slice(1)));
          if (element) { event.preventDefault(); element.scrollIntoView({block:'start'}); }
          return;
        }
        event.preventDefault();
        window.parent.HotelPreview.navigate(href);
      });
      document.addEventListener('DOMContentLoaded', () => {
        const hash = ${JSON.stringify(url.hash.slice(1))};
        if (hash) requestAnimationFrame(() => document.getElementById(decodeURIComponent(hash))?.scrollIntoView({block:'start'}));
      });`;
    doc.head.prepend(setup);
    document.title = doc.title + ' · Vista previa completa';
    const next = document.createElement('iframe');
    next.id = 'hi-app';
    next.title = doc.title;
    next.addEventListener('load', () => document.getElementById('hi-loading')?.remove(), { once:true });
    next.srcdoc = '<!doctype html>' + doc.documentElement.outerHTML;
    frame.replaceWith(next);
    frame = next;
  }
  function navigate(target) {
    const url = resolve(target);
    if (url.origin !== new URL(base).origin) {
      window.open(url.href, '_blank', 'noopener,noreferrer');
      return;
    }
    const path = url.pathname.slice(1);
    if (!allowed.has(path)) { download(target); return; }
    const route = path + url.search + url.hash;
    history.pushState({ route }, '', '#/' + route);
    if (url.pathname === current.pathname && url.search === current.search && url.hash) {
      current = url;
      frame.contentDocument?.getElementById(decodeURIComponent(url.hash.slice(1)))?.scrollIntoView({ block:'start' });
      return;
    }
    render(route);
  }
  window.HotelPreview = { navigate, fetchAsset };
  window.addEventListener('popstate', () => render(readRoute()));
  history.replaceState({ route:readRoute() }, '', '#/' + readRoute());
  render(readRoute());
})();
