# Docker best practices

## Dockerfile

| Do | Why |
|---|---|
| Multi-stage | Compilers do not reach production |
| Dependencies before code | A change in the code does not reinstall them |
| Lockfile and exact installation | The same image tomorrow |
| `.dockerignore` that denies everything | Neither secrets nor `.git` enter the build |
| `USER` with a numeric UID | Kubernetes can verify that it is not root |
| `CMD` in exec form | The application receives `SIGTERM` |
| Update and install in the same `RUN` | Avoids a stale package list in the cache |
| Clean in the same `RUN` | In another one it does not reduce the image |

```dockerfile
FROM python:3.13-slim AS build
WORKDIR /app
RUN python -m venv /venv
ENV PATH=/venv/bin:$PATH
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.13-slim
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
COPY --from=build /venv /venv
WORKDIR /app
COPY app ./app
ENV PATH=/venv/bin:$PATH PYTHONUNBUFFERED=1
USER 10001
CMD ["python", "-m", "app"]
```

The complete version is in [templates/docker/Dockerfile](../../../templates/docker/Dockerfile).

## Application

- One responsibility per container.
- Configuration through the environment, secrets through files.
- Logs to stdout and stderr, without files inside.
- Closes in order when it receives `SIGTERM`.
- Retries connections: a dependency can restart at any time, and `depends_on` only helps at startup.

## Compose

- `healthcheck` and `condition: service_healthy`, instead of `sleep`.
- Ports on `127.0.0.1`. Docker writes its own firewall rules, and published ports can bypass `ufw`.
- One internal network per data layer.
- Limits of memory, CPU and processes.
- Required variables with `${NAME:?message}`.
- Log rotation: the default `json-file` driver grows without limit.

Complete example: [templates/docker/compose.yml](../../../templates/docker/compose.yml).

## Healthcheck

A good healthcheck is fast, local and does not depend on other services. If it checks the database, a failure of the database marks all the applications as unhealthy at the same time. Docker alone does not restart an unhealthy container: it only marks it.

## Limits

Measure before choosing them, and leave a margin:

```bash
docker stats --no-stream --format 'table {{.Name}}\t{{.MemUsage}}\t{{.CPUPerc}}'
```

Exceeding the CPU slows down the container, and exceeding the memory kills a process. Check that your runtime respects the limit: old versions look at the memory of the host.

## Tags

Tag with the version and the commit, and never overwrite a published one. Production deploys by digest.

```bash
docker buildx build -t "registry.example.com/app:1.2.0" -t "registry.example.com/app:$(git rev-parse --short HEAD)" .
```
