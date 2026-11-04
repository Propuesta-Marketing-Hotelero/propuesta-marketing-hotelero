# Actualización de perfiles y revisión general

Aplicar sobre la última actualización de recomendaciones que ya estás utilizando.

1. Descomprime el ZIP fuera del repositorio.
2. Combina su carpeta web con vuestra carpeta web, reemplazando archivos coincidentes. No borres vuestra carpeta: este ZIP solo contiene cambios.
3. Mantén el servidor funcionando o, desde web, arráncalo con:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

4. Abre http://127.0.0.1:8000/dashboard.html?tab=recomendaciones y pulsa Cmd+Shift+R.

No hace falta instalar dependencias ni ejecutar análisis para ver la actualización: los datos están incluidos.

## Prueba rápida

- En familia: mueve edad, estancias previas y niños. La fidelidad cambia entre Nuevo, Silver, Gold y Platinum. La propuesta se identifica como simulada.
- Usar un huésped: consulta por nombre con edad, hotel y país. Si cambias su edad o sus estancias, el panel pasa a simulación y no modifica la ficha.
- Clientes: busca nombres y revisa el historial de estancias y reservas, con fechas e importes.
- Campañas: elige perfiles por viaje, edad, relación o gasto; revisa nombres y descarga la audiencia.
- Recuperación: consulta un huésped por nombre y prepara su borrador.
- Presentación: el paso 5 explica el nuevo flujo.

Demanda y Previsión conservan sus funciones y datos. No se incluyen prevision.py, prevision.json ni analisis.py en esta actualización. app.js es compartido por el dashboard: se actualiza para los otros apartados conservando exactamente las funciones de Demanda y Previsión.

Lee REVISION_REALIZADA.md para ver lo revisado y las comprobaciones. PROTECCION_DEMANDA_PREVISION.json contiene las huellas de los elementos protegidos.

Si más adelante cambias la base y quieres regenerar solo nombres/recomendaciones, desde web con el entorno del proyecto activo:

```bash
python analysis/recomendaciones.py
```

La base conserva claves internas para las relaciones; no se muestran como nombres en la interfaz.

## Archivos incluidos

- web/README.md
- web/analysis/generar_paginas.py
- web/analysis/historial.py
- web/analysis/identidades.py
- web/analysis/recomendaciones.py
- web/analysis/segmentacion.py
- web/analysis/segmentacion_marketing.py
- web/dist/app.js
- web/dist/campanas.html
- web/dist/clientes.html
- web/dist/dashboard.html
- web/dist/downloads/hotel_intelligence_proyecto.zip
- web/dist/downloads/perfiles_marketing_clientes.csv
- web/dist/downloads/segmentos_clientes.csv
- web/dist/experience.js
- web/dist/guest-labels.js
- web/dist/history.json
- web/dist/identities.json
- web/dist/index.html
- web/dist/presentacion.html
- web/dist/recommendation-engine.js
- web/dist/recommendation-ui.js
- web/dist/recommendations.json
- web/dist/recuperacion.html
- web/dist/servicios.html
- web/dist/style.css
