# Linux y shell

Casi todos los servidores, contenedores y pipelines corren Linux. Saber cómo maneja procesos, memoria, archivos y redes permite diagnosticar con evidencia en lugar de reiniciar y esperar suerte.

1. [Conceptos](concepts.md): procesos, archivos, permisos, memoria y shell
2. [Arquitectura](architecture.md): kernel, arranque, systemd, almacenamiento, red y aislamiento
3. [Comandos](commands.md): referencia para el día a día
4. [Buenas prácticas](best-practices.md): scripts seguros, servicios, discos y cambios
5. [Casos de uso](use-cases.md): publicar un servicio, programar tareas, analizar logs, ampliar un disco
6. [Diagnóstico](troubleshooting.md): del síntoma a la causa
7. [Seguridad](security.md): privilegios, endurecimiento, auditoría e incidentes
8. [Laboratorio](lab.md): doce sistemas rotos para reparar

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿El servidor está lento? | `uptime`, `vmstat 1`, `/proc/pressure` |
| ¿Disco lleno y `du` no encuentra nada? | Un archivo borrado sigue abierto: `lsof +L1` |
| ¿Quién usa un puerto? | `ss -ltnp` |
| ¿Por qué falló un servicio? | `systemctl status` y `journalctl -u` |
| ¿Detener un proceso? | `SIGTERM`, esperar, y `SIGKILL` solo como último recurso |
| ¿Programar una tarea? | Un timer de systemd, o cron si es simple |
| ¿`chmod 777`? | Nunca. Corrige el dueño o el grupo |
| ¿Un script de más de 200 líneas? | Considera Python o Go |
