# Linux commands

## Files and search

```bash
stat file
namei -l /path/to/file                       # permissions of every folder in the path
find /var/log -type f -size +100M -mtime +7
find . -name '*.tmp' -print0 | xargs -0 -r ls -l
find . -type f -newer reference.txt
grep -rnI --include='*.conf' 'listen' /etc
install -D -m 640 -o root -g app app.conf /etc/app/app.conf
rsync -aH --delete --dry-run source/ target/ # check before removing --dry-run
```

The final `/` in the source of `rsync` means "the content of".

## Text

```bash
cut -d: -f1,7 /etc/passwd
sort -t, -k2,2nr data.csv | head
sort file | uniq -c | sort -rn
awk '$9 ~ /^5/ { n[$1]++ } END { for (ip in n) print n[ip], ip }' access.log | sort -rn
sed -n '10,20p' file
sed -i.bak 's/old/new/g' file                # keeps a copy
jq -r '.items[] | select(.status == "failed") | .name' data.json
tail -F app.log | grep --line-buffered ERROR
diff -u before after
column -t -s, data.csv
```

## Processes

```bash
ps -eo pid,ppid,user,stat,pcpu,rss,etime,args --sort=-rss | head
pgrep -af 'pattern'                          # look before using pkill
pstree -ap PID
kill -TERM PID
timeout --kill-after=5 30 command
nice -n 10 command
strace -f -e trace=openat,connect -p PID
cat /proc/PID/limits
tr '\0' '\n' </proc/PID/environ              # may contain secrets
readlink /proc/PID/cwd /proc/PID/exe
```

`strace -p` usually requires `sudo`: with `kernel.yama.ptrace_scope=1` a user can only trace its own children, so in the lab start the program with `strace`.

## CPU and memory

```bash
uptime
free -h
vmstat 1 5
top -H -p PID                                # per thread
cat /proc/pressure/memory
grep -E '^(Rss|Pss|Swap):' /proc/PID/smaps_rollup
cat /sys/fs/cgroup/memory.events             # inside a container
journalctl -k -g 'out of memory|oom'
```

## Disk

```bash
df -hT
df -i
du -xh --max-depth=1 /var | sort -h
lsof +L1                                     # deleted files still open
lsblk -f
findmnt
iostat -xz 1 5                               # package sysstat
```

## Network

```bash
ip -br address
ip route get 1.1.1.1
ss -ltnp                                     # who listens
ss -tn state established '( dport = :5432 )'
ss -s
getent ahosts example.com                    # as applications resolve it
dig +short example.com
dig +trace example.com
nc -vz -w 3 example.com 443
curl -sS -o /dev/null -w '%{http_code} dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} total=%{time_total}\n' https://example.com
openssl s_client -connect example.com:443 -servername example.com </dev/null | openssl x509 -noout -dates
sudo tcpdump -ni any -c 50 'port 53'
```

## Permissions and users

```bash
id user
chmod u=rw,g=r,o= file
chmod -R u=rwX,g=rX,o= folder                # X: only folders and executables
chown app:app file
chmod 2775 /srv/shared                       # new files inherit the group
getfacl file
setfacl -m u:ana:r file
sudo -l
sudo usermod -aG group user                  # without -a it removes the others
sudo useradd --system --no-create-home --shell /usr/sbin/nologin app
getcap -r /usr/bin 2>/dev/null
```

## systemd and logs

```bash
systemctl status app
systemctl --failed
systemctl cat app
sudo systemctl edit app
sudo systemctl daemon-reload
sudo systemctl enable --now app
sudo systemctl reset-failed app
systemctl list-timers
systemd-analyze verify app.service
systemd-analyze security app
systemd-analyze calendar 'Mon..Fri 09:00'
systemd-cgtop
journalctl -u app -b --since '1 hour ago' -p warning
journalctl -u app -f -o json-pretty
journalctl --disk-usage
```

## Packages

| Action | Debian / Ubuntu | Fedora / RHEL | Arch |
|---|---|---|---|
| Install | `apt install x` | `dnf install x` | `pacman -S x` |
| Update everything | `apt update && apt upgrade` | `dnf upgrade` | `pacman -Syu` |
| Which package owns a file | `dpkg -S /path` | `rpm -qf /path` | `pacman -Qo /path` |
| Files in a package | `dpkg -L x` | `rpm -ql x` | `pacman -Ql x` |
| Verify its files | `dpkg -V x` | `rpm -V x` | `pacman -Qkk x` |

## Bash

```bash
name=${1:?missing name}
port=${PORT:-8080}
file=/var/log/app.log
echo "${file##*/} ${file%/*} ${file%.log}"
items=("one" "two words")
printf '%s\n' "${items[@]}"
mapfile -t lines <file
while IFS= read -r line; do printf '%s\n' "$line"; done <file
if [[ $name =~ ^[a-z-]+$ ]]; then echo valid; fi
diff <(sort a) <(sort b)
(cd folder && make)                          # does not change the current folder
set -x; command; set +x                      # trace; may show secrets
```
