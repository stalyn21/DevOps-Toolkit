# Diagnóstico de Git

## Método

```bash
git status                        # ¿qué operación está en curso?
git log --oneline --graph --all -20
git reflog -20                    # ¿qué hice antes?
GIT_TRACE=1 GIT_SSH_COMMAND="ssh -v" git fetch
```

## ! [rejected] (fetch first)

Alguien publicó antes que tú. No fuerces:

```bash
git pull --rebase
git push
```

## ! [rejected] (non-fast-forward)

Tu rama y la del servidor divergieron. Mira qué tiene cada una antes de decidir:

```bash
git fetch
git log --oneline --left-right HEAD...@{upstream}
```

Si reescribiste **tu** rama a propósito, usa `git push --force-with-lease`.

## Not possible to fast-forward, aborting

Con `pull.ff only`, hay commits en ambos lados: `git pull --rebase` o `git merge`.

## refusing to merge unrelated histories

Normalmente el repositorio se creó en el servidor con un README, y otro en local. Si de verdad son el mismo proyecto:

```bash
git pull --rebase origin main
```

## Merge conflict

```bash
git status                    # qué archivos
git diff                      # ambas versiones
git log --merge --oneline     # commits que lo causaron
git grep -nE '^(<{7}|={7}|>{7})'  # marcas olvidadas
```

Entiende qué quería cada lado y ejecuta los tests después: un conflicto sin marcas puede estar mal resuelto. Para empezar de nuevo: `git merge --abort` o `git rebase --abort`.

## You are in 'detached HEAD' state

Si hiciste commits, consérvalos con una rama:

```bash
git switch -c my-work
```

## Permission denied (publickey)

Es un problema de SSH: mira [su página de diagnóstico](../02-ssh/troubleshooting.md). Comprueba antes qué cuenta y dirección usas:

```bash
git remote -v
ssh -T git@github.com
```

## detected dubious ownership

La carpeta es de otro usuario, común con contenedores y `sudo`. Corrige el dueño. Solo si es lo esperado, confía en esa ruta concreta, nunca en `*`:

```bash
git config --global --add safe.directory /path/to/project
```

## Unable to create '.git/index.lock': File exists

Otro proceso de Git está en ejecución, o uno se interrumpió. Compruébalo antes de borrar el archivo:

```bash
pgrep -a git
```

## El archivo se ignora o no deja de aparecer

```bash
git check-ignore -v file      # ignorado: por qué regla
git ls-files file             # registrado: .gitignore no lo afecta
```

## Commits con el autor equivocado

```bash
git config --show-origin user.email
git commit --amend --reset-author --no-edit              # el último
git rebase --exec 'git commit --amend --reset-author --no-edit' main  # rama sin publicar
```

Para usar una identidad distinta por carpeta:

```ini
[includeIf "gitdir:~/work/"]
  path = ~/.gitconfig-work
```

## El repositorio pesa demasiado

```bash
git count-objects -vH
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | sort -k3 -nr | head -20
```

Borrar un archivo no lo reduce: el contenido sigue en la historia. Reducirlo exige reescribirla, mira [seguridad](security.md#quitar-un-secreto-del-historial).
