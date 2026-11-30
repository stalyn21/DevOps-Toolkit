# GitHub architecture

## From a change to production

```mermaid
flowchart LR
  B[Branch] --> PR[Pull request]
  PR --> CI[CI: lint, tests, build, scan]
  PR --> R[Review and CODEOWNERS]
  CI --> G{Ruleset}
  R --> G
  G --> M[main]
  M --> A[Immutable artifact]
  A --> S[Staging]
  S --> E{Approval}
  E --> P[Production]
```

**Build once and promote the same artifact.** If each environment builds again, what you tested is not what you deploy.

## Anatomy of a workflow

```mermaid
flowchart TB
  E[Event] --> W[Workflow: permissions and concurrency]
  W --> J1[Job test: matrix]
  W --> J2[Job build]
  J1 --> J3[Job deploy: needs and environment]
  J2 --> J3
```

## Trust boundary

The origin of the code decides what it is allowed to do:

| Event | Workflow and code from | Secrets | Token |
|---|---|---|---|
| `push` | Your repository | Yes | As declared |
| `pull_request` from your repository | The proposal | Yes | As declared |
| `pull_request` from a fork | The proposal | **No** | Read only |
| `pull_request_target` | The base repository | **Yes** | Can write |
| `workflow_run` | The default branch | **Yes** | Can write |

The danger of the last two is mixing privileges with untrusted data: downloading the fork's code, or using its artifacts.

## OIDC

```mermaid
sequenceDiagram
  participant J as Job
  participant G as GitHub
  participant C as Cloud
  J->>G: Requests an identity
  G->>J: Signed token: repository, branch, environment
  J->>C: Presents the token
  Note over C: Verifies signature and conditions
  C->>J: Temporary credential
```

No key is stored in GitHub. The security depends on the conditions you set in the cloud: if they accept any branch, any branch can deploy.

## Reuse

| Mechanism | Reuses | Choose it when |
|---|---|---|
| Matrix | The same job with other values | Several versions or systems |
| Composite action | Steps | The same preparation in several jobs |
| Reusable workflow | Entire jobs | The same pipeline in several repositories |

## Hosted or self-hosted runners

| | Hosted by GitHub | Self-hosted |
|---|---|---|
| Isolation | New machine for each job | Yours to provide |
| Private network | No, by default | Yes |
| Maintenance | None | Patches, capacity, security |
| Public repositories | Yes | **No:** a fork could run code in your network |
