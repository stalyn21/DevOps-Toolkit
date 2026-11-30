# Docker concepts

## Container

A container is a Linux process with restrictions. It is not a virtual machine: it shares the kernel of the host.

| Mechanism | What it does |
|---|---|
| Namespaces | Limit what it **sees**: processes, network, files, users |
| cgroups | Limit what it **uses**: memory, CPU, processes |
| Capabilities | Split root's power into parts |
| seccomp | Filters system calls |
| OverlayFS | Joins the layers into one file system |

## Image and layers

An image is a list of read-only layers plus metadata. Each container adds a writable layer, which disappears when it is removed.

Layers only add. **Deleting a file in a later layer hides it, but it is still in the image.** That is why a deleted secret can be recovered, and cleaning in another `RUN` does not reduce the size.

## Tag and digest

| Reference | Changes | Use it for |
|---|---|---|
| `postgres` or `postgres:latest` | Without warning | Never in production |
| `postgres:17-alpine` | Receives patches | Development |
| `postgres:17.6-alpine@sha256:...` | Never | Production, with automatic updates |

`latest` does not mean "the newest": it is the default name when you do not write a tag.

## Process 1 and signals

`docker stop` sends `SIGTERM` to process 1, waits 10 seconds and then sends `SIGKILL`. Process 1 has two particularities:

1. Without its own handler, it **ignores** `SIGTERM`.
2. It must collect finished child processes, or they accumulate as zombies.

| Form | Process 1 |
|---|---|
| `CMD ["app"]` | `app`, receives the signals |
| `CMD app; other` | `sh`, which does not forward them |
| Script that ends with `exec app` | `app` |
| `init: true` | A tiny init that forwards and collects |

## Storage

| Type | Managed by | Use it for |
|---|---|---|
| Named volume | Docker | Databases and persistent data |
| Anonymous volume | Docker, without a name | Avoid: hard to find again |
| Bind mount | You | Code in development, configuration |
| tmpfs | Memory | Temporary files |

## Networks

| Type | Behavior |
|---|---|
| User-defined `bridge` | Containers find each other by name. The usual one |
| Default `bridge` | No name resolution. Avoid |
| `internal` | No access to the outside |
| `host` | No network isolation |
| `none` | No network |

`EXPOSE` only documents. What opens a port is `-p` or `ports`.
