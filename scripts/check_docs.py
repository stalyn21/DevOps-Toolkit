"""Checks the documentation: language parity, links, shell syntax and forbidden words."""

import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"^```(\w*)[^\n]*\n(.*?)^```\s*$", re.M | re.S)
HEADING = re.compile(r"^(#{1,6}) +(.+?)\s*$", re.M)
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]*)\)")
EXTERNAL = ("http://", "https://", "mailto:")


def prose(text: str) -> str:
    return FENCE.sub("", text)


def slug(title: str) -> str:
    title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).lower()
    return re.sub(r"[^\w\- ]", "", title).strip().replace(" ", "-")


def headings(text: str) -> list[tuple[int, str]]:
    return [(len(marks), title) for marks, title in HEADING.findall(prose(text))]


def blocks(text: str) -> list[tuple[str, str]]:
    """Code blocks without comments, which are translated. Other text is not compared."""
    result = []
    for language, body in FENCE.findall(text):
        if language in ("", "text", "mermaid", "markdown"):
            result.append((language, ""))
            continue
        lines = (re.sub(r"(^|\s+)#( .*)?$", "", line) for line in body.splitlines())
        result.append((language, "\n".join(line for line in lines if line.strip())))
    return result


def compare(english: str, spanish: str) -> list[str]:
    problems = []
    if [level for level, _ in headings(english)] != [level for level, _ in headings(spanish)]:
        problems.append("headings differ between languages")
    first, second = blocks(english), blocks(spanish)
    if len(first) != len(second):
        problems.append("the number of code blocks differs between languages")
    for number, (a, b) in enumerate(zip(first, second), 1):
        if a != b:
            problems.append(f"code block {number} differs between languages")
    return problems


def links(path: Path, text: str) -> list[str]:
    problems = []
    for target in LINK.findall(prose(text)):
        if target.startswith(EXTERNAL):
            continue
        name, _, anchor = unquote(target).partition("#")
        destination = (path.parent / name).resolve() if name else path
        if not target or not destination.exists():
            problems.append(f"broken link: '{target}'")
        elif anchor and destination.suffix == ".md":
            found = {slug(title) for _, title in headings(destination.read_text("utf-8"))}
            if anchor not in found:
                problems.append(f"broken anchor: '{target}'")
    return problems


def shell(text: str) -> list[str]:
    problems = []
    for number, (language, body) in enumerate(FENCE.findall(text), 1):
        if language != "bash":
            continue
        result = subprocess.run(["bash", "-n"], input=body, capture_output=True, text=True)
        if result.returncode:
            problems.append(f"code block {number} is not valid: {result.stderr.strip()}")
    return problems


def check(root: Path, forbidden: str = "") -> list[str]:
    found: list[str] = []

    def add(path: Path, problems: list[str]) -> None:
        found.extend(f"{path.relative_to(root)}: {problem}" for problem in problems)

    english = {p.relative_to(root / "docs/en") for p in (root / "docs/en").rglob("*.md")}
    spanish = {p.relative_to(root / "docs/es") for p in (root / "docs/es").rglob("*.md")}
    if not english:
        found.append("docs/en: there are no pages")
    pairs = [(root / "docs/en" / p, root / "docs/es" / p) for p in sorted(english | spanish)]
    for first, second in [(root / "README.md", root / "README.es.md"), *pairs]:
        existing = [page for page in (first, second) if page.exists()]
        for page in (first, second):
            if page not in existing:
                add(page, ["missing translation"])
        for page in existing:
            text = page.read_text("utf-8")
            if len(text.split()) < 20:
                add(page, ["the page is almost empty"])
            add(page, links(page, text) + shell(text))
        if len(existing) == 2:
            add(second, compare(first.read_text("utf-8"), second.read_text("utf-8")))

    if forbidden:
        pattern = re.compile(forbidden, re.I)
        for path in sorted(root.rglob("*")):
            if ".git" in path.relative_to(root).parts or not path.is_file():
                continue
            # The matched word is not printed, so it does not reach public logs.
            text = path.read_text("utf-8", errors="ignore")
            for number, line in enumerate(text.splitlines(), 1):
                if pattern.search(line):
                    add(path, [f"forbidden word in line {number}"])
            if pattern.search(str(path.relative_to(root))):
                found.append("a file name has a forbidden word")
    return found


if __name__ == "__main__":
    errors = check(ROOT, os.environ.get("FORBIDDEN_PATTERN", ""))
    print("\n".join(errors) or "Documentation is valid")
    sys.exit(bool(errors))
