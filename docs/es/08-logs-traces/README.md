# Logs y trazas

Las métricas dicen que algo va mal. Una traza dice dónde, y los logs dicen por qué. OpenTelemetry los produce de forma estándar, Loki y Tempo los guardan, y Grafana los une.

1. [Conceptos](concepts.md): eventos, streams, spans, contexto y muestreo
2. [Arquitectura](architecture.md): recolección, almacenamiento y correlación
3. [Comandos](commands.md): referencia de LogQL, TraceQL, logcli, Alloy y colector
4. [Buenas prácticas](best-practices.md): escribir logs y spans útiles
5. [Casos de uso](use-cases.md): instrumentar, propagar, muestrear, investigar
6. [Diagnóstico](troubleshooting.md): del síntoma a la causa
7. [Seguridad](security.md): datos privados, acceso e integridad
8. [Laboratorio](lab.md): diecinueve ejercicios, y todas las señales unidas en Grafana

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Qué formato para los logs? | JSON, una línea por evento, a `stdout` |
| ¿El usuario como etiqueta en Loki? | No. En la línea, o en metadatos estructurados |
| ¿Log, métrica o span? | Cuántos: métrica. Dónde se va el tiempo: span. Qué pasó: log |
| ¿Identificadores en el nombre de un span? | No. La plantilla de la ruta, y el detalle en atributos |
| ¿Muestreo al inicio o al final? | Al final, si no es aceptable perder errores |
| ¿Dónde se ocultan los secretos? | No escribiéndolos. El colector es la segunda barrera |
| ¿SDK del proveedor u OpenTelemetry? | OpenTelemetry: cambiar de destino es configuración |
