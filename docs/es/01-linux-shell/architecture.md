# Arquitectura de Linux

## Capas

```mermaid
flowchart TD
A[Aplicaciones] --> B[Bibliotecas: libc]
B -->|llamadas al sistema| K[Kernel]
K --> P[Planificador]
K --> M[Memoria]
  K --> V[VFS: ext4, xfs, tmpfs, proc]
K --> N[Red]
  P & M & V & N --> H[Hardware]
```

`strace` muestra la frontera entre una aplicación y el kernel, así que responde "¿qué archivo busca?" o "¿qué está esperando?" sin el código fuente.

## Arranque

```mermaid
flowchart LR
  F[UEFI] --> G[Bootloader] --> K[Kernel + initramfs] --> S[systemd PID 1] --> T[default target]
```

1. El firmware carga el gestor de arranque.
2. El kernel inicia con `initramfs`, que tiene los controladores para montar la raíz.
3. systemd inicia unidades en paralelo hasta alcanzar el target.

```bash
systemd-analyze blame
systemd-analyze critical-chain
```

## systemd

| Unidad | Propósito |
|---|---|
| `.service` | Un proceso |
| `.timer` | Inicia otra unidad según un horario |
| `.socket` | Inicia un servicio al llegar una conexión |
| `.mount` | Un sistema de archivos |
| `.target` | Un grupo de unidades |
| `.slice` | Una rama del árbol de cgroups, para repartir recursos |

**Orden y dependencia son independientes.** `After=` solo ordena; `Wants=` y `Requires=` solo solicitan. Normalmente hacen falta ambos. `network.target` no significa que haya red: usa `network-online.target` solo si el programa no sabe reintentar.

| `Type=` | Se considera iniciado cuando |
|---|---|
| `simple` | Hace fork, aunque el programa no exista |
| `exec` | El programa se ejecutó |
| `notify` | El programa lo avisa con `sd_notify` |
| `oneshot` | Terminó |

Los archivos en `/etc/systemd/system` tienen prioridad sobre los del paquete en `/usr/lib/systemd/system`. Usa `systemctl edit` para crear un complemento en lugar de copiar la unidad.

## Árbol de archivos

| Ruta | Contenido |
|---|---|
| `/etc` | Configuración de esta máquina |
| `/usr` | Programas y bibliotecas de paquetes |
| `/usr/local`, `/opt` | Software instalado fuera de los paquetes |
| `/var/lib` | Estado de los servicios: bases de datos |
| `/var/log`, `/var/cache` | Registros y datos descartables |
| `/run` | Estado desde el arranque, en memoria |
| `/tmp`, `/var/tmp` | Temporales; el segundo sobrevive a reinicios |
| `/proc`, `/sys` | Información del kernel, no son archivos reales |

## Almacenamiento

```mermaid
flowchart LR
D[Disco] --> P[Partición] --> V[LVM: PV, VG, LV] --> F[ext4 / xfs] --> M[Punto de montaje]
```

| Opción | Elígela para | Considera |
|---|---|---|
| ext4 | Uso general | La cantidad de inodos se fija al formatear |
| xfs | Archivos grandes y trabajo en paralelo | No se reduce de la forma habitual |
| LVM | Ampliar sin detener, snapshots | Un snapshot clásico lleno queda inválido |
| RAID 1/10 | Sobrevivir a la falla de un disco | No es un respaldo |

Una escritura llega primero a la caché de páginas. Solo `fsync` pide que sea durable, así que un corte de energía puede perder datos recientes aunque el programa haya terminado bien.

## Red

```mermaid
flowchart LR
I[Interfaz] --> N[nftables: input] --> S[Socket] --> A[Proceso]
A --> R[Rutas] --> O[nftables: output] --> X[Interfaz]
```

Resolver un nombre sigue `/etc/nsswitch.conf`: normalmente `/etc/hosts` y luego DNS. `dig` consulta directo al servidor DNS, así que puede funcionar mientras la aplicación falla. `getent` sigue el mismo camino que la aplicación.

| Síntoma | Significado |
|---|---|
| `Connection refused` | Llegó, pero nadie escucha (o fue rechazada) |
| Tiempo agotado | Firewall, ruta o equipo apagado |
| `No route to host` | No hay camino, o un firewall lo rechaza |
| `Connection reset` | El otro lado cerró abruptamente |

Un servicio en `127.0.0.1` solo acepta conexiones locales; `0.0.0.0` las acepta por cualquier interfaz IPv4.

## Aislamiento: qué es un contenedor

| Mecanismo | Qué limita |
|---|---|
| Namespaces | Lo que un proceso **ve**: PID, red, montajes, usuarios |
| cgroups v2 | Lo que **usa**: CPU, memoria, E/S, procesos |
| Capabilities | Qué partes de `root` tiene |
| seccomp | Qué llamadas al sistema puede hacer |
| AppArmor / SELinux | A qué objetos accede |

Docker, Kubernetes y systemd combinan estas mismas piezas.
