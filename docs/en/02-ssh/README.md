# SSH

SSH gives you an encrypted and authenticated channel to another machine. It carries remote shells, file copies, Git operations and tunnels.

1. [Concepts](concepts.md): keys, algorithms, host verification and certificates
2. [Architecture](architecture.md): how a connection works, bastions and tunnels
3. [Commands](commands.md): reference for daily work
4. [Best practices](best-practices.md): recommendations and their reasons
5. [Use cases](use-cases.md): two GitHub accounts, bastion, deploy keys, rotation
6. [Troubleshooting](troubleshooting.md): from the error message to the solution
7. [Security](security.md): server hardening, certificates and incident response
8. [Lab](lab.md): practice everything without touching your machine

## Quick decisions

| Question | Answer |
|---|---|
| Which key should I create? | Ed25519 |
| When RSA? | Only if the other side does not support Ed25519. Use 4096 bits |
| Passphrase? | Yes for people. Automation uses restricted keys without one |
| One key for everything? | No: one per device, and one per automated task |
| Jump through a server? | `ProxyJump`, not agent forwarding |
| Many people or servers? | Certificates with a short lifetime |
