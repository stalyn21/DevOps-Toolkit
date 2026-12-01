# Logs and traces use cases

## Instrument a service

With [`telemetry.py`](../../../templates/traces/telemetry.py), traces and JSON logs that carry their trace:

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

## Automatic instrumentation

```bash
pip install opentelemetry-distro opentelemetry-exporter-otlp
opentelemetry-bootstrap -a install
OTEL_SERVICE_NAME=shop opentelemetry-instrument python app.py
```

```bash
npm install @opentelemetry/api @opentelemetry/auto-instrumentations-node
OTEL_SERVICE_NAME=shop node --require @opentelemetry/auto-instrumentations-node/register app.js
```

With Uvicorn or Gunicorn and several processes, initialize after the `fork`: the threads that send do not survive it.

## Propagate by HTTP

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

The default extractor looks for `traceparent` in lower case. Many libraries send or deliver `Traceparent`, and then the trace is cut without any error: convert the names, unless your framework ignores the case.

## Propagate through a queue

The context travels **in the message**, not in the memory of the process:

```python
carrier = {}
propagate.inject(carrier)
queue.send({"order": order, "carrier": carrier})

message = queue.receive()
context = propagate.extract(message["carrier"])
with tracer.start_as_current_span("orders process", context=context, kind=SpanKind.CONSUMER):
    process(message)
```

In Kafka and RabbitMQ use the headers of the message. For a batch of many messages, one span with a **link** to each one.

## Mark errors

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

## Reduce without losing errors

```yaml
processors:
  tail_sampling:
    decision_wait: 10s
    policies:
      - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }
      - { name: slow, type: latency, latency: { threshold_ms: 1000 } }
      - { name: rest, type: probabilistic, probabilistic: { sampling_percentage: 10 } }
```

A trace is kept if **any** policy wants it. `decision_wait` must exceed the duration of your longest requests.

## Collect the logs of Kubernetes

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

Not the name of the pod as a label: it changes with each deploy.

## Alert from logs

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

If the event is important, expose it as a metric: it is cheaper and does not depend on the text.

## Investigate a slow request

1. In the panel of latency, click on an exemplar of the peak: it opens the trace.
2. Look for the longest span **without children** that explain it: that is where the time goes.
3. From the span, go to its logs.
4. Is it one case or a pattern? Search for others alike with TraceQL and compare attributes.

| Shape of the trace | Usual cause |
|---|---|
| Many equal spans in a row | N+1 queries |
| A gap between parent and child | Waiting for a connection, queue, or CPU |
| Calls in a row that could be parallel | Sequential design |
| The child ends after the parent | Background work, or a timeout |
| The child begins before the parent | Unsynchronized clocks |
