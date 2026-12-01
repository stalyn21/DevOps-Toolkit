# Prometheus and Grafana use cases

## Instrument an API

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

Expose `/metrics` on an internal port, not the public one. With several processes (gunicorn) use the multiprocess mode of the library: otherwise each scrape sees a different process.

A complete example is [`labs/shop/shop.py`](../../../labs/shop/shop.py).

## Define and watch an SLO

1. Choose with the business what it means to work: "99.9% of the requests without a 5xx in 30 days".
2. Record the error ratio in several windows (5m, 30m, 1h, 6h).
3. Alert on the speed of spending, not on the instantaneous value.
4. Test the alerts with invented series.
5. When the budget runs out, prioritize reliability over new functions.

Budget left, in a panel:

```text
1 - (sum(increase(shop_requests_total{status=~"5.."}[30d])) / sum(increase(shop_requests_total[30d]))) / 0.001
```

## Watch a batch job

A nightly job can fail without any service being down. Publish the moment of its last success and alert if it is old:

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

On a server, the textfile collector of node_exporter avoids the Pushgateway. Write to another file and use `mv`, so that a half-written file is never read.

## Watch a data pipeline

| Signal | Metric |
|---|---|
| Freshness | Age of the newest row |
| Volume | Rows per run, against the same weekday |
| Quality | Rejected rows / total |
| Duration | Time per stage |

```text
pipeline_rows_total offset 7d
increase(pipeline_rows_total[1d]) < 0.5 * increase(pipeline_rows_total[1d] offset 7d)
```

## Watch a model in production

Besides the rate, errors and duration of the API:

- Distribution of the inputs against training (PSI) and of the predictions.
- Fraction of rejected or incomplete inputs.
- Version of the model in use, and its age.
- Real quality, when the truth arrives: it may take days.

[ml-serving-api](https://github.com/stalyn21/ml-serving-api) implements it, with alerts.

## Watch from outside

blackbox_exporter checks as a user would: DNS, TLS and content. The certificate that expires in less than 14 days:

```text
probe_ssl_earliest_cert_expiry - time() < 14 * 86400
probe_success == 0
```

## Predict a full disk

```text
node_filesystem_avail_bytes / node_filesystem_size_bytes < 0.15
and predict_linear(node_filesystem_avail_bytes[6h], 24 * 3600) < 0
```

The first condition avoids warning about a nearly empty disk that receives a large file.

## Monitor Kubernetes

The chart `kube-prometheus-stack` installs Prometheus, Alertmanager, Grafana, exporters and rules. Your application declares a `ServiceMonitor`:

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

If it does not appear, the cause is almost always the label that the operator expects (`release`) or the name of the port. A NetworkPolicy must also allow Prometheus.
