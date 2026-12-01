# Diagnóstico de logs y trazas

## Método

Sigue el camino y encuentra el último punto donde está el dato: aplicación, colector, almacenamiento, consulta.

```mermaid
flowchart LR
A[¿La aplicación lo produce?] --> B[¿El colector lo recibe?] --> C[¿Lo envía?] --> D[¿Se guarda?] --> E[¿La consulta lo encuentra?]
```

En el colector, el exportador `debug` con `verbosity: detailed` muestra lo que pasa. En la aplicación, `OTEL_LOG_LEVEL=debug` o un exportador de consola.

## Los logs no llegan a Loki

```bash
L=http://localhost:13100
curl -fsS "$L/ready"
curl -fsS "$L/metrics" | grep loki_discarded_samples_total
curl -fsS "$L/loki/api/v1/labels"
```

| Motivo | Causa |
|---|---|
| `rate_limited` | Más MB por segundo que el límite |
| `stream_limit` | Demasiados streams: alguna etiqueta tiene demasiados valores |
| `line_too_long` | Línea mayor que `max_line_size` |
| `greater_than_max_sample_age` | Demasiado antiguo |
| `too_far_behind` | Desordenado en su stream por más de una hora |
| `max_label_names_per_series` | Demasiadas etiquetas |

En Alloy: permisos del archivo, ruta, y su interfaz en el puerto 12345.

## Llegan, pero la consulta no los encuentra

- **Hora.** Sin `stage.timestamp` tienen la hora de lectura; con una zona equivocada, están a horas de distancia.
- `| json` no falla: deja `__error__`. Míralo con `| json | __error__ != ""`.
- Los campos JSON con puntos pasan a `_`: `http.route` es `http_route`.
- La comparación de texto y número: `status="500"` y `status >= 500` no son el mismo filtro.
- Un rango antiguo puede estar fuera de la retención.

## Loki está lento

```bash
export LOKI_ADDR=http://localhost:13100
logcli stats '{job="shop"}' --since=24h
logcli series '{job="shop"}' --analyze-labels
```

Etiquetas más específicas, `|=` antes de `json`, y un rango más corto. Muchos streams pequeños son peores que pocos grandes.

## Un stack trace en muchas entradas

Mejor JSON, con la excepción en un campo. Si no se puede cambiar, `stage.multiline` con la expresión de la **primera línea** de un evento.

## No llegan trazas

```bash
curl -fsS http://localhost:13133/
curl -fsS http://localhost:8888/metrics | grep -E 'otelcol_(receiver_accepted|receiver_refused|exporter_sent|exporter_send_failed)_spans'
curl -i http://localhost:4318/v1/traces -H 'Content-Type: application/json' -d '{}'
```

| Síntoma | Causa |
|---|---|
| `connection refused` | El colector escucha en `localhost` dentro de su contenedor: usa `0.0.0.0` |
| Errores de protocolo | gRPC es 4317, HTTP es 4318 |
| 404 | `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` necesita la ruta `/v1/traces`; la general no |
| Recibe, pero no envía | El exportador no está en el pipeline |
| Un script corto no envía nada | Termina antes del lote: `shutdown()` |
| Nada después del `fork` | Inicializa el SDK en cada proceso |
| Algunas no aparecen | Muestreo |

## La traza se corta

1. ¿La petición lleva `traceparent`? Míralo en el servidor.
2. ¿El servidor lo extrae, con el nombre en minúsculas, y lo usa como `context`?
3. ¿Un proxy o un gateway quita la cabecera?
4. ¿Todos usan el mismo formato? (`tracecontext`, B3, Jaeger)
5. ¿Pasa por una cola, un hilo o una tarea programada?

## Trazas incompletas

- `root span not yet received`: la raíz se perdió, no se muestreó, o sigue abierta.
- Con muestreo al final: `decision_wait` muy corto, `num_traces` muy bajo, o varios colectores sin balancear por traza.
- Cada servicio decide por su cuenta: usa `ParentBased`.
- Un proceso que terminó sin enviar.

## Tiempos incorrectos

Un hijo fuera de su padre indica relojes sin sincronizar:

```bash
timedatectl
chronyc tracking
```

Cada span mide bien su duración; lo equivocado es su posición.

## El colector usa mucha memoria

`tail_sampling` mantiene en memoria las trazas de `decision_wait`. Reduce `num_traces`, pon `memory_limiter` primero y mira si un destino no responde: las colas crecen.

## No hay exemplars

1. ¿El endpoint expone OpenMetrics? Los exemplars no existen en el formato clásico.
2. Prometheus con `--enable-feature=exemplar-storage`.
3. En Grafana, el interruptor *Exemplars* de la consulta, y el destino en la fuente de datos.

```bash
curl -fsS -H 'Accept: application/openmetrics-text' http://localhost:8889/metrics | grep -m 3 trace_id
```
