# Diagnóstico de Prometheus y Grafana

## Método

```mermaid
flowchart LR
A{¿El target la expone?} -->|curl /metrics| B{¿Se recolecta?} -->|targets| C{¿Se guarda?} -->|consulta simple| D{¿La expresión funciona?} -->|reglas| E{¿Llega?}
```

Recorre el camino en orden. En una expresión que no devuelve nada, empieza por dentro y añade una operación a la vez.

## Target caído

```bash
P=http://localhost:19090
curl -fsS "$P/api/v1/targets" | jq '.data.activeTargets[] | select(.health != "up") | {scrapeUrl, lastError}'
curl -fsS "$P/api/v1/targets?state=dropped" | jq '.data.droppedTargets | length'
```

| Error | Causa |
|---|---|
| `connection refused` | Puerto equivocado, o escucha en `127.0.0.1` |
| `no such host` | Nombre o DNS |
| `server returned HTTP status 404` | `metrics_path` equivocado |
| `context deadline exceeded` | Más lento que `scrape_timeout`, o firewall |
| `sample limit exceeded` | Cardinalidad: mira qué creció |
| `received unsupported Content-Type` | No es una página de métricas |

Si no aparece ni como caído, lo descartó `relabel_configs` o no fue descubierto.

## La consulta no devuelve nada

- Etiquetas que no coinciden en una operación: añade `sum by` en ambos lados.
- Ventana más corta que dos recolecciones.
- La serie lleva más de cinco minutos ausente.
- Expresión regular anclada: `=~"5.."`.
- Nada no es 0: añade `or 0 * total`, o `or vector(0)` si no tiene etiquetas.

## Valores imposibles

| Síntoma | Causa |
|---|---|
| Picos enormes tras un despliegue | `rate` de un `sum` |
| Tasa negativa | `deriv` o `delta` sobre un counter |
| Decimales en `increase` | Extrapolación: es normal |
| El p99 es siempre el mismo número | Supera el último bucket finito |
| `NaN` | División entre cero: sin tráfico |
| El doble | Dos Prometheus, o dos jobs para el mismo target |
| Cambia con el zoom | Ventana fija menor que el paso |

## La alerta no dispara

```bash
P=http://localhost:19090
curl -fsS "$P/api/v1/rules?type=alert" | jq '.data.groups[].rules[] | {name, state, health, lastError, query}'
promtool test rules rules_test.yml
```

1. ¿La expresión devuelve algo ahora?
2. ¿Lleva `for` sin huecos?
3. ¿Desapareció la serie? Necesita `absent()`.
4. ¿Está cargado el archivo de reglas?

## La alerta dispara, pero nadie la recibe

```bash
A=http://localhost:19093
amtool --alertmanager.url="$A" alert query
amtool --alertmanager.url="$A" silence query
amtool config routes test --config.file=alertmanager.yml alertname=ShopDown severity=critical
curl -fsS "$A/metrics" | grep alertmanager_notifications_failed_total
```

Silencio, inhibición, una ruta anterior que coincide primero, o un receptor que falla.

## Demasiadas alertas

Busca las más ruidosas de la semana, y decide: corregir, relajar o borrar.

```text
topk(10, count by (alertname) (count_over_time(ALERTS{alertstate="firing"}[7d])))
```

## Prometheus usa mucha memoria

```bash
P=http://localhost:19090
curl -fsS "$P/api/v1/status/tsdb" | jq '.data | {headStats, seriesCountByMetricName, labelValueCountByLabelName}'
```

```text
topk(10, count by (__name__) ({__name__!=""}))
topk(10, scrape_samples_post_metric_relabeling)
rate(prometheus_tsdb_head_series_created_total[5m])
```

Descarta lo que no se usa con `metric_relabel_configs`. Las series que nacen y mueren constantemente (churn) cuestan tanto como las activas: busca etiquetas que cambian en cada despliegue.

## Consultas lentas

Usa recording rules para lo que se repite, filtra por `job` y reduce el rango. La métrica `prometheus_engine_query_duration_seconds` muestra el total.

## Sin datos en Grafana

1. Query inspector: ¿qué consulta se envió de verdad?
2. Ejecútala en Prometheus. Si ahí funciona, es la fuente de datos, una variable o el rango de tiempo.
3. `localhost` en la fuente de datos es el propio contenedor de Grafana.
4. Variable con varios valores y `=` en lugar de `=~`.
5. Ventana más corta que dos recolecciones: usa `$__rate_interval`.

## Los cambios en la fuente de datos no tienen efecto

Grafana conserva la conexión en caché unos segundos. Espera y prueba de nuevo. Si viene de un archivo, se lee al iniciar.

## Muestras fuera de orden o duplicadas

`Error on ingesting out-of-order samples` o `duplicate sample`: dos targets con las mismas etiquetas, normalmente tras quitar la que los distinguía.
