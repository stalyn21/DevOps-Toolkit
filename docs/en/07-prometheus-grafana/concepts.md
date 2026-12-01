# Prometheus and Grafana concepts

## Series

A time series is a name plus a set of labels. Every different combination is another series:

```text
shop_requests_total{method="GET", route="/cart", status="200"}  1027
```

**Cardinality** is the number of series, and it determines the memory. Multiply the values of each label: 10 routes × 5 states × 20 instances are 1000. Adding a user label with 100 000 values makes it unviable.

## Types

| Type | Behavior | Question |
|---|---|---|
| Counter | Only grows, and returns to 0 on restart | How many per second? `rate` |
| Gauge | Goes up and down | How much is there now? |
| Histogram | Counts in ranges (buckets) | Which percentile? |
| Summary | Percentiles calculated in the application | They cannot be joined between instances |

A native histogram stores the buckets in a single series, with better precision and lower cost, if the library supports it.

## rate

`rate(x[5m])` is the average growth per second in that window. It detects the resets of the counter **of each series**. That is why the order matters:

| Expression | Result |
|---|---|
| `sum(rate(x[5m]))` | Correct |
| `rate(sum(x)[5m:])` | The restart of one instance looks like a reset of the total: false peaks |
| `irate(x[5m])` | Only the last two samples: for dashboards, not for alerts |
| `increase(x[5m])` | `rate` × 300; it extrapolates, so it can give decimals |

The window must cover at least four scrapes, to tolerate one that fails. A counter that **appears** with value 1 gives no increase: initialize the known combinations to 0.

## Vectors that match

A binary operation joins series with **exactly the same labels**. Otherwise the result is empty, without an error:

```text
sum by (job) (errors) / sum by (job) (total)
errors / ignoring (status) group_left total
metric * on (instance) group_left (version) app_info
```

`and`, `or`, `unless` operate on sets. `absent(x)` returns 1 when there is nothing: an alert on a series that disappeared does not fire without it. Its result only has the labels of a direct selector: `absent(x == 1)` has none, so add them in the rule.

## Percentiles

The p95 of a group is not the average of the p95 of its members. If an instance attends 900 fast requests and another 100 slow ones, averaging gives both the same weight. Add up the buckets and then calculate:

```text
histogram_quantile(0.95, sum by (le) (rate(shop_request_duration_seconds_bucket[5m])))
```

The result is interpolated within a bucket: put limits close to your objective. It can never exceed the last finite limit.

## What to measure

| Method | For | Signals |
|---|---|---|
| RED | Services | Rate, errors, duration |
| USE | Resources | Utilization, saturation, errors |
| Golden signals | User-facing systems | Latency, traffic, errors, saturation |

## SLI, SLO and error budget

- **SLI:** what is measured. Good events / valid events.
- **SLO:** the objective. 99.9% in 30 days.
- **Budget:** what may fail. 0.1%, about 43 minutes of total failure.
- **Burn rate:** how fast it is spent. At 1 it lasts exactly 30 days.

| Burn rate | Windows | Budget spent | Action |
|---|---|---|---|
| 14.4 | 1h and 5m | 2% in one hour | Page |
| 6 | 6h and 30m | 5% in six hours | Page or ticket |
| 1 | 3d and 6h | 10% in three days | Ticket |

The long window confirms that it is serious; the short one, that it is still happening.

## Life of an alert

```mermaid
flowchart LR
  I[inactive] -->|true| P[pending] -->|lasts 'for'| F[firing] --> A[Alertmanager]
  P -->|false| I
  F -->|false| R[resolved]
```

If the expression returns nothing a single time, `for` starts again. `keep_firing_for` avoids the opposite: closing and opening for a gap.
