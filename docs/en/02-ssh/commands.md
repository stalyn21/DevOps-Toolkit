# SSH commands

## Create keys

```bash
# Recommended. -a 100 makes guessing the passphrase slower
ssh-keygen -t ed25519 -a 100 -C "ana@laptop-2026" -f ~/.ssh/id_ed25519

# Compatibility with systems that do not support Ed25519
ssh-keygen -t rsa -b 4096 -a 100 -C "ana@laptop-2026" -f ~/.ssh/id_rsa

# Hardware key: needs the PIN and a touch for every use
ssh-keygen -t ed25519-sk -O verify-required -C "ana@security-key" -f ~/.ssh/id_ed25519_sk
```

Do not repeat a file name that exists: you would replace that key.

## Inspect and maintain keys

```bash
ssh-keygen -lf ~/.ssh/id_ed25519.pub              # fingerprint, size and type
ssh-keygen -y -f ~/.ssh/id_ed25519                # rebuild the public key
ssh-keygen -p -a 100 -f ~/.ssh/id_ed25519         # change the passphrase
ssh-keygen -c -C "ana@laptop" -f ~/.ssh/id_ed25519  # change the comment
```

## Install a key on a server

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub user@host
```

Always pass the `.pub` file with `-i`, to avoid installing every key of your agent.

## Agent

```bash
eval "$(ssh-agent -s)"          # only if your desktop does not start one
ssh-add -t 8h ~/.ssh/id_ed25519  # forget it after 8 hours
ssh-add -c ~/.ssh/id_ed25519     # ask for confirmation on every use
ssh-add -l                       # list loaded keys
ssh-add -D                       # unload all of them
```

## Connect

```bash
ssh user@host
ssh -p 2222 user@host
ssh user@host 'df -h / && uptime'   # run a command and exit
ssh -J user@bastion user@server     # jump through a bastion
ssh -o IdentitiesOnly=yes -i ~/.ssh/id_work user@host
```

## Copy files

```bash
scp file.tar.gz user@host:/tmp/
scp -J user@bastion file.tar.gz user@server:/tmp/
rsync -avz --partial --dry-run folder/ user@host:/srv/folder/
sftp user@host
```

`rsync` only transfers differences. Remove `--dry-run` after reviewing the list. The final slash in `folder/` copies its contents instead of the folder.

## Tunnels

```bash
ssh -N -L 5432:db.internal:5432 user@bastion     # local
ssh -N -R 127.0.0.1:8080:localhost:3000 user@host  # remote
ssh -N -D 127.0.0.1:1080 user@host               # SOCKS proxy
ssh -f -N -o ExitOnForwardFailure=yes -L 5432:db.internal:5432 user@bastion
```

`-N` does not open a shell and `-f` goes to the background. Without `ExitOnForwardFailure`, SSH can stay connected with no working tunnel.

## Client configuration

```ssh-config
# ~/.ssh/config: the first value found wins, so specific hosts go first
Host bastion
  HostName bastion.example.com
  User ana

Host app-*
  ProxyJump bastion
  User deploy

Host *
  IdentityFile ~/.ssh/id_ed25519
  IdentitiesOnly yes
  ServerAliveInterval 30
  ServerAliveCountMax 3
```

```bash
ssh -G app-1 | grep -E '^(hostname|user|proxyjump|identityfile) '  # effective settings
```

## Multiplexing

```ssh-config
Host app-*
  ControlMaster auto
  ControlPath ~/.ssh/cm-%C
  ControlPersist 10m
```

```bash
ssh -O check app-1
ssh -O exit app-1
```

## Known hosts

```bash
ssh-keygen -F host.example.com   # search
ssh-keygen -R host.example.com   # remove, after confirming why it changed
ssh-keyscan -t ed25519 host.example.com | ssh-keygen -lf -
```

`ssh-keyscan` does not verify anything. Compare the fingerprint with one obtained through another channel.

## Inside a session

Press Enter and then:

| Keys | Action |
|---|---|
| `~.` | Close a frozen connection |
| `~#` | List tunnels and channels |
| `~?` | Show help |

## Server

```bash
sudo sshd -t                                # validate before reloading
sudo sshd -T | grep -i passwordauthentication  # effective settings
sudo sshd -T -C user=ana,addr=10.0.0.5      # settings for a given case
sudo systemctl reload ssh                   # Debian, Ubuntu. Others: sshd
sudo journalctl -u ssh --since "1 hour ago"
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```
