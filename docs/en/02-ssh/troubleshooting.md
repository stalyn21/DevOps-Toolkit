# SSH troubleshooting

## Method

Find out at which stage it fails before changing anything:

```bash
ssh -G host | grep -E '^(hostname|port|user|identityfile|proxyjump) '  # 1. what will it do?
nc -vz -w 5 host.example.com 22                                        # 2. is the port reachable?
ssh -vv host true                                                      # 3. where does it stop?
```

| Last line of `ssh -vv` | Stage |
|---|---|
| `Connecting to` | Network, DNS or firewall |
| `kex_exchange_identification` | The server closed early: limits, bans or another service |
| `Host key verification failed` | Host key |
| `Offering public key` with no `Server accepts key` | The server does not accept that key |
| `Authentication succeeded` and then closes | Shell, account or forced command |

The server knows the exact reason, and does not tell the client:

```bash
sudo journalctl -u ssh -f
```

## Permission denied (publickey)

In order of frequency:

1. **Wrong user.** Look at `user` in `ssh -G host`.
2. **The key is not offered.** Look for `Offering public key` in `ssh -v host`.
3. **The key is not authorized.** Compare fingerprints:

   ```bash
   ssh-keygen -lf ~/.ssh/id_ed25519.pub   # client
   ssh-keygen -lf ~/.ssh/authorized_keys  # server
   ```

4. **Permissions on the server.** If others can write to the home, `.ssh` or `authorized_keys`, the file is ignored:

   ```bash
   chmod go-w ~
   chmod 700 ~/.ssh
   chmod 600 ~/.ssh/authorized_keys
   ```

5. **Server policy:** `AllowUsers`, `AllowGroups` or `RequiredRSASize`.
6. **SELinux**, if the home is in an unusual location: `restorecon -Rv ~/.ssh`.

## Too many authentication failures

The agent offered too many keys. Choose one:

```bash
ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519 user@host
```

## UNPROTECTED PRIVATE KEY FILE

Others can read your key, so SSH ignores it:

```bash
chmod 600 ~/.ssh/id_ed25519
```

If someone else could have read it, replace it.

## REMOTE HOST IDENTIFICATION HAS CHANGED

Either the server was reinstalled, its address was reused, or someone is intercepting you. **Do not delete the entry yet:**

1. Get the new fingerprint through another channel, such as the provider's console.
2. Compare it with the one in the message.
3. Only if they match: `ssh-keygen -R host`.

## no matching host key type found

A very old server only offers `ssh-rsa` (SHA-1). Upgrade it. Meanwhile, limit the exception to that host:

```ssh-config
Host legacy-switch
  HostKeyAlgorithms +ssh-rsa
  PubkeyAcceptedAlgorithms +ssh-rsa
```

## Connection refused or timed out

| Message | Meaning |
|---|---|
| `Connection refused` | The machine answers, but nobody listens on that port |
| `Connection timed out` | A firewall discards packets, or the address is wrong |
| `No route to host` | There is no route, or a firewall rejects it |
| `Could not resolve hostname` | DNS, or an alias missing from your configuration |
| `Connection reset` | The server or something in between cut it |

## The session freezes

- After a while without use: a firewall or NAT forgot the connection. Set `ServerAliveInterval 30`.
- When showing a lot of text: suspect the MTU, common with VPNs.
- To exit: Enter, then `~.`

## Slow login

```bash
time ssh -v host true
```

Look at where it pauses: server DNS (`UseDNS no`), GSSAPI, or scripts such as `.bashrc`.

## scp or rsync fail but ssh works

Something on the server prints text in non-interactive sessions. This must print nothing:

```bash
ssh host true
```

In `.bashrc`, stop before printing: `[[ $- == *i* ]] || return`.

## The tunnel opens but does not work

| Message | Cause |
|---|---|
| `bind: Address already in use` | The local port is taken: use another |
| `administratively prohibited` | The server forbids it: `AllowTcpForwarding` or `PermitOpen` |
| `connect failed: Connection refused` | The server cannot reach the destination |

Remember that the destination of `-L` is resolved **from the server**: `localhost` is the server itself.
