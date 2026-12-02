import importlib.util
import unittest
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("hooks", ROOT / "website" / "hooks.py")
hooks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hooks)

PAGE = PurePosixPath("02-ssh/lab.md")
SOURCE = ROOT / "docs/en/02-ssh/lab.md"


def rewrite(target, source=SOURCE, page=PAGE, language="en"):
    return hooks.rewrite(target, source, page, language)


class Rewrite(unittest.TestCase):
    def test_a_page_of_the_same_language_stays_relative(self):
        self.assertEqual(rewrite("security.md#certificates"), "security.md#certificates")
        self.assertEqual(rewrite("../03-git/README.md"), "../03-git/README.md")

    def test_the_other_language_goes_to_its_site(self):
        self.assertEqual(rewrite("../../es/02-ssh/lab.md#a"), "https://stalyn21.github.io/DevOps-Toolkit/es/02-ssh/lab/#a")
        self.assertEqual(rewrite("../../es/02-ssh/README.md"), "https://stalyn21.github.io/DevOps-Toolkit/es/02-ssh/")

    def test_files_outside_the_docs_go_to_github(self):
        self.assertEqual(rewrite("../../../templates/security/threat-model.md"),
                         f"{hooks.REPOSITORY}/blob/main/templates/security/threat-model.md")
        self.assertEqual(rewrite("../../../templates/operations"), f"{hooks.REPOSITORY}/tree/main/templates/operations")

    def test_external_links_and_anchors_do_not_change(self):
        for target in ("https://example.com/a.md", "#method", "mailto:a@example.com"):
            self.assertEqual(rewrite(target), target)

    def test_the_home_page_is_the_readme(self):
        home = PurePosixPath("index.md")
        readme = ROOT / "README.md"
        self.assertEqual(rewrite("docs/en/02-ssh/README.md", readme, home), "02-ssh/README.md")
        self.assertEqual(rewrite("LICENSE", readme, home), f"{hooks.REPOSITORY}/blob/main/LICENSE")
        self.assertEqual(rewrite("README.es.md", readme, home), "https://stalyn21.github.io/DevOps-Toolkit/es/")
        self.assertNotIn("README.es.md", hooks.home("en"))
        self.assertNotIn("(README.md)", hooks.home("es"))
        self.assertNotIn("github.io", hooks.home("en"))


class Transform(unittest.TestCase):
    def test_code_blocks_do_not_change(self):
        text = "[a](../../../LICENSE)\n\n```bash\necho '[b](../../../LICENSE)'\n> [!WARNING]\n```\n"
        result = hooks.transform(text, SOURCE, PAGE, "en")
        self.assertIn(f"[a]({hooks.REPOSITORY}/blob/main/LICENSE)", result)
        self.assertIn("echo '[b](../../../LICENSE)'\n> [!WARNING]\n```", result)

    def test_a_link_with_an_image(self):
        result = hooks.transform("[![MIT](https://img/x.svg)](../../../LICENSE)", SOURCE, PAGE, "en")
        self.assertEqual(result, f"[![MIT](https://img/x.svg)]({hooks.REPOSITORY}/blob/main/LICENSE)")

    def test_alerts_become_admonitions(self):
        text = "Before\n\n> [!WARNING]\n> First line\n>\n> Second `code`\n\nAfter\n"
        self.assertEqual(hooks.transform(text, SOURCE, PAGE, "en"),
                         "Before\n\n!!! warning \"Warning\"\n    First line\n\n    Second `code`\n\nAfter\n")

    def test_the_title_of_an_alert_is_translated(self):
        self.assertTrue(hooks.transform("> [!NOTE]\n> Hola\n", SOURCE, PAGE, "es").startswith('!!! note "Nota"\n    Hola'))

    def test_the_inside_of_details_is_markdown(self):
        text = "<details>\n<summary>hint</summary>\n\nSee [a](security.md#b).\n\n</details>\n"
        self.assertTrue(hooks.transform(text, SOURCE, PAGE, "en").startswith('<details markdown="1">\n<summary>hint'))

    def test_a_normal_quote_stays(self):
        self.assertEqual(hooks.transform("> Just a quote\n", SOURCE, PAGE, "en"), "> Just a quote\n")


if __name__ == "__main__":
    unittest.main()
