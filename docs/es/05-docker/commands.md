# Comandos de Docker

## Ejecutar

```bash
docker run --rm -it debian:13-slim bash
docker run -d --name web -p 127.0.0.1:8080:80 nginx:1.29-alpine
docker run --rm -v "$PWD:/work:ro" -w /work python:3.13-slim python script.py
docker run --rm --env-file .env IMAGE
docker run -d --memory 256m --cpus 1 --pids-limit 100 IMAGE
docker run --rm --entrypoint sh -it IMAGE
```

## Ver

```bash
docker ps -a
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
docker stats --no-stream
docker top web
docker port web
docker diff web                        # archivos cambiados desde su creación
docker events --since 10m --until 0s
```

## Logs

```bash
docker logs --tail 100 -f web
docker logs --since 15m --timestamps web
docker logs web 2>&1 | grep -i error   # incluye stderr
```

## Inspeccionar

```bash
docker inspect web
docker inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}' web
docker inspect -f '{{json .Mounts}}' web | jq
docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{$v.IPAddress}}{{"\n"}}{{end}}' web
docker inspect -f '{{json .State.Health}}' web | jq
docker inspect -f '{{.Config.Image}} {{.Image}}' web
```

## Entrar

```bash
docker exec -it web sh
docker exec -u 0 -it web sh            # como root, solo para diagnosticar
docker run --rm -it --network container:web --pid container:web nicolaka/netshoot
docker cp web:/etc/nginx/nginx.conf .
```

El tercero lleva herramientas de diagnóstico a un contenedor sin shell.

## Construir

```bash
docker buildx build -t app:1.2.0 .
docker buildx build --target build -t app:build .
docker buildx build --secret id=token,src=token.txt -t app .
docker buildx build --progress=plain --no-cache -t app .
docker buildx build --check .
docker buildx build --platform linux/amd64,linux/arm64 -t registry.example.com/app:1.2.0 --push .
docker buildx build --sbom=true --provenance=mode=max -t registry.example.com/app:1.2.0 --push .
```

Los builds multiplataforma y las attestations necesitan un builder de tipo `docker-container` o el almacén de imágenes de containerd:

```bash
docker buildx create --name multi --driver docker-container --use
```

## Imágenes

```bash
docker image ls
docker history --no-trunc app:1.2.0
docker image inspect -f '{{.Size}} {{.Config.User}}' app:1.2.0
docker buildx imagetools inspect postgres:17-alpine   # digest y plataformas, sin descargar
docker save app:1.2.0 | gzip > app.tar.gz
docker load < app.tar.gz
```

## Volúmenes y redes

```bash
docker volume ls
docker volume inspect data
docker ps -a --filter volume=data      # quién lo usa
docker network ls
docker network inspect front
docker network connect back api
```

## Compose

```bash
docker compose config                  # configuración final, con variables
docker compose up -d --build --wait
docker compose ps -a
docker compose logs -f --tail 50 app
docker compose exec app sh
docker compose run --rm app python manage.py migrate
docker compose up -d --no-deps app     # actualizar un solo servicio
docker compose down                    # conserva los volúmenes
docker compose watch
```

> [!WARNING]
> `docker compose down -v` borra los volúmenes del proyecto, es decir, las bases de datos.

## Limpiar

```bash
docker system df -v                    # mirar antes de borrar
docker container prune --filter until=24h
docker image prune                     # solo imágenes sin etiqueta
docker builder prune --filter until=168h
docker volume ls --filter dangling=true
```

> [!WARNING]
> Un volumen *dangling* solo significa que ningún contenedor lo usa **ahora**: puede ser la base de un proyecto detenido. Borra los volúmenes uno a uno, tras inspeccionarlos. Evita `docker system prune -a --volumes`.
