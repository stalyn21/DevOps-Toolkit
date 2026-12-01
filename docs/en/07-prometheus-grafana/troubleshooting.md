# Prometheus and Grafana troubleshooting

## Method

```mermaid
flowchart LR
  A{Does the target expose it?} -->|curl /metrics| B{Is it collected?} -->|targets| C{Is it stored?} -->|simple query| D{Does the expression work?} -->|rules| E{Does it arrive?}
```

Go through the path in order. In an expression that returns nothing, start from the inside and add one operation at a time.

## Target down

```bash
P=http://localhost:19090
curl -fsS "$P/api/v1/targets" | jq '.data.activeTargets[] | select(.health != "up") | {scrapeUrl, lastError}'
curl -fsS "$P/api/v1/targets?state=dropped" | jq '.data.droppedTargets | length'
```

| Error | Cause |
|---|---|
| `connection refused` | Wrong port, or it listens on `127.0.0.1` |
| `no such host` | Name or DNS |
| `server returned HTTP status 404` | Wrong `metrics_path` |
| `context deadline exceeded` | Slower than `scrape_timeout`, or firewall |
| `sample limit exceeded` | Cardinality: look at what grew |
| `received unsupported Content-Type` | It is not a metrics page |

If it does not appear even as down, it was discarded by `relabel_configs` or it was not discovered.

## The query returns nothing

- Labels that do not match in an operation: add `sum by` on both sides.
- Window shorter than two scrapes.
- The series has been absent for more than five minutes.
- Anchored regular expression: `=~"5.."`.
- Nothing is not 0: add `or 0 * total`, or `or vector(0)` if it has no labels.

## Impossible values

| Symptom | Cause |
|---|---|
| Huge peaks after a deploy | `rate` of a `sum` |
| Negative rate | `deriv` or `delta` on a counter |
| Decimals in `increase` | Extrapolation: it is normal |
| The p99 is always the same number | It exceeds the last finite bucket |
| `NaN` | Division by zero: no traffic |
| Double | Two Prometheus, or two jobs for the same target |
| It changes with the zoom | Fixed window smaller than the step |

## The alert does not fire

```bash
P=http://localhost:19090
curl -fsS "$P/api/v1/rules?type=alert" | jq '.data.groups[].rules[] | {name, state, health, lastError, query}'
promtool test rules rules_test.yml
```

1. Does the expression return something now?
2. Has it lasted `for` without gaps?
3. Did the series disappear? It needs `absent()`.
4. Is the rules file loaded?

## The alert fires, but nobody receives it

```bash
A=http://localhost:19093
amtool --alertmanager.url="$A" alert query
amtool --alertmanager.url="$A" silence query
amtool config routes test --config.file=alertmanager.yml alertname=ShopDown severity=critical
curl -fsS "$A/metrics" | grep alertmanager_notifications_failed_total
```

Silence, inhibition, an earlier route that matches first, or a receiver that fails.

## Too many alerts

Find the noisiest ones of the week, and decide: fix, loosen or delete.

```text
topk(10, count by (alertname) (count_over_time(ALERTS{alertstate="firing"}[7d])))
```

## Prometheus uses a lot of memory

```bash
P=http://localhost:19090
curl -fsS "$P/api/v1/status/tsdb" | jq '.data | {headStats, seriesCountByMetricName, labelValueCountByLabelName}'
```

```text
topk(10, count by (__name__) ({__name__!=""}))
topk(10, scrape_samples_post_metric_relabeling)
rate(prometheus_tsdb_head_series_created_total[5m])
```

Discard what is not used with `metric_relabel_configs`. Series that are created and die constantly (churn) cost as much as the active ones: look for labels that change on each deploy.

## Slow queries

Use recording rules for what is repeated, filter by `job` and reduce the range. The `prometheus_engine_query_duration_seconds` metric shows the total.

## No data in Grafana

1. Query inspector: which query was really sent?
2. Run it in Prometheus. If it works there, it is the data source, a variable or the time range.
3. `localhost` in the data source is the Grafana container itself.
4. Variable with several values and `=` instead of `=~`.
5. Window shorter than two scrapes: use `$__rate_interval`.

## Changes to the data source have no effect

Grafana keeps the connection in cache for a few seconds. Wait and try again. If it comes from a file, it is read when starting.

## Out of order or duplicate samples

`Error on ingesting out-of-order samples` or `duplicate sample`: two targets with the same labels, usually after removing the one that told them apart.
