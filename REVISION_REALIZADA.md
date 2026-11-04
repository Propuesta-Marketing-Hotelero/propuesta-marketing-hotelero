# Revisión de la web — 4 de noviembre de 2026

## Recomendaciones

Se mantienen los cuatro ejemplos rápidos. Se añaden sliders de edad, fidelidad por estancias previas y niños. El tipo de viaje, el interés, el hotel, el aparcamiento y los servicios incluidos se pueden adaptar. En Diseñar perfil se trabaja con un escenario; en Usar un huésped se parte de una ficha por nombre. Si se cambian las características de esa ficha, el panel pasa a simulación y no usa sus consumos como si pertenecieran al perfil editado.

Las recomendaciones de un escenario utilizan patrones comerciales por viaje, edad y fidelidad. No se inventan compras ni se guardan modificaciones en las fichas. Las sugerencias son orientativas y los mensajes son borradores descargables.

## Clientes y nombres

Se muestran los nombres ficticios de la base, además de edad, país, hotel y nivel de fidelidad. La base contiene 149 nombres distintos reutilizados en 6.151 clientes: el selector añade contexto y un ordinal de ficha cuando hace falta. No se fusionan personas por tener el mismo nombre. Las claves de cliente y reserva se conservan internamente para mantener las relaciones, pero se sustituyen en la interfaz y en las descargas comerciales por nombres y fechas.

Las fichas separan reservas de estancias completadas, muestran Sin estancias cuando no hay importe medio disponible, y mantienen la fidelidad histórica de cada reserva distinta del nivel actual al corte. Una cancelación no se presenta como consumo realizado.

## Campañas

La selección de audiencia utiliza las divisiones comerciales de Segmentación (viaje, edad, relación o gasto), en lugar de ofrecer únicamente dos grupos automáticos. Las tablas y CSV muestran nombres/contexto. Solo se excluyen automáticamente servicios de la última reserva si esa reserva se completó. Se ha comprobado presupuesto cero, restricciones económicas y ausencia de divisiones por cero. La conversión y el margen siguen siendo supuestos ajustables.

## Recuperación

Se muestran nombres en listas, propuestas y descargas. Los detalles de reserva se identifican por fechas/hotel. Se conserva el criterio de excluir a quienes ya regresaron, con corte explícito al 2026-11-04: 789 huéspedes sin regreso posterior. Los importes cancelados no se describen como ingresos recuperables garantizados. Se ha unificado la marca del borrador a Hotel Intelligence.

## Segmentación, presentación, portada y servicios

Se mantienen las cuatro vistas de segmentación y los 25 cruces edad/viaje. Los puntos y enlaces de huéspedes utilizan nombres. La presentación explica sliders, simulación e historial sin pedir códigos. Se comprobaron enlaces y recursos de las siete páginas. El formulario de servicios continúa preparando una solicitud local sin envío.

## Demanda y Previsión: protección explícita

Se compararon, antes y después, todas sus funciones específicas en app.js, el script prevision.py y el archivo prevision.json. Son idénticos. También se conservaron los agregados y las previsiones de results.json. No se ejecutó un nuevo entrenamiento de demanda/previsión durante esta revisión. Sus gráficos, controles y métricas conservan el comportamiento anterior. El archivo compartido app.js incluye cambios de otros apartados, pero no cambia las funciones protegidas.

El archivo PROTECCION_DEMANDA_PREVISION.json contiene las huellas de comparación. No se cambia la metodología de esas secciones.

## Comprobaciones

- 6.151 fichas con etiquetas de nombre únicas y resolución consistente entre páginas.
- 24.604 escenarios de recomendación (cuatro niveles de estancias para cada cliente) sin atribuir consumo histórico al perfil simulado.
- Exclusión de servicios incluidos, infantiles sin niños y aparcamiento sin necesidad indicada.
- CSV comerciales sin códigos de cliente; 5.909 personas por clasificación de segmentación.
- Navegación, edición de sliders, historial por nombre, campañas, recuperación, presentación y descarga de propuestas comprobadas en navegador.

La revisión no equivale a una validación comercial de conversiones. Todos los datos de huéspedes son sintéticos.
