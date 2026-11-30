# Buenas prácticas de SSH

## Llaves

| Haz | Por qué |
|---|---|
| Usa Ed25519 | Segura por defecto, sin parámetros en los que equivocarse |
| Una llave por dispositivo | Puedes revocar una laptop perdida sin afectar a las demás |
| Una llave por tarea automatizada | Cada una con permisos mínimos y rotación independiente |
| Passphrase en las llaves personales | Robar el archivo no basta para entrar |
| Comentarios con dueño, equipo y año | Sabes qué es cada línea de `authorized_keys` |
| Planifica la rotación | Una llave desconocida que nadie se atreve a borrar es un riesgo |

**No** envíes llaves privadas por chat o correo, ni las guardes en un repositorio, ni las copies entre máquinas, ni las incluyas en imágenes. Si algo de eso ocurrió, considera la llave comprometida y reemplázala.

## Cliente

- Configura `IdentitiesOnly yes`. Si no, el agente ofrece todas sus llaves y el servidor puede cortarte con `Too many authentication failures`.
- Deja `StrictHostKeyChecking` en `ask` para personas y en `yes` para automatización. Nunca uses `no`.
- Usa `ProxyJump` en lugar de `ForwardAgent`.
- Enlaza los túneles a `127.0.0.1`.
- Comprueba qué se aplica con `ssh -G host` en vez de suponerlo.

## Servidor

- Entra con un usuario normal y eleva con `sudo`: cada acción tiene un responsable.
- Desactiva las contraseñas **después** de confirmar que tu llave funciona.
- Permite solo los grupos que necesitan acceso, con `AllowGroups`.
- Limita el puerto 22 en el firewall a redes conocidas o al bastión.
- Cambiar el puerto reduce el ruido en los logs. No es un control de seguridad.

## Cambios seguros en un servidor remoto

1. Mantén una sesión abierta durante todo el cambio.
2. Valida con `sudo sshd -t`.
3. Recarga, no reinicies.
4. Prueba desde una terminal **nueva**.
5. Cierra la primera sesión solo cuando la nueva funcione.

Ten otra vía de entrada antes de tocar nada: una consola del proveedor o una reversión programada.

## Automatización

- Guarda la host key en el pipeline como un valor verificado. Ejecutar `ssh-keyscan` en cada build confía en quien responda.
- Usa `BatchMode=yes` y `ConnectTimeout`, para que nada espere un teclado.
- Restringe la llave en el servidor con `restrict` y `command=`.
- Prefiere credenciales de corta duración (certificados, OIDC) a llaves permanentes.

## Lista de revisión

- [ ] Sin acceso por contraseña ni como root
- [ ] Cada llave autorizada tiene un dueño conocido
- [ ] Sin llaves en desuso ni RSA de menos de 3072 bits
- [ ] Las llaves de automatización tienen un comando forzado
- [ ] Los pipelines verifican las host keys
- [ ] Existe un acceso de emergencia probado
