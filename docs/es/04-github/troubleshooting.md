# Diagnóstico de GitHub

## Método

```bash
gh run list --limit 5
gh run view --log-failed
gh run rerun --failed --debug
```

Después reprodúcelo fuera: los mismos comandos, versiones y sistema. Si la lógica está en un script, es inmediato.

## El workflow no arranca

| Comprueba | Detalle |
|---|---|
| Ubicación | `.github/workflows/*.yml`, en la rama del evento |
| Sintaxis | `actionlint` |
| `branches` y `paths` | Si están ambos, deben cumplirse los dos |
| `schedule`, `workflow_dispatch` | El archivo debe estar en la rama por defecto |
| `schedule` | Puede retrasarse, y se desactiva tras 60 días sin actividad en repositorios públicos |
| Pull request con conflictos | `pull_request` no corre hasta resolverlos |
| Push hecho con `GITHUB_TOKEN` | No inicia otros workflows, para evitar bucles |
| Primera contribución de un fork | Un mantenedor debe aprobarla |

## Resource not accessible by integration

Al token le falta un permiso. Agrega **solo** el que el job necesita:

| Operación | Permiso |
|---|---|
| Publicar un release o hacer push | `contents: write` |
| Comentar un pull request | `pull-requests: write` |
| Publicar una imagen en GHCR | `packages: write` |
| OIDC | `id-token: write` |
| Subir resultados de seguridad | `security-events: write` |

Al declarar `permissions`, los que no mencionas quedan en `none`.

## El secreto está vacío

- El evento viene de un fork o de Dependabot, que no reciben los secretos de Actions.
- Pertenece a un `environment` que el job no declara.
- Se llamó a un workflow reutilizable sin pasárselo.
- El nombre es otro: un secreto inexistente es una cadena vacía, no un error.

```yaml
steps:
  - run: test -n "$API_KEY" || { echo "API_KEY is missing"; exit 1; }
    env:
      API_KEY: ${{ secrets.API_KEY }}
```

## Una variable se pierde entre steps

Cada step es otra shell. Usa `GITHUB_ENV` para variables y `GITHUB_OUTPUT` para salidas. Están disponibles desde el step **siguiente**.

## Una tubería oculta el error

Sin `shell`, los steps en Linux usan `bash -e`, sin `pipefail`: `./test.sh | tee log` pasa aunque el test falle.

```yaml
defaults:
  run:
    shell: bash
```

Declarar `shell: bash` activa `pipefail`.

## En mi máquina funciona

Compara versiones, zona horaria, mayúsculas en nombres, archivos que no están en Git y memoria disponible. Para la historia o las etiquetas, `checkout` necesita `fetch-depth: 0`, porque solo descarga un commit.

## La comprobación queda pendiente

El nombre exigido no coincide con el del job, que cambia con una matriz: `test (3.12)`. O `paths` impidió que arrancara. Agrega un job final con nombre fijo:

```yaml
jobs:
  ready:
    if: always()
    needs: [test]
    runs-on: ubuntu-24.04
    steps:
      - run: test "$RESULT" = success
        env:
          RESULT: ${{ needs.test.result }}
```

`always()` es necesario: sin él el job se omitiría, y un job omitido cuenta como exitoso.

## Repository not found

No tienes acceso, o estás usando otra cuenta. GitHub responde igual en ambos casos para no revelar repositorios privados:

```bash
git remote -v
ssh -T git@github.com
gh auth status
```

## Push declined due to repository rule violations

Lee el mensaje: puede ser una regla de rama o un secreto detectado. Si es un secreto real, no lo permitas: quítalo de los commits y revócalo.
