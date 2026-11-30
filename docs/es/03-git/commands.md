# Comandos de Git

## Configuración

```bash
git config --global user.name "Ana"
git config --global user.email "ana@example.com"
git config --global init.defaultBranch main
git config --global pull.ff only
git config --global merge.conflictStyle zdiff3
git config --global rerere.enabled true
git config --list --show-origin --show-scope
```

`pull.ff only` evita merges accidentales, `zdiff3` muestra la versión original en los conflictos y `rerere` recuerda cómo los resolviste.

## Crear o clonar

```bash
git init -b main
git clone git@github.com:user/project.git
git clone --depth 1 URL             # solo el último commit
git clone --filter=blob:none URL    # historia completa, contenidos a demanda
```

## Día a día

```bash
git status --short --branch
git diff                    # sin preparar
git diff --staged           # lo que se va a confirmar
git add -p                  # elegir fragmento por fragmento
git commit -m "fix: validate the amount"
git commit --amend --no-edit
git commit --fixup HEAD~2   # corrección de un commit anterior
```

## Ramas

```bash
git switch -c feature
git switch -                           # rama anterior
git branch -vv
git branch --merged main
git branch -d feature                  # se niega si no está integrada
git push origin --delete feature
git fetch --prune
```

## Sincronizar

```bash
git fetch origin
git log --oneline --left-right HEAD...origin/main
git pull --rebase
git push -u origin feature
git push --force-with-lease --force-if-includes
```

`--force-with-lease` se niega si el servidor cambió desde tu último `fetch`. `--force-if-includes` exige además que hayas integrado lo descargado.

## Historia

```bash
git log --oneline --graph --all
git log -p -- path/to/file
git log --follow -- path/to/file
git log -S "function_name"          # commits que agregaron o quitaron el texto
git log -L 10,20:app.py             # historia de unas líneas
git blame -w -C app.py
git show HEAD~1:app.py              # archivo en otro commit
git range-diff main old-feature feature
```

## Deshacer

```bash
git restore file                    # descartar cambios: no se recuperan
git restore --staged file           # sacarlo del index
git restore --source HEAD~1 file    # traer una versión anterior
git reset --soft HEAD~1             # deshacer el commit, conservar cambios
git revert HEAD                     # commit nuevo que deshace otro
git revert -m 1 MERGE_COMMIT
git clean -nd                       # mostrar qué se borraría
git reflog
```

## Rebase

```bash
git rebase main
git rebase -i HEAD~3
git rebase -i --autosquash main     # aplica los commits --fixup
git rebase --onto main old-base feature
git rebase --continue
git rebase --abort
```

## Conflictos

```bash
git status
git diff
git checkout --ours file
git checkout --theirs file
git add file
git merge --continue
git merge --abort
```

## Stash y worktrees

```bash
git stash push -u -m "in progress"
git stash list
git stash apply                     # conserva el stash
git stash pop                       # lo borra si no hay conflictos
git worktree add ../hotfix main
git worktree list
git worktree remove ../hotfix
```

## Copiar commits y etiquetas

```bash
git cherry-pick -x COMMIT           # -x registra su origen
git tag -a v1.2.0 -m "Version 1.2.0"
git push origin v1.2.0
git describe --tags
```

## Encontrar una regresión

```bash
git bisect start
git bisect bad
git bisect good v1.1.0
git bisect run ./test.sh
git bisect reset
```

## Mantenimiento

```bash
git count-objects -vH
git fsck --full
git gc
git maintenance start
```
