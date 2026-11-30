# Seguridad de SSH

## Amenazas y controles

| Amenaza | Control principal |
|---|---|
| Adivinar contraseñas | Solo llaves públicas |
| Robo de la llave privada | Passphrase, llave física, certificados de corta duración |
| Suplantación del servidor | Host keys verificadas |
| Bastión comprometido | `ProxyJump`, bastión sin shell |
| Fuga de una llave de automatización | `restrict`, `command=`, `from=` |
| Accesos olvidados | Inventario, expiración, rotación |

## Hardening del servidor

Crea `/etc/ssh/sshd_config.d/10-hardening.conf`. En `sshd_config` **gana el primer valor**, y en Debian y Ubuntu esa carpeta se lee primero. Archivos como `50-cloud-init.conf` se leen en orden alfabético, así que un número bajo prevalece:

```text
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AuthenticationMethods publickey
AllowGroups ssh-users
RequiredRSASize 3072
MaxAuthTries 4
LoginGraceTime 20
X11Forwarding no
AllowAgentForwarding no
AllowTcpForwarding no
PermitUserEnvironment no
LogLevel VERBOSE
```

Antes de aplicarlo, agrega tu usuario al grupo y comprueba tu llave, o perderás el acceso:

```bash
sudo groupadd --force ssh-users
sudo usermod -aG ssh-users "$USER"
sudo sshd -t && sudo systemctl reload ssh
sudo sshd -T | grep -E '^(permitrootlogin|passwordauthentication|allowgroups) '
```

No copies listas de cifrados de internet: envejecen y suelen desactivar algoritmos más nuevos y mejores. Los valores por defecto de un OpenSSH actualizado son buenos.

## Bastión

```text
AllowTcpForwarding local
PermitOpen app-1.internal:22 app-2.internal:22
PermitTTY no
ForceCommand /usr/sbin/nologin
```

`ProxyJump` solo necesita reenvío, así que el bastión no tiene que ofrecer una shell.

## Certificados

Crea la CA en una máquina aislada, con passphrase o en hardware. Quien la tenga puede entrar a todos los servidores:

```bash
ssh-keygen -t ed25519 -a 100 -C "user-ca-2026" -f user_ca
```

Firma una llave para una persona, por 8 horas:

```bash
ssh-keygen -s user_ca -I "ana" -n ana -V +8h -z 1001 id_ed25519.pub
ssh-keygen -Lf id_ed25519-cert.pub
```

`-I` aparece en los logs, `-n` lista los usuarios permitidos, `-V` fija la vigencia y `-z` el número de serie con el que se revoca. En cada servidor:

```text
TrustedUserCAKeys /etc/ssh/user_ca.pub
RevokedKeys /etc/ssh/revoked.krl
```

Revocar antes de que expire:

```bash
echo "serial: 1001" | ssh-keygen -k -u -f revoked.krl -s user_ca.pub -
ssh-keygen -Q -f revoked.krl id_ed25519-cert.pub
```

> [!WARNING]
> Si `RevokedKeys` apunta a un archivo que no se puede leer, el servidor rechaza **todas** las llaves públicas. Créalo vacío antes con `ssh-keygen -k -f revoked.krl` y reemplázalo de forma atómica.

Los certificados también sirven para servidores. Los clientes confían en una CA de hosts y no tienen que aceptar cada huella:

```bash
ssh-keygen -s host_ca -I "app-1" -h -n app-1.internal -V +52w ssh_host_ed25519_key.pub
```

```text
@cert-authority *.internal ssh-ed25519 AAAA... host-ca-2026
```

## Reenvío del agente

Con `ForwardAgent yes`, el root del destino puede usar tu agente mientras estés conectado. Alternativas, de mejor a peor:

1. `ProxyJump`, que no lo necesita.
2. Llaves limitadas a una ruta: `ssh-add -h bastion -h "bastion>server" ~/.ssh/id_ed25519`.
3. Confirmación en cada uso: `ssh-add -c`.

## Incidente: se filtró una llave privada

1. **Primero quita el acceso.** Borra la llave pública de los servidores y de GitHub, o revoca el certificado.
2. **Cierra las sesiones abiertas.** Quitar una llave no las termina:

   ```bash
   who
   sudo loginctl terminate-user ana
   ```

3. **Busca el uso de la llave** por su huella:

   ```bash
   sudo journalctl -u ssh | grep "SHA256:FINGERPRINT"
   ```

4. **Busca persistencia:** líneas nuevas en `authorized_keys`, usuarios, tareas cron y servicios.
5. **Reemplaza** la llave y todos los secretos a los que daba acceso.
6. **Limpia el historial** si estaba en un repositorio. No sustituye los pasos anteriores: alguien puede tener ya una copia.

Genera la llave nueva en una máquina de confianza. Si el servidor fue comprometido, reconstrúyelo.
