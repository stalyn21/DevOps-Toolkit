# Docker commands

## Run

```bash
docker run --rm -it debian:13-slim bash
docker run -d --name web -p 127.0.0.1:8080:80 nginx:1.29-alpine
docker run --rm -v "$PWD:/work:ro" -w /work python:3.13-slim python script.py
docker run --rm --env-file .env IMAGE
docker run -d --memory 256m --cpus 1 --pids-limit 100 IMAGE
docker run --rm --entrypoint sh -it IMAGE
```

## View

```bash
docker ps -a
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
docker stats --no-stream
docker top web
docker port web
docker diff web                        # files changed since it was created
docker events --since 10m --until 0s
```

## Logs

```bash
docker logs --tail 100 -f web
docker logs --since 15m --timestamps web
docker logs web 2>&1 | grep -i error   # includes stderr
```

## Inspect

```bash
docker inspect web
docker inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' web
docker inspect -f '{{json .Mounts}}' web | jq
docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{$v.IPAddress}}{{"\n"}}{{end}}' web
docker inspect -f '{{json .State.Health}}' web | jq
docker inspect -f '{{.Config.Image}} {{.Image}}' web
```

## Enter

```bash
docker exec -it web sh
docker exec -u 0 -it web sh            # as root, only to diagnose
docker run --rm -it --network container:web --pid container:web nicolaka/netshoot
docker cp web:/etc/nginx/nginx.conf .
```

The third one brings diagnostic tools to a container that has no shell.

## Build

```bash
docker buildx build -t app:1.2.0 .
docker buildx build --target build -t app:build .
docker buildx build --secret id=token,src=token.txt -t app .
docker buildx build --progress=plain --no-cache -t app .
docker buildx build --check .
docker buildx build --platform linux/amd64,linux/arm64 -t registry.example.com/app:1.2.0 --push .
docker buildx build --sbom=true --provenance=mode=max -t registry.example.com/app:1.2.0 --push .
```

Multi-platform builds and attestations need a builder of type `docker-container` or the containerd image store:

```bash
docker buildx create --name multi --driver docker-container --use
```

## Images

```bash
docker image ls
docker history --no-trunc app:1.2.0
docker image inspect -f '{{.Size}} {{.Config.User}}' app:1.2.0
docker buildx imagetools inspect postgres:17-alpine   # digest and platforms, without downloading
docker save app:1.2.0 | gzip > app.tar.gz
docker load < app.tar.gz
```

## Volumes and networks

```bash
docker volume ls
docker volume inspect data
docker ps -a --filter volume=data      # who uses it
docker network ls
docker network inspect front
docker network connect back api
```

## Compose

```bash
docker compose config                  # final configuration, with variables
docker compose up -d --build --wait
docker compose ps -a
docker compose logs -f --tail 50 app
docker compose exec app sh
docker compose run --rm app python manage.py migrate
docker compose up -d --no-deps app     # update a single service
docker compose down                    # keeps the volumes
docker compose watch
```

> [!WARNING]
> `docker compose down -v` deletes the volumes of the project, that is, the databases.

## Clean

```bash
docker system df -v                    # look before deleting
docker container prune --filter until=24h
docker image prune                     # only images without a tag
docker builder prune --filter until=168h
docker volume ls --filter dangling=true
```

> [!WARNING]
> A *dangling* volume only means that no container uses it **now**: it can be the database of a stopped project. Delete volumes one by one, after inspecting them. Avoid `docker system prune -a --volumes`.
