# Casos de uso de Git

## Primer repositorio

Crea un repositorio vacío en el servidor, sin README, y luego:

```bash
mkdir project && cd project
git init -b main
echo "# Project" > README.md
git add README.md
git commit -m "docs: add readme"
git remote add origin git@github.com:user/project.git
git push -u origin main
```

Ejecuta `pwd` antes de `git init`: hacerlo en una carpeta superior crea un repositorio que abarca todos tus proyectos.

## Publicar un proyecto existente

```bash
cd project
git init -b main
git add -A
git status --short          # revisar antes de confirmar: secretos, datos, builds
git commit -m "feat: initial version"
git remote add origin git@github.com:user/project.git
git push -u origin main
```

## Recuperar un commit perdido

**Problema:** un `reset --hard` o un mal rebase hizo desaparecer commits.

```bash
git reflog
git branch recovered 'HEAD@{1}'
git log --oneline recovered
```

Crear una rama es más seguro que otro `reset`: compruébala antes de mover nada. Si no está en el reflog, busca entre los objetos inalcanzables:

```bash
git fsck --no-reflogs --lost-found
```

## Commits en la rama equivocada

**Problema:** confirmaste en `main` y no has publicado.

```bash
git branch feature
git reset --keep origin/main
git switch feature
```

`--keep` se niega si fuera a perder cambios sin confirmar, a diferencia de `--hard`.

## Deshacer algo publicado

```bash
git revert --no-edit COMMIT
git push
```

Revertir un merge le dice a Git que esos cambios ya están integrados. Para volver a traer esa rama, revierte la reversión.

## Encontrar el commit que rompió algo

**Problema:** funcionaba en `v1.4.0`, ahora falla y hay 500 commits en medio.

```bash
git bisect start HEAD v1.4.0
git bisect run ./test.sh
git bisect reset
```

Toma unos 9 pasos. El script devuelve 0 si funciona, 1 si falla y 125 si ese commit no se puede probar. Guárdalo fuera del repositorio si no existía en los commits antiguos.

## Un arreglo urgente con trabajo a medias

```bash
git worktree add -b hotfix ../project-hotfix origin/main
cd ../project-hotfix
```

Obtienes otra carpeta del mismo repositorio, sin tocar tus cambios ni usar stash.

## Limpiar tus commits antes de la revisión

```bash
git commit --fixup COMMIT
git rebase -i --autosquash main
git range-diff main 'feature@{1}' feature
git push --force-with-lease
```

`range-diff` muestra qué cambió realmente entre ambas versiones de la rama.

## Respaldar un repositorio completo

**Problema:** guardar todo en un solo archivo antes de borrar el repositorio.

```bash
git clone --mirror git@github.com:user/project.git
git -C project.git bundle create "$HOME/project.bundle" --all
git -C project.git bundle verify "$HOME/project.bundle"
```

El `--mirror` inicial importa: en un clon normal, las ramas del servidor son solo referencias `origin/*`. Un respaldo no está comprobado hasta restaurarlo:

```bash
git clone --mirror "$HOME/project.bundle" restored.git
git -C restored.git fsck --full
diff <(git -C project.git for-each-ref) <(git -C restored.git for-each-ref) && echo "identical"
```

> [!NOTE]
> `git bundle verify` debe ejecutarse dentro de un repositorio, porque comprueba que tenga los commits previos que el bundle requiere. Fuera de uno falla, aunque el archivo esté bien.

## Llevar una carpeta a su propio repositorio

```bash
git clone git@github.com:user/project.git library
cd library
git filter-repo --subdirectory-filter packages/library
```

Conserva la historia de esa carpeta. Trabaja siempre sobre un clon nuevo.
