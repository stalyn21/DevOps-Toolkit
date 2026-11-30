# Laboratorio de Git

## Entorno

```mermaid
flowchart LR
C[client] -->|SSH, red interna| S[server: git@server]
```

Un cliente y un servidor Git real, sin acceso a internet. No se usan la configuración ni las llaves de tu máquina.

```bash
./lab up git
./lab shell git
```

Dentro de `client`, cada escenario crea un repositorio con un problema y verifica tu solución:

```bash
scenario list
scenario start lost-commit
cd ~/work/lost-commit
scenario check lost-commit
scenario restart lost-commit    # borra tu intento
```

## Escenarios

| Escenario | Problema | Nivel |
|---|---|---|
| `lost-commit` | Un `reset --hard` quitó un commit | Básico |
| `deleted-branch` | Se borró una rama sin integrar | Básico |
| `wrong-branch` | Commits en `main` por error | Básico |
| `conflict` | Un merge a medias | Intermedio |
| `diverged` | `push` es rechazado | Intermedio |
| `revert` | Un cambio defectuoso ya está publicado | Intermedio |
| `bisect` | Algo se rompió entre 40 commits | Intermedio |
| `signing` | Commits firmados y verificables | Avanzado |
| `secret` | Un token está en la historia publicada | Avanzado |

La verificación mira el resultado, así que hay varias soluciones válidas. Rechaza los atajos que harían daño en la vida real, como forzar un push sobre el trabajo de otra persona.

## Pistas

<details>
<summary>lost-commit, deleted-branch</summary>

Mira `git reflog` y crea una rama en el commit que encuentres.

</details>

<details>
<summary>wrong-branch</summary>

Una rama es solo un puntero: crea la nueva antes de mover `main`.

</details>

<details>
<summary>conflict</summary>

`git diff` muestra ambas versiones. Los dos cambios son compatibles.

</details>

<details>
<summary>diverged, revert</summary>

Ninguno necesita `--force`.

</details>

<details>
<summary>bisect</summary>

`./check.sh` ya devuelve el código que `git bisect run` necesita. Etiqueta antes de `git bisect reset`.

</details>

<details>
<summary>signing</summary>

Sigue [firmar commits con SSH](security.md#firmar-commits-con-ssh), usando `dev@example.com`.

</details>

<details>
<summary>secret</summary>

Comprueba qué referencias lo contienen: `git log --all --oneline -- .env`. Hay que publicar ramas y etiquetas. Aquí puedes usar `git filter-repo --force`, porque el repositorio es desechable.

</details>

## Práctica libre

`git@server:playground.git` está vacío. Clónalo dos veces y haz de ambas personas de un equipo:

```bash
cd ~/work
git clone git@server:playground.git ana
git clone git@server:playground.git luis
```

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test git
./lab reset git
```

La prueba resuelve todos los escenarios en una carpeta temporal y restaura los repositorios del servidor al terminar. `reset` elimina tu trabajo.
