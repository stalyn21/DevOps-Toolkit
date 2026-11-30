# GitHub best practices

## Repository

- `README` that explains what it is, how to run it and its limitations.
- `LICENSE`: without one, nobody has permission to reuse your code.
- `CODEOWNERS` for sensitive paths, including `.github/`.
- `SECURITY.md` with a private way to report vulnerabilities.
- Archive what you do not maintain, instead of leaving it abandoned.

## Main branch

| Rule | Team | One person |
|---|---|---|
| No deletion or forced push | Yes | Yes |
| Required checks | Yes | If you use pull requests |
| Pull request with review | Yes | No: you cannot approve your own |
| Code owner review | Sensitive paths | No |
| Signed commits | Recommended | Optional |
| Linear history | According to your strategy | Optional |

Working alone directly on `main` is valid. CI still warns you, although after the push.

## Pull requests

- Small: a change of 200 lines gets a real review, one of 2000 gets an approval.
- Explain why, how you tested it and how to roll it back.
- Draft until it is ready for review.
- When reviewing, separate what blocks from what is a preference.

## Workflows

| Do | Why |
|---|---|
| `permissions` in every workflow | The default token may be able to write |
| `timeout-minutes` | By default a hung job lasts 6 hours |
| `concurrency` | Cancels obsolete runs, and avoids two deployments at once |
| Pin actions to a commit | A tag can be moved |
| Pin the system: `ubuntu-24.04` | `latest` changes without warning |
| Logic in scripts | It can be run and tested locally |
| `persist-credentials: false` | The token does not stay on disk for later steps |
| Lockfiles and `npm ci`, `uv sync --frozen` | The same versions in every run |

## Cost and speed

1. Fail early: lint before long tests.
2. Parallelize independent jobs.
3. Cache downloads, not results you need to trust.
4. Be careful with `paths` and required checks: a workflow that does not start leaves the check pending.
5. Public repositories have free standard runners. Private ones consume the quota of your plan.

## Account

- Two-factor authentication with a passkey or security key, and saved recovery codes.
- Private email in commits, if you do not want to publish yours.
- Review tokens, keys and authorized applications every few months.
