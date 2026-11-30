# Casos de uso de SSH

## Primera llave para GitHub

```bash
ssh-keygen -t ed25519 -a 100 -C "ana@laptop-2026" -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub
```

Agrega la llave pública en GitHub, en *Settings → SSH and GPG keys*. Luego pruébala:

```bash
ssh -T git@github.com
```

La primera vez, compara la huella con las [que publica GitHub](https://docs.github.com/es/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints). El mensaje `does not provide shell access` significa éxito, aunque el código de salida sea 1.

## Dos cuentas de GitHub en una máquina

**Problema:** GitHub te identifica por tu llave, y una llave solo puede pertenecer a una cuenta.

```ssh-config
Host github-personal
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_github_personal
  IdentitiesOnly yes

Host github-work
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_github_work
  IdentitiesOnly yes
```

```bash
ssh -T github-personal
ssh -T github-work
git clone git@github-work:company/project.git
git remote set-url origin git@github-personal:ana/project.git
```

Sin `IdentitiesOnly`, el agente puede ofrecer antes la otra llave y actuarías con la cuenta equivocada. El autor del commit es independiente: configúralo con `git config user.email`.

## GitHub con el puerto 22 bloqueado

```ssh-config
Host github.com
  HostName ssh.github.com
  Port 443
  User git
```

```bash
ssh -T git@github.com
```

## Servidores detrás de un bastión

**Problema:** llegar a servidores privados sin exponerlos ni dejar llaves en el bastión.

```ssh-config
Host bastion
  HostName bastion.example.com
  User ana

Host app-1 app-2
  HostName %h.internal
  User ana
  ProxyJump bastion
```

```bash
ssh app-1
scp report.csv app-2:/tmp/
```

## Una base de datos privada desde tu máquina

**Problema:** consultar por unos minutos una base sin acceso público.

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15432:db.internal:5432 bastion
```

En otra terminal:

```bash
psql -h 127.0.0.1 -p 15432 -U reader app
```

Usa un puerto local distinto de 5432: evita conectarte por error a una base de tu máquina.

## Deploy key con un solo permiso

**Problema:** un pipeline debe desplegar, pero su llave no debería dar una shell. En `authorized_keys` del servidor:

```text
restrict,command="/usr/local/bin/deploy" ssh-ed25519 AAAA... ci-deploy-2026
```

`restrict` desactiva túneles, agente y terminal, y `command` se ejecuta siempre, pida lo que pida el cliente. El script debe tratar `SSH_ORIGINAL_COMMAND` como una entrada no confiable:

```bash
#!/usr/bin/env bash
set -euo pipefail

case ${SSH_ORIGINAL_COMMAND:-} in
  "deploy staging") exec /opt/app/deploy.sh staging ;;
  "deploy production") exec /opt/app/deploy.sh production ;;
  *)
    echo "command not allowed" >&2
    exit 1
    ;;
esac
```

## Rotar una llave sin perder el acceso

```bash
# 1. Crear la llave nueva
ssh-keygen -t ed25519 -a 100 -C "ana@laptop-2027" -f ~/.ssh/id_ed25519_2027
# 2. Instalarla usando la anterior
ssh-copy-id -i ~/.ssh/id_ed25519_2027.pub -o IdentityFile=~/.ssh/id_ed25519 user@host
# 3. Comprobar que la nueva funciona por sí sola
ssh -o IdentitiesOnly=yes -o IdentityAgent=none -i ~/.ssh/id_ed25519_2027 user@host true && echo "works"
```

Solo entonces borra la línea anterior de `authorized_keys` y repite el paso 3. Elimina la llave privada anterior al final, cuando ningún servidor la use.

## Acceso temporal

```text
expiry-time="20271231",from="203.0.113.0/24" ssh-ed25519 AAAA... contractor-2027
```

La línea deja de funcionar en esa fecha y solo acepta conexiones desde esa red. Para muchas personas, usa [certificados](security.md#certificados).
