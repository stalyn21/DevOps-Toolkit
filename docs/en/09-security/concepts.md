# Security concepts

## Risk

| Term | Meaning |
|---|---|
| Asset | What has value: data, availability, reputation |
| Threat | What can harm it |
| Vulnerability | The weakness that allows it |
| Risk | Probability × impact |
| Control | What reduces it: prevents, detects or corrects |

A risk is mitigated, transferred, eliminated or **accepted by someone with a name and a date**. Ignoring it is not a decision.

## Principles

- **Least privilege:** only what is needed, only while it is needed.
- **Defense in depth:** no control is the only one.
- **Secure by default:** the unsafe option must be requested.
- **Fail closed:** if it cannot be verified, it is denied.
- **Do not trust the network:** each request is authenticated and authorized.
- **Small surface:** what does not exist is not attacked.

## Authentication and authorization

Authenticating is knowing **who** it is; authorizing, **what it can do**. The most frequent failure of the web is the second one: verifying that there is a session, but not that the order belongs to that user.

```text
GET /orders/1017    with the session of who owns 1016
```

## Hash, MAC, signature, encryption

| Primitive | Guarantees | Key | Example |
|---|---|---|---|
| Hash | Integrity, if you already trust the hash | None | SHA-256 |
| MAC | Integrity and origin, between those who share the key | Shared | HMAC-SHA-256 |
| Signature | Integrity and origin, before anyone | Private and public | Ed25519 |
| Authenticated encryption | Confidentiality and integrity | Shared | AES-GCM, ChaCha20-Poly1305 |
| Password derivation | That trying is slow | Salt | Argon2id, scrypt |

base64 and hexadecimal are **not** encryption: anyone reverses them. A checksum published next to the file only detects accidents: whoever changes the file changes the checksum.

## Envelope encryption

A data key encrypts the content, and that key is encrypted for each person:

```mermaid
flowchart LR
  D[Content] -->|data key| C[Encrypted content]
  K[Data key] -->|public of Ana| A[Copy for Ana]
  K -->|public of the CI| B[Copy for the CI]
```

Removing a person is not enough: they may have kept the data key. It has to be **rotated**, and the secrets that they knew have to be changed.

## TLS

A certificate joins a name with a public key, and an authority signs it. The client checks: the chain up to an authority it trusts, the name in `subjectAltName` (the CN is ignored), the dates, the use (`serverAuth`), and that the server has the private key.

In **mTLS**, the server also asks the client for a certificate.

## Tokens

A JWT is signed, not encrypted: anyone reads its content. Verifying it is: expected algorithm (**not** the one the token says), signature, `exp`, `nbf`, `iss` and `aud`. It is difficult to revoke, so it must last minutes.

## Supply chain

Your software is your code plus that of thousands of strangers, plus the machines that build it.

| Attack | Control |
|---|---|
| Malicious version of a known package | Lock file with hashes, waiting some days |
| Name similar to a known one (typosquatting) | Reviewing new dependencies |
| Public package with the name of a private one (dependency confusion) | A single index, reserved namespaces |
| Tag of an action that is moved | Pinning to a commit |
| Compromised build | Ephemeral machines, provenance |
| Replaced image | Signature and digest |

| Piece | Says |
|---|---|
| SBOM | What it is made of |
| Provenance (SLSA) | Who built it, from which commit and how |
| Signature | That it is what I published |
| VEX | Which vulnerabilities do not affect it, and why |

None is useful if **nobody verifies it** before deploying.

## Prioritize vulnerabilities

| Signal | Says |
|---|---|
| CVSS | How serious it would be, in general |
| EPSS | Probability that it is exploited in 30 days |
| KEV | It is already being exploited |
| Reachability | If your code gets to use it |
| Exposure | If someone from outside gets there |

First: in KEV and exposed. `under_investigation` in a VEX means affected until the contrary is proven.
