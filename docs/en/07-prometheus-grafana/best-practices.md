# Prometheus and Grafana best practices

The templates in [`templates/prometheus`](../../../templates/prometheus/rules.yml) and [`templates/grafana`](../../../templates/grafana/dashboards/shop.json) apply what follows, and are the ones that the lab runs.

## Names

- `application_thing_unit_total`: `shop_request_duration_seconds`, `shop_requests_total`.
- Base units: seconds, bytes, fractions from 0 to 1. Grafana converts them.
- The same meaning for every value of a label: `sum` over it must make sense.
- Recording rules: `level:metric:operation`, such as `job:shop_errors:ratio_rate5m`.

## Cardinality

- Labels with few, known values. Not users, e-mails, identifiers, full URLs or error texts.
- The **template** of the route (`/orders/{id}`), not the requested path.
- `sample_limit` and `label_limit` in every job: a target that explodes fails alone.
- To discard: drop the metric. Removing only the label leaves series that collide.
- The detail of each request belongs in logs and traces.

## Instrument

- Count attempts **and** failures, not successes and failures: the ratio is simpler.
- Measure at the edge of the service, including what is rejected.
- Histogram buckets around the objective.
- For ages, expose the moment (`..._timestamp_seconds`) and subtract with `time()`.
- `app_info{version="1.4.0"} 1` to relate changes with deploys.

## Alert

Every alert that wakes someone up must be **urgent, important, actionable and real**.

- Symptoms, not causes: "the users see errors", not "CPU at 90%".
- Causes as warnings, or in the dashboard.
- `for` so as not to warn about a spike, and a minimum of traffic so as not to warn about one failure out of two.
- Cover the absence: `absent()`, and a Watchdog that an **external** service expects.
- `summary`, `description` with the value and `runbook_url` in each one.
- Test them with `promtool test rules`: when it fires, when it does not, and when it ends.
- Review each month which ones nobody acted on, and remove them.

| Severity | Expectation |
|---|---|
| `critical` | Someone acts now, at any hour |
| `warning` | Someone looks in working hours |
| `none` | Nobody: internal use |

## Dashboards

- One question per dashboard. From top to bottom: symptoms, causes, detail.
- Unit, description and minimum 0 in each panel. An axis that starts at 95% turns a variation into a catastrophe.
- `$__rate_interval`, and `timeInterval` of the data source equal to `scrape_interval`.
- Variables with `=~`, because they can have several values.
- Percentiles, not averages. A latency average hides the worst.
- Same color for the same thing. Red only for what is wrong.
- In Git, with `allowUiUpdates: false`. Annotations for deploys.

## Monitor the monitoring

```text
up == 0
prometheus_config_last_reload_successful == 0
increase(prometheus_rule_evaluation_failures_total[5m]) > 0
increase(prometheus_notifications_dropped_total[5m]) > 0
prometheus_tsdb_head_series
scrape_duration_seconds > 5
```
