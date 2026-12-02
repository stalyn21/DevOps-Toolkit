import unittest

import versions
from versions import Dep, check, find, hub, numbers, pypi, release, shape, table


class Find(unittest.TestCase):
    def test_an_image_with_its_digest(self):
        texts = {"ci.yml": "docker run ghcr.io/x/y:v1.2.3@sha256:" + "a" * 64 + " scan\n"}
        dep = versions.image("ghcr.io/x/y", ("github", "x/y"))
        self.assertEqual(find(dep, texts), {"v1.2.3@" + "a" * 64: ["ci.yml:1"]})

    def test_the_end_of_a_sentence_is_not_part_of_the_tag(self):
        self.assertEqual(list(find(hub("busybox"), {"a": "The correct one is busybox:1.37.\n"})), ["1.37"])

    def test_a_host_and_a_longer_name_are_not_the_image(self):
        texts = {"a": "mongodb://mongo:27017\nmy-mongo:9\nmongo-express:1.0\nimage: mongo:8.0\n"}
        self.assertEqual(list(find(hub("mongo"), texts)), ["8.0"])

    def test_a_tool_in_several_forms(self):
        dep = release("zizmor", "zizmorcore/zizmor", table("zizmor"), r"zizmor==(?P<v>\d+(?:\.\d+)+)")
        texts = {
            "fetch.sh": "get z https://github.com/zizmorcore/zizmor/releases/download/v1.33.1/zizmor.tgz\n",
            "lab.md": "| zizmor | 1.33.2 |\n",
            "Dockerfile": "pip install zizmor==1.33.1\n",
        }
        self.assertEqual(find(dep, texts), {"1.33.1": ["fetch.sh:1", "Dockerfile:1"], "1.33.2": ["lab.md:1"]})

    def test_a_longer_package_name_is_another_package(self):
        self.assertEqual(find(pypi("opentelemetry-sdk"), {"a": "my-opentelemetry-sdk==9.9\n"}), {})


class Check(unittest.TestCase):
    def setUp(self):
        self.saved = versions.DEPS

    def tearDown(self):
        versions.DEPS = self.saved

    def test_different_versions_and_missing_ones_are_problems(self):
        versions.DEPS = [hub("alpine"), hub("debian", ignore={"slim"}), hub("python")]
        problems = check({"a": "FROM alpine:3.23\nFROM debian:slim\nFROM debian:13-slim\n", "b": "FROM alpine:3.22\n"})
        self.assertEqual(len(problems), 2)
        self.assertIn("alpine: different versions: 3.22 in b:1; 3.23 in a:1", problems)
        self.assertIn("python: not found", problems[1])

    def test_the_repository_is_consistent(self):
        self.assertEqual(check(versions.files()), [])


class Compare(unittest.TestCase):
    def test_shape(self):
        like = shape("3.13-slim")
        self.assertTrue(like.fullmatch("3.14-slim"))
        for other in ("3.14.1-slim", "3.14-alpine", "3.14-slim-trixie"):
            self.assertFalse(like.fullmatch(other))
        self.assertTrue(shape("v1.37.0").fullmatch("v1.38.1"))

    def test_numbers(self):
        self.assertGreater(numbers("3.10-slim"), numbers("3.9-slim"))
        self.assertGreater(numbers("0.166.0"), numbers("0.99.9"))


if __name__ == "__main__":
    unittest.main()
