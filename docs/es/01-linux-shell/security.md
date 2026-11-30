# Seguridad de Linux

## Mínimo privilegio

- Cuentas con nombre; nadie comparte `root`.
- `sudo` limitado a comandos concretos con rutas absolutas, editado con `visudo -f /etc/sudoers.d/nombre`.
- Un comando que abre un shell o un editor equivale a `root`: `vim`, `less`, `find`, `tar`, `docker`.
- Un comodín en sudoers también acepta argumentos que no previste.
- Pertenecer al grupo `docker` equivale a ser `root`.

```text
deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart app.service
```

## Capabilities en lugar de root

Para un puerto menor a 1024, en la unidad:

```ini
[Service]
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
PrivateUsers=no
```

`CAP_SYS_ADMIN`, `CAP_SYS_PTRACE`, `CAP_DAC_OVERRIDE` y `CAP_SYS_MODULE` equivalen casi a `root`.

## Buscar permisos débiles

```bash
sudo find / -xdev -type f -perm /6000 -ls
sudo find / -xdev -type f -perm -0002 -ls
sudo find / -xdev -type d -perm -0002 ! -perm -1000 -ls
sudo find / -xdev \( -nouser -o -nogroup \) -ls
sudo getcap -r / 2>/dev/null
```

## Aislar servicios

`systemd-analyze security app` puntúa de 0 (aislado) a 10 (expuesto). Mide la configuración de la unidad, no si el programa es seguro. Se comprueba que la [plantilla](../../../templates/linux/app.service) puntúe 2 o menos.

| Objetivo | Opciones |
|---|---|
| Sin `root` | `DynamicUser`, `NoNewPrivileges`, `CapabilityBoundingSet=` |
| Archivos | `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, `StateDirectory` |
| Kernel | `ProtectKernelTunables`, `ProtectKernelModules`, `SystemCallFilter` |
| Red | `RestrictAddressFamilies`, `IPAddressDeny` |

## Secretos

- No en argumentos: se ven con `ps`. No en la unidad: `systemctl cat` la muestra a cualquier usuario.
- Los procesos hijos heredan el entorno, y aparece en volcados. Prefiere archivos o `LoadCredential=`.
- `set -x` los imprime y el historial los guarda. Pídelos con `read -rs`.
- Crea el archivo ya cerrado, en lugar de cerrarlo después:

```bash
(umask 077 && printf '%s' "$TOKEN" >token)
```

## Temporales seguros

Un nombre predecible en `/tmp` permite que otro usuario lo cree antes, por ejemplo como enlace. Usa `mktemp` y bórralo con `trap`.

## Entradas ajenas

```bash
bash -c "process $input"                     # mal: ejecuta lo que contenga
process -- "$input"                          # bien
```

Inspecciona un archivo comprimido antes de extraerlo, y hazlo en una carpeta vacía. No uses `curl ... | sudo bash`: descarga, verifica firma o hash, lee y ejecuta.

## Firewall

Niega por defecto y abre lo necesario. Ejemplo para `/etc/nftables.conf`:

```text
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif "lo" accept
    meta l4proto { icmp, ipv6-icmp } accept
    tcp dport 22 ip saddr 10.0.0.0/8 accept
    tcp dport { 80, 443 } accept
  }
}
```

Ajusta la red de SSH a la tuya, valídalo con `nft -c -f` y programa una reversión automática antes de aplicarlo a distancia. Los puertos publicados por Docker no pasan por `input`: ver [seguridad de Docker](../05-docker/security.md).

## Actualizaciones

Aplica las actualizaciones de seguridad automáticamente, y reinicia lo que sigue usando bibliotecas anteriores:

```bash
sudo lsof +c 0 | awk '/DEL/ && /\.so/ { print $1, $2 }' | sort -u
```

## Auditoría

```bash
last -n 20
sudo lastb -n 20
sudo journalctl _COMM=sudo --since today
sudo auditctl -w /etc/passwd -p wa -k identity
sudo ausearch -k identity --start today
```

Envía los registros a otro servidor: quien tenga `root` puede borrar los locales.

## Sospecha de compromiso

1. No apagues ni limpies: la memoria es evidencia. Avisa a quien corresponda.
2. Aíslalo de la red, si es posible desde el hipervisor o la nube.
3. Toma un snapshot del disco, y de la memoria si puedes.
4. Recolecta, guardando en otra máquina:

```bash
date -u
ps auxfww
sudo ss -tanp
sudo lsof -nP +L1
sudo ls -la /proc/*/exe 2>/dev/null | grep deleted
systemctl list-timers --all
sudo ls -la /etc/cron.* /var/spool/cron
sudo find / -xdev -newermt '2 days ago' -type f -ls
```

5. Revoca las credenciales a las que el servidor tenía acceso.
6. Reconstruye desde una imagen conocida. Una máquina comprometida no se limpia, porque sus propios comandos pueden mentir.
