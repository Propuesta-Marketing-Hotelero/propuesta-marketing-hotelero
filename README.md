# propuesta-marketing-hotelero
## Web publicada

https://propuesta-marketing-hotelero.github.io/propuesta-marketing-hotelero/

La carpeta `web/dist` se publica sola en GitHub Pages con cada push a `main` (`.github/workflows/pages.yml`).

- **Activar Pages (una vez):** Settings → Pages → Source: *GitHub Actions*.
- **Google Analytics:** pegar el ID de medición (`G-…`) en `web/dist/analytics.js`. Solo se carga si el visitante acepta el aviso de cookies.
- **SEO:** títulos, descripciones, keywords y Open Graph se generan en `web/analysis/generar_paginas.py`; `sitemap.xml` y `robots.txt` están en `web/dist`. Para indexar: dar de alta la URL en Google Search Console y enviar el sitemap.
