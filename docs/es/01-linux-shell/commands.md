# Comandos de Linux

## Archivos y búsqueda

```bash
stat file
namei -l /path/to/file                       # permisos de cada carpeta de la ruta
find /var/log -type f -size +100M -mtime +7
find . -name '*.tmp' -print0 | xargs -0 -r ls -l
find . -type f -newer reference.txt
grep -rnI --include='*.conf' 'listen' /etc
install -D -m 640 -o root -g app app.conf /etc/app/app.conf
rsync -aH --delete --dry-run source/ target/ # revisa antes de quitar --dry-run
```

La `/` final en el origen de `rsync` significa "el contenido de".

## Texto

```bash
cut -d: -f1,7 /etc/passwd
sort -t, -k2,2nr data.csv | head
sort file | uniq -c | sort -rn
awk '$9 ~ /^5/ { n[$1]++ } END { for (ip in n) print n[ip], ip }' access.log | sort -rn
sed -n '10,20p' file
sed -i.bak 's/old/new/g' file                # conserva una copia
jq -r '.items[] | select(.status == "failed") | .name' data.json
tail -F app.log | grep --line-buffered ERROR
diff -u before after
column -t -s, data.csv
```

## Procesos

```bash
ps -eo pid,ppid,user,stat,pcpu,rss,etime,args --sort=-rss | head
pgrep -af 'pattern'                          # mira antes de usar pkill
pstree -ap PID
kill -TERM PID
timeout --kill-after=5 30 command
nice -n 10 command
strace -f -e trace=openat,connect -p PID
cat /proc/PID/limits
tr '\0' '\n' </proc/PID/environ              # puede contener secretos
readlink /proc/PID/cwd /proc/PID/exe
```

`strace -p` suele requerir `sudo`: con `kernel.yama.ptrace_scope=1` un usuario solo puede trazar a sus hijos, así que en el laboratorio inicia el programa con `strace`.

## CPU y memoria

```bash
uptime
free -h
vmstat 1 5
top -H -p PID                                # por hilo
cat /proc/pressure/memory
grep -E '^(Rss|Pss|Swap):' /proc/PID/smaps_rollup
cat /sys/fs/cgroup/memory.events             # dentro de un contenedor
journalctl -k -g 'out of memory|oom'
```

## Disco

```bash
df -hT
df -i
du -xh --max-depth=1 /var | sort -h
lsof +L1                                     # archivos borrados aún abiertos
lsblk -f
findmnt
iostat -xz 1 5                               # paquete sysstat
```

## Red

```bash
ip -br address
ip route get 1.1.1.1
ss -ltnp                                     # quién escucha
ss -tn state established '( dport = :5432 )'
ss -s
getent ahosts example.com                    # como lo resuelven las aplicaciones
dig +short example.com
dig +trace example.com
nc -vz -w 3 example.com 443
curl -sS -o /dev/null -w '%{http_code} dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} total=%{time_total}\n' https://example.com
openssl s_client -connect example.com:443 -servername example.com </dev/null | openssl x509 -noout -dates
sudo tcpdump -ni any -c 50 'port 53'
```

## Permisos y usuarios

```bash
id user
chmod u=rw,g=r,o= file
chmod -R u=rwX,g=rX,o= folder                # X: solo carpetas y ejecutables
chown app:app file
chmod 2775 /srv/shared                       # los archivos nuevos heredan el grupo
getfacl file
setfacl -m u:ana:r file
sudo -l
sudo usermod -aG group user                  # sin -a quita los demás
sudo useradd --system --no-create-home --shell /usr/sbin/nologin app
getcap -r /usr/bin 2>/dev/null
```

## systemd y registros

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

## Paquetes

| Acción | Debian / Ubuntu | Fedora / RHEL | Arch |
|---|---|---|---|
| Instalar | `apt install x` | `dnf install x` | `pacman -S x` |
| Actualizar todo | `apt update && apt upgrade` | `dnf upgrade` | `pacman -Syu` |
| Paquete de un archivo | `dpkg -S /ruta` | `rpm -qf /ruta` | `pacman -Qo /ruta` |
| Archivos de un paquete | `dpkg -L x` | `rpm -ql x` | `pacman -Ql x` |
| Verificar sus archivos | `dpkg -V x` | `rpm -V x` | `pacman -Qkk x` |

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
(cd folder && make)                          # no cambia la carpeta actual
set -x; command; set +x                      # traza; puede mostrar secretos
```
