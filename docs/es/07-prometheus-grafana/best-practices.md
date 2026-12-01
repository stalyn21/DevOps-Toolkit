# Buenas prácticas de Prometheus y Grafana

Las plantillas en [`templates/prometheus`](../../../templates/prometheus/rules.yml) y [`templates/grafana`](../../../templates/grafana/dashboards/shop.json) aplican lo siguiente, y son las que ejecuta el laboratorio.

## Nombres

- `aplicación_cosa_unidad_total`: `shop_request_duration_seconds`, `shop_requests_total`.
- Unidades base: segundos, bytes, fracciones de 0 a 1. Grafana las convierte.
- El mismo significado para cada valor de una etiqueta: `sum` sobre ella debe tener sentido.
- Recording rules: `nivel:métrica:operación`, como `job:shop_errors:ratio_rate5m`.

## Cardinalidad

- Etiquetas con pocos valores conocidos. No usuarios, correos, identificadores, URLs completas ni textos de error.
- La **plantilla** de la ruta (`/orders/{id}`), no la ruta pedida.
- `sample_limit` y `label_limit` en cada job: un target que explota falla solo.
- Para descartar: elimina la métrica. Quitar solo la etiqueta deja series que chocan.
- El detalle de cada petición va en logs y trazas.

## Instrumentar

- Cuenta intentos **y** fallas, no éxitos y fallas: la proporción es más simple.
- Mide en el borde del servicio, incluido lo que se rechaza.
- Buckets del histograma alrededor del objetivo.
- Para antigüedades, expón el momento (`..._timestamp_seconds`) y resta con `time()`.
- `app_info{version="1.4.0"} 1` para relacionar cambios con despliegues.

## Alertar

Cada alerta que despierta a alguien debe ser **urgente, importante, accionable y real**.

- Síntomas, no causas: "los usuarios ven errores", no "CPU al 90%".
- Las causas, como advertencias o en el dashboard.
- `for` para no avisar de un pico, y un mínimo de tráfico para no avisar de una falla entre dos.
- Cubre la ausencia: `absent()`, y un Watchdog que espera un servicio **externo**.
- `summary`, `description` con el valor y `runbook_url` en cada una.
- Pruébalas con `promtool test rules`: cuándo dispara, cuándo no y cuándo termina.
- Revisa cada mes sobre cuáles nadie actuó, y elimínalas.

| Severidad | Expectativa |
|---|---|
| `critical` | Alguien actúa ahora, a cualquier hora |
| `warning` | Alguien mira en horario laboral |
| `none` | Nadie: uso interno |

## Dashboards

- Una pregunta por dashboard. De arriba abajo: síntomas, causas, detalle.
- Unidad, descripción y mínimo 0 en cada panel. Un eje que empieza en 95% convierte una variación en catástrofe.
- `$__rate_interval`, y `timeInterval` de la fuente de datos igual a `scrape_interval`.
- Variables con `=~`, porque pueden tener varios valores.
- Percentiles, no promedios. Un promedio de latencia esconde lo peor.
- El mismo color para lo mismo. Rojo solo para lo que está mal.
- En Git, con `allowUiUpdates: false`. Anotaciones para los despliegues.

## Vigilar la vigilancia

```text
up == 0
prometheus_config_last_reload_successful == 0
increase(prometheus_rule_evaluation_failures_total[5m]) > 0
increase(prometheus_notifications_dropped_total[5m]) > 0
prometheus_tsdb_head_series
scrape_duration_seconds > 5
```
