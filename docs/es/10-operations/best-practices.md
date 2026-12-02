# Buenas prácticas de operaciones

Plantillas en [`templates/operations`](../../../templates/operations/runbook.md). Los programas se prueban en el laboratorio.

## Timeouts

- En **toda** llamada de red: conexión y total. Muchas bibliotecas no traen ninguno.
- Decrecientes hacia adentro: balanceador 30 s, API 10 s, base 5 s.
- Mejor, propaga un **plazo**: quien lo recibe sabe cuánto queda, y no empieza lo que no terminará.
- Elígelo a partir del p99.9 medido, no por intuición.

## Reintentos

Listo para copiar: [`retry.py`](../../../templates/operations/retry.py).

- Solo lo temporal: 429, 502, 503, 504, conexión cerrada. Nunca un 400 ni un 403.
- Solo lo que es seguro repetir. Un timeout **no** significa que no se hizo.
- `random() * min(cap, base * 2**n)`, respetando `Retry-After` y el plazo total.
- En una sola capa, con presupuesto: por ejemplo, como máximo 10% de peticiones adicionales.

## Circuit breaker

Listo para copiar: [`breaker.py`](../../../templates/operations/breaker.py). Uno por dependencia, con una métrica de su estado. Decide qué se responde mientras está abierto: datos en caché, una función reducida, o un error inmediato.

## Idempotencia

1. El cliente genera la clave, y la repite en cada reintento.
2. Guarda la **intención** (clave y parámetros) y confírmala **antes** de llamar afuera.
3. Bloquea esa clave mientras trabajas.
4. Pasa tu clave al proveedor: puedes morir entre cobrar y guardar.
5. La misma clave con otros parámetros es un error, no una repetición.

## Respaldos

- [`backup.sh`](../../../templates/operations/backup.sh) y [`restore.sh`](../../../templates/operations/restore.sh). Para bases grandes: pgBackRest, Barman o WAL-G.
- Restaura **automáticamente** cada semana, en una base nueva, y cuenta filas.
- Alerta por la **edad del último bueno**, no solo por la falla: un job que no se ejecuta tampoco falla.
- Borra los viejos solo después de guardar uno nuevo.
- Incluye roles, configuración, claves de cifrado y cómo usarlas.

## Cambios de esquema

| Operación | En PostgreSQL | En su lugar |
|---|---|---|
| `CREATE INDEX` | Bloquea escrituras | `CONCURRENTLY`, y comprobar que es válido |
| `ADD CONSTRAINT ... CHECK` / `FOREIGN KEY` | Lee todo con un bloqueo | `NOT VALID`, y luego `VALIDATE` |
| `SET NOT NULL` | Lee todo con un bloqueo | Antes, un `CHECK (c IS NOT NULL)` validado |
| `ADD COLUMN ... DEFAULT` constante | Inmediato | Está bien |
| `ADD COLUMN ... DEFAULT random()` | Reescribe la tabla | Sin default, y rellenar por lotes |
| `ALTER COLUMN TYPE` | Suele reescribir | Columna nueva |
| `UPDATE` de todo | Bloquea filas, genera WAL y filas muertas | Lotes, con pausas |
| `RENAME`, `DROP COLUMN` | Inmediato, pero rompe la versión anterior | Expandir y contraer |

**Siempre** `lock_timeout` y reintento, salvo en `CREATE INDEX CONCURRENTLY`: un `ALTER TABLE` que espera detrás de una consulta larga bloquea a todas las que llegan después, incluso las lecturas.

## Alertas y guardias

- Una página es por algo **urgente, accionable y que afecta a usuarios**. Lo demás es un ticket.
- Cada alerta enlaza su runbook: [`runbook.md`](../../../templates/operations/runbook.md).
- Más de dos páginas por turno: la prioridad pasa a ser corregirlo.
- Una persona principal y otra secundaria, con descanso y compensación.

## Runbooks

- Para alguien que no conoce el servicio, a las 3 de la mañana.
- Comandos que se pueden copiar, qué esperar, y qué hacer si sale otra cosa.
- Primero la mitigación, después el diagnóstico.
- Dice qué **no** hacer.
- Si siempre se ejecuta igual, automatízalo.

## Postmortem

[`postmortem.md`](../../../templates/operations/postmortem.md), en menos de cinco días, por cada SEV1 y SEV2. Pocas acciones, con responsable y fecha, que **cambien el sistema**. "Tener más cuidado" no es una acción.
