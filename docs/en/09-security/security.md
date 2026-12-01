# Secure the pipeline and respond

## The CI is production

Whoever controls the CI controls what is deployed. It has secrets, writes in the registry and runs code of strangers (your dependencies).

| Risk | Control |
|---|---|
| A pull request runs code with secrets | `pull_request`, approval for new collaborators |
| Text of an issue that is executed | Environment variables, never `${{ }}` in scripts |
| A compromised action | Pinned commit, minimum permissions, restricted output |
| A dependency that steals variables | Installing and publishing in different jobs |
| A poisoned cache | Without cache in the job that publishes |
| A persistent runner | Ephemeral |
| Modified workflow | CODEOWNERS in `.github/`, mandatory review |

## The security tools are also dependencies

They run with access to everything. Scanners and their actions have been compromised: tags that were moved to malicious code that stole the secrets of the CI.

- Pinned by digest or checksum, and verified.
- In a job without secrets and with read permission.
- Wait some days before adopting a version.
- Without network, if they can work that way.

The lab applies it: see [`fetch.sh`](../../../labs/security/fetch.sh).

## Protect the keys

| Key | Where |
|---|---|
| Signing images | Without keys (OIDC), or a KMS |
| Root authority | Offline, HSM |
| Intermediate authority | KMS or HSM |
| Signing commits | Hardware key |
| Recovery | Two people, in different places |

Test the recovery. A lost key without a copy is also an incident.

## Detect

- Use of a credential from a new place or at an unusual hour.
- **Canary tokens:** credentials that nobody uses, placed where they would be stolen. Any use is an alarm.
- Changes in permissions, rulesets, webhooks and deploy keys.
- Entries in the transparency log with your identity that you did not make.
- Output connections of the CI towards unknown destinations.

## Respond

```mermaid
flowchart LR
  D[Detect] --> C[Contain] --> E[Eradicate] --> R[Recover] --> L[Learn]
  C -.->|preserve evidence| E
```

1. **Name someone in charge**, and a channel that the attacker does not read.
2. **Write down everything** with the time, in UTC.
3. **Preserve** before cleaning: snapshots, logs, memory.
4. **Contain** in the least destructive way: isolate, revoke, block.
5. **Scope:** what could be reached with what was stolen. Assume that it was.
6. **Eradicate** the way in, not only the symptom. Rebuild; do not clean.
7. **Notify:** there may be legal deadlines. Involve who decides it early.
8. **Learn** without blame: what would have prevented it, or detected it sooner?

## A malicious dependency

1. Do not run it again, not even to study it.
2. Who installed it? Search for the version in lock files, SBOM and logs of the CI.
3. Revoke **everything** those machines could read: CI, developers, registries, cloud.
4. Pin the previous version, and clear the caches.
5. Did you publish something since then? Withdraw it and warn.

## Minimum checklist

- [ ] MFA for everyone, resistant to phishing for those who administer
- [ ] Nobody publishes directly to `main`
- [ ] Secret scanning with push protection
- [ ] CI with minimum permissions, pinned actions and OIDC
- [ ] Lock files with hashes, and automatic updates
- [ ] SBOM, signature and **verification** before deploying
- [ ] Backups that the attacker cannot delete, and restored this quarter
- [ ] Response plan rehearsed this year
