# DevOps Toolkit

[![CI](https://github.com/stalyn21/DevOps-Toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/stalyn21/DevOps-Toolkit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**[Versión en español](README.es.md)** · **[Read it online](https://stalyn21.github.io/DevOps-Toolkit/en/)**

A practical DevOps handbook with labs you can run. The main behaviors of each lab are checked automatically.

## Topics

| Topic | Guide | Lab | Status |
|---|---|---|---|
| Linux and shell | [Read](docs/en/01-linux-shell/README.md) | `./lab up linux` | Complete |
| SSH | [Read](docs/en/02-ssh/README.md) | `./lab up ssh` | Complete |
| Git | [Read](docs/en/03-git/README.md) | `./lab up git` | Complete |
| GitHub | [Read](docs/en/04-github/README.md) | `./lab up github` | Complete |
| Docker | [Read](docs/en/05-docker/README.md) | `./lab up docker` | Complete |
| Kubernetes and Helm | [Read](docs/en/06-kubernetes/README.md) | `./lab up kubernetes` | Complete |
| Prometheus and Grafana | [Read](docs/en/07-prometheus-grafana/README.md) | `./lab up prometheus grafana` | Complete |
| Logs and traces | [Read](docs/en/08-logs-traces/README.md) | `./lab up logs traces` | Complete |
| Security | [Read](docs/en/09-security/README.md) | `./lab up security` | Complete |
| Operations | [Read](docs/en/10-operations/README.md) | `./lab up operations` | Complete |

Every guide has the same pages: concepts, architecture, commands, best practices, use cases, troubleshooting, security and lab.

## Labs

Requires Docker with Compose, and Bash. Start only what you want to practice, or everything:

```bash
./lab list
./lab up ssh          # a single lab
./lab up linux ssh    # several
./lab up              # the full stack
```

Work with a lab:

```bash
./lab shell ssh       # open a shell inside
./lab test ssh        # run its checks
./lab logs ssh        # see what happened
./lab down ssh        # stop it, keeping your work
./lab reset ssh       # delete it, including your work
```

Each lab is independent, with its own network and volumes, and publishes no ports unless its guide says so. There are two exceptions: the exercises of the Docker lab run in your own Docker, with the prefix `toolkit-docker`, and the Kubernetes lab creates a kind cluster, whose node is a privileged container. Without names, `./lab up` skips the labs whose tools are not installed.

## Structure

```
├── lab                 lab launcher
├── docs/en, docs/es    the same pages in both languages
├── labs/               one folder per lab
├── templates/          files ready to copy
├── website/            the site, built from docs/
└── scripts/            documentation and version checks
```

## Quality checks

```bash
python3 scripts/check_docs.py
python3 -m unittest discover -s scripts
python3 scripts/versions.py            # each pinned version is the same everywhere
python3 scripts/versions.py outdated   # newer versions published
./lab test
```

Both languages must have the same pages, headings and commands, links must resolve and shell examples must parse. Every image, tool, package and action has a fixed version, the same in every file that uses it; once a month, a workflow reports the ones that have a newer release.

## License

[MIT](LICENSE)
