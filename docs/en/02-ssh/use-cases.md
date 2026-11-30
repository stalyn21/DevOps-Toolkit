# SSH use cases

## First key for GitHub

```bash
ssh-keygen -t ed25519 -a 100 -C "ana@laptop-2026" -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub
```

Add the public key in GitHub, in *Settings → SSH and GPG keys*. Then test it:

```bash
ssh -T git@github.com
```

The first time, compare the fingerprint with the [ones GitHub publishes](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints). The message `does not provide shell access` is a success, even though the exit code is 1.

## Two GitHub accounts on one machine

**Problem:** GitHub identifies you by your key, and a key can only belong to one account.

```ssh-config
Host github-personal
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_github_personal
  IdentitiesOnly yes

Host github-work
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_github_work
  IdentitiesOnly yes
```

```bash
ssh -T github-personal
ssh -T github-work
git clone git@github-work:company/project.git
git remote set-url origin git@github-personal:ana/project.git
```

Without `IdentitiesOnly`, the agent may offer the other key first and you would act with the wrong account. The commit author is independent: set it with `git config user.email`.

## GitHub when port 22 is blocked

```ssh-config
Host github.com
  HostName ssh.github.com
  Port 443
  User git
```

```bash
ssh -T git@github.com
```

## Servers behind a bastion

**Problem:** reach private servers without exposing them or leaving keys on the bastion.

```ssh-config
Host bastion
  HostName bastion.example.com
  User ana

Host app-1 app-2
  HostName %h.internal
  User ana
  ProxyJump bastion
```

```bash
ssh app-1
scp report.csv app-2:/tmp/
```

## A private database from your machine

**Problem:** query a database without public access, for a few minutes.

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15432:db.internal:5432 bastion
```

In another terminal:

```bash
psql -h 127.0.0.1 -p 15432 -U reader app
```

Use a local port other than 5432: it avoids connecting by mistake to a database on your machine.

## Deploy key with one permission

**Problem:** a pipeline must deploy, but its key should not give a shell. In `authorized_keys` on the server:

```text
restrict,command="/usr/local/bin/deploy" ssh-ed25519 AAAA... ci-deploy-2026
```

`restrict` disables tunnels, agent and terminal, and `command` runs always, whatever the client asks for. The script must treat `SSH_ORIGINAL_COMMAND` as untrusted input:

```bash
#!/usr/bin/env bash
set -euo pipefail

case ${SSH_ORIGINAL_COMMAND:-} in
  "deploy staging") exec /opt/app/deploy.sh staging ;;
  "deploy production") exec /opt/app/deploy.sh production ;;
  *)
    echo "command not allowed" >&2
    exit 1
    ;;
esac
```

## Rotate a key without losing access

```bash
# 1. Create the new key
ssh-keygen -t ed25519 -a 100 -C "ana@laptop-2027" -f ~/.ssh/id_ed25519_2027
# 2. Install it using the old one
ssh-copy-id -i ~/.ssh/id_ed25519_2027.pub -o IdentityFile=~/.ssh/id_ed25519 user@host
# 3. Check that the new one works by itself
ssh -o IdentitiesOnly=yes -o IdentityAgent=none -i ~/.ssh/id_ed25519_2027 user@host true && echo "works"
```

Only then delete the old line from `authorized_keys`, and repeat step 3. Remove the old private key at the end, when no server uses it.

## Temporary access

```text
expiry-time="20271231",from="203.0.113.0/24" ssh-ed25519 AAAA... contractor-2027
```

The line stops working on that date and only accepts connections from that network. For many people, use [certificates](security.md#certificates).
