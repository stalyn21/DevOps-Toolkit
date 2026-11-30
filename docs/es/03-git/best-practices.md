# Buenas prácticas de Git

## Commits

| Haz | Por qué |
|---|---|
| Una idea por commit | Se puede revisar, revertir y bisecar por sí solo |
| Cada commit compila y pasa los tests | `git bisect` se vuelve fiable |
| Explica el **porqué** en el mensaje | El diff ya muestra el qué |
| Separa refactors de cambios de comportamiento | La revisión encuentra lo importante |
| Revisa con `git diff --staged` | Evita secretos y restos |

## Mensajes

```text
fix(payments): reject duplicated webhooks

The provider retries after 5 seconds, and the second delivery
created another charge. The event id is now unique.

Refs: #123
```

Asunto de unos 50 caracteres, en imperativo, seguido de una línea vacía. [Conventional Commits](https://www.conventionalcommits.org/) permite generar versiones y changelogs:

| Tipo | Uso | Versión |
|---|---|---|
| `feat` | Comportamiento nuevo | Menor |
| `fix` | Corrección | Parche |
| `feat!` o `BREAKING CHANGE:` | Cambio incompatible | Mayor |
| `docs`, `test`, `refactor`, `ci`, `chore` | No afecta a los usuarios | Ninguna |

## Ramas

- Que sean cortas: horas o pocos días.
- Actualiza tu rama a menudo con `git pull --rebase` si solo la usas tú.
- Protege `main`: pull request, comprobaciones y sin push forzado.
- Borra las ramas integradas. Los commits quedan en `main`.
- Usa `--force-with-lease`, nunca `--force` a secas.

## Qué no va en Git

- Secretos, ni siquiera en repositorios privados.
- Dependencias y resultados de compilación.
- Binarios grandes y datasets: usa almacenamiento de objetos o Git LFS.
- Archivos del editor: van en tu `core.excludesFile` global.

`.gitignore` no afecta a los archivos ya registrados. Para dejar de registrarlos sin borrarlos:

```bash
git rm --cached .env
git check-ignore -v path/to/file    # qué regla lo ignora
```

## Fines de línea

Un archivo `.gitattributes` evita diferencias entre sistemas:

```text
* text=auto
*.sh text eol=lf
*.bat text eol=crlf
*.png binary
```

## Antes de una operación peligrosa

```bash
git status --short          # ¿hay algo sin confirmar?
git branch backup           # copia de seguridad gratuita
```

`reset --hard`, `restore` y `clean` descartan lo que no se confirmó, y el reflog no puede devolverlo.
