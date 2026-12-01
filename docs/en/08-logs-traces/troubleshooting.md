# Logs and traces troubleshooting

## Method

Follow the path and find the last point where the data is: application, collector, storage, query.

```mermaid
flowchart LR
  A[Does the application produce it?] --> B[Does the collector receive it?] --> C[Does it send it?] --> D[Is it stored?] --> E[Does the query find it?]
```

In the collector, the `debug` exporter with `verbosity: detailed` shows what passes. In the application, `OTEL_LOG_LEVEL=debug` or a console exporter.

## The logs do not reach Loki

```bash
L=http://localhost:13100
curl -fsS "$L/ready"
curl -fsS "$L/metrics" | grep loki_discarded_samples_total
curl -fsS "$L/loki/api/v1/labels"
```

| Reason | Cause |
|---|---|
| `rate_limited` | More MB per second than the limit |
| `stream_limit` | Too many streams: some label has too many values |
| `line_too_long` | Line greater than `max_line_size` |
| `greater_than_max_sample_age` | Too old |
| `too_far_behind` | Out of order in its stream by more than an hour |
| `max_label_names_per_series` | Too many labels |

In Alloy: permissions of the file, path, and its interface in port 12345.

## They arrive, but the query does not find them

- **Time.** Without `stage.timestamp` they have the time of reading; with a wrong zone, they are hours away.
- `| json` does not fail: it leaves `__error__`. Look at it with `| json | __error__ != ""`.
- JSON fields with dots become `_`: `http.route` is `http_route`.
- The comparison of text and number: `status="500"` and `status >= 500` are not the same filter.
- An old time range can be outside of the retention.

## Loki is slow

```bash
export LOKI_ADDR=http://localhost:13100
logcli stats '{job="shop"}' --since=24h
logcli series '{job="shop"}' --analyze-labels
```

More specific labels, `|=` before `json`, and a shorter range. Many small streams are worse than few large ones.

## A stack trace in many entries

Better JSON, with the exception in a field. If it cannot be changed, `stage.multiline` with the expression of the **first line** of an event.

## No traces arrive

```bash
curl -fsS http://localhost:13133/
curl -fsS http://localhost:8888/metrics | grep -E 'otelcol_(receiver_accepted|receiver_refused|exporter_sent|exporter_send_failed)_spans'
curl -i http://localhost:4318/v1/traces -H 'Content-Type: application/json' -d '{}'
```

| Symptom | Cause |
|---|---|
| `connection refused` | The collector listens on `localhost` inside of its container: use `0.0.0.0` |
| Protocol errors | gRPC is 4317, HTTP is 4318 |
| 404 | `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` needs the path `/v1/traces`; the general one does not |
| It receives, but does not send | The exporter is not in the pipeline |
| A short script sends nothing | It ends before the batch: `shutdown()` |
| Nothing after the `fork` | Initialize the SDK in each process |
| Some do not appear | Sampling |

## The trace is cut

1. Does the request carry `traceparent`? Look at it in the server.
2. Does the server extract it, with the name in lower case, and use it as `context`?
3. Does a proxy or a gateway remove the header?
4. Do all use the same format? (`tracecontext`, B3, Jaeger)
5. Does it go through a queue, a thread or a scheduled task?

## Incomplete traces

- `root span not yet received`: the root was lost, was not sampled, or is still open.
- With tail sampling: `decision_wait` too short, `num_traces` too low, or several collectors without balancing by trace.
- Each service decides by itself: use `ParentBased`.
- A process that ended without sending.

## Wrong times

A child outside of its parent indicates unsynchronized clocks:

```bash
timedatectl
chronyc tracking
```

Each span measures its own duration well; what is wrong is its position.

## The collector uses a lot of memory

`tail_sampling` keeps in memory the traces of `decision_wait`. Reduce `num_traces`, put `memory_limiter` first and look at a destination that does not answer: the queues grow.

## There are no exemplars

1. Does the endpoint expose OpenMetrics? Exemplars do not exist in the classic format.
2. Prometheus with `--enable-feature=exemplar-storage`.
3. In Grafana, the switch *Exemplars* of the query, and the destination in the data source.

```bash
curl -fsS -H 'Accept: application/openmetrics-text' http://localhost:8889/metrics | grep -m 3 trace_id
```
