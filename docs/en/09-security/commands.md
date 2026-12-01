# Security commands

## Secrets in the code

```bash
gitleaks git . --redact
gitleaks dir . --redact
gitleaks git . --pre-commit --staged --redact
gitleaks git . --log-opts='origin/main..HEAD' --redact
gitleaks git . --report-path report.json --redact
gitleaks git . --baseline-path report.json --redact     # only what is new
```

## SBOM

```bash
syft dir:. -o cyclonedx-json=sbom.json
syft registry.example.com/shop:1.4.0 -o spdx-json=sbom.spdx.json
jq -r '.components[] | "\(.name) \(.version)"' sbom.json | sort
```

## Vulnerabilities

```bash
grype sbom:sbom.json --only-fixed --fail-on high
grype registry.example.com/shop:1.4.0 --vex vex.json
osv-scanner scan source --recursive .
trivy image --ignore-unfixed --severity HIGH,CRITICAL --exit-code 1 registry.example.com/shop:1.4.0
pip-audit -r requirements.txt
npm audit --omit=dev --audit-level=high
```

## Sign and verify

```bash
cosign generate-key-pair
cosign sign --yes --key cosign.key -a environment=production registry.example.com/shop@sha256:DIGEST
cosign verify --key cosign.pub -a environment=production registry.example.com/shop@sha256:DIGEST
cosign attest --yes --key cosign.key --type cyclonedx --predicate sbom.json registry.example.com/shop@sha256:DIGEST
cosign verify-attestation --key cosign.pub --type cyclonedx registry.example.com/shop@sha256:DIGEST
cosign sign-blob --yes --key cosign.key --bundle release.bundle release.tar.gz
cosign verify-blob --key cosign.pub --bundle release.bundle release.tar.gz
```

Without keys, with the identity of the CI:

```bash
cosign sign --yes registry.example.com/shop@sha256:DIGEST
cosign verify --certificate-identity='https://github.com/example/shop/.github/workflows/release.yml@refs/tags/v1.4.0' --certificate-oidc-issuer=https://token.actions.githubusercontent.com registry.example.com/shop@sha256:DIGEST
gh attestation verify release.tar.gz --repo example/shop
```

## Encrypt files

```bash
age-keygen -o key.txt
age-keygen -y key.txt                                   # the public one
age -r PUBLIC_KEY -o file.age file
age -d -i key.txt -o file file.age
export SOPS_AGE_KEY_FILE=key.txt
sops encrypt -i secrets.yaml
sops edit secrets.yaml
sops decrypt secrets.yaml
sops set secrets.yaml '["database"]["password"]' '"new"'
sops updatekeys -y secrets.yaml                         # applies the recipients of .sops.yaml
sops rotate -i secrets.yaml                             # new data key
sops exec-env secrets.yaml 'printenv | sort'
```

## Random

```bash
openssl rand -hex 32
openssl rand -base64 32
python3 -c 'import secrets; print(secrets.token_urlsafe(32))'
```

## Certificates

```bash
openssl x509 -in server.crt -noout -subject -issuer -dates -ext subjectAltName,extendedKeyUsage
openssl x509 -in server.crt -noout -checkend 1209600    # does it expire in 14 days?
openssl verify -CAfile ca.crt -untrusted intermediate.crt server.crt
openssl s_client -connect example.com:443 -servername example.com -verify_return_error -brief </dev/null
openssl x509 -in server.crt -noout -pubkey | sha256sum  # both must
openssl pkey -in server.key -pubout | sha256sum         # be equal
openssl req -in server.csr -noout -text
```

## Integrity

```bash
sha256sum --check --strict checksums.txt
pip hash package.whl
pip install --require-hashes --no-deps -r requirements.txt
npm ci --ignore-scripts
go mod verify
```

## Workflows

```bash
zizmor --offline .github/workflows
zizmor --offline --persona pedantic .github/workflows
zizmor --fix=safe .github/workflows
actionlint
```

## Static analysis

```bash
semgrep scan --config p/default --error
bandit -r src -ll
gosec ./...
shellcheck script.sh
hadolint Dockerfile
```
