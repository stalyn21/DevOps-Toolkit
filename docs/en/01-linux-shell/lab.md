# Linux lab

## Environment

A Debian container with a regular user, without privileges, and limited to 1 CPU and 256 MiB. `/mnt/disk`, `/mnt/logs` and `/mnt/spool` are small disks in memory, so you can fill them without affecting your machine.

```bash
./lab up linux
./lab shell linux
```

Inside, each scenario breaks something and verifies your repair:

```bash
scenario list
scenario start disk-full
cd ~/work/disk-full
scenario check disk-full
scenario restart disk-full    # deletes your attempt
scenario stop memory          # stops its processes
```

Some scenarios leave processes running. `./lab down linux` ends them all and empties the disks of `/mnt`, but keeps `~/work`: use `restart` to practice those again.

## Scenarios

| Scenario | Problem | Level |
|---|---|---|
| `disk-full` | A disk is full | Basic |
| `permissions` | An application without the right permissions | Basic |
| `port` | Another process holds the port | Basic |
| `logs` | Find who causes the errors | Basic |
| `inodes` | No space, with free bytes | Intermediate |
| `deleted-file` | `df` and `du` disagree | Intermediate |
| `memory` | One of three processes leaks | Intermediate |
| `cpu` | One of three uses everything, and must save its state | Intermediate |
| `cron` | It works in the terminal and fails from cron | Intermediate |
| `dns` | A name does not resolve | Intermediate |
| `zombie` | A parent does not collect its children | Advanced |
| `script` | A backup that fails in silence | Advanced |

The verification looks at the result, so there are several valid solutions. It rejects the shortcuts that would cause harm in real life: deleting the database to free space, `chmod 777`, `kill -9` or stopping healthy processes.

## Hints

<details>
<summary>disk-full, inodes, deleted-file</summary>

Compare `df -h`, `df -i` and `du -ah`. `ls` does not show hidden folders, and `lsof +L1` shows what `du` cannot see.

</details>

<details>
<summary>port, memory, cpu</summary>

`ss -ltnp` and `ps -eo pid,pcpu,rss,args`. Wait a few seconds so that the difference is noticeable.

</details>

<details>
<summary>permissions</summary>

`namei -l app/config/key.pem`. A folder needs `x` to be entered.

</details>

<details>
<summary>zombie</summary>

Think of `wait`: what does the parent have to do after `fork`? Restart it to apply your change. Checking takes several seconds.

</details>

<details>
<summary>dns</summary>

Ask for each name with `dig @127.0.0.1 -p 5353`, and follow the alias to its destination. The server reads its files when it starts.

</details>

<details>
<summary>script, cron</summary>

Run `shellcheck` first. For `script`, see [safe scripts](best-practices.md#safe-scripts) and test a file that you cannot read. For `cron`, compare the folder and the `PATH`.

</details>

<details>
<summary>logs</summary>

The status is column 9. Searching for `5` in the whole line gives another answer.

</details>

## Practice systemd

The container does not run systemd, because it would need more privileges. From your machine, if it uses systemd, validate the templates without installing them:

```bash
bash templates/linux/test.sh
```

You can also run units as your own user, without `sudo`:

```bash
systemd-run --user --wait --pipe --property=MemoryMax=100M -- id
systemd-analyze calendar 'Mon..Fri 09:00'
```

## Verify and clean up

From your machine:

```bash
./lab test linux
./lab reset linux
```

The test solves every scenario in a separate container, so it does not touch your work, and takes a few minutes. `reset` deletes your work.
