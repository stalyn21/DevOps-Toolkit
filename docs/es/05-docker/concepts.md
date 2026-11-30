# Conceptos de Docker

## Contenedor

Un contenedor es un proceso de Linux con restricciones. No es una máquina virtual: comparte el kernel del host.

| Mecanismo | Qué hace |
|---|---|
| Namespaces | Limitan lo que **ve**: procesos, red, archivos, usuarios |
| cgroups | Limitan lo que **usa**: memoria, CPU, procesos |
| Capabilities | Dividen el poder de root en partes |
| seccomp | Filtra llamadas al sistema |
| OverlayFS | Une las capas en un sistema de archivos |

## Imagen y capas

Una imagen es una lista de capas de solo lectura más metadatos. Cada contenedor añade una capa escribible, que desaparece al eliminarlo.

Las capas solo suman. **Borrar un archivo en una capa posterior lo oculta, pero sigue en la imagen.** Por eso un secreto borrado se puede recuperar, y limpiar en otro `RUN` no reduce el tamaño.

## Etiqueta y digest

| Referencia | Cambia | Úsala para |
|---|---|---|
| `postgres` o `postgres:latest` | Sin aviso | Nunca en producción |
| `postgres:17-alpine` | Recibe parches | Desarrollo |
| `postgres:17.6-alpine@sha256:...` | Nunca | Producción, con actualizaciones automáticas |

`latest` no significa "la más nueva": es el nombre por defecto cuando no escribes una etiqueta.

## Proceso 1 y señales

`docker stop` envía `SIGTERM` al proceso 1, espera 10 segundos y luego envía `SIGKILL`. El proceso 1 tiene dos particularidades:

1. Sin un manejador propio, **ignora** `SIGTERM`.
2. Debe recoger los procesos hijos terminados, o se acumulan como zombis.

| Forma | Proceso 1 |
|---|---|
| `CMD ["app"]` | `app`, recibe las señales |
| `CMD app; other` | `sh`, que no las reenvía |
| Script que termina con `exec app` | `app` |
| `init: true` | Un init mínimo que reenvía y recoge |

## Almacenamiento

| Tipo | Lo administra | Úsalo para |
|---|---|---|
| Volumen con nombre | Docker | Bases de datos y datos persistentes |
| Volumen anónimo | Docker, sin nombre | Evítalo: difícil de reencontrar |
| Bind mount | Tú | Código en desarrollo, configuración |
| tmpfs | Memoria | Archivos temporales |

## Redes

| Tipo | Comportamiento |
|---|---|
| `bridge` propia | Los contenedores se encuentran por nombre. La habitual |
| `bridge` por defecto | Sin resolución de nombres. Evítala |
| `internal` | Sin salida al exterior |
| `host` | Sin aislamiento de red |
| `none` | Sin red |

`EXPOSE` solo documenta. Lo que abre un puerto es `-p` o `ports`.
