# Security troubleshooting

## Method

Do not disable the verification to "see if it works" (`-k`, `--insecure`, `verify=False`, `--no-verify`): it stays there. Find out **which** check fails.

## certificate verify failed

```bash
openssl s_client -connect example.com:443 -servername example.com -showcerts </dev/null
openssl verify -CAfile ca.crt -untrusted intermediate.crt server.crt
date -u
```

| Message | Cause |
|---|---|
| `unable to get local issuer certificate` | The server does not send the intermediate, or you do not trust the authority |
| `self-signed certificate in certificate chain` | Private authority: add **that** one, do not disable |
| `certificate has expired` / `not yet valid` | Dates, or the clock |
| `Hostname mismatch` | The name is not in `subjectAltName` |
| `unsuitable certificate purpose` | `extendedKeyUsage` does not include serverAuth |
| `ee key too small`, `ca md too weak` | Short key or SHA-1 |
| `key values mismatch` | The key is not that of the certificate |
| It works in the browser, but not in curl | The browser downloads the missing intermediate |

## gitleaks finds nothing, or too much

- A custom configuration **replaces** the rules, unless `[extend] useDefault = true`.
- `keywords` is a previous filter: if none appears, the rule is not evaluated.
- Anchor with `\b`, or it will match parts of other words.
- `regexTarget = "line"` in an exception also hides a real secret in the same line: use `secret`.
- `gitleaks git` only looks at commits; `gitleaks dir`, at files.

## sops

| Message | Cause |
|---|---|
| `no matching creation rules found` | `path_regex` does not match the path from `.sops.yaml` |
| `Failed to get the data key` | Your key is not among the recipients, or `SOPS_AGE_KEY_FILE` is missing |
| `MAC mismatch` | It was edited without sops: recover it from Git |
| Everything is encrypted | `encrypted_regex` is missing |
| Someone who left can still read it | Data key not rotated, and old versions in Git |

## cosign

| Message | Cause |
|---|---|
| `no signatures found` | Without signature, or the tag points to another digest |
| `no matching signatures` | Another key or identity, or the annotations do not match |
| `error getting signing config from TUF` | Without internet: `--use-signing-config=false` |
| The identity does not match | It includes the **path of the workflow and the reference**: compare it literally |
| It does not work with a copy of the image | Copy also the signatures: `cosign copy` |

`--insecure-ignore-tlog` renounces the public log, which reveals uses of your key that you did not make. Only without internet.

## pip: hashes are required, hashes do not match

- `In --require-hashes mode, all requirements must have their versions pinned`: also the transitive ones. Generate the file with `uv pip compile --generate-hashes` or `pip-compile`.
- `THESE PACKAGES DO NOT MATCH THE HASHES`: do not copy the new one. Find out why it changed: another platform, or an altered file.

## Invalid token

```bash
python3 -c 'import base64, json, sys; print([json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))) for p in sys.argv[1].split(".")[:2]])' "$TOKEN"
```

Look at `exp` (clock), `aud`, `iss` and the algorithm. Do not paste real tokens in web pages.

## zizmor

| Finding | Correction |
|---|---|
| `template-injection` | The value, to an environment variable |
| `dangerous-triggers` | `pull_request`, or separating into two workflows |
| `excessive-permissions` | `permissions: {}` and by job |
| `unpinned-uses` | Commit of 40 characters |
| `artipacked` | `persist-credentials: false` |
| `cache-poisoning` | No shared cache in what publishes |

## Too many vulnerabilities

1. Update the base image: it usually removes the majority.
2. A smaller base (slim, distroless).
3. Only those that have a fix.
4. Prioritize: exploited and exposed first.
5. VEX with a justification for those that do not affect you, and a review date.
