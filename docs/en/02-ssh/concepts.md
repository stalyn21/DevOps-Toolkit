# SSH concepts

## The two verifications

Every connection answers two different questions:

1. **Is this the right server?** The server proves it owns its *host key*, and you compare it with `known_hosts`.
2. **Are you allowed in?** You prove you own a *private key* whose public part is authorized on the server.

Skipping the first one lets an attacker in the middle pose as the server. The private key never leaves your machine: it only signs data of the current session.

## Key types

| Type | Recommendation | Notes |
|---|---|---|
| `ed25519` | **Default choice** | Small, fast, no parameters to choose |
| `ed25519-sk` | Best for people with high privileges | Needs a FIDO2 device and a touch |
| `rsa` 4096 | Compatibility | Old devices and systems. Never below 3072 |
| `ecdsa` | Only if required | Depends on good randomness for every signature |
| `dsa` | Never | Removed in OpenSSH 10.0 |

RSA keys are not the same as the `ssh-rsa` signature. OpenSSH 8.8 disabled `ssh-rsa` because it uses SHA-1, but the same RSA key still works with `rsa-sha2-256` and `rsa-sha2-512`.

## Files

| File | Where | Purpose | Permissions |
|---|---|---|---|
| `~/.ssh/id_ed25519` | Client | Private key | `600` |
| `~/.ssh/id_ed25519.pub` | Client | Public key, safe to share | `644` |
| `~/.ssh/config` | Client | Settings per host | `600` |
| `~/.ssh/known_hosts` | Client | Host keys you trust | `600` |
| `~/.ssh/authorized_keys` | Server | Public keys allowed in | `600` |
| `/etc/ssh/ssh_host_*_key` | Server | Private host keys | `600` |
| `/etc/ssh/sshd_config` | Server | Server settings | `600` |

## Passphrase and agent

The passphrase encrypts the private key on disk. `ssh-agent` keeps the decrypted key in memory, so you type it once. Whoever can use your agent's socket can sign as you while the key is loaded, but cannot copy the key.

## Certificates

An SSH certificate is a public key signed by an authority (CA), with an identity, allowed users (*principals*) and an expiry date. Servers trust the CA, so you no longer copy keys to each server. They are not X.509 certificates.

## Post-quantum key exchange

Recorded traffic could be decrypted in the future by a quantum computer. OpenSSH uses a hybrid post-quantum key exchange by default since 9.0, and `mlkem768x25519-sha256` since 10.0. It protects the session; keys like Ed25519 still do the authentication.
