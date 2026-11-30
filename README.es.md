# DevOps Toolkit

[![CI](https://github.com/stalyn21/DevOps-Toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/stalyn21/DevOps-Toolkit/actions/workflows/ci.yml)
[![Licencia: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**[English version](README.md)**

Un manual práctico de DevOps con laboratorios que puedes ejecutar. Los comportamientos principales de cada laboratorio se comprueban automáticamente.

## Temas

| Tema | Guía | Laboratorio | Estado |
|---|---|---|---|
| Linux y shell | [Leer](docs/es/01-linux-shell/README.md) | `./lab up linux` | Completo |
| SSH | [Leer](docs/es/02-ssh/README.md) | `./lab up ssh` | Completo |
| Git | [Leer](docs/es/03-git/README.md) | `./lab up git` | Completo |
| GitHub | [Leer](docs/es/04-github/README.md) | `./lab up github` | Completo |
| Docker | [Leer](docs/es/05-docker/README.md) | `./lab up docker` | Completo |
| Kubernetes y Helm | | | Planificado |
| Prometheus y Grafana | | | Planificado |
| Logs y trazas | | | Planificado |
| Seguridad y operaciones | | | Planificado |

Todas las guías tienen las mismas páginas: conceptos, arquitectura, comandos, buenas prácticas, casos de uso, diagnóstico, seguridad y laboratorio.

## Laboratorios

Requiere Docker con Compose, y Bash. Levanta solo lo que quieras practicar, o todo:

```bash
./lab list
./lab up ssh          # un solo laboratorio
./lab up linux ssh    # varios
./lab up              # el stack completo
```

Trabajar con un laboratorio:

```bash
./lab shell ssh       # abrir una terminal dentro
./lab test ssh        # ejecutar sus comprobaciones
./lab logs ssh        # ver qué pasó
./lab down ssh        # detenerlo, conservando tu trabajo
./lab reset ssh       # eliminarlo, incluido tu trabajo
```

Cada laboratorio es independiente, con su propia red y volúmenes, y no publica puertos salvo que su guía lo indique. El de Docker es la excepción: sus ejercicios corren en tu propio Docker, con el prefijo `toolkit-docker`.

## Estructura

```
├── lab                 lanzador de laboratorios
├── docs/en, docs/es    las mismas páginas en ambos idiomas
├── labs/               una carpeta por laboratorio
├── templates/          archivos listos para copiar
└── scripts/            comprobaciones de la documentación
```

## Controles de calidad

```bash
python3 scripts/check_docs.py
python3 -m unittest discover -s scripts
./lab test
```

Ambos idiomas deben tener las mismas páginas, secciones y comandos; los enlaces deben existir y los ejemplos de shell deben ser válidos.

## Licencia

[MIT](LICENSE)
