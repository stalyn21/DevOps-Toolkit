# Git concepts

## Objects

Git stores four types of objects, identified by the hash of their content:

| Object | Contains |
|---|---|
| `blob` | The content of a file, without its name |
| `tree` | A folder: names, permissions and hashes |
| `commit` | A tree, its parents, author, date and message |
| `tag` | An annotated tag: message, author and signature |

```bash
git cat-file -t HEAD          # type
git cat-file -p HEAD          # content of the commit
git cat-file -p 'HEAD^{tree}' # files of the commit
```

A commit is a **complete snapshot**, not a difference. Differences are calculated when shown.

Objects never change. Amending or rebasing creates new commits, and the old ones stay for a while. That is why almost everything committed can be recovered.

## References

A branch is a file with the hash of a commit. Creating or deleting it does not create or delete commits.

| Reference | Meaning |
|---|---|
| `main` | Local branch |
| `origin/main` | Last known position on the server, not the current one |
| `HEAD` | What is checked out, usually a branch |
| `HEAD~2` | Two generations back, through the first parent |
| `HEAD^2` | Second parent of a merge |
| `HEAD@{1}` | Where `HEAD` was before its last movement |

With a *detached HEAD* you are on a commit without a branch. New commits there are easy to lose: create a branch with `git switch -c`.

## The three areas

```mermaid
flowchart LR
  W[Working tree] -->|git add| I[Index] -->|git commit| R[Repository]
  R -->|git restore --staged| I
  I -->|git restore| W
```

| `git reset` | Moves the branch | Changes the index | Changes your files |
|---|---|---|---|
| `--soft` | Yes | No | No |
| `--mixed` (default) | Yes | Yes | No |
| `--hard` | Yes | Yes | **Yes: uncommitted changes are lost** |

## Reflog

Each repository records the movements of `HEAD` and the branches. By default it keeps them 90 days, and 30 if the commit is no longer reachable from the branch. It is local: it is not pushed or cloned.

What was never committed, stashed or added to the index is not there.
