# Conceptos de Prometheus y Grafana

## Series

Una serie temporal es un nombre más un conjunto de etiquetas. Cada combinación distinta es otra serie:

```text
shop_requests_total{method="GET", route="/cart", status="200"}  1027
```

La **cardinalidad** es la cantidad de series, y determina la memoria. Multiplica los valores de cada etiqueta: 10 rutas × 5 estados × 20 instancias son 1000. Añadir una etiqueta de usuario con 100 000 valores lo vuelve inviable.

## Tipos

| Tipo | Comportamiento | Pregunta |
|---|---|---|
| Counter | Solo crece, y vuelve a 0 al reiniciar | ¿Cuántos por segundo? `rate` |
| Gauge | Sube y baja | ¿Cuánto hay ahora? |
| Histogram | Cuenta por rangos (buckets) | ¿Qué percentil? |
| Summary | Percentiles calculados en la aplicación | No se pueden unir entre instancias |

Un histograma nativo guarda los buckets en una sola serie, con mejor precisión y menor costo, si la biblioteca lo soporta.

## rate

`rate(x[5m])` es el crecimiento medio por segundo en esa ventana. Detecta los reinicios del contador **de cada serie**. Por eso importa el orden:

| Expresión | Resultado |
|---|---|
| `sum(rate(x[5m]))` | Correcto |
| `rate(sum(x)[5m:])` | El reinicio de una instancia parece un reinicio del total: picos falsos |
| `irate(x[5m])` | Solo las dos últimas muestras: para dashboards, no para alertas |
| `increase(x[5m])` | `rate` × 300; extrapola, así que puede dar decimales |

La ventana debe cubrir al menos cuatro recolecciones, para tolerar una que falle. Un contador que **aparece** con valor 1 no da incremento: inicializa en 0 las combinaciones conocidas.

## Vectores que coinciden

Una operación binaria une series con **exactamente las mismas etiquetas**. Si no, el resultado es vacío, sin error:

```text
sum by (job) (errors) / sum by (job) (total)
errors / ignoring (status) group_left total
metric * on (instance) group_left (version) app_info
```

`and`, `or`, `unless` operan sobre conjuntos. `absent(x)` devuelve 1 cuando no hay nada: sin él, una alerta sobre una serie que desapareció no dispara. Su resultado solo tiene las etiquetas de un selector directo: `absent(x == 1)` no tiene ninguna, así que añádelas en la regla.

## Percentiles

El p95 de un grupo no es el promedio de los p95 de sus miembros. Si una instancia atiende 900 peticiones rápidas y otra 100 lentas, promediar da a ambas el mismo peso. Suma los buckets y después calcula:

```text
histogram_quantile(0.95, sum by (le) (rate(shop_request_duration_seconds_bucket[5m])))
```

El resultado se interpola dentro de un bucket: pon límites cerca de tu objetivo. Nunca puede superar el último límite finito.

## Qué medir

| Método | Para | Señales |
|---|---|---|
| RED | Servicios | Tasa, errores, duración |
| USE | Recursos | Utilización, saturación, errores |
| Señales doradas | Sistemas de cara al usuario | Latencia, tráfico, errores, saturación |

## SLI, SLO y presupuesto de error

- **SLI:** lo que se mide. Eventos buenos / eventos válidos.
- **SLO:** el objetivo. 99.9% en 30 días.
- **Presupuesto:** lo que puede fallar. 0.1%, unos 43 minutos de falla total.
- **Burn rate:** qué tan rápido se gasta. A 1 dura exactamente 30 días.

| Burn rate | Ventanas | Presupuesto gastado | Acción |
|---|---|---|---|
| 14.4 | 1h y 5m | 2% en una hora | Despertar |
| 6 | 6h y 30m | 5% en seis horas | Despertar o ticket |
| 1 | 3d y 6h | 10% en tres días | Ticket |

La ventana larga confirma que es grave; la corta, que sigue ocurriendo.

## Vida de una alerta

```mermaid
flowchart LR
I[inactive] -->|verdadera| P[pending] -->|dura 'for'| F[firing] --> A[Alertmanager]
P -->|falsa| I
F -->|falsa| R[resolved]
```

Si la expresión no devuelve nada una sola vez, `for` vuelve a empezar. `keep_firing_for` evita lo contrario: cerrar y abrir por un hueco.
