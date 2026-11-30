# Seguridad de Docker

## Amenazas y controles

| Amenaza | Control principal |
|---|---|
| Escape al host | Sin root, sin capabilities, kernel actualizado |
| Acceso al socket | No montarlo, modo rootless |
| Secreto en la imagen | Secretos de build |
| Imagen maliciosa o vulnerable | Fuentes oficiales, digest, escaneo |
| Movimiento lateral | Redes separadas |
| Agotamiento de recursos | Límites de memoria, CPU y procesos |
| Exposición accidental | Puertos en `127.0.0.1` |

## Privilegios mínimos

```bash
docker run --rm \
  --user 10001:10001 \
  --read-only --tmpfs /tmp \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --memory 256m --pids-limit 100 \
  --network back \
  IMAGE
```

Empieza con todo cerrado y abre solo lo que falle. Para saber qué capability necesita, lee el error: `NET_BIND_SERVICE` para puertos menores a 1024, `CHOWN`, `SETUID` y `SETGID` para servidores que cambian de usuario.

## Qué entrega el control del host

| Opción | Por qué |
|---|---|
| `--privileged` | Elimina casi todas las restricciones |
| `-v /var/run/docker.sock:...` | Puede crear un contenedor privilegiado. `:ro` no lo impide |
| `-v /:/host` | Lee y escribe todo el disco |
| `--pid host` con `SYS_PTRACE` | Lee la memoria de otros procesos |
| `--cap-add SYS_ADMIN` | Demasiado amplia: cercana a privilegiado |
| API en TCP sin TLS | Root remoto sin contraseña |

## Secretos

| Lugar | Se filtra por |
|---|---|
| `ARG` | Historial y procedencia de la imagen |
| `ENV` en el Dockerfile | Metadatos de la imagen |
| `COPY` y luego `rm` | La capa anterior |
| Variable de entorno en ejecución | `docker inspect`, procesos hijos, reportes de error |
| Archivo en `/run/secrets` | Solo quien pueda leer ese archivo |

```bash
docker history --no-trunc IMAGE | grep -iE 'token|password|secret'
docker inspect -f '{{json .Config.Env}}' IMAGE
```

Si una imagen publicada contiene un secreto, rótalo primero. Borrar la etiqueta no borra las copias.

## Escaneo

```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 app:1.2.0
trivy image --scanners secret,misconfig app:1.2.0
trivy config .
hadolint Dockerfile
```

Un escáner lista vulnerabilidades conocidas, no si te afectan. Prioriza por exposición y explotación, y reconstruye con regularidad: una imagen no cambia, pero lo que se sabe de ella sí.

## Cadena de suministro

```bash
docker buildx build --sbom=true --provenance=mode=max -t registry.example.com/app:1.2.0 --push .
docker buildx imagetools inspect registry.example.com/app:1.2.0 --format '{{json .SBOM}}'
cosign sign registry.example.com/app@sha256:DIGEST
cosign verify --certificate-identity-regexp '^https://github.com/OWNER/REPO/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  registry.example.com/app@sha256:DIGEST
```

El SBOM dice qué contiene, la procedencia cómo se construyó y la firma quién la publicó. Solo protegen si alguien los verifica antes de desplegar. Firma el digest, nunca una etiqueta.

## Rootless y user namespaces

| | Rootless | `userns-remap` |
|---|---|---|
| Daemon | Sin root | Con root |
| Root en el contenedor | Tu usuario, sin privilegios | Usuario sin privilegios |
| Limitaciones | Puertos bajos, algunas redes y drivers | Permisos de volúmenes existentes |

```bash
dockerd-rootless-setuptool.sh install
docker context use rootless
```

## Incidente: un contenedor comprometido

1. **Aísla sin destruir la evidencia:**

```bash
docker network disconnect front CONTAINER
docker pause CONTAINER
```

2. **Preserva:**

```bash
docker inspect CONTAINER > inspect.json
docker logs --timestamps CONTAINER > container.log 2>&1
docker diff CONTAINER > diff.txt
docker commit --pause=false CONTAINER evidence:incident-1
```

Protege esos archivos: pueden contener secretos.

3. **Rota** todo lo que el contenedor podía leer.
4. **Evalúa el host:** si tenía el socket, `--privileged` o montajes del disco, considéralo comprometido también.
5. **Reconstruye** desde una fuente confiable. No repares el contenedor.
