# Diagnóstico de SSH

## Método

Averigua en qué etapa falla antes de cambiar nada:

```bash
ssh -G host | grep -E '^(hostname|port|user|identityfile|proxyjump) '  # 1. ¿qué va a hacer?
nc -vz -w 5 host.example.com 22                                        # 2. ¿se alcanza el puerto?
ssh -vv host true                                                      # 3. ¿dónde se detiene?
```

| Última línea de `ssh -vv` | Etapa |
|---|---|
| `Connecting to` | Red, DNS o firewall |
| `kex_exchange_identification` | El servidor cerró antes de tiempo: límites, bloqueos u otro servicio |
| `Host key verification failed` | Host key |
| `Offering public key` sin `Server accepts key` | El servidor no acepta esa llave |
| `Authentication succeeded` y luego se cierra | Shell, cuenta o comando forzado |

El servidor conoce el motivo exacto, y no se lo dice al cliente:

```bash
sudo journalctl -u ssh -f
```

## Permission denied (publickey)

Por orden de frecuencia:

1. **Usuario equivocado.** Mira `user` en `ssh -G host`.
2. **La llave no se ofrece.** Busca `Offering public key` en `ssh -v host`.
3. **La llave no está autorizada.** Compara las huellas:

   ```bash
   ssh-keygen -lf ~/.ssh/id_ed25519.pub   # cliente
   ssh-keygen -lf ~/.ssh/authorized_keys  # servidor
   ```

4. **Permisos en el servidor.** Si otros pueden escribir en el home, `.ssh` o `authorized_keys`, el archivo se ignora:

   ```bash
   chmod go-w ~
   chmod 700 ~/.ssh
   chmod 600 ~/.ssh/authorized_keys
   ```

5. **Política del servidor:** `AllowUsers`, `AllowGroups` o `RequiredRSASize`.
6. **SELinux**, si el home está en una ubicación poco común: `restorecon -Rv ~/.ssh`.

## Too many authentication failures

El agente ofreció demasiadas llaves. Elige una:

```bash
ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519 user@host
```

## UNPROTECTED PRIVATE KEY FILE

Otros pueden leer tu llave, así que SSH la ignora:

```bash
chmod 600 ~/.ssh/id_ed25519
```

Si alguien más pudo leerla, reemplázala.

## REMOTE HOST IDENTIFICATION HAS CHANGED

O reinstalaron el servidor, o se reutilizó su dirección, o alguien te está interceptando. **No borres la entrada todavía:**

1. Obtén la huella nueva por otro canal, como la consola del proveedor.
2. Compárala con la del mensaje.
3. Solo si coinciden: `ssh-keygen -R host`.

## no matching host key type found

Un servidor muy antiguo solo ofrece `ssh-rsa` (SHA-1). Actualízalo. Mientras tanto, limita la excepción a ese host:

```ssh-config
Host legacy-switch
  HostKeyAlgorithms +ssh-rsa
  PubkeyAcceptedAlgorithms +ssh-rsa
```

## Connection refused o timed out

| Mensaje | Significado |
|---|---|
| `Connection refused` | La máquina responde, pero nadie escucha en ese puerto |
| `Connection timed out` | Un firewall descarta paquetes, o la dirección es incorrecta |
| `No route to host` | No hay ruta, o un firewall la rechaza |
| `Could not resolve hostname` | DNS, o un alias que falta en tu configuración |
| `Connection reset` | El servidor o algo intermedio la cortó |

## La sesión se congela

- Tras un rato sin uso: un firewall o NAT olvidó la conexión. Configura `ServerAliveInterval 30`.
- Al mostrar mucho texto: sospecha del MTU, común con VPN.
- Para salir: Enter y luego `~.`

## Inicio de sesión lento

```bash
time ssh -v host true
```

Mira dónde se detiene: DNS del servidor (`UseDNS no`), GSSAPI, o scripts como `.bashrc`.

## scp o rsync fallan pero ssh funciona

Algo en el servidor imprime texto en sesiones no interactivas. Esto no debe imprimir nada:

```bash
ssh host true
```

En `.bashrc`, termina antes de imprimir: `[[ $- == *i* ]] || return`.

## El túnel abre pero no funciona

| Mensaje | Causa |
|---|---|
| `bind: Address already in use` | El puerto local está ocupado: usa otro |
| `administratively prohibited` | El servidor lo prohíbe: `AllowTcpForwarding` o `PermitOpen` |
| `connect failed: Connection refused` | El servidor no puede llegar al destino |

Recuerda que el destino de `-L` se resuelve **desde el servidor**: `localhost` es el propio servidor.
