# Arquitectura de Prometheus y Grafana

## Componentes

```mermaid
flowchart LR
D[Descubrimiento] --> P
A[Aplicaciones /metrics] -->|scrape| P[Prometheus]
E[Exportadores] -->|scrape| P
  P --> T[(TSDB)]
P -->|reglas| M[Alertmanager] --> N[Guardia, chat]
  G[Grafana] -->|PromQL| P
P -->|remote write| L[(Largo plazo)]
```

Prometheus **consulta**: sabe quién debería responder, así que un target caído es visible (`up == 0`). Quien empuja solo desaparece.

## Descubrimiento y etiquetas

```mermaid
flowchart LR
S[Descubrimiento] -->|__meta_*| R[relabel_configs] --> C[scrape] --> X[metric_relabel_configs] --> T[(TSDB)]
```

| Etapa | Decide |
|---|---|
| `relabel_configs` | Qué targets, y con qué etiquetas |
| `metric_relabel_configs` | Qué métricas se guardan, después de pagar el scrape |

`job` e `instance` los añade Prometheus. Si el target también los expone, pasan a `exported_job`, salvo que se use `honor_labels`.

## Almacenamiento

Las muestras recientes están en memoria y en el WAL; cada dos horas pasan a bloques inmutables. Estimación:

```text
disk = retention (s) × samples per second × 1 to 2 bytes
samples per second = active series / scrape interval
```

El disco local no se replica y no admite NFS. Respáldalo con snapshots si lo necesitas.

## Alta disponibilidad

```mermaid
flowchart TD
  T[Targets] --> P1[Prometheus A]
  T --> P2[Prometheus B]
  P1 --> A1[Alertmanager 1]
  P1 --> A2[Alertmanager 2]
  P2 --> A1
  P2 --> A2
  A1 <-->|gossip| A2
A1 & A2 --> N[Una notificación]
```

Dos Prometheus idénticos, sin hablar entre sí, y varios Alertmanager que deduplican. Cada Prometheus debe enviar a **todos** los Alertmanager: no pongas un balanceador entre ellos.

## Crecer

| Necesidad | Solución |
|---|---|
| Meses de historia | Remote write a Mimir, Thanos o VictoriaMetrics |
| Varios clústeres | Un Prometheus en cada uno, y una vista global |
| Solo recolectar | Modo agente: sin consultas ni reglas locales |
| Aplicaciones con OpenTelemetry | Receptor OTLP de Prometheus, o el colector |

## Alertmanager

| Función | Evita |
|---|---|
| Agrupar | 200 mensajes por el mismo incidente |
| Enrutar | Que el aviso llegue a quien no puede actuar |
| Inhibir | Las consecuencias, cuando la causa ya avisó |
| Silenciar | El ruido durante un mantenimiento |

| Tiempo | Significado |
|---|---|
| `group_wait` | Cuánto esperar a otras del grupo, la primera vez |
| `group_interval` | Cuándo avisar que se sumaron nuevas |
| `repeat_interval` | Cuándo insistir sin cambios |

Las rutas se evalúan en orden y gana la primera que coincide, salvo que tenga `continue: true`.

## Grafana

```mermaid
flowchart LR
  G[(Git)] --> F[Provisioning] --> A[Grafana]
A --> D[(Base de datos)]
  A -->|proxy| P[Prometheus, Loki, Tempo]
U[Usuario] --> A
```

Las fuentes de datos las consulta el servidor, no el navegador. Dashboards como archivos en Git, con un `uid` fijo para que los enlaces sobrevivan.
