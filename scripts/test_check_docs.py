import tempfile
import unittest
from pathlib import Path

from check_docs import check

PAGE = "# Title\n\n" + "word " * 30 + "\n\n## Part two\n\n```bash\nls -l # list\n```\n"


class CheckTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in ("README.md", "README.es.md", "docs/en/a.md", "docs/es/a.md"):
            self.write(name, PAGE)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")

    def expect(self, text: str, forbidden: str = "") -> None:
        self.assertIn(text, "\n".join(check(self.root, forbidden)))

    def test_valid(self) -> None:
        self.write("docs/es/a.md", PAGE.replace("# list", "# listar"))
        self.assertEqual(check(self.root), [])

    def test_missing_translation(self) -> None:
        (self.root / "docs/es/a.md").unlink()
        self.expect("docs/es/a.md: missing translation")

    def test_different_command(self) -> None:
        self.write("docs/es/a.md", PAGE.replace("ls -l", "ls -a"))
        self.expect("code block 1 differs")

    def test_different_headings(self) -> None:
        self.write("docs/es/a.md", PAGE.replace("## Part", "### Part"))
        self.expect("headings differ")

    def test_missing_block(self) -> None:
        self.write("docs/es/a.md", PAGE.split("```")[0])
        self.expect("number of code blocks")

    def test_empty_page(self) -> None:
        self.write("docs/en/a.md", "")
        self.expect("almost empty")

    def test_links(self) -> None:
        for target in ("missing.md", "", "#nothing", "b.md#nothing"):
            with self.subTest(target):
                self.write("docs/en/b.md", PAGE)
                self.write("docs/en/a.md", PAGE + f"[x]({target})\n")
                self.expect("broken")

    def test_valid_anchor(self) -> None:
        for language in ("en", "es"):
            self.write(f"docs/{language}/a.md", PAGE + "[x](#part-two) [y](../../README.md)\n")
        self.assertEqual(check(self.root), [])

    def test_shell_syntax(self) -> None:
        self.write("docs/en/a.md", PAGE.replace("ls -l", "if true"))
        self.expect("is not valid")

    def test_forbidden_word_is_found_but_not_printed(self) -> None:
        self.write("labs/x.sh", "echo BadWord\n")
        self.expect("labs/x.sh: forbidden word in line 1", "badword")
        self.assertNotIn("badword", "\n".join(check(self.root, "badword")).lower())


if __name__ == "__main__":
    unittest.main()
