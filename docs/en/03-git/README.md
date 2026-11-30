# Git

Git records the history of a project as a graph of commits. Understanding that graph turns "I lost my work" into a two-minute recovery.

1. [Concepts](concepts.md): objects, references and the three areas
2. [Architecture](architecture.md): merge, rebase and branching strategies
3. [Commands](commands.md): reference for daily work
4. [Best practices](best-practices.md): commits, branches and configuration
5. [Use cases](use-cases.md): first repository, recovery, bisect, worktrees, backups
6. [Troubleshooting](troubleshooting.md): from the error message to the solution
7. [Security](security.md): signing, secrets in history and hooks
8. [Lab](lab.md): nine broken repositories to repair

## Quick decisions

| Question | Answer |
|---|---|
| Undo a published commit? | `git revert` |
| Undo a local commit? | `git reset --soft HEAD~1` |
| I lost a commit? | `git reflog` |
| Rewrite a shared branch? | No. If agreed, `--force-with-lease` |
| Merge or rebase? | Rebase your own work, merge shared work |
| I pushed a secret? | Revoke it first, clean the history later |
