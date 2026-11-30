# GitHub troubleshooting

## Method

```bash
gh run list --limit 5
gh run view --log-failed
gh run rerun --failed --debug
```

Then reproduce it outside: the same commands, versions and system. If the logic is in a script, it is immediate.

## The workflow does not start

| Check | Detail |
|---|---|
| Location | `.github/workflows/*.yml`, in the branch of the event |
| Syntax | `actionlint` |
| `branches` and `paths` | If both are set, both must match |
| `schedule`, `workflow_dispatch` | The file must be in the default branch |
| `schedule` | It can be delayed, and is disabled after 60 days without activity in public repositories |
| Pull request with conflicts | `pull_request` does not run until they are solved |
| Push made with `GITHUB_TOKEN` | It does not start other workflows, to avoid loops |
| First contribution from a fork | A maintainer must approve it |

## Resource not accessible by integration

The token lacks a permission. Add **only** the one the job needs:

| Operation | Permission |
|---|---|
| Publish a release or push | `contents: write` |
| Comment on a pull request | `pull-requests: write` |
| Publish an image in GHCR | `packages: write` |
| OIDC | `id-token: write` |
| Upload security results | `security-events: write` |

When you declare `permissions`, those you do not mention become `none`.

## The secret is empty

- The event comes from a fork or from Dependabot, which do not receive Actions secrets.
- It belongs to an `environment` that the job does not declare.
- A reusable workflow was called without passing it.
- The name is different: a missing secret is an empty string, not an error.

```yaml
steps:
  - run: test -n "$API_KEY" || { echo "API_KEY is missing"; exit 1; }
    env:
      API_KEY: ${{ secrets.API_KEY }}
```

## A variable is lost between steps

Each step is another shell. Use `GITHUB_ENV` for variables and `GITHUB_OUTPUT` for outputs. They are available from the **next** step.

## A pipeline hides the error

Without `shell`, Linux steps use `bash -e`, without `pipefail`: `./test.sh | tee log` succeeds even if the test fails.

```yaml
defaults:
  run:
    shell: bash
```

Declaring `shell: bash` enables `pipefail`.

## It works on my machine

Compare versions, time zone, uppercase in file names, files that are not in Git and available memory. For history or tags, `checkout` needs `fetch-depth: 0`, because it only downloads one commit.

## The check stays pending

The required name does not match that of the job, which changes with a matrix: `test (3.12)`. Or `paths` prevented it from starting. Add a final job with a fixed name:

```yaml
jobs:
  ready:
    if: always()
    needs: [test]
    runs-on: ubuntu-24.04
    steps:
      - run: test "$RESULT" = success
        env:
          RESULT: ${{ needs.test.result }}
```

`always()` is necessary: without it the job would be skipped, and a skipped job counts as successful.

## Repository not found

You have no access, or you are using another account. GitHub answers the same in both cases so as not to reveal private repositories:

```bash
git remote -v
ssh -T git@github.com
gh auth status
```

## Push declined due to repository rule violations

Read the message: it can be a branch rule or a detected secret. If it is a real secret, do not allow it: remove it from the commits and revoke it.
