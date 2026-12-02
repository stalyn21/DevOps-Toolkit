# Casos de uso de Docker

## Inspeccionar un deploy desconocido

**Problema:** heredas un servidor sin documentación. Todo el procedimiento es de solo lectura.

**1. ¿Qué está corriendo y qué arranca solo?**

```bash
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
docker inspect -f '{{.Name}} {{.HostConfig.RestartPolicy.Name}}' $(docker ps -aq)
docker compose ls -a
```

**2. ¿De dónde salen los archivos?** Compose los deja en etiquetas:

```bash
docker inspect -f '{{index .Config.Labels "com.docker.compose.project.config_files"}}' CONTAINER
```

**3. ¿Qué configuración tiene en realidad?** Muestra los nombres de las variables sin sus valores, que pueden ser secretos:

```bash
docker inspect CONTAINER | jq -r '.[0].Config.Env[] | split("=")[0]'
docker inspect CONTAINER | jq '.[0] | {cmd: .Config.Cmd, entrypoint: .Config.Entrypoint, user: .Config.User, memory: .HostConfig.Memory, privileged: .HostConfig.Privileged}'
```

**4. ¿Dónde están los datos?**

```bash
docker inspect -f '{{range .Mounts}}{{.Type}} {{.Name}} {{.Source}} -> {{.Destination}}{{"\n"}}{{end}}' CONTAINER
docker system df -v
```

Sin montajes, los datos están en la capa escribible y se perderán al recrear el contenedor. Míralos con `docker diff`.

**5. ¿Quién habla con quién?**

```bash
docker network ls
docker network inspect -f '{{.Name}}: {{range .Containers}}{{.Name}} {{end}}' $(docker network ls -q)
sudo ss -ltnp
```

**6. ¿Qué versión exacta es?**

```bash
docker inspect -f '{{.Config.Image}} {{.Image}}' CONTAINER
docker image inspect -f '{{json .RepoDigests}} {{.Created}}' IMAGE
```

**7. ¿Está sano?**

```bash
docker stats --no-stream
docker logs --since 1h CONTAINER 2>&1 | tail -50
docker inspect -f '{{.RestartCount}} {{.State.OOMKilled}}' CONTAINER
```

Dibuja el resultado, anota los riesgos (root, `latest`, sin límites, sin respaldo, puertos públicos) y **haz un respaldo antes del primer cambio**.

## Reducir una imagen

```bash
docker history --format 'table {{.Size}}\t{{.CreatedBy}}' app:1.2.0
```

Por orden de impacto: multi-stage, base `slim`, solo dependencias de producción, `.dockerignore` y limpiar en el mismo `RUN`.

## Dependencia privada durante el build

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

El secreto solo existe durante ese `RUN`. Escríbelo en el comando anterior solo si tu shell no guarda el historial, o léelo con `read -rs`.

## Builds más rápidos en CI

```bash
docker buildx build \
  --cache-from type=registry,ref=registry.example.com/app:cache \
  --cache-to type=registry,ref=registry.example.com/app:cache,mode=max \
  -t registry.example.com/app:1.2.0 --push .
```

`mode=max` guarda también las etapas intermedias. Necesita un builder `docker-container`.

## Respaldar y restaurar una base de datos

**Problema:** copiar los archivos de una base en marcha puede producir una copia inconsistente. Usa su propia herramienta:

```bash
set -o pipefail
docker compose exec -T db pg_dump -U postgres -Fc app > app.dump
docker compose exec -T db pg_restore --list < app.dump > /dev/null && echo "readable"
```

Un respaldo no está comprobado hasta restaurarlo en otra base:

```bash
docker compose exec -T db createdb -U postgres restored
docker compose exec -T db pg_restore -U postgres -d restored --exit-on-error < app.dump
```

## Copiar un volumen

Con el contenedor detenido:

```bash
docker run --rm -v data:/from:ro -v "$PWD:/to" alpine:3.24 tar -C /from -czf /to/data.tar.gz .
docker volume create data-copy
docker run --rm -v data-copy:/to -v "$PWD:/from:ro" alpine:3.24 tar -C /to -xzf /from/data.tar.gz
```

## Actualizar sin sorpresas

```bash
docker compose images                         # anotar la versión actual
docker compose pull app
docker compose up -d --no-deps --wait app
docker compose logs --since 2m app
```

Para volver, restaura la etiqueta o digest anterior y ejecuta `up` otra vez. Una migración de base de datos puede impedirlo: diséñalas compatibles con la versión anterior.

## Entorno de desarrollo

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

Sincroniza el código sin los problemas de permisos de los bind mounts.
