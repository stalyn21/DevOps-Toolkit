# Docker troubleshooting

## Method

```bash
docker ps -a                                   # 1. state and exit code
docker logs --tail 50 CONTAINER                # 2. what it said
docker inspect -f '{{json .State}}' CONTAINER | jq  # 3. why it ended
docker events --since 10m --until 0s           # 4. what Docker did
sudo journalctl -u docker --since "10 min ago" # 5. the daemon
```

## Exit codes

| Code | Meaning | Look at |
|---|---|---|
| 0 | It finished well | Maybe the process went to the background |
| 1 - 2 | Application error | The logs |
| 125 | Docker could not create it | The message of the command |
| 126 | Without execution permission | `chmod +x`, architecture |
| 127 | Command not found | Path, `PATH`, interpreter of the script |
| 137 | SIGKILL | Memory, or `docker stop` ran out of patience |
| 139 | SIGSEGV | Native library, musl against glibc |
| 143 | SIGTERM | Normal when stopping |

## It closes immediately

The container lives as long as process 1. Enter with another command to look:

```bash
docker run --rm -it --entrypoint sh IMAGE
docker inspect -f '{{json .Config.Entrypoint}} {{json .Config.Cmd}}' CONTAINER
```

## exec format error

The image is for another architecture, or the script has no `#!` line:

```bash
uname -m
docker image inspect -f '{{.Os}}/{{.Architecture}}' IMAGE
```

`no such file or directory` with a file that exists usually means Windows line endings or an interpreter missing in the image.

## 137 and memory

```bash
docker inspect -f '{{.State.OOMKilled}} {{.HostConfig.Memory}}' CONTAINER
docker stats --no-stream CONTAINER
sudo dmesg -T | grep -i 'killed process'
```

Measure what it needs before raising the limit: it can be a leak. If a **child** process is killed, the container may stay alive without working.

## docker stop takes 10 seconds

Process 1 does not handle `SIGTERM`:

```bash
docker top CONTAINER
```

If it is `sh`, use the exec form or `exec` at the end of the script. If it is your application, add a handler or `init: true`.

## A container cannot reach another

```bash
docker inspect -f '{{json .NetworkSettings.Networks}}' A B | jq 'keys'
docker exec A getent hosts B
docker exec A nc -vz B 5432
docker exec B ss -ltn
```

| Symptom | Cause |
|---|---|
| The name is not resolved | They do not share a network, or it is the default `bridge` |
| `Connection refused` | It listens on `127.0.0.1` instead of `0.0.0.0`, or has not started |
| `localhost` does not work | Inside a container it is the container itself |
| The published port does not work between containers | Use the name and the internal port |

## port is already allocated

```bash
docker ps --filter publish=8080
sudo ss -ltnp 'sport = :8080'
```

## permission denied on a volume

Permissions are compared by number, not by name:

```bash
docker exec CONTAINER id
docker exec CONTAINER ls -ln /data
ls -ln ./data
```

Create the folder with its owner in the image before mounting a named volume, which inherits it. A path created by Docker, for example by `working_dir`, belongs to root. On systems with SELinux, add `:z` or `:Z` to the bind mount.

## permission denied ... docker.sock

Your user cannot use Docker. Adding it to the `docker` group is equivalent to giving it root. Consider [rootless mode](security.md#rootless-and-user-namespaces).

## no space left on device

```bash
df -h /var/lib/docker
df -i /var/lib/docker
docker system df -v
sudo sh -c 'du -h /var/lib/docker/containers/*/*-json.log' | sort -h | tail -5
```

Usual causes: logs without rotation, build cache and old images. Never delete files by hand in `/var/lib/docker`.

## The build does not use the cache, or uses it too much

```bash
docker buildx build --progress=plain . 2>&1 | grep -E 'CACHED|RUN|COPY'
```

Find the first instruction that is not `CACHED`: something before it changed. Common: `COPY . .` too early, or files missing from `.dockerignore`. If an update is ignored, remember that `RUN apt-get update` is also cached: `--no-cache` or `--pull`.

## It works locally but not in production

```bash
docker inspect -f '{{.Image}}' CONTAINER
docker version -f '{{.Server.Version}} {{.Server.Arch}}'
```

Compare the digest, the architecture, the limits, the variables and the mounted volumes: a bind mount may be hiding what is in the image.
