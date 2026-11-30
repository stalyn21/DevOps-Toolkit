# Conceptos de SSH

## Las dos verificaciones

Cada conexión responde dos preguntas distintas:

1. **¿Es el servidor correcto?** El servidor demuestra que posee su *host key*, y tú la comparas con `known_hosts`.
2. **¿Tienes permiso para entrar?** Demuestras que posees una *llave privada* cuya parte pública está autorizada en el servidor.

Omitir la primera permite que un atacante intermedio se haga pasar por el servidor. La llave privada nunca sale de tu máquina: solo firma datos de la sesión actual.

## Tipos de llave

| Tipo | Recomendación | Notas |
|---|---|---|
| `ed25519` | **Opción por defecto** | Pequeña, rápida y sin parámetros que elegir |
| `ed25519-sk` | La mejor para personas con privilegios altos | Requiere un dispositivo FIDO2 y un toque |
| `rsa` 4096 | Compatibilidad | Equipos y sistemas antiguos. Nunca menos de 3072 |
| `ecdsa` | Solo si te la exigen | Depende de buena aleatoriedad en cada firma |
| `dsa` | Nunca | Eliminada en OpenSSH 10.0 |

Las llaves RSA no son lo mismo que la firma `ssh-rsa`. OpenSSH 8.8 desactivó `ssh-rsa` porque usa SHA-1, pero la misma llave RSA sigue funcionando con `rsa-sha2-256` y `rsa-sha2-512`.

## Archivos

| Archivo | Dónde | Para qué | Permisos |
|---|---|---|---|
| `~/.ssh/id_ed25519` | Cliente | Llave privada | `600` |
| `~/.ssh/id_ed25519.pub` | Cliente | Llave pública, se puede compartir | `644` |
| `~/.ssh/config` | Cliente | Configuración por host | `600` |
| `~/.ssh/known_hosts` | Cliente | Host keys en las que confías | `600` |
| `~/.ssh/authorized_keys` | Servidor | Llaves públicas admitidas | `600` |
| `/etc/ssh/ssh_host_*_key` | Servidor | Host keys privadas | `600` |
| `/etc/ssh/sshd_config` | Servidor | Configuración del servidor | `600` |

## Passphrase y agente

La passphrase cifra la llave privada en el disco. `ssh-agent` mantiene la llave descifrada en memoria para que la escribas una sola vez. Quien pueda usar el socket de tu agente puede firmar en tu nombre mientras la llave esté cargada, pero no puede copiarla.

## Certificados

Un certificado SSH es una llave pública firmada por una autoridad (CA), con identidad, usuarios permitidos (*principals*) y fecha de expiración. Los servidores confían en la CA, así que ya no copias llaves a cada uno. No son certificados X.509.

## Intercambio de llaves poscuántico

El tráfico grabado hoy podría descifrarse en el futuro con un computador cuántico. OpenSSH usa por defecto un intercambio híbrido poscuántico desde la versión 9.0, y `mlkem768x25519-sha256` desde la 10.0. Protege la sesión; la autenticación la siguen haciendo llaves como Ed25519.
