# Linux troubleshooting

## Method

1. **Define** the symptom: what, since when, who is affected.
2. **What changed?** Deploys, configuration, packages, traffic, certificates.
3. **USE** for each resource: utilization, saturation, errors.
4. **One hypothesis**, a test that could refute it, and one change at a time.
5. **Save the evidence** before restarting: it is often lost.

| Resource | Utilization | Saturation | Errors |
|---|---|---|---|
| CPU | `top` | `/proc/pressure/cpu`, `vmstat` column `r` | `dmesg` |
| Memory | `free -h` | `/proc/pressure/memory`, `si`/`so` | OOM in `journalctl -k` |
| Disk | `iostat -xz 1` | `/proc/pressure/io` | `dmesg`, `smartctl` |
| Network | `sar -n DEV 1` | `ss -ti`, queues | `ip -s link` |

## No space left on device

```bash
df -h /path
df -i /path                                  # 100%: no inodes left
sudo du -xh --max-depth=1 /path | sort -h
sudo lsof +L1
```

- **Bytes:** find what grows. Do not delete what you do not know.
- **Inodes:** look for folders with many small files, such as sessions or mail queues.
- **`df` high and `du` low:** a deleted file is still open. Restart the process or, if you cannot, empty it:

```bash
sudo truncate -s 0 /proc/PID/fd/NUMBER
```

Another cause is data hidden under a mount point. Bind-mount the parent in another place to see it.

## Text file busy / Argument list too long

The first: a program in use is being overwritten; write another file and use `mv`. The second: the wildcard expands to too many names:

```bash
find folder -maxdepth 1 -type f -name '*.tmp' -print
find folder -maxdepth 1 -type f -name '*.tmp' -delete
```

## Address already in use

```bash
ss -ltnp 'sport = :8080'
ps -o pid,ppid,user,lstart,args -p PID
systemctl status PID                         # which unit it belongs to
```

Stop it through its service manager: if you kill it, it may be restarted.

## Permission denied

```bash
id
namei -l /path/to/file                       # a folder without x blocks everything
findmnt -T /path/to/file                     # ro, noexec
getfacl /path/to/file
lsattr /path/to/file                         # i: immutable
sudo journalctl -k -g 'apparmor|avc'
```

If a service fails but you do not, review its user and its `ProtectSystem`, `ProtectHome` and `ReadWritePaths`. Groups are applied at login: a new one is not seen until you open another session.

## No such file or directory, but it exists

The missing one may be the interpreter or the loader:

```bash
head -n 1 script | cat -A                    # ^M: Windows line endings
file program                                 # architecture and loader
strace -f -e trace=execve,openat ./program
```

## High CPU

```bash
ps -eo pid,pcpu,etime,args --sort=-pcpu | head
top -H -p PID
sudo perf top -p PID
strace -c -p PID                             # Ctrl+C to see the summary
```

The `pcpu` of `ps` is the average since it started; use `top` for the current moment. In a container, check throttling in `cpu.stat`: it can be slow with a half-idle CPU.

## Memory and exit code 137

```bash
journalctl -k -g 'out of memory|oom'
cat /sys/fs/cgroup/memory.events
ps -eo pid,rss,args --sort=-rss | head
watch -n 5 'grep -E "^(Rss|Pss):" /proc/PID/smaps_rollup'
```

137 means `SIGKILL`, not necessarily memory: confirm it with `oom_kill`. A leak grows without stabilizing under constant load; a cache reaches a ceiling. Raising the limit without knowing which one it is only delays it.

## Zombies and state D

```bash
ps -eo pid,ppid,stat,wchan:30,args | awk '$3 ~ /^[ZD]/'
```

Zombie: fix or restart the **parent**. State `D`: look for a disk failure or NFS without an answer; normally not even `SIGKILL` removes it.

## Too many open files

```bash
grep 'open files' /proc/PID/limits
sudo ls /proc/PID/fd | wc -l
sudo lsof -p PID | awk '{ print $5 }' | sort | uniq -c | sort -rn
```

If it grows without stopping, it is a leak. If not, set `LimitNOFILE` in the unit; `/etc/security/limits.conf` does not affect system services.

## Name resolution fails

```bash
getent ahosts name
cat /etc/resolv.conf /etc/nsswitch.conf
dig name
dig @1.1.1.1 name                            # another server
resolvectl status
```

| Result of `dig` | Meaning |
|---|---|
| `NXDOMAIN` | The name does not exist |
| `NOERROR` without an answer | It exists, but not that record type |
| `SERVFAIL` | The server could not resolve it, perhaps DNSSEC |
| `REFUSED` | The server does not serve you |
| Timeout | Network, firewall, or server down |

## The connection fails

Go through the layers in order:

```bash
getent ahosts host
ip route get ADDRESS
nc -vz -w 3 host 443
openssl s_client -connect host:443 -servername host </dev/null
curl -v https://host/
ss -ltnp                                     # on the server: which address does it listen on?
sudo nft list ruleset
sudo tcpdump -ni any host ADDRESS and port 443
```

If `SYN` arrives at the server and there is no answer, look at the firewall and the return route.

## A service does not start

```bash
systemctl status app
journalctl -u app -b -n 50 --no-pager
systemctl cat app
systemd-analyze verify /etc/systemd/system/app.service
systemctl show app -p Result,ExecMainStatus,NRestarts
```

| Code | Meaning |
|---|---|
| `200/CHDIR` | `WorkingDirectory` does not exist |
| `203/EXEC` | The program does not exist or is not executable |
| `217/USER` | The user does not exist |
| `226/NAMESPACE` | A path of the isolation does not exist |
| `start-limit-hit` | It failed too many times: fix it and `reset-failed` |

## It works in my terminal, but not in cron

Cron uses a minimal `PATH`, another folder, `/bin/sh`, and does not load your profile. Reproduce it:

```bash
cd / && env -i HOME="$HOME" PATH=/usr/bin:/bin SHELL=/bin/sh sh -c '/path/script'
```

In a crontab, `%` means a new line: escape it as `\%`.
