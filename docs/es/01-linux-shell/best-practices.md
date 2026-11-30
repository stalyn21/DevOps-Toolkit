# Buenas prácticas de Linux

## Scripts seguros

Parte de [`templates/linux/script.sh`](../../../templates/linux/script.sh): argumentos, bloqueo, limpieza y escritura atómica.

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
shopt -s inherit_errexit
```

| Opción | Qué hace | Límite |
|---|---|---|
| `-e` | Sale ante un error | Se ignora dentro de `if`, `&&`, `\|\|` y las funciones que llaman |
| `-u` | Falla con variables no definidas | Usa `${x:-}` si es opcional |
| `-o pipefail` | Una tubería falla si falla alguna parte | `grep -q` o `head` pueden causar `SIGPIPE` antes |
| `-E` | Las funciones heredan el trap `ERR` | No sustituye el manejo de errores |
| `inherit_errexit` | `-e` también aplica dentro de `$(...)` | Bash 4.4 o posterior |

`set -e` es una red de seguridad, no manejo de errores. Estas dos formas esconden la falla:

```bash
local value=$(command)            # 'local' tiene éxito. Declara y asigna por separado
if function_with_steps; then :; fi  # -e no aplica dentro de la función
```

- Pon comillas en toda expansión, usa `--` antes de nombres de archivo y ejecuta `shellcheck`.
- `rm -rf "${dir:?}/cache"` se detiene si la variable está vacía.
- No proceses la salida de `ls`: usa comodines, o `find -print0` con `read -d ''`.
- Escribe en un temporal **en la misma carpeta** y luego `mv`.
- `flock` para que dos ejecuciones no se solapen, `timeout` para lo que depende de la red.
- Hazlo idempotente: ejecutarlo dos veces deja el mismo resultado.
- Errores a `stderr`, un código de salida útil, y nada de `eval` con datos externos.

## Servicios

Parte de [`app.service`](../../../templates/linux/app.service), [`backup.service`](../../../templates/linux/backup.service) y [`backup.timer`](../../../templates/linux/backup.timer).

- Un usuario por servicio, sin shell y sin `sudo`.
- `Restart=on-failure` con un límite, para que una falla permanente sea visible.
- Límites de memoria, procesos y archivos.
- Registros a `stdout`; journald añade fecha, unidad y rotación.
- Apagado ordenado con `SIGTERM`, dentro de `TimeoutStopSec`.

## Tareas programadas

| | cron | systemd timer |
|---|---|---|
| Simple | Sí | Dos archivos |
| Registros y estado | Correo o manual | journald y `systemctl` |
| Recupera ejecuciones perdidas | No | `Persistent=true` |
| Evita solapamiento | Requiere `flock` | Sí, por unidad |
| Límites y aislamiento | No | Sí |

En ambos: rutas absolutas, entorno explícito, UTC en servidores, y una alerta cuando la tarea **no** se ejecuta.

## Discos y registros

- Alerta antes de que se llene, por bytes **e** inodos, idealmente por tendencia.
- Separa `/var/lib` de las bases de datos de los registros.
- Rota con un límite de tamaño. Sin una señal de recarga, `logrotate` deja al proceso escribiendo en el archivo anterior.
- En `/etc/fstab` usa `UUID=`, y `nofail` en discos no esenciales. Prueba con `findmnt --verify` antes de reiniciar.
- Un respaldo existe cuando se ha restaurado.

## Cambios

- Configuración en Git y aplicada con automatización; el servidor no se edita a mano.
- Valida antes de recargar: `nginx -t`, `sshd -t`, `visudo -c`, `systemd-analyze verify`.
- Mantén una segunda sesión abierta al tocar SSH, red o firewall.
- Anota el valor anterior y cómo volver antes de cambiarlo.
