# Prometheus y Grafana

Prometheus recolecta números en el tiempo, responde preguntas sobre ellos y decide cuándo avisar. Grafana los muestra. Juntos responden "¿funciona para los usuarios?" antes de que ellos te lo digan.

1. [Conceptos](concepts.md): métricas, etiquetas, PromQL, percentiles y SLO
2. [Arquitectura](architecture.md): componentes, descubrimiento, alta disponibilidad y almacenamiento
3. [Comandos](commands.md): referencia de PromQL, promtool, amtool y API
4. [Buenas prácticas](best-practices.md): instrumentar, alertar y diseñar dashboards
5. [Casos de uso](use-cases.md): instrumentar una API, SLO, procesos por lotes, modelos en producción
6. [Diagnóstico](troubleshooting.md): del síntoma a la causa
7. [Seguridad](security.md): acceso, secretos y datos sensibles
8. [Laboratorio](lab.md): quince ejercicios y alertas reales

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Counter o gauge? | Counter si solo crece; gauge si sube y baja |
| ¿Primero `rate` o `sum`? | Siempre `sum(rate(...))` |
| ¿Percentil de varias instancias? | `histogram_quantile` sobre la suma de buckets, nunca un promedio |
| ¿Puedo usar el usuario o la URL como etiqueta? | No: cardinalidad |
| ¿Sobre qué alerto? | Sobre lo que sufre el usuario |
| ¿Qué ventana en un dashboard? | `$__rate_interval` |
| ¿Pushgateway? | Solo para procesos por lotes que terminan |
| ¿Facturación o auditoría? | No: las métricas son aproximadas |
