# Conceptos de Git

## Objetos

Git guarda cuatro tipos de objetos, identificados por el hash de su contenido:

| Objeto | Contiene |
|---|---|
| `blob` | El contenido de un archivo, sin su nombre |
| `tree` | Una carpeta: nombres, permisos y hashes |
| `commit` | Un tree, sus padres, autor, fecha y mensaje |
| `tag` | Una etiqueta anotada: mensaje, autor y firma |

```bash
git cat-file -t HEAD          # tipo
git cat-file -p HEAD          # contenido del commit
git cat-file -p 'HEAD^{tree}' # archivos del commit
```

Un commit es una **foto completa**, no una diferencia. Las diferencias se calculan al mostrarlas.

Los objetos nunca cambian. Enmendar o hacer rebase crea commits nuevos, y los anteriores permanecen un tiempo. Por eso casi todo lo que se confirmó se puede recuperar.

## Referencias

Una rama es un archivo con el hash de un commit. Crearla o borrarla no crea ni borra commits.

| Referencia | Significado |
|---|---|
| `main` | Rama local |
| `origin/main` | Última posición conocida en el servidor, no la actual |
| `HEAD` | Lo que tienes activo, normalmente una rama |
| `HEAD~2` | Dos generaciones atrás, por el primer padre |
| `HEAD^2` | Segundo padre de un merge |
| `HEAD@{1}` | Dónde estaba `HEAD` antes de su último movimiento |

Con un *detached HEAD* estás en un commit sin rama. Los commits nuevos ahí son fáciles de perder: crea una rama con `git switch -c`.

## Las tres áreas

```mermaid
flowchart LR
W[Directorio de trabajo] -->|git add| I[Index] -->|git commit| R[Repositorio]
  R -->|git restore --staged| I
  I -->|git restore| W
```

| `git reset` | Mueve la rama | Cambia el index | Cambia tus archivos |
|---|---|---|---|
| `--soft` | Sí | No | No |
| `--mixed` (por defecto) | Sí | Sí | No |
| `--hard` | Sí | Sí | **Sí: se pierde lo no confirmado** |

## Reflog

Cada repositorio registra los movimientos de `HEAD` y de las ramas. Por defecto los conserva 90 días, y 30 si el commit ya no es alcanzable desde la rama. Es local: no se publica ni se clona.

Lo que nunca se confirmó, guardó en stash o agregó al index no está ahí.
