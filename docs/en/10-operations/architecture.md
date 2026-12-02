# Operations architecture

## Response to an incident

```mermaid
flowchart LR
A[Alert] --> T{Impact?} -->|yes| D[Declare] --> M[Mitigate] --> V{Recovered?}
V -->|no| M
V -->|yes| P[Postmortem] --> AC[Actions with owner and date]
T -->|no| F[Fix the alert]
```

| Role | Does | Does not |
|---|---|---|
| Commander | Decides, distributes, asks for times | Type commands |
| Operations | The only ones who change production | Change without announcing it |
| Communication | Informs, at a fixed interval | Promise times |
| Scribe | Timeline with times in UTC | Interpret |

One person can have several roles, except in a SEV1. The handover is explicit: "you are the commander" — "I am the commander".

## Deployment strategies

| | Return | Cost | Requires |
|---|---|---|---|
| Recreate | Slow, with downtime | Minimum | Accepting the downtime |
| Rolling | Minutes | Low | Two versions living together |
| Blue-green | Seconds | Double, for a while | A shared database compatible with both |
| Canary | Seconds, few affected | Low | Traffic and metrics **per version** |
| Flag | Immediate | Debt: each flag is another path | Removing them |

Deploying (the code is there) and releasing (users see it) are different decisions.

```mermaid
flowchart LR
U[Users] --> N[nginx]
N -->|active| B[Blue 1.4]
N -.->|after checking| G[Green 1.5]
B --> D[(Database)]
G --> D
```

The order of the change, in [`switch.sh`](../../../templates/operations/switch.sh): wait for health, check a real response **before** sending traffic, change atomically, validate the configuration, reload without cutting, check through the same path as the users, and go back if it fails.

## Orderly shutdown

```mermaid
sequenceDiagram
participant O as Orchestrator
participant A as Application
participant B as Balancer
  O->>A: SIGTERM
B->>A: /ready
  A-->>B: 503
Note over A,B: keeps serving: the balancer takes time to know
A->>A: stops accepting
A->>A: finishes what is in progress
A-->>O: exit 0, before SIGKILL
```

## Migrations without downtime

```mermaid
flowchart LR
E[Expand: new column] --> W[Write in both] --> F[Fill in batches] --> R[Read from the new one] --> S[Stop writing the old one] --> C[Contract: delete it]
```

Each arrow is a separate deployment that can be undone. The rule: **version N and N-1 of the code work with the current schema**.

## PITR

```mermaid
flowchart LR
B[Base backup, Sunday] --> W1[WAL] --> W2[WAL] --> T((10:41:59)) -.-> X[10:42 DELETE without WHERE]
```

The base backup plus **all** the WAL since then recover any moment. A missing segment cuts the chain there. Templates:

- [`archive.sh`](../../../templates/operations/archive.sh): never incomplete, never overwritten.
- [`recover.sh`](../../../templates/operations/recover.sh): on a separate server, and without touching the archive of the original.

## Failure domains

| Domain | What falls together | Mitigation |
|---|---|---|
| Process, machine | One instance | Replicas, spread |
| Zone | One data center | Three zones |
| Region | All your zones | Backup in another, rehearsed |
| Account or provider | All of the above, at once | Copy in another account, with other credentials |
| Configuration, DNS, certificate | All the replicas: redundancy does not help | Gradual changes |

Look for the **common dependency**: if the incident chat, the runbooks and the access depend on what fell, they also fall.
