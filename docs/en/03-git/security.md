# Git security

## Sign commits with SSH

Anyone can write your name and email in a commit. A signature proves who made it:

```bash
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

To verify locally you need a list of who can sign:

```bash
echo "ana@example.com namespaces=\"git\" $(cat ~/.ssh/id_ed25519.pub)" >> ~/.ssh/allowed_signers
git config --global gpg.ssh.allowedSignersFile ~/.ssh/allowed_signers
git log --show-signature -1
git verify-commit HEAD
```

On GitHub, add the key again as a *Signing key*: the authentication one does not count. A signature proves the origin, not that the code is correct.

## Prevent secrets

In layers, because each one fails at some point:

1. `.gitignore` with `.env` and keys, and an `.env.example` without values.
2. A `pre-commit` hook on each machine. It can be skipped with `--no-verify`.
3. A scan in CI, which cannot be skipped.
4. Push protection on the server, which stops it before it is published.

```bash
gitleaks git . --redact --log-opts="--all"
gitleaks git . --redact --staged
```

Scanners find known formats. A password like `root` goes unnoticed: a clean result is not a guarantee.

## Remove a secret from history

> [!WARNING]
> **Revoke or rotate it first.** Once published it must be considered copied: there are clones, forks, caches and bots that watch public repositories. Cleaning reduces exposure, and does not undo the leak.

1. Tell the team, and stop pushing.
2. Make a backup and work on a new clone:

```bash
git clone --mirror git@github.com:user/project.git backup.git
git clone git@github.com:user/project.git clean
cd clean
for branch in $(git for-each-ref --format='%(refname:lstrip=3)' refs/remotes/origin | grep -vx HEAD); do
  git branch --force "$branch" "origin/$branch" 2>/dev/null || true
done
```

The loop creates every branch locally, so none is left uncleaned.

3. Remove the file, or replace the text wherever it appears:

```bash
git filter-repo --invert-paths --path .env
git filter-repo --force --replace-text ../replacements.txt
```

```text
the-secret-value==>REMOVED
```

4. Check that it is gone before publishing:

```bash
git log --all -p | grep -c "the-secret-value"
```

5. Publish every branch and tag. `filter-repo` removes the remote on purpose:

```bash
git remote add origin git@github.com:user/project.git
git push --force --all origin
git push --force --tags origin
```

6. Everyone must clone again. A `git pull` from an old clone brings the secret back.
7. On GitHub, old commits remain accessible by their hash and in pull requests. Ask support to purge them, or delete and recreate the repository if it has no forks, issues or history worth keeping.

## Hooks and untrusted repositories

Hooks are not cloned, but a repository can contain scripts, build files and editor settings that run code. Inspect before building:

```bash
git clone --no-checkout URL review
git -C review ls-tree -r --name-only HEAD
```

Do not trust a `.git` folder received in a compressed file: its configuration can execute programs.

## Credentials

- Prefer SSH, or HTTPS with a credential manager.
- Never put a token in the URL: it stays in `.git/config` and in the logs.
- `credential.helper store` saves it in plain text. Avoid it.

```bash
git remote -v | grep -E '://[^/]*:[^/]*@' && echo "there is a credential in the URL"
```
