# Operations use cases

## Lead an incident

1. **Declare** it, with severity, and open the channel and the document: [`incident.md`](../../../templates/operations/incident.md).
2. Distribute roles.
3. What changed? If something changed, undo it **without waiting to understand**.
4. One change at a time, announced: "I am going to X, I expect Y, if not I undo it".
5. Inform every 30 minutes, even if there is nothing new.
6. Save evidence before restarting: logs, `pg_stat_activity`, a thread dump.
7. Recovered is that **the user metrics** returned, for a while.

A message that works:

```text
[SEV2] Payments with errors since 14:05 UTC. 18% fail.
We are rolling back version 1.5. Next message: 14:45 UTC.
```

## Someone deleted data

1. **Stop the damage**: the job, the deployment, the writes if necessary.
2. Write down the exact time and zone.
3. Protect the evidence: do not let retention delete the backup or the WAL.
4. Recover **apart**, to just before:

```bash
bash recover.sh /backups/base /backups/wal '2026-03-01 10:41:59+00' /var/lib/recovered
pg_ctl -D /var/lib/recovered -o '-p 5433' -l recovered.log start
psql -p 5433 -c "SELECT count(*) FROM orders"
```

5. Copy only what is missing to production, reviewing what changed since:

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

Returning everything to the past loses what is good that happened after: it is the last option.

## Verify backups automatically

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

## Rename a column without downtime

| Deployment | Schema | Code |
|---|---|---|
| 1 | Adds `full_name`, and a trigger that copies `name` | Does not change |
| 2 | Fills in batches, validates | Does not change |
| 3 | | Reads and writes both |
| 4 | Removes the trigger | Uses only `full_name` |
| 5 | Deletes `name`, days later | |

## Fill in batches

```bash
last=0
while next=$(psql -Atc "SELECT max(id) FROM (SELECT id FROM orders WHERE id > $last ORDER BY id LIMIT 1000) b") && [[ $next ]]; do
  psql -qc "UPDATE orders SET full_name = name WHERE id > $last AND id <= $next AND full_name IS NULL"
  last=$next
  sleep 0.1                                    # leaves room for replicas and vacuum
done
```

Advancing by key, not with `OFFSET`, which reads again everything it skips.

## A game day

With [`game-day.md`](../../../templates/operations/game-day.md):

1. A hypothesis: "if the database dies, we lose at most 1 minute and return in 15".
2. First in test. In production, announced, with a stop condition and someone who watches.
3. Whoever responds does not know the failure, and uses only the runbooks.
4. Measure: detection, mitigation, data lost.
5. What was missing becomes actions.

Start with the one that always surprises: **restore the backup in an empty machine, with the person who knows the most on vacation**.

## Launch a service

| Question | Evidence |
|---|---|
| How is it known that it works? | SLO, dashboard and alerts |
| How is it undone? | Rollback rehearsed |
| What if a dependency falls? | Tested by cutting it |
| How much does it withstand? | Load test up to breaking it |
| How are the data recovered? | Restoration measured |
| Who responds? | On-call and runbooks |
