# Operations best practices

Templates in [`templates/operations`](../../../templates/operations/runbook.md). The programs are tested in the lab.

## Timeouts

- In **every** network call: connection and total. Many libraries have none by default.
- Decreasing inwards: balancer 30 s, API 10 s, database 5 s.
- Better, propagate a **deadline**: whoever receives it knows how much is left, and does not start what will not finish.
- Choose it from the p99.9 measured, not by intuition.

## Retries

Ready to copy: [`retry.py`](../../../templates/operations/retry.py).

- Only what is temporary: 429, 502, 503, 504, connection closed. Never a 400 or a 403.
- Only what is safe to repeat. A timeout does **not** mean that it was not done.
- `random() * min(cap, base * 2**n)`, respecting `Retry-After` and the total deadline.
- In a single layer, with a budget: for example, at most 10% of additional requests.

## Circuit breaker

Ready to copy: [`breaker.py`](../../../templates/operations/breaker.py). One per dependency, with a metric of its state. Decide what is answered while it is open: cached data, a reduced function, or an immediate error.

## Idempotency

1. The client generates the key, and repeats it in each retry.
2. Save the **intention** (key and parameters) and commit it **before** calling outwards.
3. Lock that key while you work.
4. Pass your key to the provider: you can die between charging and saving.
5. The same key with other parameters is an error, not a repetition.

## Backups

- [`backup.sh`](../../../templates/operations/backup.sh) and [`restore.sh`](../../../templates/operations/restore.sh). For large databases: pgBackRest, Barman or WAL-G.
- Restore **automatically** every week, in a new database, and count rows.
- Alert on the **age of the last good one**, not only on the failure: a job that does not run does not fail either.
- Delete old ones only after saving a new one.
- Include roles, configuration, encryption keys and how to use them.

## Schema changes

| Operation | In PostgreSQL | Instead |
|---|---|---|
| `CREATE INDEX` | Blocks writes | `CONCURRENTLY`, and check that it is valid |
| `ADD CONSTRAINT ... CHECK` / `FOREIGN KEY` | Reads everything with a lock | `NOT VALID`, then `VALIDATE` |
| `SET NOT NULL` | Reads everything with a lock | A `CHECK (c IS NOT NULL)` validated first |
| `ADD COLUMN ... DEFAULT` constant | Immediate | Fine |
| `ADD COLUMN ... DEFAULT random()` | Rewrites the table | Without default, and fill in batches |
| `ALTER COLUMN TYPE` | Usually rewrites | New column |
| `UPDATE` of everything | Locks rows, generates WAL and dead rows | Batches, with pauses |
| `RENAME`, `DROP COLUMN` | Immediate, but breaks the previous version | Expand and contract |

**Always** `lock_timeout` and retry, except in `CREATE INDEX CONCURRENTLY`: an `ALTER TABLE` that waits behind a long query blocks all the queries that arrive later, even the reads.

## Alerts and on-call

- A page is for something **urgent, actionable, and that affects users**. The rest is a ticket.
- Each alert links to its runbook: [`runbook.md`](../../../templates/operations/runbook.md).
- More than two pages per shift: the priority becomes fixing it.
- A primary and a secondary, with rest and compensation.

## Runbooks

- For someone who does not know the service, at 3 in the morning.
- Commands that can be copied, what to expect, and what to do if it is something else.
- The mitigation first, the diagnosis later.
- It says what **not** to do.
- If it is always executed the same way, automate it.

## Postmortem

[`postmortem.md`](../../../templates/operations/postmortem.md), in less than five days, for every SEV1 and SEV2. Few actions, with owner and date, that **change the system**. "Be more careful" is not an action.
