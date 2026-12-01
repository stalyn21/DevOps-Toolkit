# Comandos de Prometheus y Grafana

## PromQL: seleccionar

```text
shop_requests_total{job="shop", status=~"5..", route!="/health"}
shop_requests_total offset 1d
shop_requests_total[5m]
{__name__=~"shop_.*"}
```

Las expresiones regulares están ancladas: `status=~"5"` no coincide con `500`.

## PromQL: calcular

```text
sum by (route) (rate(shop_requests_total[5m]))
sum without (instance) (rate(shop_requests_total[5m]))
topk(5, sum by (route) (rate(shop_requests_total[5m])))
histogram_quantile(0.99, sum by (route, le) (rate(shop_request_duration_seconds_bucket[5m])))
sum(rate(shop_request_duration_seconds_sum[5m])) / sum(rate(shop_request_duration_seconds_count[5m]))
max_over_time(shop_queue_size[1h])
avg_over_time(up[30d])
predict_linear(node_filesystem_avail_bytes[6h], 4 * 3600) < 0
deriv(shop_queue_size[15m])
changes(process_start_time_seconds[1h])
delta(shop_queue_size[10m])
clamp_min(x, 0)
label_replace(up, "host", "$1", "instance", "(.*):.*")
count by (version) (app_info)
time() - job_last_success_timestamp_seconds > 86400
absent(up{job="shop"})
max_over_time(rate(shop_requests_total[5m])[1h:1m])
```

`rate`, `increase` e `irate` son para counters. `delta`, `deriv` y `predict_linear` son para gauges.

## promtool

```bash
promtool check config prometheus.yml
promtool check rules --lint=all rules.yml
promtool test rules rules_test.yml
curl -s http://localhost:8080/metrics | promtool check metrics
promtool query instant http://localhost:9090 'up'
promtool query range --start=2026-01-01T00:00:00Z --end=2026-01-01T01:00:00Z --step=1m http://localhost:9090 'up'
promtool query series --match='{job="shop"}' http://localhost:9090
promtool query labels http://localhost:9090 job
promtool tsdb analyze /prometheus            # cardinalidad por métrica y etiqueta
promtool tsdb create-blocks-from rules --start 2026-01-01T00:00:00Z --url http://localhost:9090 rules.yml
```

## Pruebas de reglas

Ejemplos completos en [`rules_test.yml`](../../../templates/prometheus/rules_test.yml).

| Notación | Significado |
|---|---|
| `0+10x5` | 0, 10, 20, 30, 40, 50 |
| `1x3` | 1, 1, 1, 1 |
| `_x3` | Sin muestras |
| `stale` | La serie termina ahora |

## API de Prometheus

```bash
P=http://localhost:19090
curl -fsS "$P/-/ready"
curl -fsS "$P/api/v1/query" --data-urlencode 'query=up'
curl -fsS "$P/api/v1/targets?state=active" | jq '.data.activeTargets[] | {scrapeUrl, health, lastError}'
curl -fsS "$P/api/v1/rules" | jq '.data.groups[].rules[] | {name, health, lastError}'
curl -fsS "$P/api/v1/alerts" | jq '.data.alerts[]'
curl -fsS "$P/api/v1/status/tsdb" | jq '.data.seriesCountByMetricName'
curl -fsS "$P/api/v1/metadata?metric=shop_requests_total"
curl -fsS "$P/api/v1/status/config" | jq -r '.data.yaml'
```

Recarga la configuración con `SIGHUP`, o con `POST /-/reload` si `--web.enable-lifecycle` está activo. Si es inválida, queda la anterior: vigila `prometheus_config_last_reload_successful`.

## amtool

```bash
amtool check-config alertmanager.yml
amtool config routes show --config.file=alertmanager.yml
amtool config routes test --config.file=alertmanager.yml severity=critical team=shop
A=http://localhost:19093
amtool --alertmanager.url="$A" alert query
amtool --alertmanager.url="$A" alert add alertname=Test severity=warning --annotation=summary=test
amtool --alertmanager.url="$A" silence add alertname=ShopSlow --duration=2h --comment='maintenance' --author=ana
amtool --alertmanager.url="$A" silence query
amtool --alertmanager.url="$A" silence expire ID
```

## API de Grafana

```bash
G=http://localhost:13000
curl -fsS "$G/api/health"
curl -fsS -H "Authorization: Bearer $GRAFANA_TOKEN" "$G/api/search?type=dash-db"
curl -fsS -H "Authorization: Bearer $GRAFANA_TOKEN" "$G/api/dashboards/uid/shop" | jq .dashboard
curl -fsS -H "Authorization: Bearer $GRAFANA_TOKEN" "$G/api/datasources/uid/prometheus/health"
```

## Variables de Grafana

| Variable | Significado |
|---|---|
| `$__rate_interval` | Ventana para `rate`, al menos cuatro recolecciones |
| `$__interval` | Distancia entre puntos del panel |
| `$__range` | El periodo visible, para totales |
| `label_values(métrica, etiqueta)` | Consulta de una variable |
