# Arquitectura de logs y trazas

## El camino

```mermaid
flowchart LR
A[Aplicaciones + SDK] -->|OTLP| C[Colector]
F[Archivos, stdout] --> L[Alloy]
  L --> K[(Loki)]
  C -->|logs| K
C -->|trazas| T[(Tempo)]
C -->|métricas de los spans| P[(Prometheus)]
  G[Grafana] --> K & T & P
```

## Quién recolecta

| Herramienta | Elígela para |
|---|---|
| OpenTelemetry Collector | OTLP, transformar, muestrear, varios destinos |
| Alloy | Archivos y pipelines de Loki, el ecosistema de Grafana; también habla OTLP |
| Fluent Bit | Muy pocos recursos, muchos destinos |
| Vector | Transformaciones complejas |

Promtail llegó al fin de su vida: migra a Alloy, que convierte su configuración.

## El colector

```mermaid
flowchart LR
  R[receivers] --> P[processors] --> E[exporters]
P -.-> N[connectors] -.-> R2[otro pipeline]
```

El orden de los procesadores es el de la lista en el **pipeline**, no el del archivo. Definir uno sin ponerlo en un pipeline no hace nada.

1. `memory_limiter` rechaza antes de quedarse sin memoria.
2. Quitar datos privados.
3. Enriquecer y muestrear.
4. `batch` agrupa.

## Agente y gateway

```mermaid
flowchart LR
A1[App] --> N1[Agente, por nodo]
A2[App] --> N2[Agente, por nodo]
N1 & N2 -->|loadbalancing por trace_id| G1[Gateway 1] & G2[Gateway 2] --> S[(Tempo)]
```

Con muestreo al final y varios colectores, todos los spans de una traza deben llegar al mismo: exportador `loadbalancing` por `trace_id`.

## Loki

```mermaid
flowchart LR
W[Escritura: distributor, ingester] --> O[(Almacenamiento de objetos)]
R[Lectura: frontend, querier] --> O
  B[Backend: compactor, ruler] --> O
```

| Modo | Uso |
|---|---|
| Un solo binario | Hasta decenas de GB por día |
| Microservicios | Gran volumen, escalando lecturas y escrituras por separado |

Sin `retention_enabled` en el compactor, **nunca se borra nada**, aunque haya un periodo de retención.

## Tempo

Guarda trazas en bloques columnares (Parquet) en almacenamiento de objetos y no tiene índice: las búsquedas leen las columnas necesarias. Por eso es barato, y por eso una búsqueda necesita un rango de tiempo.

## Correlación

```mermaid
flowchart LR
M[Métrica] -->|exemplar| T[Traza] -->|trace_id| L[Logs]
  L -->|trace_id| T
  T -->|service.name| M
```

| Salto | Necesita |
|---|---|
| Métrica a traza | Exemplars en el histograma, OpenMetrics y `exemplar-storage` en Prometheus |
| Traza a logs | `trace_id` en los logs, y el mismo nombre de servicio |
| Logs a traza | Un campo derivado en la fuente de Loki |
| Traza a métricas | Métricas generadas a partir de los spans |

Un exemplar puede apuntar a una traza que el muestreo descartó. Los de errores y peticiones lentas sí existen, si siempre se conservan.
