# Paso 1: integrar la segmentación

Este ZIP solo contiene archivos nuevos o modificados respecto al main que compartiste.

1. Sitúate en tu rama feature/segmentacion-recomendaciones.
2. Descomprime el ZIP fuera del repositorio.
3. Copia el contenido de la carpeta web del ZIP dentro de la carpeta web que ya tienes, conservando la estructura y reemplazando los archivos coincidentes. NO borres tu carpeta web: el ZIP no incluye todo el proyecto.
4. Los resultados ya están calculados. Desde web, abre la web como antes:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

5. Abre http://127.0.0.1:8000/dashboard.html?tab=segmentos y recarga con Cmd+Shift+R si ves la versión anterior.
6. Prueba los dos grupos, las métricas y las descargas. Comprueba también la pestaña Previsión.

Para recalcular, con tu entorno virtual activo y desde web:

```bash
python -m pip install --only-binary=:all: -r requirements.txt
python analysis/segmentacion.py
```

Si cambiaste la base original, ejecuta primero python analysis/analisis.py: reutiliza el nuevo módulo de segmentación y mantiene el análisis general. El comando independiente comprueba que la base coincide con la del análisis general.

## Qué incluye este paso

- Un módulo independiente, reutilizado por analisis.py.
- Validaciones de columnas, duplicados, ausencias, valores, canales y fechas.
- Una fila por cliente y proporciones por cliente para los servicios.
- K-means con k=2…6 y comparación sobre la misma muestra para silhouette.
- Davies–Bouldin y repetición con otras dos semillas para valorar estabilidad.
- Nombres descriptivos, acción orientativa y explicaciones en la web.
- CSV por cliente y evaluación JSON descargables.
- Dependencia pandas actualizada a 2.3.3 por el problema previo con Python 3.14.

## Resultado de esta base

5.909 clientes agrupados y 242 excluidos sin estancias completadas.
G1: Viajes con niños, 1.768 clientes.
G2: Viajes principalmente sin niños, 4.141 clientes.
Silhouette aproximada 0,208: separación limitada. La estabilidad al repetir semillas no demuestra validez comercial. No se fuerzan categorías perfectas ni una cantidad fija de perfiles.

## Alcance

Se conserva la predicción de demanda de vuestro main: prevision.py y prevision.json no cambian. Se ha comprobado que los agregados y las previsiones anteriores coinciden con los originales. Las recomendaciones siguen usando las reglas previas; su mejora será el siguiente paso.

## Archivos incluidos

- web/README.md
- web/analysis/analisis.py
- web/analysis/resultados.json
- web/analysis/segmentacion.py
- web/dist/app.js
- web/dist/downloads/evaluacion_segmentacion.json
- web/dist/downloads/hotel_intelligence_proyecto.zip
- web/dist/downloads/resultados_analisis.json
- web/dist/downloads/segmentos_clientes.csv
- web/dist/results.json
- web/requirements.txt
