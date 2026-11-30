# Linux use cases

## Publish an application as a service

With the [unit template](../../../templates/linux/app.service), after adjusting `ExecStart`:

```bash
sudo install -D -m 755 app /opt/app/bin/app
sudo install -m 644 app.service /etc/systemd/system/app.service
systemd-analyze verify /etc/systemd/system/app.service
sudo systemctl daemon-reload
sudo systemctl enable --now app
systemctl status app
journalctl -u app -n 20
systemd-analyze security app
```

If it fails because of the isolation, relax one option at a time: `MemoryDenyWriteExecute` breaks programs with JIT (Node.js, Java, PyTorch), and `PrivateUsers` with empty capabilities prevents ports below 1024.

## Deploy with instant rollback

Each version in its own folder, and a symbolic link to the active one. Changing the link with `mv -T` is atomic:

```bash
version=1.4.0
sudo mkdir -p "/opt/app/releases/$version"
sudo tar -xzf "app-$version.tar.gz" -C "/opt/app/releases/$version"
sudo ln -sfn "releases/$version" /opt/app/current.new
sudo mv -T /opt/app/current.new /opt/app/current
sudo systemctl restart app
curl -fsS --retry 10 --retry-connrefused http://127.0.0.1:8080/health
```

To go back, point the link at the previous version. Database migrations must be compatible with both.

## Schedule a backup

```bash
sudo install -m 644 backup.service backup.timer /etc/systemd/system/
systemd-analyze calendar '*-*-* 02:30:00'
sudo systemctl daemon-reload
sudo systemctl start backup.service          # try it once by hand
sudo systemctl enable --now backup.timer
systemctl list-timers backup.timer
```

## Analyze an access log

```bash
awk '{ print $9 }' access.log | sort | uniq -c | sort -rn              # by status
awk '{ print $1 }' access.log | sort | uniq -c | sort -rn | head       # by address
awk '$9 ~ /^5/ { print $7 }' access.log | sort | uniq -c | sort -rn | head
awk '{ split($4, t, ":"); n[t[2] ":" t[3]]++ } END { for (m in n) print m, n[m] }' access.log | sort
```

Filter by the status **column**: searching for `500` in the whole line also finds paths and sizes.

## Extend a disk without stopping

After enlarging the virtual disk and taking a backup, with LVM on `/dev/sda3`:

```bash
lsblk
sudo growpart /dev/sda 3                     # package cloud-guest-utils
sudo pvresize /dev/sda3
sudo lvextend -r -L +20G /dev/vg0/data       # -r also extends the file system
df -h /data
```

Device names vary: confirm each one with `lsblk`.

## Limit a heavy process

```bash
sudo systemd-run --unit=report --property=CPUQuota=50% --property=MemoryMax=1G --property=IOWeight=50 /opt/app/bin/report
systemctl status report
```

## Process many files in parallel

```bash
find data -name '*.csv' -print0 | xargs -0 -r -n 1 -P "$(nproc)" gzip -k
```

`xargs` returns 123 if any execution failed.

## First minute on a slow server

```bash
uptime
dmesg -T | tail -n 20
vmstat 1 5
free -h
df -h; df -i
cat /proc/pressure/{cpu,memory,io}
ps -eo pid,user,stat,pcpu,pmem,args --sort=-pcpu | head
ss -s
systemctl --failed
journalctl -p err --since '30 min ago' --no-pager | tail -n 30
```

Then follow the [method](troubleshooting.md#method).
