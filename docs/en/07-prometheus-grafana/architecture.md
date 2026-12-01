# Prometheus and Grafana architecture

## Components

```mermaid
flowchart LR
  D[Discovery] --> P
  A[Applications /metrics] -->|scrape| P[Prometheus]
  E[Exporters] -->|scrape| P
  P --> T[(TSDB)]
  P -->|rules| M[Alertmanager] --> N[Pager, chat]
  G[Grafana] -->|PromQL| P
  P -->|remote write| L[(Long term)]
```

Prometheus **pulls**: it knows who should answer, so a fallen target is visible (`up == 0`). Who pushes only disappears.

## Discovery and labels

```mermaid
flowchart LR
  S[Discovery] -->|__meta_*| R[relabel_configs] --> C[scrape] --> X[metric_relabel_configs] --> T[(TSDB)]
```

| Stage | Decides |
|---|---|
| `relabel_configs` | Which targets, and with which labels |
| `metric_relabel_configs` | Which metrics are stored, after paying for the scrape |

`job` and `instance` are added by Prometheus. If the target also exposes them, they become `exported_job`, unless `honor_labels` is used.

## Storage

Recent samples are in memory and in the WAL; every two hours they become immutable blocks. Estimate:

```text
disk = retention (s) × samples per second × 1 to 2 bytes
samples per second = active series / scrape interval
```

The local disk is not replicated and does not support NFS. Back it up with snapshots if you need it.

## High availability

```mermaid
flowchart TD
  T[Targets] --> P1[Prometheus A]
  T --> P2[Prometheus B]
  P1 --> A1[Alertmanager 1]
  P1 --> A2[Alertmanager 2]
  P2 --> A1
  P2 --> A2
  A1 <-->|gossip| A2
  A1 & A2 --> N[One notification]
```

Two identical Prometheus, without talking to each other, and several Alertmanagers that deduplicate. Each Prometheus must send to **all** the Alertmanagers: do not put a balancer between them.

## Grow

| Need | Solution |
|---|---|
| Months of history | Remote write to Mimir, Thanos or VictoriaMetrics |
| Several clusters | One Prometheus in each, and a global view |
| Only collect | Agent mode: without local queries or rules |
| Applications with OpenTelemetry | OTLP receiver of Prometheus, or the collector |

## Alertmanager

| Function | Avoids |
|---|---|
| Group | 200 messages for the same incident |
| Route | The warning reaching who cannot act |
| Inhibit | The consequences, when the cause already warned |
| Silence | Noise during a maintenance |

| Time | Meaning |
|---|---|
| `group_wait` | How long to wait for others of the group, the first time |
| `group_interval` | When to warn that new ones joined |
| `repeat_interval` | When to insist without changes |

Routes are evaluated in order and the first that matches wins, unless it has `continue: true`.

## Grafana

```mermaid
flowchart LR
  G[(Git)] --> F[Provisioning] --> A[Grafana]
  A --> D[(Database)]
  A -->|proxy| P[Prometheus, Loki, Tempo]
  U[User] --> A
```

Data sources are queried by the server, not by the browser. Dashboards as files in Git, with a fixed `uid` so that links survive.
