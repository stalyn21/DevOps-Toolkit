# Arquitectura de Docker

## Componentes

```mermaid
flowchart LR
  CLI[docker CLI] -->|API, socket| D[dockerd]
  CLI -->|buildx| BK[BuildKit]
D --> C[containerd] --> R[runc] --> P[Proceso]
  D <-->|pull / push| REG[(Registry)]
```

`runc` crea el contenedor y termina. `containerd` lo supervisa. Quien pueda escribir en el socket puede crear un contenedor con el disco del host montado, es decir, ser root.

## Build

```mermaid
flowchart LR
F[Dockerfile] --> B[BuildKit]
CTX[Contexto filtrado por .dockerignore] --> B
SEC[Secretos de build] -.->|no se guardan| B
  CACHE[(Cache)] <--> B
B --> I[Imagen]
B --> SB[SBOM y procedencia]
```

Cada instrucción tiene una clave de caché: su texto, la capa anterior y, en `COPY`, el contenido de los archivos. Cuando una cambia, **todas las siguientes se vuelven a ejecutar**. Por eso, lo que menos cambia va primero.

## Multi-stage

```mermaid
flowchart LR
  subgraph build
SDK[Compilador y dependencias] --> BIN[Artefacto]
  end
  subgraph final
BASE[Base mínima] --> OUT[Imagen]
  end
  BIN -->|COPY --from=build| OUT
```

Solo se publica la última etapa. BuildKit ni siquiera construye las etapas que nadie usa.

## Imágenes base

| Base | Tamaño | Shell | libc | Elígela cuando |
|---|---|---|---|---|
| `debian:slim` | Medio | Sí | glibc | Por defecto: compatible y fácil de diagnosticar |
| `alpine` | Pequeño | Sí | musl | Importa el tamaño y tus dependencias admiten musl |
| distroless | Pequeño | No | glibc | Producción con buena observabilidad |
| `scratch` | Nada | No | Ninguna | Binarios estáticos |

## Red de una aplicación

```mermaid
flowchart LR
I[Internet] --> PX[Proxy]
  subgraph front
    PX --> API
  end
subgraph back, interna
API --> DB[(Base de datos)]
  end
```

Solo el proxy publica puertos. La base de datos no tiene ruta hacia ni desde el exterior.

## Cuándo no usarlo

| Situación | Mejor |
|---|---|
| Ejecutar código de desconocidos | Máquina virtual, gVisor o Kata |
| Alta disponibilidad entre máquinas | Kubernetes o un servicio administrado |
| Una base crítica sin equipo que la opere | Servicio administrado |
| Un solo binario en un solo servidor | Un servicio de systemd |

Compose es excelente para desarrollo, CI y despliegues pequeños en una máquina. No mueve los contenedores si esa máquina falla.
