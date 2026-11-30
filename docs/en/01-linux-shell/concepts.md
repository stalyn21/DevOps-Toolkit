# Linux concepts

## Processes

A process is a running program, with a PID, a parent, a user, a working directory, an environment and open files. `fork` copies it and `exec` replaces its program.

| State | Meaning |
|---|---|
| `R` | Running, or waiting for CPU |
| `S` | Sleeping, waiting for an event |
| `D` | Uninterruptible wait, usually disk or network storage |
| `T` | Stopped |
| `Z` | Zombie: it finished, and its parent has not read its result |

A zombie uses no memory or CPU, only a PID, and cannot be killed: the parent must be fixed or stopped. If the parent ends, PID 1 adopts and collects it.

## Signals

| Signal | Use | Can be handled? |
|---|---|---|
| `TERM` (15) | Ask it to finish in an orderly way | Yes |
| `INT` (2) | Ctrl+C | Yes |
| `HUP` (1) | Terminal closed; many services reload configuration | Yes |
| `QUIT` (3) | Finish with a core dump | Yes |
| `KILL` (9) | Finish immediately, without cleaning up | No |
| `STOP` (19) | Pause | No |

A shell returns `128 + signal` when a process dies because of one: 137 is `KILL` and 143 is `TERM`.

## Files and inodes

A name in a folder points to an inode, which holds the owner, permissions, dates and location of the data. From that follows:

- A **hard link** is another name for the same inode, in the same file system. A **symbolic link** is a file that contains a path.
- Deleting removes the name. The space is freed when there are no names **and** no process has it open.
- Deleting depends on the permissions of the **folder**, not of the file.
- The disk can be full for lack of inodes, with free bytes.
- `mv` in the same file system is atomic: others see the old file or the new one, never half of it.

## File descriptors

Each process numbers its open files: `0` input, `1` output, `2` errors. They can be files, pipes or sockets. Redirections are processed from left to right:

```bash
command >out.log 2>&1     # both to the file
command 2>&1 >out.log     # errors to the terminal, output to the file
```

## Permissions

Read, write and execute, for the owner, the group and others. Only the first class that matches applies: an owner without permission is not helped by the group.

| Permission | In a file | In a folder |
|---|---|---|
| `r` (4) | Read it | List names |
| `w` (2) | Modify it | Create and delete entries (also needs `x`) |
| `x` (1) | Run it | Enter and access its content |
| setuid (4000) | Runs as its owner | No effect |
| setgid (2000) | Runs with its group | New files inherit the group |
| sticky (1000) | No effect | Only the owner deletes, as in `/tmp` |

`umask` removes permissions from new files: with `027`, files are created as `640` and folders as `750`.

## Memory

- **Resident (RSS):** physical memory in use, including shared pages. Adding up the RSS of several processes counts them more than once; **PSS** divides them.
- **Virtual (VSZ):** reserved addresses. A high value is not a problem by itself.
- **Page cache:** files kept in memory, freed when needed. That is why `available` matters, not `free`.
- **OOM killer:** without memory, the kernel kills the process with the highest score, or one inside the cgroup that exceeded its limit.

## Load and pressure

The load average counts processes running, waiting for CPU **or** in state `D`. High load with idle CPU usually means disk. Pressure (PSI) is more direct: the percentage of time that work was stalled.

```bash
nproc
cat /proc/loadavg
cat /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io
```

## Shell

Before running a line, Bash expands braces, `~`, variables and commands, then splits the unquoted results into words and expands wildcards. Quotes prevent the last two:

```bash
file="my report.txt"
rm $file        # two files: 'my' and 'report.txt'
rm -- "$file"   # one
```
