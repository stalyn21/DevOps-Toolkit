# Linux architecture

## Layers

```mermaid
flowchart TD
  A[Applications] --> B[Libraries: libc]
  B -->|system calls| K[Kernel]
  K --> P[Scheduler]
  K --> M[Memory]
  K --> V[VFS: ext4, xfs, tmpfs, proc]
  K --> N[Network]
  P & M & V & N --> H[Hardware]
```

`strace` shows the boundary between an application and the kernel, so it answers "what file is it looking for?" or "what is it waiting for?" without the source code.

## Boot

```mermaid
flowchart LR
  F[UEFI] --> G[Bootloader] --> K[Kernel + initramfs] --> S[systemd PID 1] --> T[default target]
```

1. The firmware loads the bootloader.
2. The kernel starts with `initramfs`, which has the drivers needed to mount the root.
3. systemd starts units in parallel until it reaches the target.

```bash
systemd-analyze blame
systemd-analyze critical-chain
```

## systemd

| Unit | Purpose |
|---|---|
| `.service` | A process |
| `.timer` | Starts another unit on a schedule |
| `.socket` | Starts a service when a connection arrives |
| `.mount` | A file system |
| `.target` | A group of units |
| `.slice` | A branch of the cgroup tree, to share resources |

**Order and dependency are independent.** `After=` only orders; `Wants=` and `Requires=` only request. Both are usually needed. `network.target` does not mean that there is a network: use `network-online.target` only if the program cannot retry by itself.

| `Type=` | Considered started when |
|---|---|
| `simple` | It forks, even if the program does not exist |
| `exec` | The program was executed |
| `notify` | The program says so with `sd_notify` |
| `oneshot` | It finished |

Files in `/etc/systemd/system` have priority over those of the package in `/usr/lib/systemd/system`. Use `systemctl edit` to create an override instead of copying the unit.

## File system tree

| Path | Content |
|---|---|
| `/etc` | Configuration of this machine |
| `/usr` | Programs and libraries from packages |
| `/usr/local`, `/opt` | Software installed outside the packages |
| `/var/lib` | State of the services: databases |
| `/var/log`, `/var/cache` | Logs and disposable data |
| `/run` | State since boot, in memory |
| `/tmp`, `/var/tmp` | Temporary files; the second survives restarts |
| `/proc`, `/sys` | Kernel information, not real files |

## Storage

```mermaid
flowchart LR
  D[Disk] --> P[Partition] --> V[LVM: PV, VG, LV] --> F[ext4 / xfs] --> M[Mount point]
```

| Option | Choose it for | Consider |
|---|---|---|
| ext4 | General use | Inode count is fixed when formatting |
| xfs | Large files and parallel work | It cannot be reduced in the usual way |
| LVM | Extending without stopping, snapshots | A full classic snapshot becomes invalid |
| RAID 1/10 | Surviving a disk failure | It is not a backup |

A write reaches the page cache first. Only `fsync` asks for it to be durable, so a power cut can lose recent data even if the program finished correctly.

## Network

```mermaid
flowchart LR
  I[Interface] --> N[nftables: input] --> S[Socket] --> A[Process]
  A --> R[Routes] --> O[nftables: output] --> X[Interface]
```

Resolving a name follows `/etc/nsswitch.conf`: usually `/etc/hosts` and then DNS. `dig` asks the DNS server directly, so it can work while the application fails. `getent` follows the same path as the application.

| Symptom | Meaning |
|---|---|
| `Connection refused` | It arrived, but nobody listens (or it was rejected) |
| Timeout | Firewall, route, or host down |
| `No route to host` | There is no path, or a firewall rejects it |
| `Connection reset` | The other side closed abruptly |

A service on `127.0.0.1` only accepts local connections; `0.0.0.0` accepts them through any IPv4 interface.

## Isolation: what a container is

| Mechanism | What it limits |
|---|---|
| Namespaces | What a process **sees**: PID, network, mounts, users |
| cgroups v2 | What it **uses**: CPU, memory, I/O, processes |
| Capabilities | Which pieces of `root` it has |
| seccomp | Which system calls it can make |
| AppArmor / SELinux | Which objects it can access |

Docker, Kubernetes and systemd combine these same pieces.
