# Laboratorio de logs y trazas

## Entorno

Dos laboratorios, que funcionan solos, juntos, o unidos a Grafana:

```bash
./lab up logs
./lab up traces
./lab up logs traces grafana
```

```mermaid
flowchart LR
  subgraph L1[logs]
S[shop] -->|archivo| A[Alloy] --> K[(Loki)]
  end
  subgraph L2[traces]
    G[gateway] --> O[orders] --> P[payments]
G & O & P -->|OTLP| C[Colector] --> T[(Tempo)]
  end
  C -.->|logs| K
  subgraph L3[grafana]
    F[Grafana]
  end
  K -.-> F
  T -.-> F
C -.->|métricas| F
```

| Servicio | Dirección |
|---|---|
| Loki (API) | <http://localhost:13100> |
| Tempo (API) | <http://localhost:13200> |
| Grafana | <http://localhost:13000>, usuario `admin`, contraseña `lab` |

Los puertos solo escuchan en `127.0.0.1`, y se cambian con `LOKI_PORT`, `TEMPO_PORT` y `GRAFANA_PORT`. La configuración de Loki, Alloy, Tempo y el colector son los archivos de `templates/`.

## Trabajar

```bash
./lab shell logs
```

```bash
exercise list
exercise start labels
nano ~/work/labels/config.alloy
exercise check labels
exercise restart labels                      # descarta tu intento
logcli query '{job="shop"}' --limit=5        # los logs reales del laboratorio
```

En `traces` es igual:

```bash
exercise start propagation
nano ~/work/propagation/gateway.py
exercise check propagation
curl -s -G http://tempo:3200/api/search --data-urlencode 'q={ status = error }' | jq .traces
```

## Ejercicios

| Laboratorio | Ejercicio | Problema | Nivel |
|---|---|---|---|
| logs | `filter` | Una consulta que devuelve de más | Básico |
| logs | `metric` | Contar errores por ruta | Básico |
| logs | `structured` | Logs que las máquinas no pueden leer | Intermedio |
| logs | `latency` | El p95 a partir de los logs | Intermedio |
| logs | `labels` | Un stream por usuario | Intermedio |
| logs | `multiline` | Stack traces partidos en líneas | Intermedio |
| logs | `timestamp` | La hora de lectura en lugar de la del evento | Intermedio |
| logs | `noise` | Comprobaciones de salud que lo llenan todo | Intermedio |
| logs | `secret` | Secretos y tarjetas en los logs | Avanzado |
| traces | `errors` | Un 500 que parece correcto | Básico |
| traces | `names` | Un nombre de span por pedido | Básico |
| traces | `logs` | Logs sin su traza | Básico |
| traces | `propagation` | Una traza cortada entre dos servicios | Intermedio |
| traces | `queue` | Una traza perdida en una cola | Intermedio |
| traces | `query` | Dos condiciones del mismo span | Intermedio |
| traces | `pipeline` | Un colector que no envía nada | Intermedio |
| traces | `structure` | Un error que sube por el árbol | Avanzado |
| traces | `sampling` | Un muestreo que pierde los errores | Avanzado |
| traces | `sensitive` | Datos privados en los atributos | Avanzado |

Cada comprobación ejecuta tu programa, pipeline o consulta con Loki, Alloy, Tempo o el colector reales, sobre datos inventados que incluyen casos engañosos. Puede tardar hasta un minuto.

## De una métrica a la causa

Con `logs`, `traces` y `grafana` en marcha, espera un par de minutos y, en Grafana:

1. *Explore*, fuente `Prometheus`, con *Exemplars* activo (en *Options*):

```text
histogram_quantile(0.95, sum by (le) (rate(traces_span_metrics_duration_seconds_bucket{service_name="payments", status_code="STATUS_CODE_ERROR"}[5m])))
```

2. Haz clic en un punto y en su traza: se abre en Tempo.
3. En un span, *Logs for this span*: se abre en Loki.
4. En un log, el campo `Trace` vuelve a la traza.

## Pistas

<details>
<summary>filter, metric, latency</summary>

Analiza con `| json` y compara el campo. Una línea no es JSON: mira [LogQL](commands.md#logql-calcular).

</details>

<details>
<summary>structured</summary>

Una clase que herede de `logging.Formatter`. `record.getMessage()`, `self.formatException`, y `json.dumps` para escapar.

</details>

<details>
<summary>labels, multiline, timestamp, noise</summary>

[`config.alloy`](../../../templates/logs/config.alloy) tiene ejemplos de casi todas las etapas. Valida con `alloy validate`.

</details>

<details>
<summary>secret, sensitive</summary>

Oculta solo el grupo que capturas. ¿Dónde termina el valor? Piensa en `&`, espacios y comillas.

</details>

<details>
<summary>propagation, queue, logs</summary>

`propagate.inject`, `propagate.extract` y `trace.get_current_span()`. El contexto de un mensaje viaja en el mensaje. Imprime las cabeceras que llegan: ¿están en minúsculas?

</details>

<details>
<summary>errors, names</summary>

Mira [estado](concepts.md#estado) y [spans](best-practices.md#spans).

</details>

<details>
<summary>query, structure</summary>

La diferencia entre `{ a && b }` y `{ a } && { b }`, y entre `>` y `>>`.

</details>

<details>
<summary>pipeline, sampling</summary>

Un procesador solo actúa si está en la lista del pipeline. `tail_sampling` espera a la traza completa.

</details>

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test logs traces
./lab reset logs traces
```

Cada prueba inicia una segunda copia de su laboratorio, así que no toca tu trabajo ni tus datos, y tarda varios minutos. `reset` elimina tu trabajo.
