# Docker use cases

## Inspect an unknown deployment

**Problem:** you inherit a server without documentation. The whole procedure only reads.

**1. What is running, and what starts by itself?**

```bash
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
docker inspect -f '{{.Name}} {{.HostConfig.RestartPolicy.Name}}' $(docker ps -aq)
docker compose ls -a
```

**2. Where do the files come from?** Compose leaves them in labels:

```bash
docker inspect -f '{{index .Config.Labels "com.docker.compose.project.config_files"}}' CONTAINER
```

**3. What configuration does it really have?** Show the names of the variables without their values, which can be secrets:

```bash
docker inspect CONTAINER | jq -r '.[0].Config.Env[] | split("=")[0]'
docker inspect CONTAINER | jq '.[0] | {cmd: .Config.Cmd, entrypoint: .Config.Entrypoint, user: .Config.User, memory: .HostConfig.Memory, privileged: .HostConfig.Privileged}'
```

**4. Where is the data?**

```bash
docker inspect -f '{{range .Mounts}}{{.Type}} {{.Name}} {{.Source}} -> {{.Destination}}{{"\n"}}{{end}}' CONTAINER
docker system df -v
```

Without mounts, the data is in the writable layer and will be lost when the container is recreated. Look at it with `docker diff`.

**5. Who talks to whom?**

```bash
docker network ls
docker network inspect -f '{{.Name}}: {{range .Containers}}{{.Name}} {{end}}' $(docker network ls -q)
sudo ss -ltnp
```

**6. Which exact version is it?**

```bash
docker inspect -f '{{.Config.Image}} {{.Image}}' CONTAINER
docker image inspect -f '{{json .RepoDigests}} {{.Created}}' IMAGE
```

**7. Is it healthy?**

```bash
docker stats --no-stream
docker logs --since 1h CONTAINER 2>&1 | tail -50
docker inspect -f '{{.RestartCount}} {{.State.OOMKilled}}' CONTAINER
```

Draw the result, note down the risks (root, `latest`, no limits, no backup, public ports) and **make a backup before the first change**.

## Reduce an image

```bash
docker history --format 'table {{.Size}}\t{{.CreatedBy}}' app:1.2.0
```

In order of impact: multi-stage, `slim` base, only production dependencies, `.dockerignore`, and cleaning in the same `RUN`.

## Private dependency during the build

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.13-slim
COPY requirements.txt .
RUN --mount=type=secret,id=pip_token,env=PIP_TOKEN \
    PIP_INDEX_URL="https://user:${PIP_TOKEN}@pypi.example.com/simple" \
    pip install --no-cache-dir -r requirements.txt
```

```bash
PIP_TOKEN=... docker buildx build --secret id=pip_token,env=PIP_TOKEN -t app .
```

The secret only exists during that `RUN`. Write it in the previous command only if your shell does not save the history, or read it with `read -rs`.

## Faster builds in CI

```bash
docker buildx build \
  --cache-from type=registry,ref=registry.example.com/app:cache \
  --cache-to type=registry,ref=registry.example.com/app:cache,mode=max \
  -t registry.example.com/app:1.2.0 --push .
```

`mode=max` also saves the intermediate stages. It needs a `docker-container` builder.

## Back up and restore a database

**Problem:** copying the files of a running database can produce an inconsistent copy. Use its own tool:

```bash
set -o pipefail
docker compose exec -T db pg_dump -U postgres -Fc app > app.dump
docker compose exec -T db pg_restore --list < app.dump > /dev/null && echo "readable"
```

A backup is not proven until it is restored in another database:

```bash
docker compose exec -T db createdb -U postgres restored
docker compose exec -T db pg_restore -U postgres -d restored --exit-on-error < app.dump
```

## Copy a volume

With the container stopped:

```bash
docker run --rm -v data:/from:ro -v "$PWD:/to" alpine:3.24 tar -C /from -czf /to/data.tar.gz .
docker volume create data-copy
docker run --rm -v data-copy:/to -v "$PWD:/from:ro" alpine:3.24 tar -C /to -xzf /from/data.tar.gz
```

## Update without surprises

```bash
docker compose images                         # write down the current version
docker compose pull app
docker compose up -d --no-deps --wait app
docker compose logs --since 2m app
```

To go back, restore the previous tag or digest and run `up` again. A database migration may prevent it: design them compatible with the previous version.

## Development environment

```yaml
services:
  app:
    build:
      context: .
      target: build
    develop:
      watch:
        - action: sync
          path: ./app
          target: /app/app
        - action: rebuild
          path: requirements.txt
```

```bash
docker compose up --watch
```

It synchronizes the code without the permission problems of bind mounts.
