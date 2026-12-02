# Laboratorio de operaciones

## Entorno

Un contenedor con PostgreSQL 17 y nginx, **sin acceso a internet**. La verificación inicia sus propios servidores, provoca las fallas y observa qué pasa: nunca toca los tuyos.

```bash
./lab up operations
./lab shell operations
```

```bash
exercise list
exercise start retry
cd ~/work/retry
nano retry.py                                  # su contrato está en el archivo
exercise check retry
exercise restart retry                         # descarta tu intento
```

Hay un PostgreSQL para practicar:

```bash
psql -c "SELECT version()"
```

## Ejercicios

| Ejercicio | Problema | Nivel |
|---|---|---|
| `incident` | Reconstruir un incidente: inicio, causa, tiempos y presupuesto | Básico |
| `retry` | Reintentos que tumban el servicio | Básico |
| `restore` | Una restauración que destruye lo que existe | Básico |
| `backup` | Respaldos en los que nadie puede confiar | Intermedio |
| `shutdown` | Peticiones cortadas en cada despliegue | Intermedio |
| `locks` | La aplicación se cuelga: ¿quién tiene la culpa? | Intermedio |
| `deploy` | Blue-green sin perder una petición, y con regreso | Intermedio |
| `archive` | WAL que se pierde o se sobrescribe | Intermedio |
| `breaker` | Un circuit breaker con hilos | Avanzado |
| `idempotency` | Cobrar una sola vez, pase lo que pase | Avanzado |
| `pitr` | Recuperar hasta justo antes del desastre | Avanzado |
| `migration` | Cambiar el esquema con la aplicación funcionando | Avanzado |

`migration` tarda hasta un minuto: migra varias veces, e interrumpe algunas.

## Pistas

<details>
<summary>incident</summary>

Convierte todo a UTC antes de comparar. Dos minutos malos no son el incidente.

</details>

<details>
<summary>retry</summary>

El último intento no duerme. ¿Cuánto da `2 ** 1999`, multiplicado por 0.1?

</details>

<details>
<summary>breaker</summary>

El lock protege el estado, no la llamada. Un número de generación identifica las llamadas que empezaron en otro estado. `finally` también se ejecuta con `BaseException`.

</details>

<details>
<summary>idempotency</summary>

`INSERT ... ON CONFLICT DO NOTHING` y commit, antes de llamar. Después, `SELECT ... FOR UPDATE`.

</details>

<details>
<summary>shutdown</summary>

`server.shutdown()` se bloquea si se llama desde el hilo que atiende. `daemon_threads = False` hace que `server_close()` espere. El límite necesita otro hilo.

</details>

<details>
<summary>deploy</summary>

`nginx -t`, y después `-s reload`. `mv` en el mismo sistema de archivos es atómico. La recarga es asíncrona: comprueba varias veces.

</details>

<details>
<summary>backup, restore</summary>

`set -euo pipefail`, `mktemp -d` en la misma carpeta, `trap ... EXIT`, y publica al final. En la restauración, activa la limpieza solo **después** de crear la base.

</details>

<details>
<summary>archive, pitr</summary>

Archivo: nombre temporal en la misma carpeta, y `ln` falla si el definitivo existe. PITR: `recovery.signal`, `recovery_target_time`, `recovery_target_action`, y algo que impida al servidor recuperado archivar sobre el original. La ruta del archivo tiene un espacio.

</details>

<details>
<summary>locks</summary>

`pg_blocking_pids(pid)`, `state` y `state_change`.

</details>

<details>
<summary>migration</summary>

Columna, trigger, lotes, `NOT VALID`, `VALIDATE`, `CONCURRENTLY`. `lock_timeout` corto con reintento. Un índice interrumpido existe, pero no es válido.

</details>

## Simulacros

Sin verificador: con reloj, y el runbook como única ayuda.

1. `exercise start pitr` y recupera `practice/` sin ver las pistas. ¿Cuánto tardaste? Ese es tu RTO.
2. En dos shells, bloquea una tabla con un `BEGIN` olvidado y diagnostícalo desde la otra.
3. Escribe el runbook de uno de ellos con la plantilla, y que otra persona lo siga.

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test operations
./lab reset operations
```

La prueba inicia una segunda copia del laboratorio, así que no toca tu trabajo, y tarda unos veinte minutos. `reset` elimina tu trabajo.
