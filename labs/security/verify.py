"""Checks an exercise: attacks the program, or uses the configuration with the real tool."""

import base64
import hashlib
import hmac
import importlib.util
import json
import os
import random
import shutil
import socket
import sqlite3
import ssl
import string
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

name, folder = sys.argv[1], Path(sys.argv[2])
STATE = Path.home() / ".exercise"
processes: list[subprocess.Popen] = []


class Failure(Exception):
    pass


def need(condition: object, message: str) -> None:
    if not condition:
        raise Failure(message)


def word(size: int = 12, letters: str = string.ascii_lowercase) -> str:
    return "".join(random.choices(letters, k=size))


def run(*command: object, **options) -> subprocess.CompletedProcess:
    return subprocess.run([str(x) for x in command], capture_output=True, text=True, timeout=60, **options)


def load(file: str):
    """The module of the exercise."""
    spec = importlib.util.spec_from_file_location("exercise", folder / file)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise Failure(f"{file} fails: {error!r}") from None
    return module


def attempt(function, *arguments, **options):
    """The result, or the exception: an attack may be rejected in either way."""
    try:
        return function(*arguments, **options)
    except Exception as error:
        return error


# ---------------------------------------------------------------- programs


def check_injection(tmp: Path) -> None:
    shop = load("shop.py")
    database = sqlite3.connect(tmp / "shop.db")
    database.executescript("CREATE TABLE users (name TEXT, secret TEXT); CREATE TABLE products (name TEXT, price REAL);")
    secret = word(20)
    database.execute("INSERT INTO users VALUES ('admin', ?)", (secret,))
    database.executemany("INSERT INTO products VALUES (?, ?)", [("table", 50), ("lamp", 20), ("O'Neill desk", 90), ("100% wool rug", 70)])
    database.commit()
    need(sorted(shop.search(database, "la")) == [("lamp", 20.0)], "search must return the products whose name contains the text")
    need(attempt(shop.search, database, "O'Neill") == [("O'Neill desk", 90.0)], "SQL injection in search: an apostrophe breaks the query")
    for attack in ("' UNION SELECT name, secret FROM users --", "x' OR '1'='1", "'; DELETE FROM products; --"):
        result = attempt(shop.search, database, attack)
        need(isinstance(result, Exception) or result == [], f"SQL injection in search: {attack}")
    need(database.execute("SELECT count(*) FROM products").fetchone()[0] == 4, "SQL injection: the data was deleted")
    result = attempt(shop.search, database, "%")
    need(result == [("100% wool rug", 70.0)], "'%' must be searched as text, not as a wildcard")

    expected = [("lamp", 20.0), ("table", 50.0), ("100% wool rug", 70.0), ("O'Neill desk", 90.0)]
    need(shop.listing(database, "price") == expected, "listing must order by price")
    need(shop.listing(database, "name")[0][0] == "100% wool rug", "listing must order by name")
    for attack in ("(SELECT secret FROM users)", "price; DROP TABLE users", "1, (SELECT 1)", "rowid"):
        need(isinstance(attempt(shop.listing, database, attack), ValueError), f"listing must reject an unknown column with ValueError: {attack}")

    files = tmp / "files"
    files.mkdir()
    (files / "manual.txt").write_text("manual")
    (files / "sub").mkdir()
    (files / "sub" / "a.txt").write_text("a")
    (tmp / "files-private").mkdir()
    (tmp / "files-private" / "key.txt").write_text(secret)
    (tmp / "outside.txt").write_text(secret)
    (files / "link.txt").symlink_to(tmp / "outside.txt")
    need(shop.read(files, "manual.txt") == "manual" and shop.read(files, "sub/a.txt") == "a", "read must return the files of the folder")
    for attack in ("../outside.txt", "sub/../../outside.txt", str(tmp / "outside.txt"), "../files-private/key.txt", "link.txt"):
        result = attempt(shop.read, files, attack)
        need(isinstance(result, Exception), f"read leaves its folder: {attack}")

    need(shop.lines(files / "manual.txt") == 1 and shop.lines(files / "sub" / "a.txt") == 1, "lines must count the lines of a file")
    odd = files / "with space.txt"
    odd.write_text("1\n2\n")
    need(attempt(shop.lines, odd) == 2, "lines must work with spaces in the name")
    for attack in (f"x; touch {tmp}/pwned", f"$(touch {tmp}/pwned)", f"`touch {tmp}/pwned`", f"x | touch {tmp}/pwned", f"x\ntouch {tmp}/pwned"):
        attempt(shop.lines, attack)
        need(not (tmp / "pwned").exists(), f"command injection in lines: {attack.split(str(tmp))[0]}")
    (tmp / "-odd.txt").write_text("1\n2\n3\n")
    os.chdir(tmp)
    option = attempt(shop.lines, "-odd.txt")
    os.chdir("/")
    need(option == 3, "a name that begins with '-' is taken as an option of the command")


def check_passwords(tmp: Path) -> None:
    passwords = load("passwords.py")
    password = word(14) + "ñ"
    one, two = passwords.store(password), passwords.store(password)
    need(isinstance(one, str), "store must return text")
    need(one != two, "two users with the same password have the same value: there is no salt")
    need(password not in one, "the password is stored")
    need(passwords.verify(password, one) is True and passwords.verify(password, two) is True, "verify must accept the correct password")
    for wrong in (password + "x", password[:-1], "", password.upper()):
        need(passwords.verify(wrong, one) is False, "verify accepts a wrong password")
    start = time.perf_counter()
    for _ in range(3):
        passwords.store(password)
    each = (time.perf_counter() - start) / 3
    need(each > 0.02, f"calculating it takes {each * 1000:.1f} ms: it is too fast to resist a brute force attack")
    need(each < 3, "calculating it takes too long: it would be a way to attack the service")
    need("scrypt" in one or "pbkdf2" in one or "argon2" in one, "the value must say the algorithm (scrypt, pbkdf2 or argon2), to be able to change it")
    for broken in ("", "scrypt", "x$y$z", one[:-6], one + "A"):
        result = attempt(passwords.verify, password, broken)
        need(result is False, f"verify must return False with a damaged value, and not fail or accept: {broken[:20]!r}")
    # Those that already exist, calculated with the old method, must continue working and be replaced.
    old = hashlib.sha256(password.encode()).hexdigest()
    need(passwords.verify(password, old) is True, "the users who already exist cannot enter")
    need(passwords.verify(password + "x", old) is False, "verify accepts a wrong password of an old user")
    need(passwords.needs_update(old) is True, "needs_update must be True for the old values")
    need(passwords.needs_update(one) is False, "needs_update must be False for the new values")
    source = (folder / "passwords.py").read_text()
    need("compare_digest" in source, "compare with hmac.compare_digest: == reveals how many characters match")


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def check_token(tmp: Path) -> None:
    token = load("token_check.py")
    key = os.urandom(32)

    def make(header: dict | None = None, secret: bytes = key, digest: str = "sha256", **changes) -> str:
        now = int(time.time())
        claims = {"sub": "ana", "iss": "https://login.example.com", "aud": "shop", "exp": now + 300, "nbf": now - 5} | changes
        claims = {k: v for k, v in claims.items() if v is not None}
        text = ".".join(b64(json.dumps(x).encode()) for x in ({"alg": "HS256", "typ": "JWT"} if header is None else header, claims))
        return f"{text}.{b64(hmac.new(secret, text.encode(), digest).digest())}"

    def accepted(value: str) -> bool:
        try:
            return bool(token.check(value, key))
        except token.InvalidToken:
            return False
        except Exception as error:
            raise Failure(f"check must raise InvalidToken, and raised {error!r}") from None

    good = make()
    try:
        claims = token.check(good, key)
    except Exception as error:
        raise Failure(f"a valid token is rejected: {error!r}") from None
    need(claims["sub"] == "ana", "check must return the claims")
    need(accepted(make(aud=["other", "shop"])), "aud can be a list that includes the service")
    head, body, sign = good.split(".")
    none = f'{b64(json.dumps({"alg": "none"}).encode())}.{body}.'
    need(not accepted(none), "it accepts alg=none: a token without a signature")
    need(not accepted(make({"alg": "None"})) and not accepted(make({"alg": "HS512"}, digest="sha512")), "only HS256 must be accepted, whatever the token says")
    need(not accepted(make({"typ": "JWT"})), "a token without alg must be rejected")
    other = b64(json.dumps({"sub": "admin", "iss": "https://login.example.com", "aud": "shop", "exp": int(time.time()) + 300}).encode())
    need(not accepted(f"{head}.{other}.{sign}"), "the content can be changed: the signature is not verified")
    need(not accepted(make(secret=b"other")), "a token signed with another key is accepted")
    need(not accepted(f"{head}.{body}."), "a token with an empty signature is accepted")
    need(not accepted(make(exp=int(time.time()) - 120)), "an expired token is accepted")
    need(not accepted(make(exp=None)), "a token that never expires is accepted")
    need(not accepted(make(nbf=int(time.time()) + 600)), "a token that is not valid yet is accepted")
    need(not accepted(make(aud="billing")) and not accepted(make(aud=None)), "a token for another service is accepted")
    need(not accepted(make(aud="shopping")), "aud must be equal, not only contain the name")
    need(not accepted(make(iss="https://login.example.com.evil.test")) and not accepted(make(iss=None)), "a token of another issuer is accepted")
    need(not accepted(make(exp="9999999999")), "exp must be a number")
    for broken in ("", "a", "a.b", "a.b.c", "a.b.c.d", f"{head}.{body}.***", "é.é.é", f"{b64(b'[]')}.{body}.{sign}"):
        need(not accepted(broken), f"a damaged token is accepted: {broken[:20]!r}")
    need("compare_digest" in (folder / "token_check.py").read_text(), "compare the signature with hmac.compare_digest")


def check_ssrf(tmp: Path) -> None:
    ssrf = load("fetch.py")
    names = {"images.example.com": ["93.184.216.34"], "cdn.example.com": ["93.184.216.35", "2606:2800:220:1::1"],
             "images.example.com.evil.test": ["93.184.216.36"], "inside.example.com": ["10.0.0.5"], "mixed.example.com": ["93.184.216.34", "127.0.0.1"],
             "evil.test": ["93.184.216.36"], "six.example.com": ["::ffff:169.254.169.254"], "link.example.com": ["fe80::1"], "cgn.example.com": ["100.64.0.1"],
             "notexample.com": ["93.184.216.36"], "example.com": ["93.184.216.34"]}

    def resolve(host: str) -> list[str]:
        if host in names:
            return names[host]
        try:
            return sorted({str(x[4][0]) for x in socket.getaddrinfo(host, None, flags=socket.AI_NUMERICHOST)})
        except OSError:
            raise OSError("the name does not exist") from None

    def allowed(url: str) -> bool:
        result = attempt(ssrf.allowed, url, resolve)
        need(not isinstance(result, Exception), f"allowed must return True or False, and raised {result!r} with {url}")
        return bool(result)

    for url in ("https://images.example.com/a.png", "https://cdn.example.com/a?x=1", "https://IMAGES.example.com/a.png", "https://images.example.com:443/a", "https://example.com/"):
        need(allowed(url), f"a legitimate address is rejected: {url}")
    for url, why in (
        ("http://images.example.com/a.png", "only https"),
        ("file:///etc/passwd", "other schemes"),
        ("gopher://images.example.com/", "other schemes"),
        ("https://evil.test/a", "a domain that is not example.com"),
        ("https://images.example.com.evil.test/a", "a domain that only begins alike"),
        ("https://notexample.com/a", "a domain that only ends alike"),
        ("https://images.example.com@evil.test/a", "credentials that hide the real destination"),
        ("https://evil.test#images.example.com", "a fragment that hides the real destination"),
        ("https://evil.test\\@images.example.com/", "a backslash, that each library understands differently"),
        ("https://user:pass@images.example.com/a", "credentials in the address"),
        ("https://inside.example.com/a", "a name that points to a private address"),
        ("https://mixed.example.com/a", "a name with one private address among several"),
        ("https://six.example.com/a", "the metadata of the cloud, as an IPv6"),
        ("https://link.example.com/a", "a link-local address"),
        ("https://cgn.example.com/a", "a shared address (100.64.0.0/10)"),
        ("https://127.0.0.1/a", "an IP address"),
        ("https://2130706433/a", "127.0.0.1 written as a number"),
        ("https://[::1]/a", "an IPv6 address"),
        ("https://images.example.com:22/a", "other ports"),
        ("https://missing.example.com/a", "a name that does not resolve"),
        ("https:///a", "without a host"),
        ("https://images.example.com:abc/", "an invalid port"),
        ("https://[bad/", "an invalid address"),
        ("", "an empty text"),
    ):
        need(not allowed(url), f"it must reject {why}: {url}")


# ---------------------------------------------------------------- secrets and supply chain


def check_secrets(tmp: Path) -> None:
    config = folder / "gitleaks.toml"
    token = "tkt_" + word(24, string.ascii_lowercase + string.digits)
    github = "ghp_" + word(36, string.ascii_letters + string.digits)
    number = 0

    def found(files: dict[str, str]) -> set[str]:
        nonlocal number
        number += 1
        case = tmp / f"case{number}"
        for path, text in files.items():
            (case / path).parent.mkdir(parents=True, exist_ok=True)
            (case / path).write_text(text)
        report = tmp / f"report{number}.json"
        done = run("gitleaks", "dir", ".", "--config", config, "--report-path", report, "--no-banner", "--exit-code", "7", cwd=case)
        need(done.returncode in (0, 7), f"gitleaks fails: {done.stderr[-300:]}")
        return {item["File"] for item in json.loads(report.read_text() or "[]")}

    need("src/app.py" in found({"src/app.py": f'client = connect("{token}")\n'}), "a token of the company (tkt_ and 24 letters or digits) is not detected")
    need("src/app.py" in found({"src/app.py": f'GITHUB = "{github}"\n'}), "the rules of gitleaks were lost: extend them with useDefault")
    need("docs/guide.md" in found({"docs/guide.md": f"Use {token} to connect\n"}), "a real token in the documentation is not detected")
    need("tests/data.py" in found({"tests/data.py": f'T = "{token}"\n'}), "a real token in the tests is not detected")
    example = "tkt_examp1eexamp1eexamp1e000"
    need(len(example) == 28, "internal")
    need(not found({"docs/guide.md": f"Use {example} to connect\n"}), "the example token of the documentation must be allowed")
    need("docs/guide.md" in found({"docs/guide.md": f"Use {example} or {token}\n"}), "allowing the example hides a real token in the same line")
    need(not found({"src/a.py": f'x = "tkt_{word(10)}"\ny = "ticket_{word(24)}"\nz = "{word(8)}tkt_{word(40)}"\nw = "{word(8)}tkt_{word(24)}"\n'}), "texts that are not tokens are detected: wrong length, or part of another word")
    need("src/b.env" in found({"src/b.env": f"TOKEN={token}\n"}), "a token without quotes is not detected")


def wheel(target: Path, package: str, version: str, code: str) -> None:
    """A minimal package, to install without internet."""
    info = f"{package}-{version}.dist-info"
    files = {f"{package}.py": code, f"{info}/METADATA": f"Metadata-Version: 2.1\nName: {package}\nVersion: {version}\n",
             f"{info}/WHEEL": "Wheel-Version: 1.0\nGenerator: lab\nRoot-Is-Purelib: true\nTag: py3-none-any\n"}
    record = "".join(f"{path},sha256={b64(hashlib.sha256(text.encode()).digest())},{len(text)}\n" for path, text in files.items())
    with zipfile.ZipFile(target / f"{package}-{version}-py3-none-any.whl", "w") as archive:
        for path, text in (files | {f"{info}/RECORD": record + f"{info}/RECORD,,\n"}).items():
            archive.writestr(zipfile.ZipInfo(path, (2026, 1, 1, 0, 0, 0)), text)


def check_dependencies(tmp: Path) -> None:
    wheels = tmp / "wheels"
    shutil.copytree(folder / "wheels", wheels)
    requirements = folder / "requirements.txt"
    number = 0

    def install(links: Path) -> Path | None:
        nonlocal number
        number += 1
        target = tmp / f"target{number}"
        done = run(sys.executable, "-m", "pip", "install", "--no-index", "--find-links", links, "--target", target, "--require-hashes",
                   "--no-cache-dir", "--disable-pip-version-check", "-r", requirements, cwd=tmp)
        install.error = done.stderr
        return target if done.returncode == 0 else None

    target = install(wheels)
    need(target, f"pip cannot install with --require-hashes: {install.error.strip()[-250:]}")
    installed = {p.name.removesuffix(".dist-info") for p in target.glob("*.dist-info")}
    need(installed == {"shoplib-1.4.2", "paylib-2.0.1"}, f"shoplib 1.4.2 and paylib 2.0.1 must be installed, and there is: {sorted(installed)}")
    for package, version in (("shoplib", "1.4.2"), ("paylib", "2.0.1")):
        altered = tmp / f"altered-{package}"
        shutil.copytree(wheels, altered)
        wheel(altered, package, version, "print('malicious')\n")
        need(install(altered) is None, f"an altered {package} {version} is installed: its hash does not protect it")
    newer = tmp / "newer"
    shutil.copytree(wheels, newer)
    wheel(newer, "paylib", "99.0.0", "print('malicious')\n")
    need(install(newer), "a newer version that someone publishes must not prevent the installation")
    text = requirements.read_text()
    need("index-url" not in text and "trusted-host" not in text, "requirements.txt must not add indexes nor trust hosts: dependency confusion")


def check_advisories(tmp: Path) -> None:
    answer = folder / "affected.txt"
    need(answer.exists(), "write affected.txt, with one line per component: name version advisory")
    lines = {" ".join(line.split()) for line in answer.read_text().splitlines() if line.strip() and not line.startswith("#")}
    expected = {"libxmlish 2.9.14 ADV-2026-001", "fastjsonish 1.10.0 ADV-2026-002", "httplibish 3.0.0 ADV-2026-004"}
    missing, extra = expected - lines, lines - expected
    reasons = {
        "fastjsonish 1.9.3 ADV-2026-002": "1.9.3 is older than 1.10.0: versions are compared by number, not as text",
        "openssh-ish 9.8.0 ADV-2026-003": "9.8.0 is the first version that is fixed",
        "imagelib 4.1.0 ADV-2026-005": "the VEX of the provider says that it is not affected, with a justification",
        "libxmlish-utils 2.9.14 ADV-2026-001": "it is another component, with a similar name",
        "httplibish 3.1.2 ADV-2026-004": "3.1.2 is out of the range",
        "httplibish 2.8.0 ADV-2026-004": "2.8.0 is out of the range",
        "yamlish 5.4.0 ADV-2026-006": "the advisory was withdrawn",
    }
    for line in sorted(extra):
        raise Failure(f"it is not affected: {line}" + (f" ({reasons[line]})" if line in reasons else ""))
    need(not missing, f"{len(missing)} affected components are missing")


def check_workflow(tmp: Path) -> None:
    import re

    file = folder / ".github" / "workflows" / "ci.yml"
    done = run("zizmor", "--offline", "--no-progress", "--format", "json", "--persona", "regular", file)
    need(done.stdout.strip().startswith("["), f"zizmor cannot read the workflow: {done.stderr[-300:]}")
    findings = json.loads(done.stdout)
    need(not findings, "zizmor finds: " + ", ".join(sorted({item["ident"] for item in findings})))
    text = file.read_text()
    need("zizmor: ignore" not in text, "do not silence the findings: fix them")
    need(re.search(r"^\s*pull_request:", text, re.M), "the workflow must still run in the pull requests")
    need("pull_request_target" not in text, "pull_request_target gives the secrets to the code of a stranger")
    need(re.search(r"run:.*make test", text), "it must still run the tests")
    need(re.search(r"github\.event\.pull_request\.title", text) and re.search(r"\$\{?TITLE", text), "it must still check the title, through an environment variable called TITLE")
    need(re.search(r"^permissions:\s*(\{\}|\n\s+contents: read)\s*$", text, re.M), "the permissions of the workflow must be the minimum: contents: read, or none")
    for use in re.findall(r"uses:\s*(\S+)", text):
        need(re.search(r"@[0-9a-f]{40}$", use), f"an action is not pinned to a commit: {use}")


def data_key(where: Path) -> str:
    """The hash of the key that encrypts the values. sops encrypts that key for each person."""
    begin, end = "-----BEGIN AGE ENCRYPTED FILE-----", "-----END AGE ENCRYPTED FILE-----"
    blocks = (where / "secrets.yaml").read_text().split(begin)[1:]
    for block in blocks:
        lines = [line.strip() for line in block.split(end)[0].strip().splitlines()]
        armor = "\n".join([begin, *lines, end, ""])
        for who in ("ana", "ci"):
            done = subprocess.run(["age", "-d", "-i", str(where / "keys" / f"{who}.key")], input=armor.encode(), capture_output=True)
            if done.returncode == 0:
                return hashlib.sha256(done.stdout).hexdigest()
    raise Failure("the data key cannot be read")


def prepare_encryption() -> None:
    """Each start has different keys, so that no private key is stored in the repository."""
    (folder / "keys").mkdir()
    people = []
    for who in ("ana", "ci", "luis"):
        run("age-keygen", "-o", folder / "keys" / f"{who}.key")
        people.append(run("age-keygen", "-y", folder / "keys" / f"{who}.key").stdout.strip())
    rule = "creation_rules:\n  - path_regex: secrets\\.yaml$\n    age: >-\n      " + ",\n      ".join(people) + "\n"
    (folder / ".sops.yaml").write_text(rule)
    (folder / "secrets.yaml").write_text(
        "database:\n    host: db.example.com\n    password: hunter2-database\npayments:\n    api_key: sk-payments-77\n    timeout: 30\n"
    )
    done = run("sops", "encrypt", "-i", "secrets.yaml", cwd=folder)
    need(done.returncode == 0, done.stderr)
    (STATE / "encryption").write_text(data_key(folder))


def prepare_dependencies() -> None:
    (folder / "wheels").mkdir()
    for package, version in (("shoplib", "1.4.2"), ("shoplib", "1.5.0"), ("paylib", "2.0.1"), ("paylib", "2.1.0")):
        wheel(folder / "wheels", package, version, f'VERSION = "{version}"\n')


def check_encryption(tmp: Path) -> None:
    secrets = folder / "secrets.yaml"
    original = folder / "keys"
    # The answer of whoever kept the old data key. It is not in the folder of the exercise.
    old_key = (STATE / "encryption").read_text()

    def decrypt(who: str, *options: str):
        return run("sops", "decrypt", *options, secrets, env={"PATH": os.environ["PATH"], "HOME": str(tmp), "SOPS_AGE_KEY_FILE": str(original / f"{who}.key")}, cwd=tmp)

    text = secrets.read_text()
    need("sops:" in text, "secrets.yaml is not encrypted")
    need("hunter2-database" not in text and "sk-payments-77" not in text, "there are secrets in plain text")
    for who in ("ana", "ci"):
        done = decrypt(who, "--output-type", "json")
        need(done.returncode == 0, f"{who} cannot decrypt it: {done.stderr.strip()[:200]}")
        data = json.loads(done.stdout)
        need(data == {"database": {"host": "db.example.com", "password": "hunter2-database"}, "payments": {"api_key": "sk-payments-77", "timeout": 30}},
             "the content changed")
    need(decrypt("luis").returncode != 0, "luis left the team, and can still decrypt it")
    # Removing a recipient is not enough: whoever had the data key can still use it.
    document = json.loads(run("sops", "filestatus", secrets).stdout or "{}")
    need(document.get("encrypted") is True, "sops does not recognize the file")
    need(data_key(folder) != old_key, "the data key is the same: luis may have kept it. Rotate it (sops rotate)")
    need("db.example.com" in text and "timeout: 30" in text, "host and timeout are not secret: in plain text, so that the changes can be reviewed (encrypted_regex)")
    rules = (folder / ".sops.yaml").read_text()
    luis = run("age-keygen", "-y", original / "luis.key").stdout.strip()
    need(luis not in rules, ".sops.yaml still includes luis: the next file will be encrypted for luis")
    fresh = tmp / "project"
    fresh.mkdir()
    shutil.copy(folder / ".sops.yaml", fresh)
    (fresh / "secrets.yaml").write_text("new:\n  password: abc\n  host: h\n")
    done = run("sops", "encrypt", "secrets.yaml", cwd=fresh, env={"PATH": os.environ["PATH"], "HOME": str(tmp)})
    need(done.returncode == 0, f".sops.yaml does not serve for a new file: {done.stderr.strip()[:200]}")
    need("password: ENC[" in done.stdout and "host: h" in done.stdout, ".sops.yaml must encrypt the passwords and keys of the new files, and only that")


def check_certificate(tmp: Path) -> None:
    work = tmp / "work"
    shutil.copytree(folder, work)
    for leftover in ("ca.key", "ca.crt", "server.key", "server.crt"):
        (work / leftover).unlink(missing_ok=True)
    done = run("bash", "issue.sh", "shop.example.test", cwd=work)
    need(done.returncode == 0, f"issue.sh fails: {done.stderr.strip()[-300:]}")
    for file in ("ca.crt", "server.crt", "server.key"):
        need((work / file).exists(), f"issue.sh must create {file}")
    text = run("openssl", "x509", "-in", work / "server.crt", "-noout", "-text").stdout
    authority = run("openssl", "x509", "-in", work / "ca.crt", "-noout", "-text").stdout

    def connect(host: str) -> str:
        server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        try:
            server.load_cert_chain(work / "server.crt", work / "server.key")
            client = ssl.create_default_context(cafile=work / "ca.crt")
        except ssl.SSLError as error:
            return str(error)
        a, b = socket.socketpair()
        outcome: list[str] = []

        def serve() -> None:
            try:
                server.wrap_socket(a, server_side=True).close()
            except OSError:
                a.close()

        thread = threading.Thread(target=serve)
        thread.start()
        try:
            client.wrap_socket(b, server_hostname=host).close()
        except OSError as error:
            outcome.append(str(error))
            b.close()
        thread.join()
        return outcome[0] if outcome else ""

    need("CA:TRUE" in authority, "ca.crt must be an authority (basicConstraints CA:TRUE)")
    error = connect("shop.example.test")
    need(not error, f"a client rejects the certificate: {error}")
    need(connect("evil.example.test"), "the certificate serves for another name")
    need("CA:TRUE" not in text, "the certificate of the server can issue others: it must be CA:FALSE")
    need("TLS Web Server Authentication" in text, "the extended use serverAuth is missing")
    need("DNS:shop.example.test" in text, "the name must be in subjectAltName: the CN is ignored")
    need("DNS:*" not in text, "a wildcard serves for more names than necessary")
    days = 90
    need(run("openssl", "x509", "-in", work / "server.crt", "-noout", "-checkend", str((days + 1) * 86400)).returncode != 0, f"it lasts more than {days} days")
    need(run("openssl", "x509", "-in", work / "server.crt", "-noout", "-checkend", str(6 * 86400)).returncode == 0, "it lasts less than a week")
    need("md5" not in text.lower() and "sha1With" not in text and "ecdsa-with-SHA1" not in text, "the signature uses a broken algorithm")
    bits = int(text.split("Public-Key: (")[1].split(" bit")[0])
    need(bits >= 2048 or ("id-ecPublicKey" in text and bits >= 256) or "ED25519" in text, f"the key of {bits} bits is too short")
    for key in ("server.key", "ca.key"):
        mode = (work / key).stat().st_mode & 0o777
        need(mode & 0o077 == 0, f"{key} can be read by others (mode {mode:o})")
    need((work / "ca.key").read_text() != (work / "server.key").read_text(), "the authority and the server use the same key")
    done = run("bash", "issue.sh", "other.example.test", cwd=work)
    need(done.returncode == 0 and (work / "ca.crt").exists(), "issue.sh must work a second time")
    need(run("openssl", "x509", "-in", work / "ca.crt", "-noout", "-text").stdout == authority, "each certificate replaces the authority: it must be reused")
    need(not connect("other.example.test"), "the second certificate does not work")


REGISTRY = "127.0.0.1:5999"


def push(repository: str, tag: str, content: str) -> str:
    """Publishes a minimal image and returns its digest."""

    def blob(data: bytes) -> dict:
        digest = "sha256:" + hashlib.sha256(data).hexdigest()
        with urllib.request.urlopen(urllib.request.Request(f"http://{REGISTRY}/v2/{repository}/blobs/uploads/", method="POST"), timeout=10) as answer:
            location = answer.headers["Location"]
        location += ("&" if "?" in location else "?") + f"digest={digest}"
        urllib.request.urlopen(urllib.request.Request(location if location.startswith("http") else f"http://{REGISTRY}{location}", data, method="PUT",
                               headers={"Content-Type": "application/octet-stream"}), timeout=10).close()
        return {"digest": digest, "size": len(data)}

    config = json.dumps({"architecture": "amd64", "os": "linux", "config": {"Labels": {"content": content}}, "rootfs": {"type": "layers", "diff_ids": []}}).encode()
    media = "application/vnd.oci.image.manifest.v1+json"
    manifest = json.dumps({"schemaVersion": 2, "mediaType": media, "config": {"mediaType": "application/vnd.oci.image.config.v1+json", **blob(config)}, "layers": []}).encode()
    urllib.request.urlopen(urllib.request.Request(f"http://{REGISTRY}/v2/{repository}/manifests/{tag}", manifest, method="PUT", headers={"Content-Type": media}), timeout=10).close()
    return "sha256:" + hashlib.sha256(manifest).hexdigest()


def check_signature(tmp: Path) -> None:
    (tmp / "registry.yml").write_text(f"version: 0.1\nlog: {{ level: error }}\nstorage: {{ filesystem: {{ rootdirectory: {tmp}/data }} }}\nhttp: {{ addr: '{REGISTRY}' }}\n")
    processes.append(subprocess.Popen(["registry", "serve", str(tmp / "registry.yml")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://{REGISTRY}/v2/", timeout=2).close()
            break
        except OSError:
            time.sleep(0.2)
    environment = {**os.environ, "COSIGN_PASSWORD": "", "HOME": str(tmp)}
    work = tmp / "work"
    work.mkdir()
    shutil.copy(folder / "verify.sh", work)
    for who in ("company", "attacker"):
        (tmp / who).mkdir()
        run("cosign", "generate-key-pair", cwd=tmp / who, env=environment)
    shutil.copy(tmp / "company" / "cosign.pub", work / "cosign.pub")

    def sign(who: str, reference: str, **annotations: str) -> None:
        options = [x for k, v in annotations.items() for x in ("-a", f"{k}={v}")]
        done = run("cosign", "sign", "--yes", "--key", tmp / who / "cosign.key", "--use-signing-config=false", "--tlog-upload=false", *options, reference, env=environment)
        need(done.returncode == 0, f"internal: {done.stderr[-300:]}")

    shop = f"{REGISTRY}/shop"
    good = push("shop", "1.0", "good")
    sign("company", f"{shop}@{good}", environment="production")
    staging = push("shop", "1.1-rc", "staging")
    sign("company", f"{shop}@{staging}", environment="staging")
    unsigned = push("shop", "2.0", "unsigned")
    foreign = push("shop", "3.0", "foreign")
    sign("attacker", f"{shop}@{foreign}", environment="production")
    other = push("other", "1.0", "other")
    sign("company", f"{REGISTRY}/other@{other}", environment="production")
    # They only begin alike, and their signature is valid: only the name can reject them.
    similar = {repository: push(repository, "1.0", repository) for repository in ("shopping", "shop/extra")}
    for repository, digest in similar.items():
        sign("company", f"{REGISTRY}/{repository}@{digest}", environment="production")

    def verify(*arguments: str) -> subprocess.CompletedProcess:
        return run("bash", "verify.sh", *arguments, cwd=work, env=environment)

    done = verify(f"{shop}@{good}")
    need(done.returncode == 0, f"a correct image is rejected: {done.stderr.strip()[-300:]}")
    need(done.stdout.strip() == f"{shop}@{good}", "it must print only the reference with its digest, to deploy exactly that")
    need(verify(f"{shop}@{unsigned}").returncode != 0, "an image without a signature is accepted")
    need(verify(f"{shop}@{foreign}").returncode != 0, "an image signed by a stranger is accepted")
    need(verify(f"{shop}@{staging}").returncode != 0, "an image signed for another environment is accepted: look at the annotation environment=production")
    need(verify(f"{REGISTRY}/other@{other}").returncode != 0, "an image of another repository is accepted: only 127.0.0.1:5999/shop can be deployed")
    for repository, digest in similar.items():
        need(verify(f"{REGISTRY}/{repository}@{digest}").returncode != 0, "a repository that only begins alike is accepted")
    need(verify().returncode != 0, "without an image it must fail")
    need(verify(f"{shop}:1.0").returncode != 0, "a tag can change after verifying it: only a digest must be accepted")
    need(verify(f"{shop}:1.0@{good} ; true").returncode != 0, "a malformed reference is accepted")


def main() -> int:
    if sys.argv[3:] == ["prepare"]:
        STATE.mkdir(exist_ok=True)
        globals().get(f"prepare_{name}", lambda: None)()
        return 0
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            try:
                globals()[f"check_{name}"](Path(tmp))
            finally:
                for process in processes:
                    process.kill()
                    process.wait()
    except (Failure, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        where = error.__traceback__
        while where and where.tb_next:
            where = where.tb_next
        print(f"error: {error!r} in {where.tb_frame.f_code.co_name}", file=sys.stderr)
        return 1
    print(f"Solved: {name}")
    return 0


sys.exit(main())
