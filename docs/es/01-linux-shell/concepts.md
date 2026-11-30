# Conceptos de Linux

## Procesos

Un proceso es un programa en ejecución, con un PID, un padre, un usuario, una carpeta de trabajo, un entorno y archivos abiertos. `fork` lo copia y `exec` reemplaza su programa.

| Estado | Significado |
|---|---|
| `R` | Ejecutándose, o esperando CPU |
| `S` | Dormido, esperando un evento |
| `D` | Espera no interrumpible, normalmente disco o almacenamiento en red |
| `T` | Detenido |
| `Z` | Zombi: terminó y su padre no ha leído su resultado |

Un zombi no usa memoria ni CPU, solo un PID, y no se puede matar: hay que corregir o detener al padre. Si el padre termina, el PID 1 lo adopta y lo recoge.

## Señales

| Señal | Uso | ¿Se puede manejar? |
|---|---|---|
| `TERM` (15) | Pedir que termine ordenadamente | Sí |
| `INT` (2) | Ctrl+C | Sí |
| `HUP` (1) | Terminal cerrada; muchos servicios recargan configuración | Sí |
| `QUIT` (3) | Terminar con volcado de memoria | Sí |
| `KILL` (9) | Terminar de inmediato, sin limpiar | No |
| `STOP` (19) | Pausar | No |

Un shell devuelve `128 + señal` cuando un proceso muere por una: 137 es `KILL` y 143 es `TERM`.

## Archivos e inodos

Un nombre en una carpeta apunta a un inodo, que guarda dueño, permisos, fechas y ubicación de los datos. De ahí se deduce:

- Un **enlace duro** es otro nombre del mismo inodo, en el mismo sistema de archivos. Un **enlace simbólico** es un archivo que contiene una ruta.
- Borrar quita el nombre. El espacio se libera cuando no quedan nombres **ni** procesos que lo tengan abierto.
- Borrar depende de los permisos de la **carpeta**, no del archivo.
- El disco puede llenarse por falta de inodos, con bytes libres.
- `mv` en el mismo sistema de archivos es atómico: los demás ven el archivo anterior o el nuevo, nunca la mitad.

## Descriptores de archivo

Cada proceso numera sus archivos abiertos: `0` entrada, `1` salida, `2` errores. Pueden ser archivos, tuberías o sockets. Las redirecciones se procesan de izquierda a derecha:

```bash
command >out.log 2>&1     # ambas al archivo
command 2>&1 >out.log     # errores a la terminal, salida al archivo
```

## Permisos

Lectura, escritura y ejecución, para el dueño, el grupo y los demás. Solo se aplica la primera clase que coincide: a un dueño sin permiso no lo ayuda el grupo.

| Permiso | En un archivo | En una carpeta |
|---|---|---|
| `r` (4) | Leerlo | Listar nombres |
| `w` (2) | Modificarlo | Crear y borrar entradas (requiere además `x`) |
| `x` (1) | Ejecutarlo | Entrar y acceder a su contenido |
| setuid (4000) | Se ejecuta como su dueño | Sin efecto |
| setgid (2000) | Se ejecuta con su grupo | Los archivos nuevos heredan el grupo |
| sticky (1000) | Sin efecto | Solo el dueño borra, como en `/tmp` |

`umask` quita permisos a los archivos nuevos: con `027`, los archivos se crean como `640` y las carpetas como `750`.

## Memoria

- **Residente (RSS):** memoria física en uso, incluidas páginas compartidas. Sumar el RSS de varios procesos las cuenta varias veces; **PSS** las reparte.
- **Virtual (VSZ):** direcciones reservadas. Un valor alto no es un problema por sí solo.
- **Caché de páginas:** archivos conservados en memoria, que se libera si hace falta. Por eso importa `available`, no `free`.
- **OOM killer:** sin memoria, el kernel mata al proceso con mayor puntaje, o a uno dentro del cgroup que superó su límite.

## Carga y presión

La carga promedio cuenta procesos ejecutándose, esperando CPU **o** en estado `D`. Carga alta con CPU libre suele significar disco. La presión (PSI) es más directa: el porcentaje de tiempo en que el trabajo estuvo detenido.

```bash
nproc
cat /proc/loadavg
cat /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io
```

## Shell

Antes de ejecutar una línea, Bash expande llaves, `~`, variables y comandos; luego divide en palabras los resultados sin comillas y expande comodines. Las comillas evitan lo último:

```bash
file="my report.txt"
rm $file        # dos archivos: 'my' y 'report.txt'
rm -- "$file"   # uno
```
