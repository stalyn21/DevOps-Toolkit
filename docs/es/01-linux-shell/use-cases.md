# Casos de uso de Linux

## Publicar una aplicación como servicio

Con la [plantilla de unidad](../../../templates/linux/app.service), después de ajustar `ExecStart`:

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

Si falla por el aislamiento, relaja una opción a la vez: `MemoryDenyWriteExecute` rompe programas con JIT (Node.js, Java, PyTorch), y `PrivateUsers` sin capabilities impide puertos menores a 1024.

## Desplegar con reversión inmediata

Cada versión en su carpeta, y un enlace simbólico a la activa. Cambiar el enlace con `mv -T` es atómico:

```bash
version=1.4.0
sudo mkdir -p "/opt/app/releases/$version"
sudo tar -xzf "app-$version.tar.gz" -C "/opt/app/releases/$version"
sudo ln -sfn "releases/$version" /opt/app/current.new
sudo mv -T /opt/app/current.new /opt/app/current
sudo systemctl restart app
curl -fsS --retry 10 --retry-connrefused http://127.0.0.1:8080/health
```

Para volver, apunta el enlace a la versión anterior. Las migraciones de base de datos deben ser compatibles con ambas.

## Programar un respaldo

```bash
sudo install -m 644 backup.service backup.timer /etc/systemd/system/
systemd-analyze calendar '*-*-* 02:30:00'
sudo systemctl daemon-reload
sudo systemctl start backup.service          # pruébalo una vez a mano
sudo systemctl enable --now backup.timer
systemctl list-timers backup.timer
```

## Analizar un registro de accesos

```bash
awk '{ print $9 }' access.log | sort | uniq -c | sort -rn              # por estado
awk '{ print $1 }' access.log | sort | uniq -c | sort -rn | head       # por dirección
awk '$9 ~ /^5/ { print $7 }' access.log | sort | uniq -c | sort -rn | head
awk '{ split($4, t, ":"); n[t[2] ":" t[3]]++ } END { for (m in n) print m, n[m] }' access.log | sort
```

Filtra por la **columna** de estado: buscar `500` en toda la línea también encuentra rutas y tamaños.

## Ampliar un disco sin detener

Después de agrandar el disco virtual y respaldar, con LVM en `/dev/sda3`:

```bash
lsblk
sudo growpart /dev/sda 3                     # paquete cloud-guest-utils
sudo pvresize /dev/sda3
sudo lvextend -r -L +20G /dev/vg0/data       # -r amplía también el sistema de archivos
df -h /data
```

Los nombres de dispositivo varían: confirma cada uno con `lsblk`.

## Limitar un proceso pesado

```bash
sudo systemd-run --unit=report --property=CPUQuota=50% --property=MemoryMax=1G --property=IOWeight=50 /opt/app/bin/report
systemctl status report
```

## Procesar muchos archivos en paralelo

```bash
find data -name '*.csv' -print0 | xargs -0 -r -n 1 -P "$(nproc)" gzip -k
```

`xargs` devuelve 123 si alguna ejecución falló.

## Primer minuto en un servidor lento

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

Después sigue el [método](troubleshooting.md#método).
