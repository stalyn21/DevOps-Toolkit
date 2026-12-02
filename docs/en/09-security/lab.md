# Security lab

## Environment

A container with the tools, **without internet access**: nothing that is practiced here can leave. The vulnerable programs are yours, and are attacked by the verification; do not try these attacks on systems that are not yours.

```bash
./lab up security
./lab shell security
```

```bash
exercise list
exercise start injection
cd ~/work/injection
nano shop.py
exercise check injection
exercise restart injection                   # discards your attempt
```

| Tool | Version |
|---|---|
| gitleaks | 8.30.1 |
| syft | 1.57.2 |
| cosign | 3.1.6 |
| sops | 3.13.3 |
| age | 1.4.0 |
| zizmor | 1.33.1 |
| registry (distribution) | 3.1.2 |

They are downloaded when building the image and verified by checksum.

## Exercises

| Exercise | Problem | Level |
|---|---|---|
| `injection` | SQL, commands and paths | Basic |
| `secrets` | A scanner that does not see your tokens | Basic |
| `dependencies` | Anyone can replace a dependency | Basic |
| `advisories` | Which advisories really affect you? | Basic |
| `passwords` | Passwords in SHA-256 | Intermediate |
| `workflow` | A CI that gives its secrets to strangers | Intermediate |
| `certificate` | Certificates that nobody accepts | Intermediate |
| `token` | Forged tokens | Advanced |
| `ssrf` | Reaching the internal network through a URL | Advanced |
| `encryption` | Someone left the team | Advanced |
| `signature` | Deploying only what is signed | Advanced |

The verification attacks your solution with dozens of cases: those that almost all the corrections forget are there. It also checks that the legitimate use still works.

## Hints

<details>
<summary>injection</summary>

Parameters do not serve for names of columns. In `LIKE`, `%` and `_` are wildcards: see `ESCAPE`. `Path.resolve()` follows links, and `is_relative_to` compares by components.

</details>

<details>
<summary>passwords</summary>

`hashlib.scrypt` is in the standard library. The old values have 64 hexadecimal characters: recognize them.

</details>

<details>
<summary>token</summary>

Decide the algorithm yourself. First verify the signature, and only then read the content. `aud` can be a text or a list: what happens with `in` in each case?

</details>

<details>
<summary>ssrf</summary>

`urllib.parse.urlsplit` and `ipaddress`. What is not `is_global` is not public; an IPv4 can travel inside of an IPv6.

</details>

<details>
<summary>secrets</summary>

`[extend] useDefault = true`, `\b`, and an `[[rules.allowlists]]` with `regexTarget = "secret"`.

</details>

<details>
<summary>dependencies, advisories</summary>

`pip hash wheels/*`. In the advisories, `introduced` is included and `fixed` is not.

</details>

<details>
<summary>workflow</summary>

Run `zizmor --offline .github/workflows/ci.yml` and correct one finding at a time. Any commit of 40 characters serves: the lab has no internet to check it.

</details>

<details>
<summary>encryption</summary>

`updatekeys` changes who can read, `rotate` changes the data key, and neither of them changes which fields are encrypted.

</details>

<details>
<summary>certificate</summary>

`-addext` for the authority and `-extfile` for the server. `umask` before creating the keys.

</details>

<details>
<summary>signature</summary>

Check the reference with a complete regular expression (`^...$`) before calling cosign. `-a` requires an annotation.

</details>

## Verify and clean up

From your machine:

```bash
./lab test security
./lab reset security
```

The test starts a second copy of the lab, so it does not touch your work, and takes a few minutes. `reset` deletes your work.
