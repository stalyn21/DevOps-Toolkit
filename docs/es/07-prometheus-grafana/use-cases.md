# Casos de uso de Prometheus y Grafana

## Instrumentar una API

```python
from prometheus_client import Counter, Histogram, start_http_server

REQUESTS = Counter("shop_requests", "Requests handled", ["method", "route", "status"])
DURATION = Histogram(
    "shop_request_duration_seconds", "Time to handle a request", ["route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)

# The known combinations, so that the first error is also an increase.
for status in ("200", "404", "500"):
    REQUESTS.labels("GET", "/cart", status)

start_http_server(9000)
with DURATION.labels("/cart").time():
    REQUESTS.labels("GET", "/cart", "200").inc()
```

Expón `/metrics` en un puerto interno, no en el público. Con varios procesos (gunicorn) usa el modo multiproceso de la biblioteca: si no, cada scrape ve un proceso distinto.

Un ejemplo completo es [`labs/shop/shop.py`](../../../labs/shop/shop.py).

## Definir y vigilar un SLO

1. Elige con el negocio qué significa funcionar: "99.9% de las peticiones sin 5xx en 30 días".
2. Registra la proporción de errores en varias ventanas (5m, 30m, 1h, 6h).
3. Alerta sobre la velocidad de gasto, no sobre el valor instantáneo.
4. Prueba las alertas con series inventadas.
5. Cuando se agota el presupuesto, prioriza la fiabilidad sobre funciones nuevas.

Presupuesto restante, en un panel:

```text
1 - (sum(increase(shop_requests_total{status=~"5.."}[30d])) / sum(increase(shop_requests_total[30d]))) / 0.001
```

## Vigilar un proceso por lotes

Un proceso nocturno puede fallar sin que ningún servicio esté caído. Publica el momento de su último éxito y alerta si es antiguo:

```bash
cat <<EOF | curl -fsS --data-binary @- http://pushgateway:9091/metrics/job/backup
# TYPE backup_last_success_timestamp_seconds gauge
backup_last_success_timestamp_seconds $(date +%s)
EOF
```

```yaml
- alert: BackupOld
  expr: time() - backup_last_success_timestamp_seconds > 26 * 3600
  labels: { severity: warning }
  annotations:
    summary: The last backup is {{ $value | humanizeDuration }} old
- alert: BackupNeverReported
  expr: absent(backup_last_success_timestamp_seconds)
  for: 1h
  labels: { severity: warning }
```

En un servidor, el colector textfile de node_exporter evita el Pushgateway. Escribe en otro archivo y usa `mv`, para que nunca se lea uno a medias.

## Vigilar un pipeline de datos

| Señal | Métrica |
|---|---|
| Frescura | Antigüedad de la fila más nueva |
| Volumen | Filas por ejecución, frente al mismo día de la semana |
| Calidad | Filas rechazadas / total |
| Duración | Tiempo por etapa |

```text
pipeline_rows_total offset 7d
increase(pipeline_rows_total[1d]) < 0.5 * increase(pipeline_rows_total[1d] offset 7d)
```

## Vigilar un modelo en producción

Además de la tasa, errores y duración de la API:

- Distribución de las entradas frente al entrenamiento (PSI) y de las predicciones.
- Fracción de entradas rechazadas o incompletas.
- Versión del modelo en uso, y su antigüedad.
- Calidad real, cuando llega la verdad: puede tardar días.

[ml-serving-api](https://github.com/stalyn21/ml-serving-api) lo implementa, con alertas.

## Vigilar desde fuera

blackbox_exporter comprueba como lo haría un usuario: DNS, TLS y contenido. El certificado que vence en menos de 14 días:

```text
probe_ssl_earliest_cert_expiry - time() < 14 * 86400
probe_success == 0
```

## Predecir un disco lleno

```text
node_filesystem_avail_bytes / node_filesystem_size_bytes < 0.15
and predict_linear(node_filesystem_avail_bytes[6h], 24 * 3600) < 0
```

La primera condición evita avisar de un disco casi vacío que recibe un archivo grande.

## Monitorear Kubernetes

El chart `kube-prometheus-stack` instala Prometheus, Alertmanager, Grafana, exportadores y reglas. Tu aplicación declara un `ServiceMonitor`:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: web
  labels:
    release: monitoring
spec:
  selector:
    matchLabels:
      app.kubernetes.io/instance: web
  endpoints:
    - port: http
      path: /metrics
      interval: 30s
```

Si no aparece, casi siempre la causa es la etiqueta que espera el operador (`release`) o el nombre del puerto. Una NetworkPolicy también debe permitir a Prometheus.
