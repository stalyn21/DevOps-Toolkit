# Docker

Docker packages an application with everything it needs and runs it isolated from the rest. The same image goes from your machine to production.

1. [Concepts](concepts.md): images, layers, containers, networks and volumes
2. [Architecture](architecture.md): components, builds, networks and when not to use it
3. [Commands](commands.md): reference for daily work
4. [Best practices](best-practices.md): Dockerfile, Compose and operation
5. [Use cases](use-cases.md): inspect a deployment, small images, backups
6. [Troubleshooting](troubleshooting.md): from the error to the solution
7. [Security](security.md): hardening, secrets and supply chain
8. [Lab](lab.md): nine broken projects to repair

Files ready to copy: [templates/docker](../../../templates/docker).

## Quick decisions

| Question | Answer |
|---|---|
| Which base image? | Official, `slim`, with a fixed version |
| `CMD` or `ENTRYPOINT`? | `CMD` in exec form. `ENTRYPOINT` if it always runs the same program |
| `COPY` or `ADD`? | `COPY` |
| Where does data go? | Named volume |
| A secret during the build? | `RUN --mount=type=secret`, never `ARG` |
| Publish a port? | `127.0.0.1:8000:8000` unless it must be public |
| Mount the Docker socket? | No: it is equivalent to root on the host |
