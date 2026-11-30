# Git commands

## Configuration

```bash
git config --global user.name "Ana"
git config --global user.email "ana@example.com"
git config --global init.defaultBranch main
git config --global pull.ff only
git config --global merge.conflictStyle zdiff3
git config --global rerere.enabled true
git config --list --show-origin --show-scope
```

`pull.ff only` avoids accidental merges, `zdiff3` shows the original version in conflicts and `rerere` remembers how you solved them.

## Create or clone

```bash
git init -b main
git clone git@github.com:user/project.git
git clone --depth 1 URL             # last commit only
git clone --filter=blob:none URL    # full history, contents on demand
```

## Daily work

```bash
git status --short --branch
git diff                    # not staged
git diff --staged           # what will be committed
git add -p                  # choose fragment by fragment
git commit -m "fix: validate the amount"
git commit --amend --no-edit
git commit --fixup HEAD~2   # correction for an earlier commit
```

## Branches

```bash
git switch -c feature
git switch -                           # previous branch
git branch -vv
git branch --merged main
git branch -d feature                  # refuses if it is not merged
git push origin --delete feature
git fetch --prune
```

## Synchronize

```bash
git fetch origin
git log --oneline --left-right HEAD...origin/main
git pull --rebase
git push -u origin feature
git push --force-with-lease --force-if-includes
```

`--force-with-lease` refuses if the server changed since your last `fetch`. `--force-if-includes` adds that you must have integrated what you fetched.

## History

```bash
git log --oneline --graph --all
git log -p -- path/to/file
git log --follow -- path/to/file
git log -S "function_name"          # commits that added or removed the text
git log -L 10,20:app.py             # history of some lines
git blame -w -C app.py
git show HEAD~1:app.py              # file in another commit
git range-diff main old-feature feature
```

## Undo

```bash
git restore file                    # discard changes: cannot be recovered
git restore --staged file           # take it out of the index
git restore --source HEAD~1 file    # bring an older version
git reset --soft HEAD~1             # undo the commit, keep the changes
git revert HEAD                     # new commit that undoes another
git revert -m 1 MERGE_COMMIT
git clean -nd                       # show what would be deleted
git reflog
```

## Rebase

```bash
git rebase main
git rebase -i HEAD~3
git rebase -i --autosquash main     # applies the --fixup commits
git rebase --onto main old-base feature
git rebase --continue
git rebase --abort
```

## Conflicts

```bash
git status
git diff
git checkout --ours file
git checkout --theirs file
git add file
git merge --continue
git merge --abort
```

## Stash and worktrees

```bash
git stash push -u -m "in progress"
git stash list
git stash apply                     # keeps the stash
git stash pop                       # deletes it if there are no conflicts
git worktree add ../hotfix main
git worktree list
git worktree remove ../hotfix
```

## Copy commits and tags

```bash
git cherry-pick -x COMMIT           # -x records its origin
git tag -a v1.2.0 -m "Version 1.2.0"
git push origin v1.2.0
git describe --tags
```

## Find a regression

```bash
git bisect start
git bisect bad
git bisect good v1.1.0
git bisect run ./test.sh
git bisect reset
```

## Maintenance

```bash
git count-objects -vH
git fsck --full
git gc
git maintenance start
```
