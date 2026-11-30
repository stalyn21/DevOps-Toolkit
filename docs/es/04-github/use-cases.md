# Casos de uso de GitHub

## Preparar una cuenta nueva

1. Créala en [github.com/signup](https://github.com/signup) y verifica tu correo.
2. Activa el doble factor y guarda los códigos de recuperación fuera de tu computadora.
3. Crea una llave SSH, siguiendo [su caso de uso](../02-ssh/use-cases.md#primera-llave-para-github).
4. Instala `gh` e inicia sesión:

```bash
gh auth login --git-protocol ssh
gh auth status
```

## Crear y publicar un repositorio

```bash
gh repo create user/project --private --description "What it does"
git remote add origin git@github.com:user/project.git
git push -u origin main
```

Empieza en privado. Antes de hacerlo público, escanea **toda** la historia, porque también se publica:

```bash
gitleaks git . --redact --log-opts="--all"
gh repo edit user/project --visibility public --accept-visibility-change-consequences
```

## Proteger main

**Problema:** evitar borrados y push forzados, y exigir el CI.

```json
{
  "name": "main",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": true,
        "required_status_checks": [{ "context": "test" }]
      }
    }
  ]
}
```

```bash
gh api -X POST repos/OWNER/REPO/rulesets --input ruleset.json
gh api repos/OWNER/REPO/rulesets --jq '.[].name'
```

`context` es el nombre del job. Con comprobaciones obligatorias ya no puedes publicar directo en `main`: si trabajas sin pull requests, deja solo las dos primeras reglas.

## Actualizar dependencias sin sorpresas

Copia [dependabot.yml](../../../templates/github/dependabot.yml) en `.github/`. Agrupa actualizaciones y espera unos días, para que se descubra una versión comprometida. Las de seguridad no se retrasan.

## Publicar una versión

Copia [release.yml](../../../templates/github/release.yml), y luego:

```bash
git tag -a v1.2.0 -m "Version 1.2.0"
git push origin v1.2.0
```

Protege las etiquetas `v*` con reglas, para que nadie mueva una versión publicada.

## Desplegar con aprobación

**Problema:** solo `main` debe desplegar, tras la aprobación de una persona, y nunca dos a la vez.

```yaml
jobs:
  deploy:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-24.04
    environment: production
    concurrency:
      group: production
      cancel-in-progress: false
    steps:
      - run: ./deploy.sh
        env:
          API_KEY: ${{ secrets.API_KEY }}
```

Configura los revisores y las ramas permitidas en el environment `production`, y guarda ahí el secreto. El `if` por sí solo no protege: quien pueda editar el workflow puede quitarlo. Los revisores obligatorios en repositorios privados dependen de tu plan.

## Nube sin llaves guardadas

**Problema:** desplegar en AWS sin una access key en los secretos.

```yaml
permissions:
  contents: read
  id-token: write
```

En la política de confianza del rol, limita quién puede asumirlo:

```json
{
  "StringEquals": {
    "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
    "token.actions.githubusercontent.com:sub": "repo:OWNER/REPO:environment:production"
  }
}
```

No uses comodines como `repo:OWNER/*`: cualquier repositorio o rama podría desplegar. Comprueba el formato exacto de `sub` en tu repositorio, porque se puede personalizar.

## Borrar un repositorio con seguridad

```bash
git clone --mirror git@github.com:user/project.git
git -C project.git bundle create "$HOME/project.bundle" --all
git -C project.git bundle verify "$HOME/project.bundle"
gh auth refresh -s delete_repo
gh repo delete user/project
gh auth refresh -r delete_repo
```

El bundle no contiene issues, pull requests ni releases. Continúa solo después de [restaurarlo](../03-git/use-cases.md#respaldar-un-repositorio-completo).

## Varias cuentas

Para Git, usa [un alias por cuenta](../02-ssh/use-cases.md#dos-cuentas-de-github-en-una-máquina). Para `gh`:

```bash
gh auth login
gh auth switch --user other-account
gh api user --jq .login
```
