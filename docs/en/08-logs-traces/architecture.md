# Logs and traces architecture

## The path

```mermaid
flowchart LR
  A[Applications + SDK] -->|OTLP| C[Collector]
  F[Files, stdout] --> L[Alloy]
  L --> K[(Loki)]
  C -->|logs| K
  C -->|traces| T[(Tempo)]
  C -->|metrics of the spans| P[(Prometheus)]
  G[Grafana] --> K & T & P
```

## Who collects

| Tool | Choose it for |
|---|---|
| OpenTelemetry Collector | OTLP, transforming, sampling, several destinations |
| Alloy | Files and Loki pipelines, the ecosystem of Grafana; it also speaks OTLP |
| Fluent Bit | Very few resources, many destinations |
| Vector | Complex transformations |

Promtail reached its end of life: migrate to Alloy, which converts its configuration.

## The collector

```mermaid
flowchart LR
  R[receivers] --> P[processors] --> E[exporters]
  P -.-> N[connectors] -.-> R2[another pipeline]
```

The order of the processors is that of the list in the **pipeline**, not that of the file. Defining one without putting it in a pipeline does nothing.

1. `memory_limiter` rejects before running out of memory.
2. Removing private data.
3. Enriching and sampling.
4. `batch` groups.

## Agent and gateway

```mermaid
flowchart LR
  A1[App] --> N1[Agent, per node]
  A2[App] --> N2[Agent, per node]
  N1 & N2 -->|loadbalancing by trace_id| G1[Gateway 1] & G2[Gateway 2] --> S[(Tempo)]
```

With tail sampling and several collectors, all the spans of a trace must reach the same one: `loadbalancing` exporter by `trace_id`.

## Loki

```mermaid
flowchart LR
  W[Write: distributor, ingester] --> O[(Object storage)]
  R[Read: frontend, querier] --> O
  B[Backend: compactor, ruler] --> O
```

| Mode | Use |
|---|---|
| Single binary | Up to tens of GB per day |
| Microservices | Large volume, scaling reads and writes separately |

Without `retention_enabled` in the compactor, **nothing is ever deleted**, even if there is a retention period.

## Tempo

It stores traces in columnar blocks (Parquet) in object storage and has no index: searches read the necessary columns. That is why it is cheap, and why a search needs a time range.

## Correlation

```mermaid
flowchart LR
  M[Metric] -->|exemplar| T[Trace] -->|trace_id| L[Logs]
  L -->|trace_id| T
  T -->|service.name| M
```

| Jump | It needs |
|---|---|
| Metric to trace | Exemplars in the histogram, OpenMetrics, and `exemplar-storage` in Prometheus |
| Trace to logs | `trace_id` in the logs, and the same name of service |
| Logs to trace | A derived field in the Loki data source |
| Trace to metrics | Metrics generated from the spans |

An exemplar can point to a trace that the sampling discarded. Those of errors and slow requests do exist, if they are always kept.
