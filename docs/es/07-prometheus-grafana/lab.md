# Laboratorio de Prometheus y Grafana

## Entorno

Dos laboratorios, que funcionan solos o juntos:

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
P -.->|si corren ambos| G
```

| Servicio | Dirección |
|---|---|
| Prometheus | <http://localhost:19090> |
| Alertmanager | <http://localhost:19093> |
| Grafana | <http://localhost:13000>, usuario `admin`, contraseña `lab` |

Los puertos solo escuchan en `127.0.0.1`, y se cambian con `PROMETHEUS_PORT`, `ALERTMANAGER_PORT` y `GRAFANA_PORT`. La contraseña y el acceso anónimo son solo para el laboratorio.

La configuración de Prometheus, Alertmanager y el dashboard son los archivos de `templates/`.

## Trabajar

```bash
./lab shell prometheus
```

```bash
exercise list
exercise start rate
cd ~/work/rate
nano rules.yml
exercise check rate
exercise restart rate                        # descarta tu intento
```

En `grafana` es igual, más `exercise apply`, que envía tu archivo a Grafana para que lo veas:

```bash
exercise start units
nano ~/work/units/dashboard.json
exercise apply units
exercise check units
```

También puedes editar en la interfaz de Grafana y copiar el JSON, pero guárdalo en el archivo: la comprobación lee el archivo.

## Ejercicios

| Laboratorio | Ejercicio | Problema | Nivel |
|---|---|---|---|
| prometheus | `target` | Dos targets caídos | Básico |
| prometheus | `rate` | Picos al reiniciar una instancia | Básico |
| prometheus | `routing` | Todas las alertas llegan al mismo lugar | Básico |
| prometheus | `ratio` | Una proporción de errores que siempre da 1 | Intermedio |
| prometheus | `histogram` | Un promedio de percentiles | Intermedio |
| prometheus | `absent` | Una alerta que nunca dispara | Intermedio |
| prometheus | `noisy` | Una alerta que despierta por nada | Intermedio |
| prometheus | `cardinality` | Una serie por usuario | Intermedio |
| prometheus | `slo` | Alertar sobre el presupuesto de error | Avanzado |
| grafana | `datasource` | Grafana no llega a Prometheus | Básico |
| grafana | `units` | Paneles que mienten | Básico |
| grafana | `interval` | Un panel vacío | Intermedio |
| grafana | `percentile` | Un promedio que dice latencia | Intermedio |
| grafana | `variable` | Un dashboard para una sola instancia | Intermedio |
| grafana | `table` | Una tabla de errores por ruta | Avanzado |

Las reglas se comprueban evaluándolas contra series inventadas: reinicios, picos, poco tráfico, jobs que desaparecen. Una expresión que solo parece correcta no pasa.

## Provocar una falla real

Con ambos laboratorios en marcha, en la terminal de `prometheus`:

```bash
curl -s 'http://shop-1:8080/chaos?errors=0.5&latency=0.8'
curl -s http://inbox:8080/alerts | jq .
curl -s 'http://shop-1:8080/chaos?errors=0.02&latency=0'
```

Mira Prometheus (`/alerts`), Alertmanager, y en Grafana la fuente `Prometheus lab` en Explore. El 2% normal de errores ya supera el SLO de 99.9%: por eso algunas alertas están activas desde el principio.

## Pistas

<details>
<summary>target, cardinality</summary>

Lee las métricas expuestas: `curl -s http://shop-1:8080/metrics`. Valida con `promtool check config`.

</details>

<details>
<summary>rate, ratio, histogram</summary>

Mira [rate](concepts.md#rate), [vectores que coinciden](concepts.md#vectores-que-coinciden) y [percentiles](concepts.md#percentiles).

</details>

<details>
<summary>absent, noisy</summary>

Nada no es 0. Una alerta puede pedir varias cosas con `and`, y durar con `for`.

</details>

<details>
<summary>slo</summary>

El presupuesto de 99.9% es 0.001. Multiplícalo y pide ambas ventanas.

</details>

<details>
<summary>routing</summary>

`amtool config routes show`. El orden importa, y los valores distinguen mayúsculas.

</details>

<details>
<summary>datasource, interval, variable, table</summary>

¿Quién hace la consulta, el navegador o el servidor? Mira las [variables](commands.md#variables-de-grafana). En una tabla, `instant` y `format` de la consulta.

</details>

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test prometheus grafana
./lab reset prometheus grafana
```

Cada prueba inicia una segunda copia de su laboratorio, así que no toca tu trabajo ni tus datos, y tarda varios minutos: provoca fallas reales y espera sus alertas. `reset` elimina tu trabajo.
