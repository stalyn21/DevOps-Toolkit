# GitHub concepts

## Access levels

In an organization, permissions are given to teams. Each level includes the previous ones:

| Role | Adds |
|---|---|
| Read | View, clone and comment |
| Triage | Manage issues and pull requests |
| Write | Push and merge |
| Maintain | Configure, without dangerous actions |
| Admin | Security, access and deletion |

## Credentials

| Type | Scope | Use it for |
|---|---|---|
| SSH key | Everything your account can do in Git | Daily work |
| Deploy key | A single repository | A server that only reads it |
| Fine-grained token | Chosen repositories and permissions | Personal scripts |
| Classic token | Broad: `repo` gives access to all of them | Avoid |
| `GITHUB_TOKEN` | The repository of the workflow, while the job lasts | Actions |
| GitHub App | Its own identity, tokens of 1 hour | Automation between repositories |
| OIDC | Temporary identity of a job | Access to clouds |

## Actions

| Term | Meaning |
|---|---|
| Workflow | YAML file in `.github/workflows` |
| Event | What starts it: `push`, `pull_request`, `schedule` |
| Job | Group of steps on the same machine |
| Step | A command or an action |
| Runner | Machine that runs the job |
| Environment | Destination with its own secrets and rules |
| Artifact | File passed between jobs or downloaded |
| Cache | Reusable data that can disappear |

Jobs run in parallel and on different machines, unless `needs` says otherwise. Steps share files, but not shell variables.

## Secrets and variables

`vars` are for public configuration and `secrets` for confidential values. Logs hide the exact value of a secret, so transformations of it, such as base64, can appear. Whoever can change a workflow that uses a secret can read it.

## Rulesets

They define what is required to change a branch or tag: pull request, reviews, checks, signatures or linear history. They replace the classic branch protection, can be combined and also apply to tags. On personal accounts, private repositories need a paid plan.
