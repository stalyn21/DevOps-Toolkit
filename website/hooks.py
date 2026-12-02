"""Turns the repository into the site, without changing the Markdown that GitHub shows.

- The home page is the README of the language.
- Links outside the documentation go to GitHub; links to the other language, to its site.
- GitHub alerts (> [!WARNING]) become admonitions.
- The Markdown inside <details> is rendered, as GitHub does.
- Sections take the title of their README, and pages the order of the guide.
"""

import os
import re
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "https://github.com/stalyn21/DevOps-Toolkit"
LANGUAGES = {"en": "README.md", "es": "README.es.md"}
ORDER = ["README.md", "concepts.md", "architecture.md", "commands.md", "best-practices.md",
         "use-cases.md", "troubleshooting.md", "security.md", "lab.md"]
FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.M | re.S)
LINK = re.compile(r"(!?\[(?:[^\[\]]|\[[^\]]*\])*\]\()([^)\s]+)(\))")  # the text can have an image
ALERT = re.compile(r"^> ?\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*\n((?:>.*\n?)*)", re.M)
HEADING = re.compile(r"^# +(.+?)\s*$", re.M)
TITLES = {
    "en": {"NOTE": "Note", "TIP": "Tip", "IMPORTANT": "Important", "WARNING": "Warning", "CAUTION": "Caution"},
    "es": {"NOTE": "Nota", "TIP": "Consejo", "IMPORTANT": "Importante", "WARNING": "Advertencia", "CAUTION": "Precaución"},
}


def outside_code(text: str, change) -> str:
    """Applies change to the text between code blocks."""
    parts, last = [], 0
    for block in FENCE.finditer(text):
        parts += [change(text[last:block.start()]), block[0]]
        last = block.end()
    return "".join(parts + [change(text[last:])])


def site(language: str) -> str:
    return f"https://stalyn21.github.io/DevOps-Toolkit/{language}/"


def url_of(page: PurePosixPath) -> str:
    """The address of a page, relative to the root of its site."""
    name = page.name
    if name in ("README.md", "index.md"):
        return "" if str(page.parent) == "." else f"{page.parent}/"
    return f"{page.with_suffix('')}/"


def rewrite(target: str, source: Path, page: PurePosixPath, language: str) -> str:
    """target: a link written in source, the real file. page: where it is published, inside docs/<language>."""
    if target.startswith(("http://", "https://", "mailto:", "#")):
        return target
    path, hash_, anchor = target.partition("#")
    resolved = Path(os.path.normpath(source.parent / path))
    try:
        relative = resolved.relative_to(ROOT)
    except ValueError:
        return target
    parts = relative.parts
    if parts[:1] == ("docs",) and len(parts) > 1 and parts[1] in LANGUAGES:
        inside = PurePosixPath(*parts[2:])
        if parts[1] == language:
            return os.path.relpath(inside, page.parent).replace(os.sep, "/") + hash_ + anchor
        return site(parts[1]) + url_of(inside) + hash_ + anchor
    for other, readme in LANGUAGES.items():
        if relative == Path(readme):
            return site(other) if other != language else os.path.relpath("index.md", page.parent)
    kind = "tree" if resolved.is_dir() else "blob"
    return f"{REPOSITORY}/{kind}/main/{relative.as_posix()}" + hash_ + anchor


def alerts(text: str, language: str) -> str:
    def admonition(match: re.Match) -> str:
        body = [re.sub(r"^> ?", "", line) for line in match[2].splitlines()]
        return f'!!! {match[1].lower()} "{TITLES[language][match[1]]}"\n' + "".join(f"    {line}\n" if line else "\n" for line in body)
    return ALERT.sub(admonition, text)


def transform(markdown: str, source: Path, page: PurePosixPath, language: str) -> str:
    def change(text: str) -> str:
        text = LINK.sub(lambda m: m[1] + rewrite(m[2], source, page, language) + m[3], text)
        return alerts(text, language).replace("<details>", '<details markdown="1">')
    return outside_code(markdown, change)


def home(language: str) -> str:
    """The README without the line of links to the other language and to the site: it has a selector."""
    text = (ROOT / LANGUAGES[language]).read_text(encoding="utf-8")
    return re.sub(r"^\*\*\[[^\]]+\]\(README(\.es)?\.md\)\*\*.*\n\n", "", text, flags=re.M)


def title(path: Path) -> str | None:
    match = HEADING.search(path.read_text(encoding="utf-8")) if path.is_file() else None
    return match[1] if match else None


# ---------------------------------------------------------------- MkDocs events


def _language(config) -> str:
    return config["theme"]["language"]


def on_files(files, config):
    from mkdocs.structure.files import File  # only needed when building the site

    files.append(File.generated(config, "index.md", content=home(_language(config))))
    return files


def on_page_markdown(markdown, page, config, files):
    language = _language(config)
    published = PurePosixPath(page.file.src_uri)
    source = ROOT / LANGUAGES[language] if page.file.src_uri == "index.md" else Path(page.file.abs_src_path)
    return transform(markdown, source, published, language)


def on_nav(nav, config, files):
    docs = Path(config["docs_dir"])
    for item in nav.items:
        if not item.is_section:
            continue
        folder = None
        for child in item.children:
            if child.is_page:
                folder = docs / PurePosixPath(child.file.src_uri).parent
                break
        if folder:
            item.title = title(folder / "README.md") or item.title
        item.children.sort(key=lambda c: ORDER.index(PurePosixPath(c.file.src_uri).name)
                           if c.is_page and PurePosixPath(c.file.src_uri).name in ORDER else len(ORDER))
    return nav


def on_post_build(config):
    """The root sends to the language of the browser. Only GitHub Pages uses the 404 of the root."""
    if _language(config) != "en":
        return
    out = Path(config["site_dir"]).parent
    (out / "index.html").write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>DevOps Toolkit</title>\n'
        '<meta http-equiv="refresh" content="0; url=en/"><link rel="canonical" href="en/">\n'
        '<script>location.replace(navigator.language.toLowerCase().startsWith("es") ? "es/" : "en/")</script>\n'
        '</head><body><a href="en/">English</a> · <a href="es/">Español</a></body></html>\n', encoding="utf-8")
    (out / "404.html").write_bytes((Path(config["site_dir"]) / "404.html").read_bytes())
