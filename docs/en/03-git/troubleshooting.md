# Git troubleshooting

## Method

```bash
git status                        # what operation is in progress?
git log --oneline --graph --all -20
git reflog -20                    # what did I do before?
GIT_TRACE=1 GIT_SSH_COMMAND="ssh -v" git fetch
```

## ! [rejected] (fetch first)

Someone pushed before you. Do not force:

```bash
git pull --rebase
git push
```

## ! [rejected] (non-fast-forward)

Your branch and the server's have diverged. Look at who has what before deciding:

```bash
git fetch
git log --oneline --left-right HEAD...@{upstream}
```

If you rewrote **your** branch on purpose, use `git push --force-with-lease`.

## Not possible to fast-forward, aborting

With `pull.ff only`, there are commits on both sides: `git pull --rebase` or `git merge`.

## refusing to merge unrelated histories

Usually the repository was created on the server with a README, and another one locally. If they really are the same project:

```bash
git pull --rebase origin main
```

## Merge conflict

```bash
git status                    # which files
git diff                      # both versions
git log --merge --oneline     # commits that caused it
git grep -nE '^(<{7}|={7}|>{7})'  # forgotten markers
```

Understand what each side wanted, and run the tests afterwards: a conflict without markers can still be badly solved. To start over: `git merge --abort` or `git rebase --abort`.

## You are in 'detached HEAD' state

If you made commits, keep them with a branch:

```bash
git switch -c my-work
```

## Permission denied (publickey)

It is an SSH problem: see [its troubleshooting page](../02-ssh/troubleshooting.md). Check first which account and address you use:

```bash
git remote -v
ssh -T git@github.com
```

## detected dubious ownership

The folder belongs to another user, common with containers and `sudo`. Fix the owner. Only if it is expected, trust that specific path, never `*`:

```bash
git config --global --add safe.directory /path/to/project
```

## Unable to create '.git/index.lock': File exists

Another Git process is running, or one was interrupted. Check before deleting the file:

```bash
pgrep -a git
```

## The file is ignored or does not stop appearing

```bash
git check-ignore -v file      # ignored: by which rule
git ls-files file             # tracked: .gitignore does not affect it
```

## Commits with the wrong author

```bash
git config --show-origin user.email
git commit --amend --reset-author --no-edit              # the last one
git rebase --exec 'git commit --amend --reset-author --no-edit' main  # unpublished branch
```

To use a different identity per folder:

```ini
[includeIf "gitdir:~/work/"]
  path = ~/.gitconfig-work
```

## The repository is too large

```bash
git count-objects -vH
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | sort -k3 -nr | head -20
```

Deleting a file does not reduce it: the content stays in history. Reducing it requires rewriting, see [security](security.md#remove-a-secret-from-history).
