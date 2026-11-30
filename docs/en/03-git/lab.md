# Git lab

## Environment

```mermaid
flowchart LR
  C[client] -->|SSH, internal network| S[server: git@server]
```

A client and a real Git server, without internet access. Your machine's configuration and keys are not used.

```bash
./lab up git
./lab shell git
```

Inside `client`, each scenario creates a repository with a problem and verifies your solution:

```bash
scenario list
scenario start lost-commit
cd ~/work/lost-commit
scenario check lost-commit
scenario restart lost-commit    # deletes your attempt
```

## Scenarios

| Scenario | Problem | Level |
|---|---|---|
| `lost-commit` | A `reset --hard` removed a commit | Basic |
| `deleted-branch` | A branch was deleted without merging | Basic |
| `wrong-branch` | Commits on `main` by mistake | Basic |
| `conflict` | A merge stopped halfway | Intermediate |
| `diverged` | `push` is rejected | Intermediate |
| `revert` | A faulty change is published | Intermediate |
| `bisect` | Something broke within 40 commits | Intermediate |
| `signing` | Signed and verifiable commits | Advanced |
| `secret` | A token is in the published history | Advanced |

The verification looks at the result, so there are several valid solutions. It rejects the shortcuts that would cause harm in real life, such as forcing a push over a colleague's work.

## Hints

<details>
<summary>lost-commit, deleted-branch</summary>

Look at `git reflog`, and create a branch at the commit you find.

</details>

<details>
<summary>wrong-branch</summary>

A branch is only a pointer: create the new one before moving `main`.

</details>

<details>
<summary>conflict</summary>

`git diff` shows both versions. Both changes are compatible.

</details>

<details>
<summary>diverged, revert</summary>

Neither needs `--force`.

</details>

<details>
<summary>bisect</summary>

`./check.sh` already returns the code that `git bisect run` needs. Tag before `git bisect reset`.

</details>

<details>
<summary>signing</summary>

Follow [sign commits with SSH](security.md#sign-commits-with-ssh), using `dev@example.com`.

</details>

<details>
<summary>secret</summary>

Check which references contain it: `git log --all --oneline -- .env`. Branches and tags must be published. In this lab you can use `git filter-repo --force`, because the repository is disposable.

</details>

## Free practice

`git@server:playground.git` is empty. Clone it twice and play both people of a team:

```bash
cd ~/work
git clone git@server:playground.git ana
git clone git@server:playground.git luis
```

## Verify and clean up

From your machine:

```bash
./lab test git
./lab reset git
```

The test solves every scenario in a temporary folder, and restores the server's repositories when it finishes. `reset` deletes your work.
