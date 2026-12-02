# Operations security

## Emergency access

- Daily work does not need permissions in production.
- In an incident: temporary elevation, with a reason, that expires alone and leaves a record.
- A *break-glass* account for when the identity provider falls: keys in a safe, alert on each use, tested every quarter.
- Nobody alone can delete production **and** its backups.

## Backups that survive an attack

Ransomware looks for backups first.

| Control | Why |
|---|---|
| Another account, other credentials | Those of production do not reach them |
| Immutable (object lock), with a period | Not even an administrator deletes them |
| Who writes does not read or delete | The server of the database is compromised first |
| Encrypted, with the key elsewhere | A lost copy is a leak |
| Retention longer than the detection | If you take 30 days to find out, 7 days of backups are all bad |
| Signed or with the checksum elsewhere | The checksum next to the file detects accidents, not attackers |

The encryption key deserves its own backup, and a drill: without it there is no backup.

## Restoring is also a risk

- A copy of production in test has the same data: mask it, or protect it the same.
- Restored, it can send emails or charge again: without network, or with the jobs turned off.
- It returns users and permissions already revoked, and data whose deletion someone requested. Repeat those changes.
- `pg_restore` executes the SQL in the file: from an untrusted origin, in an isolated server.

## A security incident

Different from the rest in three things: there is an adversary, who can be reading the channel; the evidence matters, so **isolate instead of deleting**; and there can be legal deadlines. See [Security](../09-security/security.md).

## Dangerous commands

- In `psql`, `BEGIN` before a `DELETE`, look at the number of rows, and only then `COMMIT`.
- In scripts, `"${var:?}"` before `rm -rf`.
- Prompt of another color in production, and the name of the environment written by hand to confirm.
- Protection against deletion in the cloud and `prevent_destroy` in what has data.
- For what is repeated: a reviewed script with `--dry-run`, not a command from the history.

## Controls that create outages

Expired certificates, rotations without overlap, an authorization service that is a single point of failure, rate limits that block your own retries. Include them in the game days.

## Postmortems and runbooks

They describe how to bring the system down. Without secrets, customer data or exploitable details if they are published, and never with passwords in a runbook: a link to the manager.
