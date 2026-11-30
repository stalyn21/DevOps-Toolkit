# Git best practices

## Commits

| Do | Why |
|---|---|
| One idea per commit | It can be reviewed, reverted and bisected alone |
| Every commit builds and passes the tests | `git bisect` becomes reliable |
| Explain **why** in the message | The diff already shows what |
| Separate refactors from changes in behavior | The review finds what matters |
| Review with `git diff --staged` | It avoids secrets and leftovers |

## Messages

```text
fix(payments): reject duplicated webhooks

The provider retries after 5 seconds, and the second delivery
created another charge. The event id is now unique.

Refs: #123
```

Subject of about 50 characters, in imperative, followed by an empty line. [Conventional Commits](https://www.conventionalcommits.org/) allows generating versions and changelogs:

| Type | Use | Version |
|---|---|---|
| `feat` | New behavior | Minor |
| `fix` | Correction | Patch |
| `feat!` or `BREAKING CHANGE:` | Incompatible change | Major |
| `docs`, `test`, `refactor`, `ci`, `chore` | Does not affect users | None |

## Branches

- Keep them short: hours or a few days.
- Update your branch often with `git pull --rebase` if only you use it.
- Protect `main`: pull request, checks and no forced push.
- Delete merged branches. The commits stay in `main`.
- Use `--force-with-lease`, never plain `--force`.

## What does not go into Git

- Secrets, even in private repositories.
- Dependencies and build output.
- Large binaries and datasets: use object storage or Git LFS.
- Editor files: put them in your global `core.excludesFile`.

`.gitignore` does not affect files that are already tracked. Stop tracking them without deleting them:

```bash
git rm --cached .env
git check-ignore -v path/to/file    # which rule ignores it
```

## Line endings

A `.gitattributes` file avoids differences between systems:

```text
* text=auto
*.sh text eol=lf
*.bat text eol=crlf
*.png binary
```

## Before a dangerous operation

```bash
git status --short          # is there anything uncommitted?
git branch backup           # free safety copy
```

`reset --hard`, `restore` and `clean` discard what was not committed, and the reflog cannot bring it back.
