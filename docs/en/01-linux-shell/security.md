# Linux security

## Least privilege

- Named accounts; nobody shares `root`.
- `sudo` limited to specific commands with absolute paths, edited with `visudo -f /etc/sudoers.d/name`.
- A command that opens a shell or an editor is equivalent to `root`: `vim`, `less`, `find`, `tar`, `docker`.
- A wildcard in sudoers also accepts arguments that you did not foresee.
- Belonging to the `docker` group is equivalent to being `root`.

```text
deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart app.service
```

## Capabilities instead of root

For a port below 1024, in the unit:

```ini
[Service]
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
PrivateUsers=no
```

`CAP_SYS_ADMIN`, `CAP_SYS_PTRACE`, `CAP_DAC_OVERRIDE` and `CAP_SYS_MODULE` are almost equivalent to `root`.

## Find weak permissions

```bash
sudo find / -xdev -type f -perm /6000 -ls
sudo find / -xdev -type f -perm -0002 -ls
sudo find / -xdev -type d -perm -0002 ! -perm -1000 -ls
sudo find / -xdev \( -nouser -o -nogroup \) -ls
sudo getcap -r / 2>/dev/null
```

## Isolate services

`systemd-analyze security app` scores from 0 (isolated) to 10 (exposed). It measures the configuration of the unit, not whether the program is safe. The [template](../../../templates/linux/app.service) is checked to score 2 or less.

| Objective | Options |
|---|---|
| Without `root` | `DynamicUser`, `NoNewPrivileges`, `CapabilityBoundingSet=` |
| Files | `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, `StateDirectory` |
| Kernel | `ProtectKernelTunables`, `ProtectKernelModules`, `SystemCallFilter` |
| Network | `RestrictAddressFamilies`, `IPAddressDeny` |

## Secrets

- Not in arguments: they are seen with `ps`. Not in the unit: `systemctl cat` shows it to any user.
- The environment is inherited by child processes and appears in dumps. Prefer files or `LoadCredential=`.
- `set -x` prints them, and the history keeps them. Ask for them with `read -rs`.
- Create the file already closed, instead of closing it afterwards:

```bash
(umask 077 && printf '%s' "$TOKEN" >token)
```

## Safe temporary files

A predictable name in `/tmp` lets another user create it before you, for example as a link. Use `mktemp` and delete it with `trap`.

## Input from others

```bash
bash -c "process $input"                     # bad: runs whatever it contains
process -- "$input"                          # good
```

Inspect an archive before extracting it, and extract it in an empty folder. Do not use `curl ... | sudo bash`: download, verify the signature or the hash, read and run.

## Firewall

Deny by default and open what is necessary. Example for `/etc/nftables.conf`:

```text
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif "lo" accept
    meta l4proto { icmp, ipv6-icmp } accept
    tcp dport 22 ip saddr 10.0.0.0/8 accept
    tcp dport { 80, 443 } accept
  }
}
```

Adjust the SSH network to yours, validate it with `nft -c -f` and schedule an automatic rollback before applying it remotely. Ports published by Docker do not pass through `input`: see [Docker security](../05-docker/security.md).

## Updates

Apply security updates automatically, and restart what still uses old libraries:

```bash
sudo lsof +c 0 | awk '/DEL/ && /\.so/ { print $1, $2 }' | sort -u
```

## Audit

```bash
last -n 20
sudo lastb -n 20
sudo journalctl _COMM=sudo --since today
sudo auditctl -w /etc/passwd -p wa -k identity
sudo ausearch -k identity --start today
```

Send the logs to another server: someone with `root` can delete the local ones.

## Suspected compromise

1. Do not shut down or clean: memory is evidence. Notify whoever is responsible.
2. Isolate it from the network, if possible from the hypervisor or the cloud.
3. Take a snapshot of the disk, and of the memory if you can.
4. Collect, saving to another machine:

```bash
date -u
ps auxfww
sudo ss -tanp
sudo lsof -nP +L1
sudo ls -la /proc/*/exe 2>/dev/null | grep deleted
systemctl list-timers --all
sudo ls -la /etc/cron.* /var/spool/cron
sudo find / -xdev -newermt '2 days ago' -type f -ls
```

5. Revoke the credentials the server had access to.
6. Rebuild from a known image. A compromised machine is not cleaned, because its own commands may lie.
