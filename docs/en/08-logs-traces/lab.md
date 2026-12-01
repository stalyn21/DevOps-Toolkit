# Logs and traces lab

## Environment

Two labs, which work alone, together, or joined to Grafana:

```bash
./lab up logs
./lab up traces
./lab up logs traces grafana
```

```mermaid
flowchart LR
  subgraph L1[logs]
    S[shop] -->|file| A[Alloy] --> K[(Loki)]
  end
  subgraph L2[traces]
    G[gateway] --> O[orders] --> P[payments]
    G & O & P -->|OTLP| C[Collector] --> T[(Tempo)]
  end
  C -.->|logs| K
  subgraph L3[grafana]
    F[Grafana]
  end
  K -.-> F
  T -.-> F
  C -.->|metrics| F
```

| Service | Address |
|---|---|
| Loki (API) | <http://localhost:13100> |
| Tempo (API) | <http://localhost:13200> |
| Grafana | <http://localhost:13000>, user `admin`, password `lab` |

The ports only listen on `127.0.0.1`, and change with `LOKI_PORT`, `TEMPO_PORT` and `GRAFANA_PORT`. The configuration of Loki, Alloy, Tempo and the collector are the files of `templates/`.

## Work

```bash
./lab shell logs
```

```bash
exercise list
exercise start labels
nano ~/work/labels/config.alloy
exercise check labels
exercise restart labels                      # discards your attempt
logcli query '{job="shop"}' --limit=5        # the real logs of the lab
```

In `traces` it is the same:

```bash
exercise start propagation
nano ~/work/propagation/gateway.py
exercise check propagation
curl -s -G http://tempo:3200/api/search --data-urlencode 'q={ status = error }' | jq .traces
```

## Exercises

| Lab | Exercise | Problem | Level |
|---|---|---|---|
| logs | `filter` | A query that returns too much | Basic |
| logs | `metric` | Count errors by route | Basic |
| logs | `structured` | Logs that machines cannot read | Intermediate |
| logs | `latency` | The p95 from the logs | Intermediate |
| logs | `labels` | A stream per user | Intermediate |
| logs | `multiline` | Stack traces broken into lines | Intermediate |
| logs | `timestamp` | The time of reading instead of that of the event | Intermediate |
| logs | `noise` | Health checks that fill everything | Intermediate |
| logs | `secret` | Secrets and cards in the logs | Advanced |
| traces | `errors` | A 500 that looks correct | Basic |
| traces | `names` | A span name per order | Basic |
| traces | `logs` | Logs without their trace | Basic |
| traces | `propagation` | A trace cut between two services | Intermediate |
| traces | `queue` | A trace lost in a queue | Intermediate |
| traces | `query` | Two conditions of the same span | Intermediate |
| traces | `pipeline` | A collector that sends nothing | Intermediate |
| traces | `structure` | An error that goes up the tree | Advanced |
| traces | `sampling` | A sampling that loses the errors | Advanced |
| traces | `sensitive` | Private data in the attributes | Advanced |

Each check runs your program, pipeline or query with the real Loki, Alloy, Tempo or collector, over invented data that includes deceptive cases. It can take up to a minute.

## From a metric to the cause

With `logs`, `traces` and `grafana` running, wait a couple of minutes and, in Grafana:

1. *Explore*, data source `Prometheus`, with *Exemplars* active (in *Options*):

```text
histogram_quantile(0.95, sum by (le) (rate(traces_span_metrics_duration_seconds_bucket{service_name="payments", status_code="STATUS_CODE_ERROR"}[5m])))
```

2. Click on a point and on its trace: it opens in Tempo.
3. In a span, *Logs for this span*: it opens in Loki.
4. In a log, the field `Trace` returns to the trace.

## Hints

<details>
<summary>filter, metric, latency</summary>

Analyze with `| json` and compare the field. One line is not JSON: see [LogQL](commands.md#logql-calculate).

</details>

<details>
<summary>structured</summary>

A class that inherits from `logging.Formatter`. `record.getMessage()`, `self.formatException`, and `json.dumps` to escape.

</details>

<details>
<summary>labels, multiline, timestamp, noise</summary>

[`config.alloy`](../../../templates/logs/config.alloy) has examples of almost all the stages. Validate with `alloy validate`.

</details>

<details>
<summary>secret, sensitive</summary>

Hide only the group that you capture. Where does the value end? Think of `&`, spaces and quotes.

</details>

<details>
<summary>propagation, queue, logs</summary>

`propagate.inject`, `propagate.extract` and `trace.get_current_span()`. The context of a message travels in the message. Print the headers that arrive: are they in lower case?

</details>

<details>
<summary>errors, names</summary>

See [status](concepts.md#status) and [spans](best-practices.md#spans).

</details>

<details>
<summary>query, structure</summary>

The difference between `{ a && b }` and `{ a } && { b }`, and between `>` and `>>`.

</details>

<details>
<summary>pipeline, sampling</summary>

A processor only acts if it is in the list of the pipeline. `tail_sampling` waits for the whole trace.

</details>

## Verify and clean up

From your machine:

```bash
./lab test logs traces
./lab reset logs traces
```

Each test starts a second copy of its lab, so it does not touch your work or your data, and takes several minutes. `reset` deletes your work.
