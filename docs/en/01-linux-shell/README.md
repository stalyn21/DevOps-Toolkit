# Linux and shell

Almost every server, container and pipeline runs Linux. Knowing how it manages processes, memory, files and networks lets you diagnose with evidence instead of restarting and hoping.

1. [Concepts](concepts.md): processes, files, permissions, memory and shell
2. [Architecture](architecture.md): kernel, boot, systemd, storage, network and isolation
3. [Commands](commands.md): reference for daily work
4. [Best practices](best-practices.md): safe scripts, services, disks and changes
5. [Use cases](use-cases.md): publish a service, schedule, analyze logs, extend a disk
6. [Troubleshooting](troubleshooting.md): from the symptom to the cause
7. [Security](security.md): privileges, hardening, audit and incidents
8. [Lab](lab.md): twelve broken systems to repair

## Quick decisions

| Question | Answer |
|---|---|
| Is the server slow? | `uptime`, `vmstat 1`, `/proc/pressure` |
| The disk is full and `du` finds nothing? | A deleted file is still open: `lsof +L1` |
| Who is using a port? | `ss -ltnp` |
| Why did a service fail? | `systemctl status` and `journalctl -u` |
| Stop a process? | `SIGTERM`, wait, and `SIGKILL` only as a last resort |
| Schedule a task? | A systemd timer, or cron if it is simple |
| `chmod 777`? | Never. Fix the owner or the group |
| A script of more than 200 lines? | Consider Python or Go |
