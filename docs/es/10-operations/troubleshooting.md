# Diagnóstico de operaciones

## Método

1. **Mitiga** si puedes, antes de entender.
2. Alcance: ¿todos o algunos? ¿qué versión, zona, cliente, endpoint?
3. Cuándo empezó exactamente, y qué cambió justo antes.
4. Una hipótesis, y la observación que la **refutaría**.
5. Un cambio a la vez. Si no sirvió, deshazlo.

## Todo lento, con CPU baja

Algo espera. En orden: pool de conexiones, bloqueos, una dependencia sin timeout, disco.

| Síntoma | Causa | Mitigación |
|---|---|---|
| Muchas `idle in transaction` | Transacción abierta durante una llamada externa | [`unblock.sh`](../../../templates/operations/unblock.sh), e `idle_in_transaction_session_timeout` |
| Muchas esperando `Lock` | Una migración, o una transacción larga | Busca la **raíz** con `pg_blocking_pids` |
| `too many clients already` | Pools más grandes que el servidor | Reducir pools, PgBouncer. Subir el máximo lo empeora |
| `statement timeout` de repente | Cambió el plan, estadísticas | `ANALYZE`, `EXPLAIN (ANALYZE, BUFFERS)` |

Terminar a las que esperan no sirve: son víctimas. Termina a la que bloquea y no trabaja.

## Disco lleno

```bash
df -h
df -i
du -xh --max-depth=2 /var | sort -h | tail -15
lsof +L1                                       # borrados, pero aún abiertos
```

- **Nunca borres archivos de `pg_wal`**: la base queda inservible. Mira por qué no se reciclan: un archivado que falla (`pg_stat_archiver`), o un slot de replicación abandonado.
- Ampliar el volumen suele ser lo más rápido.
- Un archivo de reserva de 1 GB, que se borra en una emergencia, compra tiempo.

## No se recupera tras desaparecer la causa

Falla metaestable. Corta el tráfico al 10%, desactiva reintentos, vacía las colas vencidas, calienta las cachés y sube poco a poco.

## Errores en cada despliegue

| Error | Causa |
|---|---|
| 502 al detener | No maneja SIGTERM, o no es el proceso que la recibe (`sh -c` sin `exec`) |
| 502 aunque la maneje | Deja de aceptar antes de que el balanceador lo sepa: falta un margen |
| 502 esporádicos, siempre | El keep-alive del servidor es menor que el del balanceador |
| Corte a los 10 o 30 segundos | SIGKILL: la gracia es menor que la petición más larga |
| Errores al iniciar | Lista antes de estarlo: cachés, pools, migraciones |
| Solo con las dos versiones | Esquema, sesión o mensaje incompatible |

## pg_restore

| Mensaje | Causa |
|---|---|
| `role "x" does not exist` | Los roles no están en `pg_dump`: `--no-owner --no-privileges`, o restaura los globales |
| `unsupported version (1.16) in file header` | `pg_restore` más viejo que `pg_dump` |
| `could not read from input file: end of file` | Respaldo truncado |
| `already exists` | La base no es nueva |
| Termina con avisos, incompleta | Falta `--exit-on-error` |

## PITR

| Mensaje | Causa |
|---|---|
| `recovery ended before configured recovery target was reached` | Falta WAL: el último segmento no se archivó, o la hora es futura |
| `recovery stop point is before consistent recovery point` | La hora es anterior al fin del respaldo base: usa uno previo |
| `could not locate required checkpoint record` | Se borró `backup_label`, o faltan `recovery.signal` y el WAL |
| Abre en solo lectura | `recovery_target_action` es `pause`: `SELECT pg_wal_replay_resume()` |
| `data directory ... has invalid permissions` | Debe ser 0700 o 0750 |
| Recupera otro instante | Hora sin zona: escríbela siempre (`+00`) |

## CREATE INDEX CONCURRENTLY no termina, o deja un índice inválido

Espera a todas las transacciones previas que escriben en la tabla, y a los snapshots antiguos. Si falla, el índice queda inválido: ocupa espacio, frena las escrituras y nadie lo usa. `IF NOT EXISTS` lo da por bueno.

```bash
psql -c "SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid"
psql -c "SELECT phase, lockers_done, lockers_total, blocks_done, blocks_total FROM pg_stat_progress_create_index"
psql -c "DROP INDEX CONCURRENTLY IF EXISTS orders_email_idx"
```
