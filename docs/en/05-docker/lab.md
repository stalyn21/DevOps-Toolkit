# Docker lab

## Environment

Practicing Docker inside a container would require a privileged one or mounting the socket, which is equivalent to root on your machine. That is why this lab uses **your own Docker**, with these limits:

- Everything it creates is called `toolkit-docker-...` and has its own labels.
- `./lab reset docker` only removes resources with that identity. The test checks that your containers, volumes and networks remain the same.
- Nothing is privileged and no ports are published.
- Base images and build cache stay, because other projects may share them.

Your solutions run on your machine: do not copy code that you do not understand. It requires `docker buildx` and Python 3.

```bash
./lab up docker
./labs/docker/exercise list
./labs/docker/exercise start big-image
```

Edit the files in `labs/docker/work/big-image` with your editor, and check:

```bash
./labs/docker/exercise check big-image
./labs/docker/exercise restart big-image   # discards your changes
```

## Exercises

| Exercise | Problem | Level |
|---|---|---|
| `big-image` | Hundreds of MB for a tiny program | Basic |
| `cache` | Each change reinstalls the dependencies | Basic |
| `data` | Data is lost when recreating | Basic |
| `signals` | It takes 10 seconds to stop | Intermediate |
| `startup` | It starts before its database | Intermediate |
| `network` | It cannot reach its database | Intermediate |
| `memory` | It never gets ready | Intermediate |
| `root` | It runs as root | Advanced |
| `secret` | A token stays in the image | Advanced |

The verification runs your solution and rejects the shortcuts: removing the memory limit, publishing the database or deleting the secret in another layer.

## Hints

<details>
<summary>big-image, cache</summary>

Compile in one stage and copy only the result. In `cache`, copy first what changes least.

</details>

<details>
<summary>signals</summary>

Which process is number 1? `docker top` shows it.

</details>

<details>
<summary>startup, network, data</summary>

`startup` needs a healthcheck **and** the condition. A service can be in several networks. The data of PostgreSQL 17 is in `/var/lib/postgresql/data`.

</details>

<details>
<summary>memory</summary>

`docker inspect -f '{{.State.OOMKilled}}'` and the limit. How much memory does it really need?

</details>

<details>
<summary>root, secret</summary>

In `root`, the application already allows choosing where to write. In `secret`, the file is in `/run/secrets/token` only during its `RUN`.

</details>

## Verify and clean up

```bash
./lab test docker
./lab reset docker
```

The test takes several minutes, solves every exercise with another prefix and does not touch your solutions. Do not create or delete other containers meanwhile, or its final comparison will fail. `reset` deletes your solutions.
