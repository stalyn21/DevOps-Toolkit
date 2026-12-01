# Prometheus and Grafana lab

## Environment

Two labs, which work alone or together:

```bash
./lab up prometheus
./lab up grafana
./lab up prometheus grafana
```

```mermaid
flowchart LR
  subgraph L1[prometheus]
    S[shop-1, shop-2] --> P[Prometheus] --> A[Alertmanager] --> I[inbox]
  end
  subgraph L2[grafana]
    T[app-1, app-2] --> M[metrics: Prometheus] --> G[Grafana]
  end
  P -.->|if both run| G
```

| Service | Address |
|---|---|
| Prometheus | <http://localhost:19090> |
| Alertmanager | <http://localhost:19093> |
| Grafana | <http://localhost:13000>, user `admin`, password `lab` |

The ports only listen on `127.0.0.1`, and change with `PROMETHEUS_PORT`, `ALERTMANAGER_PORT` and `GRAFANA_PORT`. The password and the anonymous access are only for the lab.

The configuration of Prometheus, Alertmanager and the dashboard are the files of `templates/`.

## Work

```bash
./lab shell prometheus
```

```bash
exercise list
exercise start rate
cd ~/work/rate
nano rules.yml
exercise check rate
exercise restart rate                        # discards your attempt
```

In `grafana` it is the same, plus `exercise apply`, which sends your file to Grafana so you can see it:

```bash
exercise start units
nano ~/work/units/dashboard.json
exercise apply units
exercise check units
```

You can also edit in the Grafana interface and copy the JSON, but save it in the file: the check reads the file.

## Exercises

| Lab | Exercise | Problem | Level |
|---|---|---|---|
| prometheus | `target` | Two targets down | Basic |
| prometheus | `rate` | Peaks when an instance restarts | Basic |
| prometheus | `routing` | Every alert reaches the same place | Basic |
| prometheus | `ratio` | A fraction of errors that always gives 1 | Intermediate |
| prometheus | `histogram` | An average of percentiles | Intermediate |
| prometheus | `absent` | An alert that never fires | Intermediate |
| prometheus | `noisy` | An alert that wakes people up for nothing | Intermediate |
| prometheus | `cardinality` | One series per user | Intermediate |
| prometheus | `slo` | Alert on the error budget | Advanced |
| grafana | `datasource` | Grafana does not reach Prometheus | Basic |
| grafana | `units` | Panels that lie | Basic |
| grafana | `interval` | An empty panel | Intermediate |
| grafana | `percentile` | An average that says latency | Intermediate |
| grafana | `variable` | A dashboard for a single instance | Intermediate |
| grafana | `table` | A table of errors by route | Advanced |

The rules are checked by evaluating them against invented series: restarts, spikes, little traffic, jobs that disappear. An expression that only looks right does not pass.

## Cause a real failure

With both labs running, in the shell of `prometheus`:

```bash
curl -s 'http://shop-1:8080/chaos?errors=0.5&latency=0.8'
curl -s http://inbox:8080/alerts | jq .
curl -s 'http://shop-1:8080/chaos?errors=0.02&latency=0'
```

Look at Prometheus (`/alerts`), Alertmanager, and in Grafana the data source `Prometheus lab` in Explore. The normal 2% of errors already exceeds the SLO of 99.9%: that is why some alerts are on from the beginning.

## Hints

<details>
<summary>target, cardinality</summary>

Read the exposed metrics: `curl -s http://shop-1:8080/metrics`. Validate with `promtool check config`.

</details>

<details>
<summary>rate, ratio, histogram</summary>

See [rate](concepts.md#rate), [vectors that match](concepts.md#vectors-that-match) and [percentiles](concepts.md#percentiles).

</details>

<details>
<summary>absent, noisy</summary>

Nothing is not 0. An alert can ask for several things with `and`, and last with `for`.

</details>

<details>
<summary>slo</summary>

The budget of 99.9% is 0.001. Multiply it, and ask for both windows.

</details>

<details>
<summary>routing</summary>

`amtool config routes show`. The order matters, and the values distinguish upper case.

</details>

<details>
<summary>datasource, interval, variable, table</summary>

Who makes the query, the browser or the server? Look at the [variables](commands.md#variables-of-grafana). In a table, `instant` and `format` of the query.

</details>

## Verify and clean up

From your machine:

```bash
./lab test prometheus grafana
./lab reset prometheus grafana
```

Each test starts a second copy of its lab, so it does not touch your work or your data, and takes several minutes: it causes real failures and waits for their alerts. `reset` deletes your work.
