# Comandos de logs y trazas

## LogQL: filtrar

```text
{job="shop"}
{job="shop", level=~"error|warn"} |= "payment" != "retry"
{job="shop"} |~ "timeout|refused"
{job="shop"} | json | status >= 500 and route="/orders"
{job="shop"} | logfmt | duration > 500ms
{job="shop"} | pattern "<ip> - - [<_>] \"<method> <path> <_>\" <status> <_>"
{job="shop"} | trace_id="4e599a7cb08e0f7fe81a54ff701dacf2"
{job="shop"} | json | line_format "{{.route}} {{.status}} {{.message}}"
{job="shop"} | json | __error__ != ""
```

| Filtro | Costo |
|---|---|
| Etiquetas `{...}` | Eligen los streams: lo más importante |
| Línea `\|=` | Muy rápido, antes de analizar |
| `json`, `logfmt`, `pattern` | Analizan cada línea |
| `regexp`, `\|~` | Los más lentos |

## LogQL: calcular

```text
sum by (route) (count_over_time({job="shop"} | json | status >= 500 [5m]))
sum(rate({job="shop"} | json | status >= 500 [5m])) / sum(rate({job="shop"} | json | status > 0 [5m]))
quantile_over_time(0.95, {job="shop"} | json | __error__="" | unwrap duration_ms [5m]) by (route)
topk(5, sum by (route) (rate({job="shop"} | json | __error__="" [5m])))
absent_over_time({job="shop"}[10m])
sum by (service) (bytes_over_time({job=~".+"}[1h]))
```

Una línea que no se puede analizar deja `__error__`, y una métrica sobre ella falla. Fíltrala con `__error__=""`, o con una condición que no pueda cumplir.

## logcli

```bash
export LOKI_ADDR=http://localhost:13100
logcli labels
logcli labels level
logcli series '{job="shop"}' --analyze-labels
logcli query '{job="shop"} |= "error"' --since=1h --limit=50
logcli query '{job="shop"}' --tail
logcli query '{job="shop"}' --output=jsonl --quiet
logcli instant-query 'sum by (level) (count_over_time({job="shop"}[5m]))'
logcli stats '{job="shop"}' --since=24h
```

## API de Loki

```bash
L=http://localhost:13100
curl -fsS "$L/ready"
curl -fsS "$L/loki/api/v1/labels"
curl -fsS -G "$L/loki/api/v1/query_range" --data-urlencode 'query={job="shop"}' --data-urlencode 'limit=5'
curl -fsS "$L/config"
curl -fsS "$L/metrics" | grep loki_discarded_samples_total
```

## Alloy

```bash
alloy validate config.alloy
alloy fmt config.alloy
alloy run config.alloy
alloy convert --source-format=promtail --output=config.alloy promtail.yml
```

Su interfaz, en el puerto 12345, muestra el estado de cada componente.

## TraceQL

```text
{ resource.service.name = "payments" && status = error }
{ span.http.response.status_code >= 500 && duration > 500ms }
{ name = "POST /orders" && kind = server }
{ traceDuration > 2s }
{ rootServiceName = "gateway" && event.exception.type != nil }
{ resource.service.name = "gateway" } >> { resource.service.name = "payments" && status = error }
{ resource.service.name = "orders" } > { kind = client }
{ status = error } | count() > 2
{ resource.service.name = "payments" } | select(span.http.response.status_code)
{ status = error } | rate() by (resource.service.name)
```

| Forma | Significado |
|---|---|
| `{ a && b }` | El **mismo** span cumple ambas |
| `{ a } && { b }` | Algún span cumple `a` y quizá otro cumple `b` |
| `{ a } > { b }` | `b` es hijo directo de `a` |
| `{ a } >> { b }` | `b` es descendiente de `a` |

## API de Tempo

```bash
T=http://localhost:13200
curl -fsS "$T/ready"
curl -fsS -G "$T/api/search" --data-urlencode 'q={ status = error }' --data-urlencode 'limit=5' | jq '.traces'
curl -fsS "$T/api/v2/traces/TRACE_ID" | jq .
curl -fsS "$T/api/v2/search/tags" | jq .
curl -fsS "$T/status/config"
```

## Colector

```bash
otelcol validate --config=collector.yml
otelcol components
otelcol --config=collector.yml
curl -fsS http://localhost:13133/
curl -fsS http://localhost:8888/metrics | grep -E 'otelcol_(receiver_refused|exporter_send_failed|processor_dropped)'
```

## Variables del SDK

| Variable | Ejemplo |
|---|---|
| `OTEL_SERVICE_NAME` | `payments` |
| `OTEL_RESOURCE_ATTRIBUTES` | `deployment.environment.name=production,service.version=1.4.0` |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://collector:4318` |
| `OTEL_TRACES_SAMPLER` | `parentbased_traceidratio` |
| `OTEL_TRACES_SAMPLER_ARG` | `0.1` |
| `OTEL_PROPAGATORS` | `tracecontext,baggage` |
| `OTEL_SDK_DISABLED` | `true` |
