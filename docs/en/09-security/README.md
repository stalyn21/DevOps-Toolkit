# Security

Security is not a final phase or a tool: it is deciding what can go wrong, making it difficult, and finding out soon when it happens. Each guide of this handbook has its security page; this one covers what they share: code, secrets, dependencies and supply chain.

1. [Concepts](concepts.md): risk, authentication, cryptography and supply chain
2. [Architecture](architecture.md): threat model, defense in depth and secure pipeline
3. [Commands](commands.md): gitleaks, syft, cosign, sops, OpenSSL and more
4. [Best practices](best-practices.md): code, secrets, dependencies and pipeline
5. [Use cases](use-cases.md): sign a release, rotate a secret, evaluate an advisory
6. [Troubleshooting](troubleshooting.md): from the error message to the solution
7. [Security](security.md): secure the pipeline, and respond to an incident
8. [Lab](lab.md): eleven vulnerabilities to repair, without internet

## Quick decisions

| Question | Answer |
|---|---|
| A secret was published? | Revoke it **first**, clean later |
| How are passwords stored? | Argon2id or scrypt, with salt. Never SHA-256 |
| Validate or escape? | Parameters and typed APIs; validating does not replace them |
| Encrypt or sign? | Encrypting hides; signing proves who and that it did not change |
| Deploy by tag or digest? | Digest: a tag can change |
| Update immediately? | Security fixes yes. The rest, after a few days |
| Does CVSS 9.8 mean urgent? | Only if it affects you: exposed, reachable, exploited |
| My own cryptography? | No |
