# Operations troubleshooting

## Method

1. **Mitigate** if you can, before understanding.
2. Scope: all or some? Which version, zone, customer, endpoint?
3. When it began exactly, and what changed just before.
4. A hypothesis, and the observation that would **refute** it.
5. One change at a time. If it did not help, undo it.

## Everything is slow, with low CPU

Something waits. In order: pool of connections, locks, a dependency without timeout, disk.

| Symptom | Cause | Mitigation |
|---|---|---|
| Many `idle in transaction` | Transaction open during an external call | [`unblock.sh`](../../../templates/operations/unblock.sh), and `idle_in_transaction_session_timeout` |
| Many waiting for `Lock` | A migration, or a long transaction | Find the **root** with `pg_blocking_pids` |
| `too many clients already` | Pools larger than the server | Reduce pools, PgBouncer. Raising the maximum makes it worse |
| `statement timeout` suddenly | Plan changed, statistics | `ANALYZE`, `EXPLAIN (ANALYZE, BUFFERS)` |

Terminating those that wait does not help: they are victims. Terminate the one that blocks and does not work.

## Disk full

```bash
df -h
df -i
du -xh --max-depth=2 /var | sort -h | tail -15
lsof +L1                                       # deleted, but still open
```

- **Never delete files from `pg_wal`**: the database becomes unusable. Look at why they are not recycled: archiving that fails (`pg_stat_archiver`), or an abandoned replication slot.
- Expanding the volume is usually the fastest.
- A reserve file of 1 GB, deleted in an emergency, buys time.

## It does not recover after the cause disappeared

Metastable failure. Cut the traffic to 10%, disable retries, empty the expired queues, warm the caches, and raise gradually.

## Errors in each deployment

| Error | Cause |
|---|---|
| 502 on stopping | Does not handle SIGTERM, or is not the process that receives it (`sh -c` without `exec`) |
| 502 even when handling it | Stops accepting before the balancer knows: a margin is missing |
| 502 sporadic, always | The keep-alive of the server is shorter than that of the balancer |
| Cut at 10 or 30 seconds | SIGKILL: the grace is shorter than the longest request |
| Errors on starting | Ready before being so: caches, pools, migrations |
| Only with both versions | Incompatible schema, session or message |

## pg_restore

| Message | Cause |
|---|---|
| `role "x" does not exist` | Roles are not in `pg_dump`: `--no-owner --no-privileges`, or restore globals |
| `unsupported version (1.16) in file header` | `pg_restore` older than `pg_dump` |
| `could not read from input file: end of file` | Truncated backup |
| `already exists` | The database is not new |
| It ends with warnings, incomplete | Missing `--exit-on-error` |

## PITR

| Message | Cause |
|---|---|
| `recovery ended before configured recovery target was reached` | WAL is missing: the last segment was not archived, or the time is in the future |
| `recovery stop point is before consistent recovery point` | The time is before the end of the base backup: use a previous one |
| `could not locate required checkpoint record` | `backup_label` was deleted, or `recovery.signal` and the WAL are missing |
| It opens read-only | `recovery_target_action` is `pause`: `SELECT pg_wal_replay_resume()` |
| `data directory ... has invalid permissions` | Must be 0700 or 0750 |
| Recovers to another moment | Time without zone: always write it (`+00`) |

## CREATE INDEX CONCURRENTLY does not end, or leaves an invalid index

It waits for all the previous transactions that write in the table, and for old snapshots. If it fails, the index remains invalid: it occupies space, slows the writes and nobody uses it. `IF NOT EXISTS` accepts it as good.

```bash
psql -c "SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid"
psql -c "SELECT phase, lockers_done, lockers_total, blocks_done, blocks_total FROM pg_stat_progress_create_index"
psql -c "DROP INDEX CONCURRENTLY IF EXISTS orders_email_idx"
```
