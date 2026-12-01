# Casos de uso de logs y trazas

## Instrumentar un servicio

Con [`telemetry.py`](../../../templates/traces/telemetry.py), trazas y logs JSON que llevan su traza:

```python
import logging

import telemetry

tracer = telemetry.setup()
log = logging.getLogger("shop")

with tracer.start_as_current_span("orders process", attributes={"order.id": "A-17"}):
    log.info("order processed", extra={"fields": {"order_id": "A-17"}})
```

```bash
pip install opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
OTEL_SERVICE_NAME=shop OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318 python app.py
```

## Instrumentación automática

```bash
pip install opentelemetry-distro opentelemetry-exporter-otlp
opentelemetry-bootstrap -a install
OTEL_SERVICE_NAME=shop opentelemetry-instrument python app.py
```

```bash
npm install @opentelemetry/api @opentelemetry/auto-instrumentations-node
OTEL_SERVICE_NAME=shop node --require @opentelemetry/auto-instrumentations-node/register app.js
```

Con Uvicorn o Gunicorn y varios procesos, inicializa después del `fork`: los hilos que envían no sobreviven a él.

## Propagar por HTTP

```python
from opentelemetry import propagate
from opentelemetry.trace import SpanKind

# Who calls
with tracer.start_as_current_span("GET /orders", kind=SpanKind.CLIENT):
    headers = {}
    propagate.inject(headers)
    client.get(url, headers=headers)

# Who receives
headers = {name.lower(): value for name, value in request.headers.items()}
context = propagate.extract(headers)
with tracer.start_as_current_span("GET /orders", context=context, kind=SpanKind.SERVER):
    handle(request)
```

El extractor por defecto busca `traceparent` en minúsculas. Muchas bibliotecas envían o entregan `Traceparent`, y entonces la traza se corta sin ningún error: convierte los nombres, salvo que tu framework ignore las mayúsculas.

## Propagar por una cola

El contexto viaja **en el mensaje**, no en la memoria del proceso:

```python
carrier = {}
propagate.inject(carrier)
queue.send({"order": order, "carrier": carrier})

message = queue.receive()
context = propagate.extract(message["carrier"])
with tracer.start_as_current_span("orders process", context=context, kind=SpanKind.CONSUMER):
    process(message)
```

En Kafka y RabbitMQ usa las cabeceras del mensaje. Para un lote de muchos mensajes, un span con un **enlace** a cada uno.

## Marcar errores

```python
from opentelemetry.trace import Status, StatusCode

with tracer.start_as_current_span("charge") as span:
    try:
        charge(order)
    except ConnectionError as error:
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR))
        return 502
```

## Reducir sin perder errores

```yaml
processors:
  tail_sampling:
    decision_wait: 10s
    policies:
      - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }
      - { name: slow, type: latency, latency: { threshold_ms: 1000 } }
      - { name: rest, type: probabilistic, probabilistic: { sampling_percentage: 10 } }
```

Una traza se conserva si **alguna** política la quiere. `decision_wait` debe superar la duración de tus peticiones más largas.

## Recolectar los logs de Kubernetes

```text
discovery.kubernetes "pods" {
  role = "pod"
}

discovery.relabel "pods" {
  targets = discovery.kubernetes.pods.targets
  rule {
    source_labels = ["__meta_kubernetes_namespace"]
    target_label  = "namespace"
  }
  rule {
    source_labels = ["__meta_kubernetes_pod_label_app_kubernetes_io_name"]
    target_label  = "app"
  }
}

loki.source.kubernetes "pods" {
  targets    = discovery.relabel.pods.output
  forward_to = [loki.write.default.receiver]
}
```

El nombre del pod no va como etiqueta: cambia en cada despliegue.

## Alertar desde logs

```yaml
groups:
  - name: shop
    rules:
      - alert: ShopPaymentErrors
        expr: sum(rate({job="shop"} |= "payment failed" [5m])) > 0.1
        for: 5m
        labels: { severity: warning }
        annotations:
          summary: Payments are failing
```

Si el evento es importante, expónlo como métrica: es más barato y no depende del texto.

## Investigar una petición lenta

1. En el panel de latencia, haz clic en un exemplar del pico: abre la traza.
2. Busca el span más largo **sin hijos** que lo expliquen: ahí se va el tiempo.
3. Desde el span, ve a sus logs.
4. ¿Es un caso o un patrón? Busca otros iguales con TraceQL y compara atributos.

| Forma de la traza | Causa habitual |
|---|---|
| Muchos spans iguales seguidos | Consultas N+1 |
| Un hueco entre padre e hijo | Espera de conexión, cola o CPU |
| Llamadas seguidas que podrían ser paralelas | Diseño secuencial |
| El hijo termina después del padre | Trabajo en segundo plano, o un timeout |
| El hijo empieza antes que el padre | Relojes sin sincronizar |
