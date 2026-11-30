# Laboratorio de Linux

## Entorno

Un contenedor Debian con un usuario normal, sin privilegios, limitado a 1 CPU y 256 MiB. `/mnt/disk`, `/mnt/logs` y `/mnt/spool` son discos pequeños en memoria, así que puedes llenarlos sin afectar tu máquina.

```bash
./lab up linux
./lab shell linux
```

Dentro, cada escenario rompe algo y verifica tu reparación:

```bash
scenario list
scenario start disk-full
cd ~/work/disk-full
scenario check disk-full
scenario restart disk-full    # borra tu intento
scenario stop memory          # detiene sus procesos
```

Algunos escenarios dejan procesos en ejecución. `./lab down linux` los termina todos y vacía los discos de `/mnt`, pero conserva `~/work`: usa `restart` para volver a practicarlos.

## Escenarios

| Escenario | Problema | Nivel |
|---|---|---|
| `disk-full` | Un disco está lleno | Básico |
| `permissions` | Una aplicación con permisos incorrectos | Básico |
| `port` | Otro proceso ocupa el puerto | Básico |
| `logs` | Encontrar quién causa los errores | Básico |
| `inodes` | Sin espacio, con bytes libres | Intermedio |
| `deleted-file` | `df` y `du` no coinciden | Intermedio |
| `memory` | Uno de tres procesos tiene una fuga | Intermedio |
| `cpu` | Uno de tres consume todo, y debe guardar su estado | Intermedio |
| `cron` | Funciona en la terminal y falla desde cron | Intermedio |
| `dns` | Un nombre no resuelve | Intermedio |
| `zombie` | Un padre no recoge a sus hijos | Avanzado |
| `script` | Un respaldo que falla en silencio | Avanzado |

La verificación mira el resultado, así que hay varias soluciones válidas. Rechaza los atajos que harían daño en la vida real: borrar la base para liberar espacio, `chmod 777`, `kill -9` o detener procesos sanos.

## Pistas

<details>
<summary>disk-full, inodes, deleted-file</summary>

Compara `df -h`, `df -i` y `du -ah`. `ls` no muestra carpetas ocultas, y `lsof +L1` muestra lo que `du` no ve.

</details>

<details>
<summary>port, memory, cpu</summary>

`ss -ltnp` y `ps -eo pid,pcpu,rss,args`. Espera unos segundos para que se note la diferencia.

</details>

<details>
<summary>permissions</summary>

`namei -l app/config/key.pem`. A una carpeta le hace falta `x` para poder entrar.

</details>

<details>
<summary>zombie</summary>

Piensa en `wait`: ¿qué debe hacer el padre después de `fork`? Reinícialo para aplicar tu cambio. Comprobarlo tarda varios segundos.

</details>

<details>
<summary>dns</summary>

Consulta cada nombre con `dig @127.0.0.1 -p 5353` y sigue el alias hasta su destino. El servidor lee sus archivos al iniciar.

</details>

<details>
<summary>script, cron</summary>

Ejecuta primero `shellcheck`. Para `script`, mira [scripts seguros](best-practices.md#scripts-seguros) y prueba con un archivo que no puedas leer. Para `cron`, compara la carpeta y el `PATH`.

</details>

<details>
<summary>logs</summary>

El estado es la columna 9. Buscar `5` en toda la línea da otra respuesta.

</details>

## Practicar systemd

El contenedor no ejecuta systemd, porque necesitaría más privilegios. Desde tu máquina, si usa systemd, valida las plantillas sin instalarlas:

```bash
bash templates/linux/test.sh
```

También puedes ejecutar unidades con tu propio usuario, sin `sudo`:

```bash
systemd-run --user --wait --pipe --property=MemoryMax=100M -- id
systemd-analyze calendar 'Mon..Fri 09:00'
```

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test linux
./lab reset linux
```

La prueba resuelve todos los escenarios en un contenedor aparte, así que no toca tu trabajo, y tarda unos minutos. `reset` elimina tu trabajo.
