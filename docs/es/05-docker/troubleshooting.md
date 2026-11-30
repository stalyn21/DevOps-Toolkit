# Diagnóstico de Docker

## Método

```bash
docker ps -a                                   # 1. estado y código de salida
docker logs --tail 50 CONTAINER                # 2. qué dijo
docker inspect -f '{{json .State}}' CONTAINER | jq  # 3. por qué terminó
docker events --since 10m --until 0s           # 4. qué hizo Docker
sudo journalctl -u docker --since "10 min ago" # 5. el daemon
```

## Códigos de salida

| Código | Significado | Mira |
|---|---|---|
| 0 | Terminó bien | Quizá el proceso pasó a segundo plano |
| 1 - 2 | Error de la aplicación | Los logs |
| 125 | Docker no pudo crearlo | El mensaje del comando |
| 126 | Sin permiso de ejecución | `chmod +x`, arquitectura |
| 127 | Comando no encontrado | Ruta, `PATH`, intérprete del script |
| 137 | SIGKILL | Memoria, o `docker stop` agotó la espera |
| 139 | SIGSEGV | Librería nativa, musl contra glibc |
| 143 | SIGTERM | Normal al detener |

## Se cierra de inmediato

El contenedor vive lo que viva el proceso 1. Entra con otro comando para mirar:

```bash
docker run --rm -it --entrypoint sh IMAGE
docker inspect -f '{{json .Config.Entrypoint}} {{json .Config.Cmd}}' CONTAINER
```

## exec format error

La imagen es de otra arquitectura, o el script no tiene la línea `#!`:

```bash
uname -m
docker image inspect -f '{{.Os}}/{{.Architecture}}' IMAGE
```

`no such file or directory` con un archivo que existe suele indicar fines de línea de Windows o un intérprete que falta en la imagen.

## 137 y la memoria

```bash
docker inspect -f '{{.State.OOMKilled}} {{.HostConfig.Memory}}' CONTAINER
docker stats --no-stream CONTAINER
sudo dmesg -T | grep -i 'killed process'
```

Mide lo que necesita antes de subir el límite: puede ser una fuga. Si matan a un proceso **hijo**, el contenedor puede seguir vivo sin funcionar.

## docker stop tarda 10 segundos

El proceso 1 no maneja `SIGTERM`:

```bash
docker top CONTAINER
```

Si es `sh`, usa la forma exec o `exec` al final del script. Si es tu aplicación, añade un manejador o `init: true`.

## Un contenedor no llega a otro

```bash
docker inspect -f '{{json .NetworkSettings.Networks}}' A B | jq 'keys'
docker exec A getent hosts B
docker exec A nc -vz B 5432
docker exec B ss -ltn
```

| Síntoma | Causa |
|---|---|
| El nombre no se resuelve | No comparten red, o es la `bridge` por defecto |
| `Connection refused` | Escucha en `127.0.0.1` en vez de `0.0.0.0`, o no ha arrancado |
| `localhost` no funciona | Dentro de un contenedor es el propio contenedor |
| El puerto publicado no sirve entre contenedores | Usa el nombre y el puerto interno |

## port is already allocated

```bash
docker ps --filter publish=8080
sudo ss -ltnp 'sport = :8080'
```

## permission denied en un volumen

Los permisos se comparan por número, no por nombre:

```bash
docker exec CONTAINER id
docker exec CONTAINER ls -ln /data
ls -ln ./data
```

Crea la carpeta con su dueño en la imagen antes de montar un volumen con nombre, que lo hereda. Una ruta creada por Docker, por ejemplo por `working_dir`, es de root. En sistemas con SELinux, añade `:z` o `:Z` al bind mount.

## permission denied ... docker.sock

Tu usuario no puede usar Docker. Añadirlo al grupo `docker` equivale a darle root. Considera el [modo rootless](security.md#rootless-y-user-namespaces).

## no space left on device

```bash
df -h /var/lib/docker
df -i /var/lib/docker
docker system df -v
sudo sh -c 'du -h /var/lib/docker/containers/*/*-json.log' | sort -h | tail -5
```

Causas habituales: logs sin rotación, caché de build e imágenes viejas. Nunca borres archivos a mano en `/var/lib/docker`.

## El build no usa la caché, o la usa de más

```bash
docker buildx build --progress=plain . 2>&1 | grep -E 'CACHED|RUN|COPY'
```

Busca la primera instrucción que no sea `CACHED`: algo anterior cambió. Común: `COPY . .` demasiado pronto, o archivos que faltan en `.dockerignore`. Si se ignora una actualización, recuerda que `RUN apt-get update` también se guarda: `--no-cache` o `--pull`.

## Funciona en local pero no en producción

```bash
docker inspect -f '{{.Image}}' CONTAINER
docker version -f '{{.Server.Version}} {{.Server.Arch}}'
```

Compara el digest, la arquitectura, los límites, las variables y los volúmenes: un bind mount puede estar ocultando lo que hay en la imagen.
