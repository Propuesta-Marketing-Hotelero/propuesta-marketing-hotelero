# Hotel Intelligence

Prototipo académico de marketing hotelero. Datos sintéticos; no representa resultados de un hotel real ni un servicio comercial activo.

## Arranque

Desde la carpeta del proyecto, con Python 3.11 o posterior:

```bash
python3 -m venv .venv
source .venv/bin/activate
cd web
python -m pip install -r requirements.txt

python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

En Windows, activar con `.venv\Scripts\activate`.
Abrir http://localhost:8000. No abrir index.html con doble clic: la web carga results.json y prevision.json mediante HTTP.
Los resultados ya están incluidos y se pueden consultar sin entrenar: para ello basta con el último comando.

Para analizar otra copia con el mismo esquema de 58 columnas:

```bash
python analysis/analisis.py /ruta/a/reservas.csv
```

## Contenido

- `data/reservas.csv`: base sintética original, sin modificar, con identidades y correos ficticios.
- `analysis/analisis.py`: validaciones, agregados, clustering, recomendaciones por afinidad de grupos y predicción.
- `analysis/prevision.py`: previsión Holt-Winters de ingresos y clientes únicos (las gráficas del notebook `Prediccion_de_demanda/prediccion.ipynb`), por hotel y cadena.
- `analysis/resultados.json`: auditoría, descripción de segmentos y métricas por hotel.
- `dist/`: web, datos derivados y tablas CSV descargables.
- `requirements.txt`: versiones usadas en el análisis.

## Definiciones

Cada fila original representa una reserva. El histórico se agrega por mes de llegada; 2026 solo llega hasta septiembre. No comparar el total de 2026 con un año entero como si la cobertura fuese igual.
Ingresos: suma de importe_total en reservas Completadas. No incluye Cancelada ni No-show. No hay evidencia sobre ingresos por penalizaciones. Cancelación: Cancelada / todas las reservas. No-show se separa. Repetición: reservas marcadas repetidor / reservas; no mide personas únicas. Valoración: media entre respuestas de estancias completadas. NPS: 100 × (promotores 9–10 menos detractores 0–6) / respuestas válidas, no media de la columna nps.

## Segmentación

Se agregan estancias completadas por cliente, sin nombres ni correos. 5.909 clientes elegibles y 242 excluidos sin estancias completadas. Frecuencia, gasto medio, recencia, noches, grupo, niños, canal digital y seis tasas de servicios: 13 variables. Log1p para frecuencia/gasto/recencia, StandardScaler, K-means con random_state=42 y n_init=10. k entre 2 y 6, seleccionado por silhouette en muestra reproducible de 1.500. No se escala ni entrena sobre PCA: PCA solo muestra dos componentes, con 650 puntos reproducibles para legibilidad. Recencia: referencia 2026-10-11, un día tras la última salida. Se trata de análisis retrospectivo de todos los datos, no de asignación predictiva al reservar.
Los nombres de los grupos se basan en las características medias relativamente destacadas: no son categorías puras. Silhouette de aproximadamente 0,21: separación limitada.
Las afinidades de servicios se promedian por cliente: cada persona pesa igual, independientemente de su número de estancias.

## Recomendaciones

La web usa afinidad de servicios del grupo, preferencia explícita y reglas: +0,6 por interés, +0,5 a actividades infantiles cuando hay niños, +0,15 a aparcamiento en negocios. Esos bonos son heurísticos, no probabilidades. Se excluyen servicios de la última reserva y actividades infantiles si no hay niños. No se envían campañas. La última reserva no necesariamente está activa: las sugerencias sirven para simular una próxima propuesta. No se incluye evaluación de conversión porque no hay campañas controladas.

## Predicción

Demanda: número mensual de estancias completadas por fecha de llegada, no ocupación. Hay 69 meses (2021-01 a 2026-09). Referencia: mismo mes del año anterior. Ridge con tendencia, seno/coseno del mes y retardo de 12 meses. Los primeros 12 meses se usan para construir retardos. Test final: octubre 2025 a septiembre 2026; entrenamiento hasta septiembre 2025. Alpha en {1,10,100}, seleccionado mediante tres splits temporales internos solo en entrenamiento. El escalador se ajusta dentro de cada partición. Los retardos del test pertenecen al entrenamiento: no se usa la demanda del test para construirlos.
Se calculan MAE y RMSE para ambas alternativas por hotel y cadena. Se escoge por MAE en el test y después se reajusta con todo el histórico para proyectar los tres meses siguientes. La selección se basa en el test mostrado, sin segundo test independiente: no es garantía de generalización. Las proyecciones por hotel no se reconcilian con el agregado de cadena. El control de escenario es un multiplicador manual, no un intervalo de confianza ni una predicción de efecto comercial.

Pestaña Previsión (`analysis/prevision.py` → `dist/prevision.json`): Holt-Winters aditivo (tendencia y estacionalidad de 12 meses), como en el notebook de predicción, sobre ingresos (importe_total de estancias Completadas) y clientes únicos por mes de llegada. Se evalúa con los últimos 12 meses (octubre 2025 a septiembre 2026) entrenando solo con los anteriores, se compara por MAE con el mismo mes del año anterior y se reajusta con todo el histórico para proyectar 24 meses. A diferencia del notebook, que filtraba cancelada == 0 e incluía no-shows, aquí se usan solo estancias Completadas, igual que en el resto de la web. Se muestra como «ingresos» y no como «beneficios»: no hay costes en la base. Sin intervalos de confianza.

## Límites

Los patrones de una base sintética dependen de cómo se generó. Los modelos no prueban efectos de marketing, rentabilidad ni incrementos de ingresos. El análisis no incluye capacidad, costes, comisiones ni disponibilidad, por lo que no calcula ocupación o beneficio. La web es estática y explora resultados previamente calculados en Python. Para actualizar modelos hay que volver a ejecutar el script.

## Navegación y nuevas herramientas

- `index.html`: portada comercial.
- `servicios.html`: oferta conceptual, entregables y formulario que descarga una solicitud en TXT; no envía ni almacena datos.
- `dashboard.html`: indicadores, segmentación, recomendación, demanda y previsión Holt-Winters. Acepta `?tab=recomendaciones&client=C00003` o `?tab=prevision`.
- `clientes.html`: historial completo, gasto de estancias, nivel actual y exportación; acepta `?cliente=C00003`.
- `campanas.html`: audiencia por grupo/hotel/servicio, presupuesto y economía de una campaña hipotética.
- `recuperacion.html`: candidatos sin regreso posterior a la última cancelación estimada, filtros y borrador descargable.
- `presentacion.html`: ocho pasos con notas de exposición, navegación por teclado y enlaces a herramientas. Acepta `?paso=1` y recuerda el paso durante la sesión del navegador.

Para regenerar todo tras cambiar la base, ejecutar desde la raíz:

```bash
python analysis/analisis.py
python analysis/prevision.py
python analysis/historial.py
python analysis/generar_paginas.py
python analysis/empaquetar.py
```

`analysis/plantilla.html` conserva la estructura original que utiliza el generador de páginas. `dist/common.js` contiene utilidades comunes y `dist/experience.js` las interacciones de las nuevas páginas. Los historiales derivados no incluyen nombres ni correos. El ZIP original sí incluye la base sintética completa.

### Reglas de recuperación

Corte fijo: 2026-10-29. La fecha de cancelación se estima como llegada menos dias_antes_cancelacion. Por persona se toma la cancelación más reciente por esa fecha y se excluye si existe una estancia Completada con llegada posterior a la cancelación y salida no posterior al corte. No se incluyen No-show. Resultado: 2.469 personas con cancelaciones; 1.680 ya regresaron; 789 sin regreso posterior. La antigüedad se mide desde la fecha estimada de cancelación, no desde la llegada cancelada.

Los importes registrados en reservas canceladas suelen ser cero y no representan necesariamente el valor inicial de la reserva. No se interpretan como pérdidas confirmadas ni ingresos recuperables. No se dispone de consentimiento de marketing: los listados son académicos, y las propuestas se descargan como borradores, sin envío.

### Fórmulas del simulador de campañas

Audiencia: clientes con al menos una estancia completada del grupo seleccionado, cuyo último hotel coincide con el filtro y que no tienen el servicio incluido en su última reserva. Actividades infantiles requiere niños en esa reserva. Se ordena por identificador, no por propensión a compra.

- Contactos = min(audiencia, floor(presupuesto / coste por contacto)).
- Coste efectivo = contactos × coste por contacto.
- Ventas esperadas = contactos × conversión supuesta; pueden ser fraccionarias.
- Ingresos brutos = ventas esperadas × precio.
- Contribución neta = ingresos brutos × margen supuesto − coste efectivo.
- ROI de contribución = contribución neta / coste efectivo; no aplica si el coste es cero.
- Conversión de equilibrio = coste efectivo / (contactos × precio × margen), cuando ese denominador es positivo.

No incluye impuestos ni otros costes fijos. Precio, margen, conversión y coste son supuestos editables, sin validación comercial. El formulario de servicios procesa los campos localmente en el navegador y descarga un TXT. No hay servicio de recepción, envío de correo ni base de leads.
