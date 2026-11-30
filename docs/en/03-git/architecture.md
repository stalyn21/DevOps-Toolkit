# Git architecture

## Distributed

```mermaid
flowchart LR
  subgraph A[Person A]
    A1[Full repository]
  end
  subgraph B[Person B]
    B1[Full repository]
  end
  A1 <-->|fetch / push| S[(Server)]
  B1 <-->|fetch / push| S
```

Each full clone has the history. `fetch` only downloads and never touches your files; `pull` is `fetch` followed by a merge or a rebase.

## Integrating changes

```mermaid
gitGraph
  commit id: "A"
  branch feature
  commit id: "B"
  commit id: "C"
  checkout main
  commit id: "D"
  merge feature id: "M"
```

| | Merge | Rebase | Squash |
|---|---|---|---|
| Result | Commit with two parents | Copies of your commits on top | A single new commit |
| Rewrites history | No | Yes | No, but loses the individual commits |
| Conflicts | Once | Possibly on each commit | Once |
| Use it for | Shared branches | Your own unpublished branch | Pull requests with noisy commits |

**Rule:** do not rewrite commits on which other people may have based their work.

## Ours and theirs

During a conflict their meaning changes with the operation:

| | `--ours` | `--theirs` |
|---|---|---|
| `merge feature` on `main` | `main` | `feature` |
| `rebase main` on `feature` | `main` | your commits |

## Branching strategies

| Strategy | How it works | Choose it when |
|---|---|---|
| Trunk-based | Branches of hours, `main` always deployable, feature flags | There are good tests and frequent deployments |
| GitHub Flow | Short branch, pull request, merge to `main` | Most web teams |
| Release branches | `main` plus one branch per supported version | Several versions are maintained at once |
| Git Flow | `main`, `develop`, `release`, `hotfix` | Scheduled releases. Excessive for continuous deployment |

The age of the branches matters more than the name of the strategy: the longer they live, the harder they are to integrate.

## One repository or many

| | Monorepo | Several repositories |
|---|---|---|
| Change across projects | One commit | Several coordinated ones |
| Permissions | Harder to separate | Per repository |
| CI | Needs to detect what changed | Simple |
| Shared code | Immediate | Versioned packages |
