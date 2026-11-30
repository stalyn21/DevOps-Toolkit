# SSH security

## Threats and controls

| Threat | Main control |
|---|---|
| Password guessing | Only public keys |
| Stolen private key | Passphrase, hardware key, short-lived certificates |
| Server impersonation | Verified host keys |
| Compromised bastion | `ProxyJump`, bastion without a shell |
| Leaked automation key | `restrict`, `command=`, `from=` |
| Forgotten access | Inventory, expiry, rotation |

## Server hardening

Create `/etc/ssh/sshd_config.d/10-hardening.conf`. In `sshd_config` **the first value wins**, and on Debian and Ubuntu that folder is read first. Files such as `50-cloud-init.conf` are read in alphabetical order, so a low number prevails:

```text
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AuthenticationMethods publickey
AllowGroups ssh-users
RequiredRSASize 3072
MaxAuthTries 4
LoginGraceTime 20
X11Forwarding no
AllowAgentForwarding no
AllowTcpForwarding no
PermitUserEnvironment no
LogLevel VERBOSE
```

Before applying it, add your user to the group and check your key, or you will lose access:

```bash
sudo groupadd --force ssh-users
sudo usermod -aG ssh-users "$USER"
sudo sshd -t && sudo systemctl reload ssh
sudo sshd -T | grep -E '^(permitrootlogin|passwordauthentication|allowgroups) '
```

Do not copy lists of ciphers from the internet: they age, and often disable newer and better algorithms. The defaults of an updated OpenSSH are good.

## Bastion

```text
AllowTcpForwarding local
PermitOpen app-1.internal:22 app-2.internal:22
PermitTTY no
ForceCommand /usr/sbin/nologin
```

`ProxyJump` only needs forwarding, so the bastion does not need to offer a shell.

## Certificates

Create the CA on an isolated machine, with a passphrase or on hardware. Whoever has it can access every server:

```bash
ssh-keygen -t ed25519 -a 100 -C "user-ca-2026" -f user_ca
```

Sign a key for one person, for 8 hours:

```bash
ssh-keygen -s user_ca -I "ana" -n ana -V +8h -z 1001 id_ed25519.pub
ssh-keygen -Lf id_ed25519-cert.pub
```

`-I` appears in the logs, `-n` lists the allowed users, `-V` sets the validity and `-z` the serial number used to revoke it. On each server:

```text
TrustedUserCAKeys /etc/ssh/user_ca.pub
RevokedKeys /etc/ssh/revoked.krl
```

Revoke before expiry:

```bash
echo "serial: 1001" | ssh-keygen -k -u -f revoked.krl -s user_ca.pub -
ssh-keygen -Q -f revoked.krl id_ed25519-cert.pub
```

> [!WARNING]
> If `RevokedKeys` points to a file that cannot be read, the server refuses **every** public key. Create it empty first with `ssh-keygen -k -f revoked.krl`, and replace it atomically.

Certificates also work for servers. Clients trust a host CA and do not have to accept each fingerprint:

```bash
ssh-keygen -s host_ca -I "app-1" -h -n app-1.internal -V +52w ssh_host_ed25519_key.pub
```

```text
@cert-authority *.internal ssh-ed25519 AAAA... host-ca-2026
```

## Agent forwarding

With `ForwardAgent yes`, root on the destination can use your agent while you are connected. Alternatives, from better to worse:

1. `ProxyJump`, which does not need it.
2. Keys restricted to a path: `ssh-add -h bastion -h "bastion>server" ~/.ssh/id_ed25519`.
3. Confirmation for each use: `ssh-add -c`.

## Incident: a private key was leaked

1. **Remove access first.** Delete the public key from servers and GitHub, or revoke the certificate.
2. **Close open sessions.** Removing a key does not end them:

   ```bash
   who
   sudo loginctl terminate-user ana
   ```

3. **Look for use of the key** by its fingerprint:

   ```bash
   sudo journalctl -u ssh | grep "SHA256:FINGERPRINT"
   ```

4. **Look for persistence:** new `authorized_keys` lines, users, cron jobs and services.
5. **Replace** the key, and every secret that was reachable with it.
6. **Clean the history** if it was in a repository. This does not replace the previous steps: someone may already have a copy.

Generate the new key on a machine you trust. If the server was compromised, rebuild it.
