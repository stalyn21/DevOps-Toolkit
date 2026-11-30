# Comandos de SSH

## Crear llaves

```bash
# Recomendada. -a 100 hace más lento adivinar la passphrase
ssh-keygen -t ed25519 -a 100 -C "ana@laptop-2026" -f ~/.ssh/id_ed25519

# Compatibilidad con sistemas que no admiten Ed25519
ssh-keygen -t rsa -b 4096 -a 100 -C "ana@laptop-2026" -f ~/.ssh/id_rsa

# Llave física: pide el PIN y un toque en cada uso
ssh-keygen -t ed25519-sk -O verify-required -C "ana@security-key" -f ~/.ssh/id_ed25519_sk
```

No repitas un nombre de archivo que ya existe: reemplazarías esa llave.

## Inspeccionar y mantener llaves

```bash
ssh-keygen -lf ~/.ssh/id_ed25519.pub              # huella, tamaño y tipo
ssh-keygen -y -f ~/.ssh/id_ed25519                # reconstruir la llave pública
ssh-keygen -p -a 100 -f ~/.ssh/id_ed25519         # cambiar la passphrase
ssh-keygen -c -C "ana@laptop" -f ~/.ssh/id_ed25519  # cambiar el comentario
```

## Instalar una llave en un servidor

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub user@host
```

Indica siempre el archivo `.pub` con `-i`, para no instalar todas las llaves de tu agente.

## Agente

```bash
eval "$(ssh-agent -s)"          # solo si tu escritorio no inicia uno
ssh-add -t 8h ~/.ssh/id_ed25519  # olvidarla tras 8 horas
ssh-add -c ~/.ssh/id_ed25519     # pedir confirmación en cada uso
ssh-add -l                       # listar las llaves cargadas
ssh-add -D                       # descargarlas todas
```

## Conectarse

```bash
ssh user@host
ssh -p 2222 user@host
ssh user@host 'df -h / && uptime'   # ejecutar un comando y salir
ssh -J user@bastion user@server     # saltar por un bastión
ssh -o IdentitiesOnly=yes -i ~/.ssh/id_work user@host
```

## Copiar archivos

```bash
scp file.tar.gz user@host:/tmp/
scp -J user@bastion file.tar.gz user@server:/tmp/
rsync -avz --partial --dry-run folder/ user@host:/srv/folder/
sftp user@host
```

`rsync` solo transfiere diferencias. Quita `--dry-run` después de revisar la lista. La barra final de `folder/` copia su contenido en vez de la carpeta.

## Túneles

```bash
ssh -N -L 5432:db.internal:5432 user@bastion     # local
ssh -N -R 127.0.0.1:8080:localhost:3000 user@host  # remoto
ssh -N -D 127.0.0.1:1080 user@host               # proxy SOCKS
ssh -f -N -o ExitOnForwardFailure=yes -L 5432:db.internal:5432 user@bastion
```

`-N` no abre una shell y `-f` pasa a segundo plano. Sin `ExitOnForwardFailure`, SSH puede quedar conectado sin un túnel que funcione.

## Configuración del cliente

```ssh-config
# ~/.ssh/config: gana el primer valor encontrado, lo específico va primero
Host bastion
  HostName bastion.example.com
  User ana

Host app-*
  ProxyJump bastion
  User deploy

Host *
  IdentityFile ~/.ssh/id_ed25519
  IdentitiesOnly yes
  ServerAliveInterval 30
  ServerAliveCountMax 3
```

```bash
ssh -G app-1 | grep -E '^(hostname|user|proxyjump|identityfile) '  # configuración efectiva
```

## Multiplexación

```ssh-config
Host app-*
  ControlMaster auto
  ControlPath ~/.ssh/cm-%C
  ControlPersist 10m
```

```bash
ssh -O check app-1
ssh -O exit app-1
```

## Hosts conocidos

```bash
ssh-keygen -F host.example.com   # buscar
ssh-keygen -R host.example.com   # quitar, tras confirmar por qué cambió
ssh-keyscan -t ed25519 host.example.com | ssh-keygen -lf -
```

`ssh-keyscan` no verifica nada. Compara la huella con otra obtenida por un canal distinto.

## Dentro de una sesión

Presiona Enter y luego:

| Teclas | Acción |
|---|---|
| `~.` | Cerrar una conexión congelada |
| `~#` | Listar túneles y canales |
| `~?` | Mostrar la ayuda |

## Servidor

```bash
sudo sshd -t                                # validar antes de recargar
sudo sshd -T | grep -i passwordauthentication  # configuración efectiva
sudo sshd -T -C user=ana,addr=10.0.0.5      # configuración para un caso concreto
sudo systemctl reload ssh                   # Debian, Ubuntu. Otros: sshd
sudo journalctl -u ssh --since "1 hour ago"
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```
