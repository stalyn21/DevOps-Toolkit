# Diagnóstico de Linux

## Método

1. **Define** el síntoma: qué, desde cuándo, a quién afecta.
2. **¿Qué cambió?** Despliegues, configuración, paquetes, tráfico, certificados.
3. **USE** por cada recurso: utilización, saturación, errores.
4. **Una hipótesis**, una prueba que pueda refutarla, y un cambio a la vez.
5. **Guarda la evidencia** antes de reiniciar: suele perderse.

| Recurso | Utilización | Saturación | Errores |
|---|---|---|---|
| CPU | `top` | `/proc/pressure/cpu`, columna `r` de `vmstat` | `dmesg` |
| Memoria | `free -h` | `/proc/pressure/memory`, `si`/`so` | OOM en `journalctl -k` |
| Disco | `iostat -xz 1` | `/proc/pressure/io` | `dmesg`, `smartctl` |
| Red | `sar -n DEV 1` | `ss -ti`, colas | `ip -s link` |

## No space left on device

```bash
df -h /path
df -i /path                                  # 100%: no quedan inodos
sudo du -xh --max-depth=1 /path | sort -h
sudo lsof +L1
```

- **Bytes:** busca qué crece. No borres lo que no conoces.
- **Inodos:** busca carpetas con muchos archivos pequeños, como sesiones o colas de correo.
- **`df` alto y `du` bajo:** un archivo borrado sigue abierto. Reinicia el proceso o, si no puedes, vacíalo:

```bash
sudo truncate -s 0 /proc/PID/fd/NUMBER
```

Otra causa son datos ocultos bajo un punto de montaje. Monta el padre con bind en otro lugar para verlos.

## Text file busy / Argument list too long

El primero: se sobrescribe un programa en uso; escribe otro archivo y usa `mv`. El segundo: el comodín se expande a demasiados nombres:

```bash
find folder -maxdepth 1 -type f -name '*.tmp' -print
find folder -maxdepth 1 -type f -name '*.tmp' -delete
```

## Address already in use

```bash
ss -ltnp 'sport = :8080'
ps -o pid,ppid,user,lstart,args -p PID
systemctl status PID                         # a qué unidad pertenece
```

Detenlo mediante su gestor de servicios: si lo matas, puede volver a iniciarse.

## Permission denied

```bash
id
namei -l /path/to/file                       # una carpeta sin x bloquea todo
findmnt -T /path/to/file                     # ro, noexec
getfacl /path/to/file
lsattr /path/to/file                         # i: inmutable
sudo journalctl -k -g 'apparmor|avc'
```

Si falla un servicio pero tú no, revisa su usuario y sus `ProtectSystem`, `ProtectHome` y `ReadWritePaths`. Los grupos se aplican al iniciar sesión: uno nuevo no se ve hasta abrir otra.

## No such file or directory, pero existe

Lo que falta puede ser el intérprete o el cargador:

```bash
head -n 1 script | cat -A                    # ^M: saltos de línea de Windows
file program                                 # arquitectura y cargador
strace -f -e trace=execve,openat ./program
```

## CPU alta

```bash
ps -eo pid,pcpu,etime,args --sort=-pcpu | head
top -H -p PID
sudo perf top -p PID
strace -c -p PID                             # Ctrl+C para ver el resumen
```

El `pcpu` de `ps` es el promedio desde que inició; usa `top` para el momento actual. En un contenedor, revisa el throttling en `cpu.stat`: puede ir lento con la CPU medio libre.

## Memoria y código de salida 137

```bash
journalctl -k -g 'out of memory|oom'
cat /sys/fs/cgroup/memory.events
ps -eo pid,rss,args --sort=-rss | head
watch -n 5 'grep -E "^(Rss|Pss):" /proc/PID/smaps_rollup'
```

137 significa `SIGKILL`, no necesariamente memoria: confírmalo con `oom_kill`. Una fuga crece sin estabilizarse bajo carga constante; una caché llega a un techo. Subir el límite sin saber cuál es solo lo retrasa.

## Zombis y estado D

```bash
ps -eo pid,ppid,stat,wchan:30,args | awk '$3 ~ /^[ZD]/'
```

Zombi: corrige o reinicia al **padre**. Estado `D`: busca una falla de disco o NFS sin respuesta; normalmente ni `SIGKILL` lo quita.

## Too many open files

```bash
grep 'open files' /proc/PID/limits
sudo ls /proc/PID/fd | wc -l
sudo lsof -p PID | awk '{ print $5 }' | sort | uniq -c | sort -rn
```

Si crece sin parar, es una fuga. Si no, define `LimitNOFILE` en la unidad; `/etc/security/limits.conf` no afecta a los servicios del sistema.

## Falla la resolución de nombres

```bash
getent ahosts name
cat /etc/resolv.conf /etc/nsswitch.conf
dig name
dig @1.1.1.1 name                            # otro servidor
resolvectl status
```

| Resultado de `dig` | Significado |
|---|---|
| `NXDOMAIN` | El nombre no existe |
| `NOERROR` sin respuesta | Existe, pero no ese tipo de registro |
| `SERVFAIL` | El servidor no pudo resolverlo, quizá DNSSEC |
| `REFUSED` | El servidor no te atiende |
| Tiempo agotado | Red, firewall o servidor caído |

## Falla la conexión

Recorre las capas en orden:

```bash
getent ahosts host
ip route get ADDRESS
nc -vz -w 3 host 443
openssl s_client -connect host:443 -servername host </dev/null
curl -v https://host/
ss -ltnp                                     # en el servidor: ¿en qué dirección escucha?
sudo nft list ruleset
sudo tcpdump -ni any host ADDRESS and port 443
```

Si el `SYN` llega al servidor y no hay respuesta, mira el firewall y la ruta de regreso.

## Un servicio no inicia

```bash
systemctl status app
journalctl -u app -b -n 50 --no-pager
systemctl cat app
systemd-analyze verify /etc/systemd/system/app.service
systemctl show app -p Result,ExecMainStatus,NRestarts
```

| Código | Significado |
|---|---|
| `200/CHDIR` | `WorkingDirectory` no existe |
| `203/EXEC` | El programa no existe o no es ejecutable |
| `217/USER` | El usuario no existe |
| `226/NAMESPACE` | No existe una ruta del aislamiento |
| `start-limit-hit` | Falló demasiadas veces: corrige y `reset-failed` |

## Funciona en mi terminal, pero no en cron

Cron usa un `PATH` mínimo, otra carpeta, `/bin/sh`, y no carga tu perfil. Reprodúcelo:

```bash
cd / && env -i HOME="$HOME" PATH=/usr/bin:/bin SHELL=/bin/sh sh -c '/path/script'
```

En un crontab, `%` significa salto de línea: escríbelo como `\%`.
