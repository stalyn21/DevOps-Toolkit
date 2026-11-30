# Seguridad de Git

## Firmar commits con SSH

Cualquiera puede escribir tu nombre y correo en un commit. Una firma demuestra quién lo hizo:

```bash
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

Para verificar en local necesitas una lista de quién puede firmar:

```bash
echo "ana@example.com namespaces=\"git\" $(cat ~/.ssh/id_ed25519.pub)" >> ~/.ssh/allowed_signers
git config --global gpg.ssh.allowedSignersFile ~/.ssh/allowed_signers
git log --show-signature -1
git verify-commit HEAD
```

En GitHub, agrega la llave otra vez como *Signing key*: la de autenticación no cuenta. Una firma demuestra el origen, no que el código sea correcto.

## Prevenir secretos

En capas, porque cada una falla en algún momento:

1. `.gitignore` con `.env` y llaves, y un `.env.example` sin valores.
2. Un hook `pre-commit` en cada máquina. Se puede omitir con `--no-verify`.
3. Un escaneo en CI, que no se puede omitir.
4. Push protection en el servidor, que lo detiene antes de publicarse.

```bash
gitleaks git . --redact --log-opts="--all"
gitleaks git . --redact --staged
```

Los escáneres encuentran formatos conocidos. Una contraseña como `root` pasa inadvertida: un resultado limpio no es una garantía.

## Quitar un secreto del historial

> [!WARNING]
> **Primero revócalo o rótalo.** Una vez publicado hay que darlo por copiado: existen clones, forks, cachés y bots que vigilan los repositorios públicos. Limpiar reduce la exposición, y no deshace la fuga.

1. Avisa al equipo y detengan los push.
2. Haz un respaldo y trabaja sobre un clon nuevo:

```bash
git clone --mirror git@github.com:user/project.git backup.git
git clone git@github.com:user/project.git clean
cd clean
for branch in $(git for-each-ref --format='%(refname:lstrip=3)' refs/remotes/origin | grep -vx HEAD); do
  git branch --force "$branch" "origin/$branch" 2>/dev/null || true
done
```

El bucle crea todas las ramas en local, para que ninguna quede sin limpiar.

3. Quita el archivo, o reemplaza el texto donde aparezca:

```bash
git filter-repo --invert-paths --path .env
git filter-repo --force --replace-text ../replacements.txt
```

```text
the-secret-value==>REMOVED
```

4. Comprueba que desapareció antes de publicar:

```bash
git log --all -p | grep -c "the-secret-value"
```

5. Publica todas las ramas y etiquetas. `filter-repo` quita el remoto a propósito:

```bash
git remote add origin git@github.com:user/project.git
git push --force --all origin
git push --force --tags origin
```

6. Todos deben clonar de nuevo. Un `git pull` desde un clon antiguo devuelve el secreto.
7. En GitHub, los commits antiguos siguen accesibles por su hash y en los pull requests. Pide a soporte que los purgue, o borra y recrea el repositorio si no tiene forks, issues ni historia que conservar.

## Hooks y repositorios no confiables

Los hooks no se clonan, pero un repositorio puede traer scripts, archivos de build y configuración del editor que ejecutan código. Inspecciona antes de compilar:

```bash
git clone --no-checkout URL review
git -C review ls-tree -r --name-only HEAD
```

No confíes en una carpeta `.git` recibida en un archivo comprimido: su configuración puede ejecutar programas.

## Credenciales

- Prefiere SSH, o HTTPS con un gestor de credenciales.
- Nunca pongas un token en la URL: queda en `.git/config` y en los logs.
- `credential.helper store` lo guarda en texto plano. Evítalo.

```bash
git remote -v | grep -E '://[^/]*:[^/]*@' && echo "there is a credential in the URL"
```
