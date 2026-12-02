# Operations concepts

## Reliability

| Term | Meaning |
|---|---|
| SLI | What is measured: proportion of good requests |
| SLO | The internal objective: 99.9% in 30 days |
| SLA | The contract with the customer, with consequences. Looser than the SLO |
| Error budget | What the SLO allows to fail |
| Toil | Manual, repetitive work that grows with the service |

| SLO | Per 30 days |
|---|---|
| 99% | 7 h 12 min |
| 99.9% | 43 min |
| 99.95% | 21 min 36 s |
| 99.99% | 4 min 19 s |

With budget left, you take risks; without it, stability comes first. Availabilities in series multiply: five dependencies of 99.9% give at most 99.5%.

## The times of an incident

```mermaid
flowchart LR
S[Start] -->|MTTD| D[Detection] -->|MTTA| A[Response] -->|diagnosis| M[Mitigation] --> R[Resolution]
```

- **Mitigate** is that users stop suffering: roll back, turn off a flag, divert traffic.
- **Resolve** is that the cause no longer exists. It can be days later.
- Averages hide: ten incidents of 5 minutes and one of 10 hours average one hour. Look at each one.

## Severity

| Level | Criterion | Response |
|---|---|---|
| SEV1 | Data loss, security, or the main function down for everyone | Now, at any hour, with a commander |
| SEV2 | An important function degraded, or many users | Now |
| SEV3 | Limited impact, with an alternative | Working hours |

It is decided by **impact on users**, not by how difficult it is. When in doubt, the higher one: lowering it is cheap.

## RPO and RTO

- **RPO:** how much data can be lost. A daily backup has an RPO of up to 24 hours, plus what it takes.
- **RTO:** how long until it works again. It includes noticing, deciding, finding the key and restoring.

The business sets them, and a drill measures them. What has not been measured is a wish.

## Backup, replica and archive

| | Protects from | Does not protect from |
|---|---|---|
| Replica | A machine failing | `DELETE`, a bad migration, ransomware |
| Logical backup (`pg_dump`) | Errors, version changes | What happened afterwards; it is slow when large |
| Physical + WAL (PITR) | Errors, to the exact moment | Corruption that was already in it; another major version |
| Volume snapshot | Quick restoration | Losing the account or the region, if it lives there |

**3-2-1-1-0:** three copies, two media, one off-site, one immutable, and zero errors when restoring.

## Resilience

| Pattern | What for | Common error |
|---|---|---|
| Timeout | Not waiting forever | Longer than that of the caller |
| Retry | Brief failures | Retrying at every layer: 3 layers × 4 attempts = 64 requests |
| Backoff and jitter | Not all returning at once | Backoff without jitter: synchronized waves |
| Circuit breaker | Giving the dependency a rest, failing soon | Counting client errors, or not letting a probe pass |
| Bulkhead | One slow dependency does not use all the threads | A single shared pool |
| Load shedding | Serving some well, instead of all badly | Unlimited queues: you work for clients who already left |
| Idempotency | Repeating without duplicating | Saving the key **after** charging |
| Degradation | Less function instead of none | A fallback that nobody has tested |

## Metastable failures

The trigger disappears and the system remains down, because its own reaction sustains the load: retries, empty caches, queues full of expired work. Restarting does not help. You have to **reduce the load** (cut traffic, disable retries) until it recovers, and return it gradually.

## A blameless postmortem

"Human error" is where the analysis begins, not where it ends. People did what seemed reasonable with what they saw. If a command typed by a tired person can delete production, the defect is that it could.
