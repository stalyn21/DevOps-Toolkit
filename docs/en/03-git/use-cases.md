# Git use cases

## First repository

Create an empty repository on the server, without a README, and then:

```bash
mkdir project && cd project
git init -b main
echo "# Project" > README.md
git add README.md
git commit -m "docs: add readme"
git remote add origin git@github.com:user/project.git
git push -u origin main
```

Run `pwd` before `git init`: doing it in a parent folder creates a repository that covers all your projects.

## Publish an existing project

```bash
cd project
git init -b main
git add -A
git status --short          # review before committing: secrets, data, builds
git commit -m "feat: initial version"
git remote add origin git@github.com:user/project.git
git push -u origin main
```

## Recover a lost commit

**Problem:** a `reset --hard` or a bad rebase made commits disappear.

```bash
git reflog
git branch recovered 'HEAD@{1}'
git log --oneline recovered
```

Creating a branch is safer than another `reset`: check it before moving anything. If it is not in the reflog, search among the unreachable objects:

```bash
git fsck --no-reflogs --lost-found
```

## Commits on the wrong branch

**Problem:** you committed on `main`, and have not pushed.

```bash
git branch feature
git reset --keep origin/main
git switch feature
```

`--keep` refuses to run if it would lose uncommitted changes, unlike `--hard`.

## Undo something that is published

```bash
git revert --no-edit COMMIT
git push
```

Reverting a merge tells Git that those changes are already integrated. To bring that branch again later, revert the revert.

## Find the commit that broke something

**Problem:** it worked in `v1.4.0`, fails now, and there are 500 commits in between.

```bash
git bisect start HEAD v1.4.0
git bisect run ./test.sh
git bisect reset
```

It takes about 9 steps. The script returns 0 if it works, 1 if it fails and 125 if that commit cannot be tested. Keep it outside the repository if it did not exist in the older commits.

## An urgent fix with work in progress

```bash
git worktree add -b hotfix ../project-hotfix origin/main
cd ../project-hotfix
```

You get another folder with the same repository, without touching your changes or using stash.

## Clean your commits before the review

```bash
git commit --fixup COMMIT
git rebase -i --autosquash main
git range-diff main 'feature@{1}' feature
git push --force-with-lease
```

`range-diff` shows what really changed between both versions of the branch.

## Back up a whole repository

**Problem:** keep everything in a single file before deleting the repository.

```bash
git clone --mirror git@github.com:user/project.git
git -C project.git bundle create "$HOME/project.bundle" --all
git -C project.git bundle verify "$HOME/project.bundle"
```

`--mirror` first is important: in a normal clone, the branches of the server are only `origin/*` references. A backup is not proven until it is restored:

```bash
git clone --mirror "$HOME/project.bundle" restored.git
git -C restored.git fsck --full
diff <(git -C project.git for-each-ref) <(git -C restored.git for-each-ref) && echo "identical"
```

> [!NOTE]
> `git bundle verify` needs to run inside a repository, because it checks that it has the previous commits that the bundle requires. Outside of one it fails, even if the file is good.

## Move a folder to its own repository

```bash
git clone git@github.com:user/project.git library
cd library
git filter-repo --subdirectory-filter packages/library
```

It preserves the history of that folder. Always work on a new clone.
