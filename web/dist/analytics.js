// Google Analytics 4 y Contentsquare (antes Hotjar) con consentimiento previo (RGPD / LSSI).
// 1. Crea una propiedad en https://analytics.google.com (Admin > Flujos de datos > Web).
// 2. Pega aquí tu ID de medición (empieza por "G-"). Si está vacío, no se carga nada.
const GA_MEASUREMENT_ID = 'G-P2Q6QBHM9W';
// ID del tag de Contentsquare (Analysis setup > Install tag). Vacío = no se carga.
const CS_TAG_ID = '7839258eea8ee';

(function () {
  const useGA = /^G-[A-Z0-9]+$/.test(GA_MEASUREMENT_ID);
  const useCS = /^[a-z0-9]+$/.test(CS_TAG_ID);
  if (!useGA && !useCS) return;
  const KEY = 'hi-analytics-consent';
  let choice = null;
  try { choice = localStorage.getItem(KEY); } catch (e) {}

  function loadAll() {
    if (useGA) loadGA();
    if (useCS) {
      const c = document.createElement('script');
      c.defer = true;
      c.src = 'https://t.contentsquare.net/uxa/' + CS_TAG_ID + '.js';
      document.head.appendChild(c);
    }
  }

  function loadGA() {
    const s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_MEASUREMENT_ID;
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    gtag('js', new Date());
    gtag('config', GA_MEASUREMENT_ID, { anonymize_ip: true });
  }

  function save(value) { try { localStorage.setItem(KEY, value); } catch (e) {} }

  if (choice === 'granted') { loadAll(); return; }
  if (choice === 'denied') return;

  function showBanner() {
    const box = document.createElement('div');
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-label', 'Preferencias de cookies');
    box.style.cssText = 'position:fixed;left:20px;right:20px;bottom:20px;max-width:560px;margin:auto;z-index:50;background:#203f36;color:#f4f6eb;padding:20px 22px;border-radius:8px;box-shadow:0 8px 30px #0003;font:12px/1.7 Arial,sans-serif;display:flex;flex-wrap:wrap;gap:14px;align-items:center';
    box.innerHTML = '<p style="margin:0;flex:1 1 260px">Usamos Google Analytics y Contentsquare para medir las visitas y ver cómo se usa esta web académica (mapas de calor y grabaciones anónimas). Solo se activan si lo aceptas.</p>' +
      '<div style="display:flex;gap:8px"><button data-c="denied" style="border:1px solid #ffffff55;background:transparent;color:#f4f6eb;border-radius:4px;padding:9px 14px;cursor:pointer">Rechazar</button>' +
      '<button data-c="granted" style="border:0;background:#e3edcd;color:#203f36;border-radius:4px;padding:9px 14px;cursor:pointer">Aceptar</button></div>';
    box.addEventListener('click', function (ev) {
      const c = ev.target.getAttribute && ev.target.getAttribute('data-c');
      if (!c) return;
      save(c);
      box.remove();
      if (c === 'granted') loadAll();
    });
    document.body.appendChild(box);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', showBanner);
  else showBanner();
})();
