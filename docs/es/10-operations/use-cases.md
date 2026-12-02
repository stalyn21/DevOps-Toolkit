# Casos de uso de operaciones

## Dirigir un incidente

1. **Decláralo**, con severidad, y abre el canal y el documento: [`incident.md`](../../../templates/operations/incident.md).
2. Reparte roles.
3. ¿Qué cambió? Si algo cambió, deshazlo **sin esperar a entender**.
4. Un cambio a la vez, anunciado: "voy a hacer X, espero Y, si no lo deshago".
5. Informa cada 30 minutos, aunque no haya novedades.
6. Guarda evidencia antes de reiniciar: logs, `pg_stat_activity`, un volcado de hilos.
7. Recuperado es que **las métricas de usuario** volvieron, por un rato.

Un mensaje que funciona:

```text
[SEV2] Pagos con errores desde las 14:05 UTC. Falla el 18%.
Estamos revirtiendo la versión 1.5. Próximo mensaje: 14:45 UTC.
```

## Alguien borró datos

1. **Detén el daño**: el job, el despliegue, las escrituras si hace falta.
2. Anota la hora exacta y su zona.
3. Protege la evidencia: que la retención no borre el respaldo ni el WAL.
4. Recupera **aparte**, hasta justo antes:

```bash
bash recover.sh /backups/base /backups/wal '2026-03-01 10:41:59+00' /var/lib/recovered
pg_ctl -D /var/lib/recovered -o '-p 5433' -l recovered.log start
psql -p 5433 -c "SELECT count(*) FROM orders"
```

5. Copia a producción solo lo que falta, revisando qué cambió desde entonces:

```bash
psql -p 5433 -c "\copy (SELECT * FROM orders) TO 'orders.csv' CSV"
psql <<'SQL'
BEGIN;
CREATE TEMP TABLE recovered (LIKE orders);
\copy recovered FROM 'orders.csv' CSV
INSERT INTO orders SELECT * FROM recovered ON CONFLICT DO NOTHING;
COMMIT;
SQL
```

Devolver todo al pasado pierde lo bueno que pasó después: es la última opción.

## Verificar respaldos automáticamente

```bash
#!/usr/bin/env bash
set -euo pipefail
last=$(find /backups -name 'shop-*.dump' | sort | tail -n 1)
bash restore.sh "$last" shop_check
trap 'dropdb --if-exists shop_check' EXIT
rows=$(psql -d shop_check -Atc "SELECT count(*) FROM orders WHERE created > now() - interval '26 hours'")
((rows > 0))
echo "backup_verified_timestamp_seconds $(date +%s)" > /var/lib/node_exporter/backup.prom
```

```promql
time() - backup_verified_timestamp_seconds > 8 * 86400
  or absent(backup_verified_timestamp_seconds)
```

## Renombrar una columna sin corte

| Despliegue | Esquema | Código |
|---|---|---|
| 1 | Agrega `full_name`, y un trigger que copia `name` | No cambia |
| 2 | Rellena por lotes, valida | No cambia |
| 3 | | Lee y escribe ambas |
| 4 | Elimina el trigger | Usa solo `full_name` |
| 5 | Borra `name`, días después | |

## Rellenar por lotes

```bash
last=0
while next=$(psql -Atc "SELECT max(id) FROM (SELECT id FROM orders WHERE id > $last ORDER BY id LIMIT 1000) b") && [[ $next ]]; do
  psql -qc "UPDATE orders SET full_name = name WHERE id > $last AND id <= $next AND full_name IS NULL"
  last=$next
  sleep 0.1                                    # deja espacio a las réplicas y al vacuum
done
```

Avanza por clave, no con `OFFSET`, que vuelve a leer todo lo que salta.

## Un simulacro

Con [`game-day.md`](../../../templates/operations/game-day.md):

1. Una hipótesis: "si muere la base, perdemos como máximo 1 minuto y volvemos en 15".
2. Primero en pruebas. En producción, anunciado, con condición de parada y alguien que vigila.
3. Quien responde no conoce la falla, y usa solo los runbooks.
4. Mide: detección, mitigación, datos perdidos.
5. Lo que faltó se convierte en acciones.

Empieza por el que siempre sorprende: **restaurar el respaldo en una máquina vacía, con la persona que más sabe de vacaciones**.

## Lanzar un servicio

| Pregunta | Evidencia |
|---|---|
| ¿Cómo se sabe que funciona? | SLO, tablero y alertas |
| ¿Cómo se deshace? | Regreso ensayado |
| ¿Y si cae una dependencia? | Probado cortándola |
| ¿Cuánto aguanta? | Prueba de carga hasta romperlo |
| ¿Cómo se recuperan los datos? | Restauración medida |
| ¿Quién responde? | Guardia y runbooks |
