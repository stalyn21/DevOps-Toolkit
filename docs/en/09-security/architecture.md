# Security architecture

## Threat model

Four questions, before writing code and on each design change. Template: [`threat-model.md`](../../../templates/security/threat-model.md).

1. What are we building?
2. What can go wrong?
3. What are we going to do?
4. Did we do it well?

```mermaid
flowchart LR
  subgraph I[Internet]
    U[User]
  end
  subgraph D[Public network]
    G[Gateway]
  end
  subgraph P[Private network]
    A[API] --> B[(Database)]
    A --> S[Secrets manager]
  end
  U -->|boundary 1| G -->|boundary 2| A
  A -->|boundary 3| T[Third party]
```

Threats live at the **boundaries**. For each flow that crosses one, STRIDE:

| | Threat | Control |
|---|---|---|
| S | Spoofing | Authentication, mTLS |
| T | Tampering | Signatures, MAC, permissions |
| R | Repudiation | Audit that cannot be changed |
| I | Information disclosure | Encryption, authorization, minimum data |
| D | Denial of service | Limits, quotas, isolation |
| E | Elevation of privilege | Least privilege, sandbox |

## Defense in depth

```mermaid
flowchart LR
  W[Edge: TLS, limits] --> A[Application: authorization, parameters] --> D[Data: permissions, encryption] --> H[Host: isolation, updates] --> V[Detection and response]
```

Ask of each control: *if this fails, what stops the attack?*

## Secure pipeline

```mermaid
flowchart LR
  C[Commit] --> P[Pull request]
  P --> S[Secrets, SAST, dependencies, workflows] --> B[Build, ephemeral]
  B --> M[SBOM + provenance] --> F[Signature by digest] --> R[(Registry)]
  R --> V{Verify} -->|valid| D[Deploy]
  V -->|not valid| X[Rejected]
```

| Stage | Blocks |
|---|---|
| Machine of the developer | Secrets, before they are published |
| Pull request | Vulnerable code and dependencies, review |
| Build | Not reproducible, with permissions left over |
| Registry | What is not signed |
| Deployment | What does not meet the policy |
| Production | What appears later: periodic scanning |

## Identity without secrets

A long-lived key in the CI is a secret that leaks. With OIDC, the CI proves what it is and receives a credential of minutes:

```mermaid
sequenceDiagram
  participant C as CI
  participant G as GitHub OIDC
  participant N as Cloud
  C->>G: token
  G-->>C: JWT (repository, branch, environment)
  C->>N: JWT
  N->>N: verifies issuer, audience and subject
  N-->>C: credential of 15 minutes
```

The condition on the **subject** is the control: without it, any repository of GitHub can ask for the credential.

## Where to keep secrets

| Option | Choose it for | Consider |
|---|---|---|
| Manager (Vault, the one of your cloud) | Production: rotation, audit, temporary credentials | One more critical service |
| SOPS in Git | Small teams, GitOps | Revoking means rotating everything |
| Variables of the CI | Only what the CI needs | Whoever modifies the workflow reads them |
| Environment variables | Delivering, not keeping | Inherited and seen in dumps |
| `.env` | Local development | Never in Git or in the image |

## Internal certificates

An offline root signs an intermediate, which issues certificates of days or weeks, automatically. Short ones make revocation unnecessary, and force the renewal to be automated.
