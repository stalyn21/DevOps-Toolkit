# Comandos de GitHub

## Autenticación

```bash
gh auth login
gh auth status
gh auth refresh -s delete_repo      # añadir un permiso
gh auth refresh -r delete_repo      # quitarlo después de usarlo
gh auth switch                      # cambiar de cuenta
```

## Repositorios

```bash
gh repo create user/project --private --description "Text"
gh repo clone user/project
gh repo list user --limit 100
gh repo view user/project --web
gh repo edit user/project --add-topic docker,devops
gh repo archive user/project
gh repo fork user/project --clone
```

## Pull requests

```bash
gh pr create --fill
gh pr status
gh pr checkout 42
gh pr diff 42
gh pr checks 42 --watch
gh pr review 42 --approve
gh pr merge 42 --squash --delete-branch
```

## Issues y releases

```bash
gh issue create --title "Title" --body "Text"
gh issue list --label bug
gh release create v1.2.0 --verify-tag --generate-notes
gh release download v1.2.0
```

## Actions

```bash
gh workflow list
gh workflow run ci.yml --ref main
gh run list --limit 10
gh run watch
gh run view --log-failed
gh run rerun --failed
gh run download
gh cache list
```

## Secretos y variables

```bash
gh secret set API_KEY                     # pide el valor sin mostrarlo
gh secret set API_KEY --env production
gh secret set API_KEY < key.txt
gh secret list
gh variable set REGION --body us-east-1
```

Evita `--body` con secretos: el valor queda en el historial de tu shell.

## API

```bash
gh api user --jq .login
gh api repos/OWNER/REPO --jq '{visibility, default_branch}'
gh api --paginate repos/OWNER/REPO/issues --jq '.[].title'
gh api repos/actions/checkout/commits/v7.0.1 --jq .sha   # commit de una etiqueta
gh api rate_limit --jq .rate
```

## Workflow mínimo

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: make test
```

## Pasar valores entre steps y jobs

```yaml
jobs:
  build:
    runs-on: ubuntu-24.04
    outputs:
      version: ${{ steps.meta.outputs.version }}
    steps:
      - id: meta
        run: echo "version=1.2.0" >> "$GITHUB_OUTPUT"
      - run: echo "COLOR=blue" >> "$GITHUB_ENV"
      - run: echo "$COLOR"
  deploy:
    needs: build
    runs-on: ubuntu-24.04
    steps:
      - run: echo "$VERSION"
        env:
          VERSION: ${{ needs.build.outputs.version }}
```

## Condiciones

```yaml
steps:
  - run: ./deploy.sh
    if: github.ref == 'refs/heads/main'
  - run: ./collect-logs.sh
    if: failure()
  - run: ./clean.sh
    if: ${{ !cancelled() }}
```

## Matriz

```yaml
jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        python: ['3.12', '3.14']
    runs-on: ubuntu-24.04
    steps:
      - run: echo "$PYTHON"
        env:
          PYTHON: ${{ matrix.python }}
```

Pon las versiones entre comillas: en YAML, `3.10` es el número `3.1`.

## Validar antes de publicar

```bash
actionlint
zizmor .github/workflows
```
