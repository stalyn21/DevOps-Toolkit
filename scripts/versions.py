"""Pinned versions of images, tools, packages and actions.

  python3 scripts/versions.py            every version is the same in all the files that use it
  python3 scripts/versions.py outdated   newer versions published (needs internet)

To update one: change every place that check lists, including checksums and digests, and run ./lab test.
"""

import json
import os
import re
import subprocess
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAG = r"(?P<v>[A-Za-z0-9_](?:[A-Za-z0-9_.-]*[A-Za-z0-9_])?)"
NUMBER = r"(?P<v>\d+(?:\.\d+)+)"


@dataclass
class Dep:
    name: str
    source: tuple  # ("hub", repository) | ("github", repository) | ("pypi", package) | ("kubernetes",)
    patterns: list
    # Versions written on purpose: examples in the docs and broken exercises.
    ignore: set = field(default_factory=set)
    # A checksum next to the version, that changes with it.
    checksum: bool = False


def image(name: str, source: tuple, ignore=()) -> Dep:
    pattern = rf"(?<![\w./-])(?:docker\.io/(?:library/)?)?{re.escape(name)}:{TAG}(?:@sha256:(?P<pin>[0-9a-f]{{64}}))?"
    return Dep(name, source, [pattern], set(ignore))


def hub(name: str, ignore=()) -> Dep:
    return image(name, ("hub", name if "/" in name else f"library/{name}"), ignore)


def release(name: str, repository: str, *patterns: str) -> Dep:
    return Dep(name, ("github", repository), [rf"{re.escape(repository)}/releases/download/v{NUMBER}/", *patterns], checksum=True)


def table(tool: str) -> str:
    """A row of the table of versions of a lab."""
    return rf"^\| {re.escape(tool)} \| {NUMBER} \|"


def pypi(package: str) -> Dep:
    return Dep(package, ("pypi", package), [rf"(?<![\w-]){re.escape(package)}=={NUMBER}"])


def action(name: str) -> Dep:
    return Dep(name, ("github", name), [rf"{re.escape(name)}@(?P<pin>[0-9a-f]{{40}}) # v{NUMBER}"])


DEPS = [
    hub("alpine"),
    hub("debian", ignore={"slim"}),
    hub("python"),
    Dep("busybox", ("hub", "library/busybox"), [
        hub("busybox").patterns[0],
        rf'repository: busybox, tag: "{TAG}"',
        rf'^tag: "{TAG}"$',  # the chart of the helm-release exercise, which uses busybox
        rf"--set tag={TAG}",
    ], {"latest", "1.38-does-not-exist", "1.38.alpine"}),
    hub("postgres", ignore={"latest", "17.6-alpine"}),
    hub("mongo"),
    hub("nginx"),
    hub("kindest/node"),
    image("prom/prometheus", ("github", "prometheus/prometheus")),
    image("prom/alertmanager", ("github", "prometheus/alertmanager")),
    image("grafana/grafana", ("github", "grafana/grafana")),
    image("grafana/loki", ("github", "grafana/loki")),
    image("grafana/logcli", ("github", "grafana/loki")),
    image("grafana/alloy", ("github", "grafana/alloy")),
    image("grafana/tempo", ("github", "grafana/tempo")),
    image("otel/opentelemetry-collector-contrib", ("github", "open-telemetry/opentelemetry-collector-releases")),
    image("hadolint/hadolint", ("github", "hadolint/hadolint")),
    image("rhysd/actionlint", ("github", "rhysd/actionlint")),
    image("ghcr.io/gitleaks/gitleaks", ("github", "gitleaks/gitleaks")),
    image("ghcr.io/zizmorcore/zizmor", ("github", "zizmorcore/zizmor")),
    release("gitleaks", "gitleaks/gitleaks", table("gitleaks")),
    release("syft", "anchore/syft", table("syft")),
    release("sops", "getsops/sops", table("sops")),
    release("cosign", "sigstore/cosign", table("cosign")),
    release("age", "FiloSottile/age", table("age")),
    release("registry", "distribution/distribution", table("registry (distribution)")),
    release("zizmor", "zizmorcore/zizmor", table("zizmor"), rf"zizmor=={NUMBER}"),
    release("kind", "kubernetes-sigs/kind"),
    release("helm", "helm/helm", rf"get\.helm\.sh/helm-v{NUMBER}-"),
    Dep("kubectl", ("kubernetes",), [rf"dl\.k8s\.io/release/v{NUMBER}/"], checksum=True),
    pypi("prometheus-client"),
    pypi("opentelemetry-sdk"),
    pypi("opentelemetry-exporter-otlp-proto-http"),
    pypi("mkdocs-material"),
    action("actions/checkout"),
    action("actions/upload-pages-artifact"),
    action("actions/deploy-pages"),
]


def files() -> dict[str, str]:
    names = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.split("\0")
    texts = {}
    for name in filter(None, names):
        if name == "scripts/test_versions.py":  # its examples are not pins
            continue
        try:
            texts[name] = (ROOT / name).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
    return texts


def find(dep: Dep, texts: dict[str, str]) -> dict[str, list[str]]:
    """{version (with its digest or commit): [file:line, ...]}"""
    found: dict[str, list[str]] = {}
    for pattern in dep.patterns:
        regex = re.compile(pattern, re.M)
        for name, text in texts.items():
            for match in regex.finditer(text):
                if match["v"] in dep.ignore:
                    continue
                pin = match.groupdict().get("pin")
                line = text.count("\n", 0, match.start()) + 1
                found.setdefault(f"{match['v']}@{pin}" if pin else match["v"], []).append(f"{name}:{line}")
    return found


def check(texts: dict[str, str]) -> list[str]:
    problems = []
    for dep in DEPS:
        found = find(dep, texts)
        if not found:
            problems.append(f"{dep.name}: not found in any file. Remove it from DEPS, or fix its pattern")
        elif len(found) > 1:
            places = "; ".join(f"{version} in {', '.join(where)}" for version, where in sorted(found.items()))
            problems.append(f"{dep.name}: different versions: {places}")
    return problems


def numbers(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version))


def shape(tag: str) -> re.Pattern:
    """Tags like this one: 3.13-slim is like 3.14-slim, but not like 3.14.1-slim or 3.14-alpine."""
    return re.compile(re.sub(r"\d+", r"\\d+", re.escape(tag)))


def get(url: str, token: str = "") -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "versions-check", "Accept": "application/json"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode())


def newest(dep: Dep, current: str) -> str:
    kind, *rest = dep.source
    if kind == "github":
        tag = get(f"https://api.github.com/repos/{rest[0]}/releases/latest", os.environ.get("GITHUB_TOKEN", ""))["tag_name"]
        return re.search(r"\d+(?:\.\d+)+", tag)[0]
    if kind == "pypi":
        return get(f"https://pypi.org/pypi/{rest[0]}/json")["info"]["version"]
    if kind == "kubernetes":
        with urllib.request.urlopen("https://dl.k8s.io/release/stable.txt", timeout=30) as response:
            return response.read().decode().strip().lstrip("v")
    like, best = shape(current), current
    url = f"https://hub.docker.com/v2/repositories/{rest[0]}/tags?page_size=100"
    for _ in range(10):
        page = get(url)
        for result in page["results"]:
            if like.fullmatch(result["name"]) and numbers(result["name"]) > numbers(best):
                best = result["name"]
        url = page.get("next")
        if not url:
            break
    return best


def outdated(texts: dict[str, str]) -> int:
    rows, failed = [], 0
    for dep in DEPS:
        found = find(dep, texts)
        if len(found) != 1:
            print(f"{dep.name}: run the check first", file=sys.stderr)
            return 1
        (version, where), = found.items()
        current = re.sub(r"@.*", "", version)
        try:
            latest = newest(dep, current)
        except Exception as error:  # noqa: BLE001 - one source down must not hide the others
            print(f"{dep.name}: cannot look up the latest version: {error}", file=sys.stderr)
            failed = 1
            continue
        if numbers(latest) > numbers(current):
            pinned = " (and its checksum)" if dep.checksum else " (and its digest)" if "@" in version else ""
            rows.append((dep.name, current, latest, f"{len(where)} place{'s' if len(where) > 1 else ''}{pinned}"))
    for row in rows:
        print("  ".join(row))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("| Dependency | Pinned | Latest | Where |\n|---|---|---|---|\n")
            out.writelines(f"| {' | '.join(row)} |\n" for row in rows)
    print(f"{len(rows)} outdated of {len(DEPS)}")
    return 1 if rows or failed else 0


def main(argv: list[str]) -> int:
    texts = files()
    if argv == ["outdated"]:
        return outdated(texts)
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    problems = check(texts)
    for problem in problems:
        print(problem)
    print(f"{len(DEPS)} pinned dependencies, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
