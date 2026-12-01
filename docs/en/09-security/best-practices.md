# Security best practices

Templates in [`templates/security`](../../../templates/security/verify-image.sh), tested in the lab.

## Code

| Vulnerability | Instead of | Use |
|---|---|---|
| SQL injection | Joining text, escaping by hand | Parameters; names of columns from a fixed list |
| Command injection | `shell=True`, `system` | A list of arguments, and `--` |
| Path traversal | `startswith`, removing `..` | Resolve the path and check that it is inside |
| XSS | Joining HTML | A template engine that escapes, CSP |
| SSRF | Searching for forbidden texts in the URL | Parse, list of domains, resolve and require public addresses |
| Deserialization | `pickle`, `yaml.load` | JSON with a schema, `yaml.safe_load` |
| Broken authorization | Checking only the session | Filtering by the owner in the query itself |
| CSRF | Only the cookie | `SameSite`, token, verifying `Origin` |
| Race | Checking and then acting | One atomic operation, or a lock |

In SSRF, between checking and connecting the DNS can change its answer: connect to the **address you verified**, do not follow redirects without checking them again, and restrict the output network.

## Passwords

- Argon2id (19 MiB, 2 iterations) or scrypt (N=2^17, r=8, p=1), with the parameters in the value. The lab uses less so that it runs fast.
- Compare in constant time.
- Recalculate when entering if the parameters are old.
- Length of 12 or more, without composition rules or forced changes; reject the leaked ones.
- Limit attempts by account **and** by address. The same answer whether or not the user exists.
- MFA, preferably passkeys: they resist phishing.

## Secrets

- Not in the code, the image, the arguments, the URL or the logs.
- With an expiration and an owner. What cannot be rotated without fear is already an incident.
- One per service and environment.
- A recognizable prefix in your own tokens (`acme_`): that way they are detected.
- Exceptions of the scanner by **exact value**, never by folder: tests and documentation also leak real ones.

## Dependencies

- Lock file with hashes, and installation that requires it (`npm ci`, `uv sync --frozen`, `--require-hashes`).
- A single index. With `--extra-index-url`, pip chooses the highest version of **any**.
- Wait some days before adopting a new version, except security fixes. Malicious ones are usually discovered in hours or days.
- Do not run installation scripts if it is not necessary.
- Before adding one: is it necessary? who maintains it? what does it bring with it?
- Remove the unused ones.

## Pipeline

- Minimum permissions (`permissions: {}` and raise by job).
- Actions pinned to a commit, with the version in a comment.
- Values of the event through environment variables, never `${{ }}` inside of a script.
- No `pull_request_target` with the code of the pull request.
- `persist-credentials: false`.
- OIDC instead of keys; environments with approval for production.
- Ephemeral runners. Never your own runners in public repositories.

Ready to copy: [`scan.yml`](../../../templates/security/scan.yml).

## Verify

- By digest, with the expected identity or key, and with what it was signed **for** (environment).
- What is verified is what is deployed: pass the digest to the next step.
- A verification whose result is ignored (`|| true`) is worse than none.
- Test that it **rejects**: without signature, another key, another repository, another environment.

## Security headers

```text
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Set-Cookie: __Host-session=...; Secure; HttpOnly; SameSite=Lax; Path=/
```
