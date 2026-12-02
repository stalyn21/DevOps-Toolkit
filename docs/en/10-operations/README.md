# Operations

Operating is keeping a promise while everything changes: versions, data, load and people. Systems will fail; what is designed is how much fails, how soon you find out, and how long it takes to recover.

1. [Concepts](concepts.md): reliability, incidents, RPO, RTO and resilience
2. [Architecture](architecture.md): deployments, migrations, backups and failure domains
3. [Commands](commands.md): PostgreSQL, nginx, processes and incidents
4. [Best practices](best-practices.md): retries, timeouts, backups, on-call and postmortems
5. [Use cases](use-cases.md): an incident, a recovery, a migration, a game day
6. [Troubleshooting](troubleshooting.md): from the symptom to the mitigation
7. [Security](security.md): emergency access, and backups that survive an attack
8. [Lab](lab.md): twelve failures of production, with real PostgreSQL and nginx

## Quick decisions

| Question | Answer |
|---|---|
| It fails after a deployment? | **Roll back first**, investigate later |
| Is there a backup? | Only if you restored it |
| Does a replica replace the backup? | No: it also replicates the DELETE |
| Retry? | Only if it is safe to repeat, with a limit, backoff and jitter |
| Which timeout? | Less than that of whoever calls you. Never infinite |
| Rename a column? | In several deployments: expand, migrate, contract |
| Blue-green, canary or rolling? | Rolling by default; canary with traffic and metrics; blue-green for an immediate return |
| Who was at fault? | Ask what allowed it |
