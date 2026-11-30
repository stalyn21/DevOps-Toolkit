# Docker architecture

## Components

```mermaid
flowchart LR
  CLI[docker CLI] -->|API, socket| D[dockerd]
  CLI -->|buildx| BK[BuildKit]
  D --> C[containerd] --> R[runc] --> P[Process]
  D <-->|pull / push| REG[(Registry)]
```

`runc` creates the container and ends. `containerd` supervises it. Whoever can write to the socket can create a container with the host's disk mounted, that is, be root.

## Build

```mermaid
flowchart LR
  F[Dockerfile] --> B[BuildKit]
  CTX[Context filtered by .dockerignore] --> B
  SEC[Build secrets] -.->|not stored| B
  CACHE[(Cache)] <--> B
  B --> I[Image] 
  B --> SB[SBOM and provenance]
```

Each instruction has a cache key: its text, the previous layer and, in `COPY`, the content of the files. When one changes, **all the following ones are executed again**. Therefore: what changes least goes first.

## Multi-stage

```mermaid
flowchart LR
  subgraph build
    SDK[Compiler and dependencies] --> BIN[Artifact]
  end
  subgraph final
    BASE[Minimal base] --> OUT[Image]
  end
  BIN -->|COPY --from=build| OUT
```

Only the last stage is published. BuildKit does not even build the stages that nobody uses.

## Base images

| Base | Size | Shell | libc | Choose it when |
|---|---|---|---|---|
| `debian:slim` | Medium | Yes | glibc | Default: compatible and easy to diagnose |
| `alpine` | Small | Yes | musl | Size matters and your dependencies support musl |
| distroless | Small | No | glibc | Production with good observability |
| `scratch` | Nothing | No | None | Static binaries |

## Network of an application

```mermaid
flowchart LR
  I[Internet] --> PX[Proxy]
  subgraph front
    PX --> API
  end
  subgraph back, internal
    API --> DB[(Database)]
  end
```

Only the proxy publishes ports. The database has no route to or from the outside.

## When not to use it

| Situation | Better |
|---|---|
| Run code from strangers | Virtual machine, gVisor or Kata |
| High availability across machines | Kubernetes or a managed service |
| A critical database without a team to operate it | Managed service |
| A single binary on a single server | A systemd service |

Compose is excellent for development, CI and small deployments on one machine. It does not move containers if that machine fails.
