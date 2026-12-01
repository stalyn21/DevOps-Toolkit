# Security use cases

## Prevent secrets from being published

Copy [`gitleaks.toml`](../../../templates/security/gitleaks.toml) and change the prefix. Three barriers, because each one can be skipped:

```bash
gitleaks git . --pre-commit --staged --redact --config gitleaks.toml   # 1. before the commit
gitleaks git . --redact --config gitleaks.toml                         # 2. in the CI
gh repo edit --enable-secret-scanning --enable-secret-scanning-push-protection   # 3. in GitHub
```

## A secret was published

1. **Revoke and replace it.** Minutes matter: bots watch public repositories.
2. Review its use since it was published.
3. Look for copies: forks, clones, caches, logs, images.
4. Clean the history if it is worth it: see [Git](../03-git/security.md).
5. Add the rule that would have detected it.

## Rotate without an outage

```mermaid
flowchart LR
  A[Create the new one] --> B[The server accepts both] --> C[The clients change] --> D[Nobody uses the old one] --> E[Revoke the old one]
```

Measure the use of the old one before revoking it. The first rotation is done in calm, not during an incident.

## Share secrets in Git

With [`sops.yaml`](../../../templates/security/sops.yaml) copied as `.sops.yaml`:

```bash
age-keygen -o ~/.config/sops/age/keys.txt
sops encrypt -i secrets.yaml
git add .sops.yaml secrets.yaml
```

When someone leaves:

```bash
# 1. Remove the public key from .sops.yaml
sops updatekeys -y secrets.yaml
sops rotate -i secrets.yaml
# 2. Change the secrets themselves: that person knew them, and Git keeps the old version
```

`updatekeys` does not change which fields are encrypted. To apply a new `encrypted_regex`, decrypt and encrypt again.

## Sign and verify a release

```bash
digest=$(docker buildx imagetools inspect registry.example.com/shop:1.4.0 --format '{{.Manifest.Digest}}')
syft "registry.example.com/shop@$digest" -o cyclonedx-json=sbom.json
cosign sign --yes -a environment=production "registry.example.com/shop@$digest"
cosign attest --yes --type cyclonedx --predicate sbom.json "registry.example.com/shop@$digest"
```

Before deploying, with [`verify-image.sh`](../../../templates/security/verify-image.sh):

```bash
image=$(REPOSITORY=registry.example.com/shop COSIGN_KEY=cosign.pub ./verify-image.sh "registry.example.com/shop@$digest")
kubectl set image deployment/shop "shop=$image"
```

## Evaluate an advisory

1. Do I use it? Search in the SBOM of **what is deployed**, not in the code.
2. Is my version in the range? By number: `1.10.0` is later than `1.9.3`.
3. Is the advisory current, or was it withdrawn?
4. Is there a VEX from the provider? Only `not_affected` **with a justification** rules it out.
5. Is it reachable and exposed? Is it being exploited?
6. Decide: update, mitigate, or accept with an owner and a date. Write down why.

```bash
jq -r '.components[] | select(.name == "libxml2") | "\(.name) \(.version)"' sbom.json
curl -fsS https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json | jq '.vulnerabilities[] | select(.cveID == "CVE-2024-3094")'
curl -fsS 'https://api.first.org/data/v1/epss?cve=CVE-2024-3094' | jq '.data'
```

## Issue internal certificates

For one service, a local authority with OpenSSL, as in the exercise `certificate`. For several, something that renews them by itself: step-ca, cert-manager or the one of your cloud.

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: shop
spec:
  secretName: shop-tls
  duration: 720h
  renewBefore: 240h
  privateKey: { algorithm: ECDSA, size: 256, rotationPolicy: Always }
  dnsNames: [shop.example.com]
  usages: [server auth]
  issuerRef: { name: internal, kind: ClusterIssuer }
```

## Credentials without secrets in the CI

```yaml
permissions:
  id-token: write
  contents: read
```

In the cloud, the condition must fix repository **and** branch or environment:

```json
{"StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com", "token.actions.githubusercontent.com:sub": "repo:example/shop:environment:production"}}
```

## Receive vulnerability reports

[`SECURITY.md`](../../../templates/security/SECURITY.md) in the repository, and private reporting enabled:

```bash
gh api -X PUT repos/OWNER/REPO/private-vulnerability-reporting
```
