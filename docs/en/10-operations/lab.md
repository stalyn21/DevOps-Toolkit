# Operations lab

## Environment

A container with PostgreSQL 17 and nginx, **without internet access**. The verification starts its own servers, provokes the failures and observes what happens: it never touches yours.

```bash
./lab up operations
./lab shell operations
```

```bash
exercise list
exercise start retry
cd ~/work/retry
nano retry.py                                  # its contract is in the file
exercise check retry
exercise restart retry                         # discards your attempt
```

There is a PostgreSQL to practice with:

```bash
psql -c "SELECT version()"
```

## Exercises

| Exercise | Problem | Level |
|---|---|---|
| `incident` | Reconstruct an incident: start, cause, times and budget | Basic |
| `retry` | Retries that bring the service down | Basic |
| `restore` | A restoration that destroys what exists | Basic |
| `backup` | Backups that nobody can trust | Intermediate |
| `shutdown` | Requests cut in each deployment | Intermediate |
| `locks` | The application hangs: who is at fault? | Intermediate |
| `deploy` | Blue-green without losing a request, and with return | Intermediate |
| `archive` | WAL that is lost or overwritten | Intermediate |
| `breaker` | A circuit breaker with threads | Advanced |
| `idempotency` | Charge only once, whatever happens | Advanced |
| `pitr` | Recover to just before the disaster | Advanced |
| `migration` | Change the schema with the application working | Advanced |

`migration` takes up to a minute: it migrates several times, and interrupts some.

## Hints

<details>
<summary>incident</summary>

Convert everything to UTC before comparing. Two bad minutes are not the incident.

</details>

<details>
<summary>retry</summary>

The last attempt does not sleep. What does `2 ** 1999` give, multiplied by 0.1?

</details>

<details>
<summary>breaker</summary>

The lock protects the state, not the call. A generation number identifies the calls that began in another state. `finally` also runs with `BaseException`.

</details>

<details>
<summary>idempotency</summary>

`INSERT ... ON CONFLICT DO NOTHING` and commit, before calling. Then `SELECT ... FOR UPDATE`.

</details>

<details>
<summary>shutdown</summary>

`server.shutdown()` blocks if it is called from the thread that serves. `daemon_threads = False` makes `server_close()` wait. The limit needs another thread.

</details>

<details>
<summary>deploy</summary>

`nginx -t`, then `-s reload`. `mv` in the same file system is atomic. The reload is asynchronous: check several times.

</details>

<details>
<summary>backup, restore</summary>

`set -euo pipefail`, `mktemp -d` in the same folder, `trap ... EXIT`, and publish at the end. In the restoration, activate the cleanup only **after** creating the database.

</details>

<details>
<summary>archive, pitr</summary>

Archive: temporary name in the same folder, and `ln` fails if the final one exists. PITR: `recovery.signal`, `recovery_target_time`, `recovery_target_action`, and something that prevents the recovered server from archiving over the original. The path of the archive has a space.

</details>

<details>
<summary>locks</summary>

`pg_blocking_pids(pid)`, `state` and `state_change`.

</details>

<details>
<summary>migration</summary>

Column, trigger, batches, `NOT VALID`, `VALIDATE`, `CONCURRENTLY`. Short `lock_timeout` with retry. An interrupted index exists, but it is not valid.

</details>

## Drills

Without a checker: with a clock, and the runbook as the only help.

1. `exercise start pitr` and recover `practice/` without looking at the hints. How long did it take? That is your RTO.
2. In two shells, block a table with a forgotten `BEGIN` and diagnose it from the other.
3. Write the runbook of one of them with the template, and have another person follow it.

## Verify and clean up

From your machine:

```bash
./lab test operations
./lab reset operations
```

The test starts a second copy of the lab, so it does not touch your work, and takes around twenty minutes. `reset` deletes your work.
