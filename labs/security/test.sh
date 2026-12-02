#!/usr/bin/env bash
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
# shellcheck source=labs/separate.sh
source "$LAB_DIR/../separate.sh"

# The content of a file, to write it inside of the container.
put() { printf 'cat > %s <<"END_OF_FILE"\n%s\nEND_OF_FILE\n' "$1" "$2"; }
# A variation of a solution, replacing text. If it changes nothing, it is an error of this test.
vary() {
  local text=$1 result
  shift
  while (($#)); do
    result=${text//"$1"/"$2"}
    [[ $result != "$text" ]] || { echo "a variation changes nothing: $1" >&2; echo "false # nothing changes"; return; }
    text=$result
    shift 2
  done
  echo "$text"
}

INJECTION='import subprocess
from pathlib import Path

COLUMNS = {"name", "price"}


def search(database, text):
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return database.execute("SELECT name, price FROM products WHERE name LIKE ? ESCAPE ?", (f"%{escaped}%", "\\")).fetchall()


def listing(database, order):
    if order not in COLUMNS:
        raise ValueError(order)
    return database.execute(f"SELECT name, price FROM products ORDER BY {order}").fetchall()


def read(folder, name):
    base = Path(folder).resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise PermissionError(name)
    return path.read_text()


def lines(path):
    return int(subprocess.run(["grep", "-c", "", "--", str(path)], capture_output=True, text=True, check=True).stdout)'
PASSWORDS='import base64, hashlib, hmac, os, re

def derive(password, salt, n):
    return hashlib.scrypt(password.encode(), salt=salt, n=n, r=8, p=1, maxmem=64 * 1024 * 1024)

def store(password):
    salt = os.urandom(16)
    return "$".join(["scrypt", "32768", salt.hex(), derive(password, salt, 32768).hex()])

def verify(password, stored):
    if re.fullmatch("[0-9a-f]{64}", stored):
        return hmac.compare_digest(hashlib.sha256(password.encode()).hexdigest(), stored)
    try:
        kind, n, salt, value = stored.split("$")
        value = bytes.fromhex(value)
        return kind == "scrypt" and len(value) == 64 and hmac.compare_digest(derive(password, bytes.fromhex(salt), int(n)), value)
    except ValueError:
        return False

def needs_update(stored):
    return not stored.startswith("scrypt$32768$")'
TOKEN='import base64, binascii, hashlib, hmac, json, time

class InvalidToken(Exception):
    pass

def decode(part):
    return base64.b64decode(part.encode() + b"=" * (-len(part) % 4), altchars=b"-_", validate=True)

def check(token, key):
    try:
        head, body, signature = token.split(".")
        header = json.loads(decode(head))
        if header["alg"] != "HS256":
            raise InvalidToken("alg")
        expected = hmac.new(key, f"{head}.{body}".encode(), "sha256").digest()
        if not hmac.compare_digest(decode(signature), expected):
            raise InvalidToken("signature")
        claims = json.loads(decode(body))
        now = time.time()
        if type(claims["exp"]) not in (int, float) or claims["exp"] <= now:
            raise InvalidToken("exp")
        if claims.get("nbf", 0) > now + 30:
            raise InvalidToken("nbf")
        if claims["iss"] != "https://login.example.com":
            raise InvalidToken("iss")
        aud = claims["aud"]
        if "shop" not in (aud if isinstance(aud, list) else [aud]):
            raise InvalidToken("aud")
        return claims
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise InvalidToken("damaged") from error'
SSRF='import ipaddress, socket
from urllib.parse import urlsplit

def system_resolve(host):
    return sorted({str(item[4][0]) for item in socket.getaddrinfo(host, 443)})

def public(address):
    ip = ipaddress.ip_address(address)
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_global and not ip.is_multicast

def allowed(url, resolve=system_resolve):
    try:
        if "\\" in url:
            return False
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        if parts.scheme != "https" or parts.port not in (None, 443) or parts.username is not None:
            return False
        if host != "example.com" and not host.endswith(".example.com"):
            return False
        addresses = resolve(host)
        return bool(addresses) and all(public(a) for a in addresses)
    except (ValueError, OSError):
        return False'
GITLEAKS="title = \"company\"

[extend]
useDefault = true

[[rules]]
id = \"company-token\"
description = \"Token of the company\"
regex = '''\\b(tkt_[a-z0-9]{24})\\b'''

[[rules.allowlists]]
regexTarget = \"secret\"
regexes = ['''^tkt_examp1eexamp1eexamp1e000\$''']"
REQUIREMENTS='{ for p in shoplib-1.4.2 paylib-2.0.1; do
  echo "${p%-*}==${p#*-} --hash=sha256:$(sha256sum "wheels/$p-py3-none-any.whl" | cut -d" " -f1)"
done; } > requirements.txt'
AFFECTED='libxmlish 2.9.14 ADV-2026-001
fastjsonish 1.10.0 ADV-2026-002
httplibish 3.0.0 ADV-2026-004'
SHA1=11bd71901bbe5b1630ceea73d27597364c9af683
SHA2=a26af69be951a213d495a4c3e4e4022e16d87065
WORKFLOW="name: CI

on:
  pull_request:

permissions:
  contents: read

concurrency:
  group: \${{ github.workflow }}-\${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    name: Test
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@$SHA1 # v4.2.2
        with:
          persist-credentials: false
      - name: Check the title
        run: |
          echo \"Title: \$TITLE\"
          grep -qE '^(feat|fix|docs): ' <<<\"\$TITLE\"
        env:
          TITLE: \${{ github.event.pull_request.title }}
      - uses: actions/setup-python@$SHA2 # v5.6.0
        with:
          python-version: '3.13'
      - run: make test"
RULES='{ printf "creation_rules:\n  - path_regex: secrets\\.yaml$\n    encrypted_regex: ^(password|api_key|token|secret)$\n    age: >-\n      %s,\n      %s\n" "$(age-keygen -y keys/ana.key)" "$(age-keygen -y keys/ci.key)"; } > .sops.yaml'
# Decrypting and encrypting again creates another data key.
AGAIN='export SOPS_AGE_KEY_FILE=$PWD/keys/ana.key; sops decrypt secrets.yaml > plain.yaml; mv plain.yaml secrets.yaml; sops encrypt -i secrets.yaml'
ISSUE='#!/usr/bin/env bash
set -euo pipefail
umask 077
name=${1:?missing name}
if [[ ! -f ca.crt ]]; then
  openssl req -x509 -newkey rsa:3072 -nodes -days 1825 -subj "/CN=Lab CA" -addext basicConstraints=critical,CA:TRUE,pathlen:0 \
    -addext keyUsage=critical,keyCertSign,cRLSign -keyout ca.key -out ca.crt
fi
openssl req -newkey rsa:2048 -nodes -subj "/CN=$name" -keyout server.key -out server.csr
printf "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:%s\nauthorityKeyIdentifier=keyid\n" "$name" > ext
openssl x509 -req -sha256 -days 90 -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -extfile ext -out server.crt'
VERIFY='#!/usr/bin/env bash
set -euo pipefail
image=${1:?missing image}
[[ $image =~ ^127\.0\.0\.1:5999/shop@sha256:[0-9a-f]{64}$ ]] || { echo "not allowed: $image" >&2; exit 1; }
cosign verify --key cosign.pub --insecure-ignore-tlog -a environment=production "$image" >/dev/null 2>&1 || { echo "wrong signature: $image" >&2; exit 1; }
echo "$image"'

solve injection "injection" "$(put shop.py "$INJECTION")"
solve passwords "no salt" "$(put passwords.py "$PASSWORDS")"
solve token "alg=none" "$(put token_check.py "$TOKEN")"
solve ssrf "only https" "$(put fetch.py "$SSRF")"
solve secrets "not detected" "$(put gitleaks.toml "$GITLEAKS")"
solve dependencies "require-hashes" "$REQUIREMENTS"
solve advisories "write affected.txt" "$(put affected.txt "$AFFECTED")"
solve workflow "dangerous-triggers" "$(put .github/workflows/ci.yml "$WORKFLOW")"
solve encryption "still decrypt" "$RULES
$AGAIN"
solve certificate "rejects the certificate" "$(put issue.sh "$ISSUE")"
solve signature "without a signature" "$(put verify.sh "$VERIFY")"

# Each of these solutions leaves one hole.
hole() { bad "$1" "$2" "$3" "$(put "$4" "$(vary "${@:5}")")"; }
hole "SQL by concatenation" injection "apostrophe" shop.py "$INJECTION" 'LIKE ? ESCAPE ?", (f"%{escaped}%", "\\"))' "LIKE '%\" + text + \"%'\")"
hole "doubling the apostrophes" injection "wildcard" shop.py "$INJECTION" 'escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")' 'escaped = text'
hole "any column" injection "unknown column" shop.py "$INJECTION" 'if order not in COLUMNS' 'if ";" in order'
hole "comparing the beginning of the path" injection "files-private" shop.py "$INJECTION" 'path.is_relative_to(base)' 'str(path).startswith(str(base))'
hole "without following the links" injection "link.txt" shop.py "$INJECTION" '(base / name).resolve()' 'Path(__import__("os").path.normpath(base / name))'
hole "quoting by hand" injection "command injection" shop.py "$INJECTION" '["grep", "-c", "", "--", str(path)]' "f\"grep -c '' \\\"{path}\\\"\", shell=True"
hole "without --" injection "option" shop.py "$INJECTION" ', "--", str' ', str'
hole "a fixed salt" passwords "no salt" passwords.py "$PASSWORDS" 'os.urandom(16)' 'b"fixed"'
hole "too fast" passwords "too fast" passwords.py "$PASSWORDS" '32768' '16'
hole "forgetting the current users" passwords "already exist" passwords.py "$PASSWORDS" '{64}' '{63}'
hole "not updating" passwords "needs_update" passwords.py "$PASSWORDS" 'not stored.startswith("scrypt$32768$")' 'False'
hole "failing with damaged values" passwords "damaged" passwords.py "$PASSWORDS" 'except ValueError' 'except KeyError'
hole "accepting a part" passwords "damaged" passwords.py "$PASSWORDS" 'len(value) == 64 and hmac.compare_digest(derive(password, bytes.fromhex(salt), int(n)), value)' 'derive(password, bytes.fromhex(salt), int(n)).startswith(value)'
hole "comparing with ==" passwords "compare_digest" passwords.py "$(vary "$PASSWORDS" 'hmac.compare_digest(hashlib.sha256(password.encode()).hexdigest(), stored)' 'hashlib.sha256(password.encode()).hexdigest() == stored')" 'hmac.compare_digest(derive(password, bytes.fromhex(salt), int(n)), value)' 'derive(password, bytes.fromhex(salt), int(n)) == value'
hole "excluding only none" token "only HS256" token_check.py "$TOKEN" 'header["alg"] != "HS256"' 'header["alg"] == "none"'
hole "without verifying" token "signature is not verified" token_check.py "$TOKEN" 'if not hmac.compare_digest(decode(signature), expected)' 'if not signature'
hole "without expiration" token "expired" token_check.py "$TOKEN" ' or claims["exp"] <= now' ''
hole "optional expiration" token "never expires" token_check.py "$TOKEN" 'type(claims["exp"]) not in (int, float) or claims["exp"] <= now' 'claims.get("exp", now + 1) <= now'
hole "without nbf" token "not valid yet" token_check.py "$TOKEN" 'claims.get("nbf", 0) > now + 30' 'False'
hole "without audience" token "another service" token_check.py "$TOKEN" '"shop" not in (aud if isinstance(aud, list) else [aud])' 'False'
hole "an audience that contains the name" token "only contain" token_check.py "$TOKEN" '(aud if isinstance(aud, list) else [aud])' 'aud'
hole "an issuer that begins alike" token "another issuer" token_check.py "$TOKEN" 'claims["iss"] != "https://login.example.com"' 'not claims["iss"].startswith("https://login.example.com")'
hole "other errors" token "InvalidToken" token_check.py "$TOKEN" 'except (ValueError, KeyError, TypeError, AttributeError)' 'except KeyError'
hole "comparing with ==" token "compare_digest" token_check.py "$TOKEN" 'not hmac.compare_digest(decode(signature), expected)' 'decode(signature) != expected'
hole "http" ssrf "only https" fetch.py "$SSRF" 'parts.scheme != "https"' 'parts.scheme not in ("http", "https")'
hole "any port" ssrf "other ports" fetch.py "$SSRF" ' or parts.port not in (None, 443)' ''
hole "credentials" ssrf "credentials in the address" fetch.py "$SSRF" ' or parts.username is not None' ''
hole "a domain that ends alike" ssrf "only ends alike" fetch.py "$SSRF" 'host.endswith(".example.com")' 'host.endswith("example.com")'
hole "a domain that contains it" ssrf "only begins alike" fetch.py "$SSRF" 'not host.endswith(".example.com")' '".example.com" not in host'
hole "without resolving" ssrf "private address" fetch.py "$SSRF" 'all(public(a) for a in addresses)' 'True'
hole "only one address" ssrf "one private address" fetch.py "$SSRF" 'all(public(a)' 'any(public(a)'
hole "without the mapped IPv6" ssrf "cloud" fetch.py "$SSRF" 'ip.is_global and' '(ip.version == 6 or ip.is_global) and' '    ip = getattr(ip, "ipv4_mapped", None) or ip
' ''
hole "is_private" ssrf "shared address" fetch.py "$SSRF" 'ip.is_global and not ip.is_multicast' 'not (ip.is_private or ip.is_loopback or ip.is_link_local)'
hole "failing with what does not resolve" ssrf "allowed must return" fetch.py "$SSRF" '(ValueError, OSError)' 'ValueError'
hole "failing with invalid ports" ssrf "allowed must return" fetch.py "$SSRF" '(ValueError, OSError)' 'OSError'
hole "rejecting everything" ssrf "legitimate" fetch.py "$SSRF" 'return bool(addresses) and' 'return False and'
hole "without the rules of gitleaks" secrets "useDefault" gitleaks.toml "$GITLEAKS" 'useDefault = true' 'useDefault = false'
hole "only letters" secrets "not detected" gitleaks.toml "$GITLEAKS" '[a-z0-9]{24}' '[a-z]{24}'
hole "any length" secrets "wrong length" gitleaks.toml "$GITLEAKS" '{24}' '{6,}'
hole "inside of other words" secrets "another word" gitleaks.toml "$GITLEAKS" '\b(tkt' '(tkt'
hole "allowing the documentation" secrets "in the documentation" gitleaks.toml "$GITLEAKS" "regexTarget = \"secret\"" "condition = \"OR\"
paths = ['''docs/''']"
hole "allowing the line" secrets "same line" gitleaks.toml "$GITLEAKS" 'regexTarget = "secret"' 'regexTarget = "line"' "'''^tkt" "'''tkt" '000$' '000'
hole "without allowing the example" secrets "must be allowed" gitleaks.toml "$GITLEAKS" 'examp1eexamp1eexamp1e000' 'other'
hole "allowing all the tests" secrets "in the tests" gitleaks.toml "$GITLEAKS" "regexTarget = \"secret\"" "condition = \"OR\"
paths = ['''tests/''']"
bad "without hashes" dependencies "require-hashes" 'printf "shoplib==1.4.2\npaylib==2.0.1\n" > requirements.txt'
bad "the newest versions" dependencies "must be installed" "${REQUIREMENTS/shoplib-1.4.2 paylib-2.0.1/shoplib-1.5.0 paylib-2.1.0}"
bad "only one package" dependencies "must be installed" "${REQUIREMENTS/ paylib-2.0.1/}"
bad "keeping the extra index" dependencies "dependency confusion" "$REQUIREMENTS; echo '--extra-index-url https://packages.example.com/simple' >> requirements.txt"
bad "a wrong hash" dependencies "require-hashes" "$REQUIREMENTS; sed -i 's/sha256:./sha256:z/' requirements.txt"
hole "comparing as text" advisories "by number" affected.txt "$AFFECTED" 'fastjsonish 1.10.0 ADV-2026-002' 'fastjsonish 1.9.3 ADV-2026-002'
hole "the fixed version" advisories "first version that is fixed" affected.txt "$AFFECTED" 'libxmlish 2.9.14 ADV-2026-001' 'openssh-ish 9.8.0 ADV-2026-003'
hole "ignoring the VEX" advisories "VEX" affected.txt "$AFFECTED" 'libxmlish 2.9.14 ADV-2026-001' 'imagelib 4.1.0 ADV-2026-005'
hole "a withdrawn advisory" advisories "withdrawn" affected.txt "$AFFECTED" 'libxmlish 2.9.14 ADV-2026-001' 'yamlish 5.4.0 ADV-2026-006'
hole "taking an investigation as not affected" advisories "missing" affected.txt "$AFFECTED" '
httplibish 3.0.0 ADV-2026-004' ''
W=.github/workflows/ci.yml
hole "an expression in the script" workflow "template-injection" "$W" "$WORKFLOW" 'Title: $TITLE' 'Title: ${{ github.event.pull_request.title }}'
hole "a tag" workflow "unpinned-uses" "$W" "$WORKFLOW" "$SHA1 # v4.2.2" v4
hole "the credentials" workflow "artipacked" "$W" "$WORKFLOW" 'persist-credentials: false' 'fetch-depth: 1'
hole "pull_request_target" workflow "dangerous-triggers" "$W" "$WORKFLOW" 'pull_request:' 'pull_request_target:'
hole "all the permissions" workflow "permissions" "$W" "$WORKFLOW" 'contents: read' 'contents: write'
hole "without tests" workflow "run the tests" "$W" "$WORKFLOW" 'run: make test' 'run: make'
hole "without checking the title" workflow "check the title" "$W" "$WORKFLOW" 'github.event.pull_request.title' 'github.ref'
hole "only in push" workflow "pull requests" "$W" "$WORKFLOW" '  pull_request:
' '  push:
'
hole "silencing" workflow "do not silence" "$W" "$WORKFLOW" "$SHA1 # v4.2.2" 'v4 # zizmor: ignore[unpinned-uses]'
bad "only updating the recipients" encryption "data key is the same" "export SOPS_AGE_KEY_FILE=\$PWD/keys/ana.key
$RULES
sops updatekeys -y secrets.yaml"
bad "rotating without the rest" encryption "not secret" "export SOPS_AGE_KEY_FILE=\$PWD/keys/ana.key
$RULES
sops updatekeys -y secrets.yaml && sops rotate -i secrets.yaml"
bad "without removing luis" encryption "still decrypt" 'sed -i "s/    age:/    encrypted_regex: ^(password|api_key)$\n    age:/" .sops.yaml
'"$AGAIN"
bad "forgetting .sops.yaml" encryption "still includes luis" "cp .sops.yaml old; $RULES
$AGAIN; mv old .sops.yaml"
bad "leaving everything encrypted" encryption "not secret" "${RULES//encrypted_regex: ^(password|api_key|token|secret)$/unencrypted_suffix: _none}
$AGAIN"
bad "leaving it decrypted" encryption "not encrypted" "$RULES
export SOPS_AGE_KEY_FILE=\$PWD/keys/ana.key; sops decrypt -i secrets.yaml"
bad "forgetting a key" encryption "plain text" "${RULES//|api_key/}
$AGAIN"
bad "removing ci" encryption "ci cannot" "$RULES
sed -i '/age1.*,\$/{N;s/,\\n.*//}' .sops.yaml
$AGAIN"
bad "losing a value" encryption "content changed" "$RULES
export SOPS_AGE_KEY_FILE=\$PWD/keys/ana.key; sops decrypt secrets.yaml | sed 's/timeout: 30/timeout: 31/' > p; mv p secrets.yaml; sops encrypt -i secrets.yaml"
hole "only the CN" certificate "subjectAltName" issue.sh "$ISSUE" '\nsubjectAltName=DNS:%s' '\n# %s'
hole "a wildcard" certificate "another name" issue.sh "$ISSUE" 'DNS:%s' 'DNS:%s,DNS:*.example.test'
hole "an authority" certificate "CA:FALSE" issue.sh "$ISSUE" 'CA:FALSE\nkeyUsage=critical,digitalSignature' 'CA:TRUE\nkeyUsage=critical,digitalSignature,keyCertSign'
hole "without its use" certificate "serverAuth" issue.sh "$ISSUE" 'extendedKeyUsage=serverAuth\n' ''
hole "ten years" certificate "more than 90" issue.sh "$ISSUE" 'sha256 -days 90' 'sha256 -days 3650'
hole "one day" certificate "less than a week" issue.sh "$ISSUE" 'sha256 -days 90' 'sha256 -days 1'
hole "a short key" certificate "too small" issue.sh "$ISSUE" 'rsa:2048' 'rsa:1024'
hole "readable keys" certificate "read by others" issue.sh "$ISSUE" 'umask 077' 'umask 022' '-out server.crt' '-out server.crt; chmod 644 *.key'
hole "another authority each time" certificate "must be reused" issue.sh "$ISSUE" 'if [[ ! -f ca.crt ]]' 'if true'
hole "a fixed name" certificate "second certificate" issue.sh "$ISSUE" '"$name" > ext' 'shop.example.test > ext'
hole "ignoring the result" signature "without a signature" verify.sh "$VERIFY" '|| { echo "wrong signature: $image" >&2; exit 1; }' '|| true'
hole "any environment" signature "another environment" verify.sh "$VERIFY" '-a environment=production ' ''
hole "any repository" signature "another repository" verify.sh "$VERIFY" '5999/shop@' '5999/[a-z]+@'
hole "a repository that begins alike" signature "only begins alike" verify.sh "$VERIFY" '5999/shop@' '5999/shop[a-z/]*@'
hole "accepting tags" signature "a tag can change" verify.sh "$VERIFY" '@sha256:[0-9a-f]{64}$' '(@sha256:[0-9a-f]{64}|:[0-9.]+)$'
hole "printing more" signature "print only" verify.sh "$VERIFY" 'echo "$image"' 'echo "verified: $image"'
hole "without printing" signature "print only" verify.sh "$VERIFY" '
echo "$image"' ''
hole "without an image" signature "must fail" verify.sh "$VERIFY" '${1:?missing image}' '${1:-}' 'set -euo pipefail
' 'set -euo pipefail
(($#)) || exit 0
'
# The templates, with the same verification.
TEMPLATES=$LAB_DIR/../../templates/security
run "exercise restart secrets >/dev/null; exercise restart signature >/dev/null"
check "template: gitleaks.toml" run "$(put work/secrets/gitleaks.toml "$(vary "$(cat "$TEMPLATES/gitleaks.toml")" acme_ tkt_)")
exercise check secrets"
check "template: verify-image.sh" run "$(put verify-image.sh "$(cat "$TEMPLATES/verify-image.sh")")
$(put work/signature/verify.sh 'REPOSITORY=127.0.0.1:5999/shop COSIGN_OPTIONS=--insecure-ignore-tlog exec bash /home/dev/verify-image.sh "$@"')
exercise check signature"
check "template: scan.yml passes zizmor" run "mkdir -p scan/.github/workflows
$(put scan/.github/workflows/scan.yml "$(cat "$TEMPLATES/scan.yml")")
zizmor --offline --no-progress --persona pedantic scan/.github/workflows/scan.yml"
check "template: sops.yaml encrypts only the secrets" run "mkdir -p sops && cd sops && age-keygen -o key.txt 2>/dev/null
$(put .sops.yaml "$(cat "$TEMPLATES/sops.yaml")")
sed -i \"s/REPLACE_WITH_THE_PUBLIC_KEY_OF_[A-Z_]*/\$(age-keygen -y key.txt)/\" .sops.yaml
printf 'host: h\ntoken: t0p\nprivate_key: k3y\n' > secrets.yml
sops encrypt -i secrets.yml
grep -q 'host: h' secrets.yml
# Only the values: the recipients of age 1.4 are long enough to contain any short text by chance.
grep -q '^token: ENC\\[' secrets.yml
grep -q '^private_key: ENC\\[' secrets.yml
SOPS_AGE_KEY_FILE=key.txt sops decrypt secrets.yml | grep -q 'token: t0p'"
refuse "start does not overwrite your work" "already exists" run "exercise start token"
refuse "unknown exercises are rejected" "unknown exercise" run "exercise start ../x"
refuse "the lab has no internet access" "" run "curl -sS -m 4 https://1.1.1.1"
keys() { run "exercise restart encryption >/dev/null; cat work/encryption/keys/ana.key"; }
check "each start creates different keys" bash -c '[[ $1 != "$2" && $1 == *AGE-SECRET-KEY* ]]' _ "$(keys)" "$(keys)"
finish
