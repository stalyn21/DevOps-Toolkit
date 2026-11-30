# Docker security

## Threats and controls

| Threat | Main control |
|---|---|
| Escape to the host | Non-root, no capabilities, updated kernel |
| Socket access | Do not mount it, rootless mode |
| Secret in the image | Build secrets |
| Malicious or vulnerable image | Official sources, digest, scanning |
| Lateral movement | Separate networks |
| Resource exhaustion | Limits of memory, CPU and processes |
| Accidental exposure | Ports on `127.0.0.1` |

## Minimum privileges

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

Start with everything closed and open only what fails. To find out which capability it needs, read the error: `NET_BIND_SERVICE` for ports below 1024, `CHOWN`, `SETUID` and `SETGID` for servers that change user.

## What gives control of the host

| Option | Why |
|---|---|
| `--privileged` | Removes almost every restriction |
| `-v /var/run/docker.sock:...` | It can create a privileged container. `:ro` does not prevent it |
| `-v /:/host` | Reads and writes the whole disk |
| `--pid host` with `SYS_PTRACE` | Reads the memory of other processes |
| `--cap-add SYS_ADMIN` | Too broad: close to privileged |
| API on TCP without TLS | Remote root without a password |

## Secrets

| Place | Leaks through |
|---|---|
| `ARG` | History and provenance of the image |
| `ENV` in the Dockerfile | Image metadata |
| `COPY` and then `rm` | The previous layer |
| Environment variable at runtime | `docker inspect`, child processes, error reports |
| File in `/run/secrets` | Only whoever can read that file |

```bash
docker history --no-trunc IMAGE | grep -iE 'token|password|secret'
docker inspect -f '{{json .Config.Env}}' IMAGE
```

If a published image contains a secret, rotate it first. Deleting the tag does not delete the copies.

## Scanning

```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 app:1.2.0
trivy image --scanners secret,misconfig app:1.2.0
trivy config .
hadolint Dockerfile
```

A scanner lists known vulnerabilities, not whether you are affected. Prioritize by exposure and exploitation, and rebuild regularly: an image does not change, but what is known about it does.

## Supply chain

```bash
docker buildx build --sbom=true --provenance=mode=max -t registry.example.com/app:1.2.0 --push .
docker buildx imagetools inspect registry.example.com/app:1.2.0 --format '{{json .SBOM}}'
cosign sign registry.example.com/app@sha256:DIGEST
cosign verify --certificate-identity-regexp '^https://github.com/OWNER/REPO/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  registry.example.com/app@sha256:DIGEST
```

The SBOM says what it contains, the provenance how it was built and the signature who published it. They only protect if someone verifies them before deploying. Sign the digest, never a tag.

## Rootless and user namespaces

| | Rootless | `userns-remap` |
|---|---|---|
| Daemon | Without root | With root |
| Root in the container | Your user, without privileges | Unprivileged user |
| Limitations | Low ports, some networks and drivers | Permissions of existing volumes |

```bash
dockerd-rootless-setuptool.sh install
docker context use rootless
```

## Incident: a compromised container

1. **Isolate without destroying the evidence:**

```bash
docker network disconnect front CONTAINER
docker pause CONTAINER
```

2. **Preserve:**

```bash
docker inspect CONTAINER > inspect.json
docker logs --timestamps CONTAINER > container.log 2>&1
docker diff CONTAINER > diff.txt
docker commit --pause=false CONTAINER evidence:incident-1
```

Protect those files: they can contain secrets.

3. **Rotate** everything the container could read.
4. **Assess the host:** if it had the socket, `--privileged` or disk mounts, consider it compromised too.
5. **Rebuild** from a trusted source. Do not repair the container.
