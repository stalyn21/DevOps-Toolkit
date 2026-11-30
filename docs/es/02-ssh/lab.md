# Laboratorio de SSH

## Entorno

```mermaid
flowchart LR
  C[client] -->|front| B[bastion]
  B -->|back, interna| S[server]
```

Trabajas en `client`. A `server` solo se llega a través de `bastion`, que no tiene shell. No se publica ningún puerto en tu máquina y no se usan tus propias llaves.

```bash
./lab up ssh
./lab shell ssh
```

La carpeta `/authorized` se comparte con ambos servidores, para que autorices llaves sin contraseñas. En la vida real ese archivo está en cada servidor. Los comandos se ejecutan dentro de `client`, salvo que se indique otra cosa.

## Ejercicio 1: crear y autorizar una llave

```bash
ssh-keygen -t ed25519 -a 100 -C "lab" -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub >> /authorized/authorized_keys
chmod 600 /authorized/authorized_keys
```

## Ejercicio 2: verificar la host key

Conéctate, pero responde `no`, y anota la huella:

```bash
ssh bastion
```

Ahora obtén la real por otro canal. Desde tu máquina, en otra terminal:

```bash
docker exec toolkit-ssh-bastion-1 ssh-keygen -lf /hostkeys/ed25519.pub
```

Si coinciden, conéctate de nuevo y responde `yes`. Verás `This account is currently not available`: tu llave funciona, y el bastión no tiene shell.

## Ejercicio 3: llegar al servidor

```bash
ssh -J bastion server hostname
```

Verifica también la huella del servidor, como en el ejercicio anterior. Luego guárdalo en `~/.ssh/config` y conéctate con `ssh server`:

```ssh-config
Host server
  ProxyJump bastion
```

## Ejercicio 4: rómpelo y diagnostícalo

Predice qué ocurrirá antes de ejecutar cada caso, y busca el motivo en `./lab logs ssh`:

```bash
chmod 644 ~/.ssh/id_ed25519 && ssh server true
chmod 600 ~/.ssh/id_ed25519

chmod 666 /authorized/authorized_keys && ssh server true
chmod 600 /authorized/authorized_keys

ssh root@bastion true
ssh -N -L 9000:localhost:22 bastion
```

En el último, ejecuta `nc -v localhost 9000` desde una segunda terminal. El puerto local se abre, y el bastión rechaza el destino.

## Ejercicio 5: llave con un comando forzado

```bash
ssh-keygen -t ed25519 -N "" -C "ci" -f ~/.ssh/ci
echo "restrict,command=\"date\" $(cat ~/.ssh/ci.pub)" >> /authorized/authorized_keys
ssh -o IdentitiesOnly=yes -i ~/.ssh/ci server whoami
```

Si todavía ves tu usuario, mira qué llave se usó con `ssh -v`.

## Ejercicio 6: certificados

```bash
cd ~/ca
ssh-keygen -t ed25519 -N "" -C "lab-ca" -f user_ca
cp user_ca.pub /authorized/user_ca.pub

ssh-keygen -t ed25519 -N "" -C "ana" -f ~/.ssh/ana
ssh-keygen -s user_ca -I "ana" -n dev -V +10m -z 1 ~/.ssh/ana.pub
ssh-keygen -Lf ~/.ssh/ana-cert.pub
ssh -o IdentitiesOnly=yes -i ~/.ssh/ana server hostname
```

`ana` no está en `authorized_keys`: el servidor confía en la CA. Ahora revócala e inténtalo de nuevo:

```bash
echo "serial: 1" | ssh-keygen -k -u -f /authorized/revoked.krl -s user_ca.pub -
ssh -o IdentitiesOnly=yes -i ~/.ssh/ana server hostname
```

## Retos

1. Emite un certificado válido por 1 minuto y comprueba qué pasa con una sesión ya abierta cuando expira.
2. Haz que `ssh server` funcione sin la llave en el disco, solo con el agente.
3. Crea una llave RSA 2048 y explica por qué el servidor la rechaza.
4. Rota tu llave principal sin perder el acceso en ningún momento.

<details>
<summary>Pistas</summary>

1. El certificado solo se verifica al iniciar sesión.
2. `ssh-add`, y luego mueve la llave privada a otra carpeta. La pública se queda.
3. Busca `RequiredRSASize` en `labs/ssh/sshd_common.conf`.
4. Sigue el [caso de uso de rotación](use-cases.md#rotar-una-llave-sin-perder-el-acceso).

</details>

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test ssh
./lab reset ssh
```

La prueba comprueba los comportamientos principales de este laboratorio y restaura tus llaves al terminar. `reset` elimina tu trabajo.
