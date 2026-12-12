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

Se agregan estancias completadas por cliente, sin usar nombres ni correos como variables de clustering. 5.909 clientes elegibles y 242 excluidos sin estancias completadas. Frecuencia, gasto medio, recencia, noches, grupo, niños, canal digital y seis tasas de servicios: 13 variables. Log1p para frecuencia/gasto/recencia, StandardScaler, K-means con random_state=42 y n_init=10. k entre 2 y 6, seleccionado por silhouette en muestra reproducible de 1.500. No se escala ni entrena sobre PCA: PCA solo muestra dos componentes, con 650 puntos reproducibles para legibilidad. Recencia: referencia 2026-10-11, un día tras la última salida. Se trata de análisis retrospectivo de todos los datos, no de asignación predictiva al reservar.
Los nombres de los grupos se basan en las características medias relativamente destacadas: no son categorías puras. Silhouette de aproximadamente 0,21: separación limitada.
Las afinidades de servicios se promedian por cliente: cada persona pesa igual, independientemente de su número de estancias.

## Recomendaciones: perfiles editables y huéspedes por nombre

La vista conserva los ejemplos En familia, En pareja, Por trabajo y Sin estancias. El modo Diseñar perfil permite mover sliders de edad, estancias previas y niños, además de seleccionar tipo de viaje, hotel, interés y aparcamiento. Esos valores no se guardan en las fichas. La fidelidad se deriva de estancias: Nuevo (0), Silver (1–2), Gold (3–5), Platinum (6 o más).

El modo Usar un huésped permite elegir una ficha por nombre, edad, hotel y país. Al cambiar sus características de perfil, la propuesta pasa a simulación y deja de atribuirle consumos históricos. Preferencias para la nueva estancia y servicios incluidos pueden ajustarse sin cambiar su ficha.

El ranking real combina frecuencia individual de uso (0,45), afinidad por tipo de viaje (0,35) y afinidad por cruce edad/viaje (0,20). En simulación se sustituye la frecuencia individual por uso del grupo de fidelidad; no se inventan compras de ese perfil. El cruce de edad requiere al menos 30 clientes. Si no los hay, se usa la afinidad por tipo de viaje. Los bonos de interés, niños y aparcamiento son reglas de diseño, no probabilidades aprendidas.

Se excluyen servicios incluidos, actividades infantiles sin niños y aparcamiento sin necesidad indicada. Solo las estancias completadas cuentan como consumo. Las cancelaciones pueden aportar interés declarado, pero no son consumo realizado. Los mensajes son borradores descargables y no se envían.

`analysis/recomendaciones.py` genera `recommendations.json` e `identities.json`. Este último conserva los nombres de la base sintética, repetidos en diferentes clientes; se añaden edad, hotel, país y, cuando hace falta, un ordinal de ficha para distinguirlos. Las claves de cliente siguen existiendo internamente, pero no aparecen como nombres de personas.

Para actualizar estos datos desde `web`:

```bash
python analysis/recomendaciones.py
```

No es necesario ejecutar análisis ni instalar dependencias para consultar los resultados incluidos mediante el servidor HTTP.

## Predicción

Demanda: número mensual de estancias completadas por fecha de llegada, no ocupación. Hay 69 meses (2021-01 a 2026-09). Referencia: mismo mes del año anterior. Ridge con tendencia, seno/coseno del mes y retardo de 12 meses. Los primeros 12 meses se usan para construir retardos. Test final: octubre 2025 a septiembre 2026; entrenamiento hasta septiembre 2025. Alpha en {1,10,100}, seleccionado mediante tres splits temporales internos solo en entrenamiento. El escalador se ajusta dentro de cada partición. Los retardos del test pertenecen al entrenamiento: no se usa la demanda del test para construirlos.
Se calculan MAE y RMSE para ambas alternativas por hotel y cadena. Se escoge por MAE en el test y después se reajusta con todo el histórico para proyectar los tres meses siguientes. La selección se basa en el test mostrado, sin segundo test independiente: no es garantía de generalización. Las proyecciones por hotel no se reconcilian con el agregado de cadena. El control de escenario es un multiplicador manual, no un intervalo de confianza ni una predicción de efecto comercial.

Pestaña Previsión (`analysis/prevision.py` → `dist/prevision.json`): Holt-Winters aditivo (tendencia y estacionalidad de 12 meses), como en el notebook de predicción, sobre ingresos (importe_total de estancias Completadas) y clientes únicos por mes de llegada. Se evalúa con los últimos 12 meses (octubre 2025 a septiembre 2026) entrenando solo con los anteriores, se compara por MAE con el mismo mes del año anterior y se reajusta con todo el histórico para proyectar 24 meses. A diferencia del notebook, que filtraba cancelada == 0 e incluía no-shows, aquí se usan solo estancias Completadas, igual que en el resto de la web. Se muestra como «ingresos» y no como «beneficios»: no hay costes en la base. Sin intervalos de confianza.

## Límites

Los patrones de una base sintética dependen de cómo se generó. Los modelos no prueban efectos de marketing, rentabilidad ni incrementos de ingresos. El análisis no incluye capacidad, costes, comisiones ni disponibilidad, por lo que no calcula ocupación o beneficio. La web es estática y explora resultados previamente calculados en Python. Para actualizar modelos hay que volver a ejecutar el script.

## Navegación y nuevas herramientas

- `index.html`: portada comercial.
- `servicios.html`: oferta conceptual, entregables y formulario que descarga una solicitud en TXT; no envía ni almacena datos.
- `dashboard.html`: indicadores, segmentación, recomendación, demanda y previsión Holt-Winters. Acepta `?tab=recomendaciones` o `?tab=prevision`.
- `clientes.html`: historial completo, gasto de estancias, nivel actual y exportación; acepta un parámetro de nombre para abrir una ficha concreta.
- `campanas.html`: audiencia por grupo/hotel/servicio, presupuesto y economía de una campaña hipotética.
- `recuperacion.html`: candidatos sin regreso posterior a la última cancelación estimada, filtros y borrador descargable.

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


## Segmentación independiente

Ejecutar desde `web`:

```bash
python analysis/segmentacion.py
```

Este comando actualiza solo la segmentación y sus asignaciones en `results.json`, `history.json`, los CSV y los resúmenes de evaluación. No ejecuta ni modifica Holt-Winters ni `prevision.json`. Para regenerar todos los indicadores y el análisis general, `python analysis/analisis.py` utiliza el mismo módulo de segmentación.

Se genera una fila por cliente con estancias completadas. Se conservan las 13 variables del proyecto: frecuencia, importe medio, recencia, noches, tamaño del grupo, niños, canal digital y seis proporciones de uso de servicios. Se omiten las variables constantes. Se transforma con log1p frecuencia/importe/recencia y se estandarizan las variables antes de K-means. No se incluyen nombre, correo, ID, nivel de fidelización derivado ni valoraciones con ausencias.

Se comparan k=2…6 sobre todos los clientes. La silhouette se mide en la misma muestra aleatoria de hasta 1.500 personas para cada candidato y se maximiza sin redondear. También se muestran Davies–Bouldin, tamaño del grupo menor y estabilidad ARI al repetir el k elegido con semillas 7 y 21. La estabilidad sobre los mismos datos no equivale a validación comercial. PCA solo muestra dos componentes; no modifica el espacio usado para el clustering.

Los perfiles se nombran tras observar sus medias. Una silhouette cercana a 0,21 implica solapamiento. No se fuerzan cinco categorías ni se tratan los grupos como segmentos puros. Las afinidades de servicios son medias por cliente y describen los datos utilizados para formar grupos; no validan probabilidades de compra.

`dist/downloads/evaluacion_segmentacion.json` permite consultar los candidatos y los parámetros. `segmentos_clientes.csv` incluye el perfil de cada cliente. Las recomendaciones utilizan el módulo comercial descrito en el apartado correspondiente.

En Python 3.14, esta versión fija pandas 2.3.3 en lugar de 2.2.3. Si ya utilizas un entorno, actualiza las dependencias con `python -m pip install --only-binary=:all: -r requirements.txt`.

## Perfiles de marketing: presentación comercial

La vista principal de Segmentos utiliza lenguaje comercial y cuatro criterios complementarios:

- Tipo de viaje: Familia, Pareja, Negocios, Grupo amigos y Solo.
- Edad: 18–25, 26–35, 36–45, 46–60 y 61 o más.
- Relación con el hotel: primera estancia (1), ya han vuelto (2–3), habituales (4–5), alta frecuencia (6 o más). Son etapas comerciales, no los niveles oficiales de fidelización de la base.
- Gasto medio por estancia: cuatro tramos delimitados por los cuartiles del histórico.

Cada criterio clasifica a las mismas 5.909 personas con estancias completadas. Por eso no deben sumarse los tamaños de grupos de criterios diferentes. Edad y tipo de viaje se toman de la última estancia completada, ordenada por salida/llegada/identificador. No describen necesariamente la edad ni las preferencias actuales. La edad no determina intereses.

Las tarjetas muestran tamaño, peso de la audiencia, importe por estancia y noches, además de acciones orientativas y mensajes de ejemplo. Los servicios más elegidos se calculan como porcentaje de clientes que contrataron el servicio alguna vez en sus estancias completadas. No equivalen a probabilidades de compra.

El cruce Edad × Tipo de viaje forma 25 combinaciones mutuamente excluyentes y permite consultar una audiencia concreta. No se envían campañas ni se demuestra un efecto sobre ventas. K-means se mantiene como análisis complementario dentro de un desplegable, sin forzar más clusters.

Para actualizar únicamente estos perfiles:

```bash
python analysis/segmentacion_marketing.py
```

`analisis.py` y `segmentacion.py` también regeneran estos perfiles. Los datos están incluidos en results.json; además se exportan perfiles_marketing_clientes.csv y perfiles_marketing_resumen.json.


## Revisión de experiencia de uso (4 de noviembre de 2026)

- Clientes muestra nombres ficticios, edad, país, hotel, fidelidad e historial con fechas; mantiene separadas reservas y estancias completadas.
- Campañas utiliza las divisiones comerciales de la segmentación y permite elegir edad, tipo de viaje, recurrencia o gasto. El orden por nombre no equivale a un ranking de compra.
- Recuperación utiliza nombres y una fecha de corte explícita (2026-11-04), excluyendo huéspedes con regreso posterior a su cancelación estimada. No muestra reservas como ingresos perdidos garantizados.
- Las descargas de uso comercial identifican por nombres/contexto, no por códigos de cliente. La base original y las relaciones internas conservan sus claves para poder unir los registros.
- Demanda y Previsión mantienen el código y los datos previos: esta revisión no los recalcula ni cambia sus gráficos, métricas o controles.


## Diseño inmersivo (diciembre de 2026)

La portada incorpora un hotel construido con HTML y CSS en tres dimensiones, movimiento ligado al scroll y un recorrido visual por segmentación, recomendaciones y demanda. El desplazamiento es nativo: no se captura la rueda ni se fuerza el avance entre pantallas.

Servicios, Clientes, Campañas y Recuperación comparten la nueva navegación y la identidad visual. El laboratorio conserva el contenido de su bloque principal, style.css, su lógica y sus datos originales. Su cabecera y pie comparten la navegación del resto de páginas, con Inicio y un enlace visible para volver a la portada. No se recalculan modelos.

- `analysis/portada_inmersiva.html`: contenido de la nueva portada.
- `dist/immersive.css`: estilos y perspectivas 3D.
- `dist/immersive.js`: animación al hacer scroll, revelado progresivo y menú móvil.
- `analysis/generar_paginas.py`: regenera las páginas conservando el diseño nuevo.

El diseño no requiere librerías, paquetes JavaScript, fuentes externas ni modelos 3D descargados. Los gráficos conceptuales de la portada están identificados como ilustraciones; los resultados calculados se consultan en el laboratorio.

Se respeta la preferencia del dispositivo de reducir movimiento. En ese caso se muestran los tres bloques sin animación ni sección fijada. En pantallas móviles de poca altura también se utiliza esa disposición. Sin JavaScript se conserva el contenido y la navegación.

Para ver la web basta con ejecutar desde la raíz del repositorio:

```bash
python -m http.server 8000 --directory web/dist
```

Abrir http://localhost:8000. No hace falta crear un entorno ni instalar dependencias para visualizarla.

Para regenerar solo el HTML (sin entrenar ni cambiar los datos):

```bash
python web/analysis/generar_paginas.py
```

Para actualizar el ZIP descargable del laboratorio después de editar archivos:

```bash
python web/analysis/empaquetar.py
```


### Navegación y demostración completa

Todas las páginas incluyen Inicio en el menú. Servicios, Análisis, Clientes, Campañas y Recuperación incorporan también Volver al inicio. El logotipo conduce a la portada.

La demostración HTML autónoma incluye las seis páginas, sus datos y las descargas. Permite navegar sin salir a la web publicada, sin instalar dependencias y sin activar herramientas de seguimiento. Para regenerarla:

```bash
python web/analysis/generar_demo_completa.py Hotel_Intelligence_Web_Completa.html
```

La versión de producción continúa siendo multipágina en web/dist, con las integraciones de analítica existentes.


## Animaciones de las páginas interiores

Servicios, Clientes, Campañas, Recuperación y el laboratorio cargan `interior-motion.css` e `interior-motion.js`. La portada conserva sus efectos originales.

Los títulos y las tarjetas aparecen de forma progresiva. Los bloques informativos sin controles tienen una inclinación ligera al pasar el ratón; los formularios y las tablas mantienen su posición. Los botones, campos y filas tienen respuestas visuales discretas.

Los efectos no cambian valores, no añaden clics ni sustituyen los eventos de los controles. Al escribir, cambiar un filtro o mover un slider, se cancelan las animaciones de entrada y no se inician nuevas sobre esos cambios inmediatos.

En Demanda y Previsión no se animan los paneles ni se añaden efectos sobre sus gráficos. Se conservan sus datos, motores, CSS original y contenido HTML del laboratorio. La preferencia del dispositivo de reducir movimiento desactiva los efectos nuevos. Sin JavaScript, el contenido permanece visible.

El generador incorpora una versión de caché calculada a partir de ambos archivos de animación. Al editarlos y regenerar las páginas, el navegador solicita su versión nueva.
