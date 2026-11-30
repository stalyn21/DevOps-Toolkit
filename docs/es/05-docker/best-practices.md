# Buenas prácticas de Docker

## Dockerfile

| Haz | Por qué |
|---|---|
| Multi-stage | Los compiladores no llegan a producción |
| Dependencias antes que el código | Un cambio en el código no las reinstala |
| Lockfile e instalación exacta | La misma imagen mañana |
| `.dockerignore` que niega todo | Ni secretos ni `.git` entran al build |
| `USER` con UID numérico | Kubernetes puede comprobar que no es root |
| `CMD` en forma exec | La aplicación recibe `SIGTERM` |
| Actualizar e instalar en el mismo `RUN` | Evita una lista de paquetes vieja en la caché |
| Limpiar en el mismo `RUN` | En otro no reduce la imagen |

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

La versión completa está en [templates/docker/Dockerfile](../../../templates/docker/Dockerfile).

## Aplicación

- Una responsabilidad por contenedor.
- Configuración por el entorno, secretos por archivos.
- Logs a stdout y stderr, sin archivos dentro.
- Se cierra en orden al recibir `SIGTERM`.
- Reintenta conexiones: una dependencia puede reiniciarse en cualquier momento, y `depends_on` solo ayuda al arrancar.

## Compose

- `healthcheck` y `condition: service_healthy`, en vez de `sleep`.
- Puertos en `127.0.0.1`. Docker escribe sus propias reglas de firewall, y los puertos publicados pueden saltarse `ufw`.
- Una red interna para la capa de datos.
- Límites de memoria, CPU y procesos.
- Variables obligatorias con `${NOMBRE:?mensaje}`.
- Rotación de logs: el driver por defecto `json-file` crece sin límite.

Ejemplo completo: [templates/docker/compose.yml](../../../templates/docker/compose.yml).

## Healthcheck

Un buen healthcheck es rápido, local y no depende de otros servicios. Si comprueba la base de datos, un fallo de esta marca todas las aplicaciones a la vez. Docker por sí solo no reinicia un contenedor unhealthy: solo lo marca.

## Límites

Mide antes de elegirlos y deja un margen:

```bash
docker stats --no-stream --format 'table {{.Name}}\t{{.MemUsage}}\t{{.CPUPerc}}'
```

Superar la CPU ralentiza el contenedor, y superar la memoria mata un proceso. Comprueba que tu runtime respete el límite: las versiones antiguas miran la memoria del host.

## Etiquetas

Etiqueta con la versión y el commit, y nunca sobrescribas una publicada. Producción despliega por digest.

```bash
docker buildx build -t "registry.example.com/app:1.2.0" -t "registry.example.com/app:$(git rev-parse --short HEAD)" .
```
