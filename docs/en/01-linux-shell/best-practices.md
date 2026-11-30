# Linux best practices

## Safe scripts

Start from [`templates/linux/script.sh`](../../../templates/linux/script.sh): arguments, lock, cleanup and atomic writing.

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
shopt -s inherit_errexit
```

| Option | What it does | Limit |
|---|---|---|
| `-e` | Exits on error | Ignored inside `if`, `&&`, `\|\|` and the functions they call |
| `-u` | Fails on undefined variables | Use `${x:-}` when it is optional |
| `-o pipefail` | A pipeline fails if any part does | `grep -q` or `head` may cause `SIGPIPE` upstream |
| `-E` | The `ERR` trap is inherited by functions | It does not replace handling errors |
| `inherit_errexit` | `-e` also applies inside `$(...)` | Bash 4.4 or later |

`set -e` is a safety net, not error handling. These two lines hide the failure:

```bash
local value=$(command)            # 'local' succeeds. Declare and assign separately
if function_with_steps; then :; fi  # -e does not apply inside the function
```

- Quote every expansion, use `--` before file names, and run `shellcheck`.
- `rm -rf "${dir:?}/cache"` stops if the variable is empty.
- Do not parse `ls`: use globs, or `find -print0` with `read -d ''`.
- Write to a temporary file **in the same folder** and then `mv`.
- `flock` so that two executions do not overlap, `timeout` for what depends on the network.
- Make it idempotent: running it twice leaves the same result.
- Errors to `stderr`, a useful exit code, and no `eval` with external data.

## Services

Start from [`app.service`](../../../templates/linux/app.service), [`backup.service`](../../../templates/linux/backup.service) and [`backup.timer`](../../../templates/linux/backup.timer).

- One user per service, without a shell and without `sudo`.
- `Restart=on-failure` with a limit, so that a permanent failure is visible.
- Memory, process and file limits.
- Logs to `stdout`; journald adds date, unit and rotation.
- Orderly shutdown on `SIGTERM`, below `TimeoutStopSec`.

## Scheduled tasks

| | cron | systemd timer |
|---|---|---|
| Simple | Yes | Two files |
| Logs and status | Email or manual | journald and `systemctl` |
| Recovers missed executions | No | `Persistent=true` |
| Avoids overlap | Needs `flock` | Yes, per unit |
| Limits and isolation | No | Yes |

In both: absolute paths, an explicit environment, UTC on servers, and an alert when the task **does not** run.

## Disks and logs

- Alert before it fills, on bytes **and** inodes, ideally on the trend.
- Separate `/var/lib` of databases from logs.
- Rotate with a size limit. Without a reload signal, `logrotate` leaves the process writing to the old file.
- In `/etc/fstab` use `UUID=`, and `nofail` on non-essential disks. Test with `findmnt --verify` before restarting.
- A backup exists when it has been restored.

## Changes

- Configuration in Git and applied with automation; the server is not edited by hand.
- Validate before reloading: `nginx -t`, `sshd -t`, `visudo -c`, `systemd-analyze verify`.
- Keep a second session open when touching SSH, network or firewall.
- Write down the previous value and how to go back before changing it.
