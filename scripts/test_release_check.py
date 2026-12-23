"""Tests for scripts/release_check.py, each with a planted fault.

python -m unittest discover -s scripts -p "test_*.py"
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import release_check

ROOT = Path(__file__).resolve().parents[1]

CARGO = """\
[package]
name = "{name}"
version = "{version}"

[lib]
name = "aquacrop"
"""

GOOD = [
    "aquacrop_rs-0.1.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
    "aquacrop_rs-0.1.0-cp312-cp312-win_amd64.whl",
    "aquacrop_rs-0.1.0.tar.gz",
]


class TagVersion(unittest.TestCase):
    def cargo(self, name: str = "aquacrop-rs", version: str = "0.1.0") -> Path:
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        path = Path(d.name) / "Cargo.toml"
        path.write_text(CARGO.format(name=name, version=version), encoding="utf-8")
        return path

    def test_matching_tag(self) -> None:
        self.assertEqual(release_check.tag_version("v0.1.0", self.cargo()), "0.1.0")

    def test_other_version(self) -> None:
        with self.assertRaisesRegex(ValueError, "does not match"):
            release_check.tag_version("v0.1.1", self.cargo())

    def test_short_version(self) -> None:
        with self.assertRaisesRegex(ValueError, "does not match"):
            release_check.tag_version("v0.1", self.cargo())

    def test_tag_without_v(self) -> None:
        with self.assertRaisesRegex(ValueError, "does not match"):
            release_check.tag_version("0.1.0", self.cargo())

    def test_old_package_name(self) -> None:
        with self.assertRaisesRegex(ValueError, "not aquacrop-rs"):
            release_check.tag_version("v0.1.0", self.cargo(name="aquacrop"))

    def test_repository_cargo_toml(self) -> None:
        # The real file must parse and name the package; v0.0.0 is never its version.
        with self.assertRaisesRegex(ValueError, "does not match aquacrop-rs"):
            release_check.tag_version("v0.0.0", ROOT / "Cargo.toml")


class DistProblems(unittest.TestCase):
    def test_good_set(self) -> None:
        self.assertEqual(release_check.dist_problems("0.1.0", GOOD), [])

    def test_wheel_of_other_version(self) -> None:
        names = [*GOOD, "aquacrop_rs-0.1.1-cp312-cp312-win_amd64.whl"]
        self.assertEqual(len(release_check.dist_problems("0.1.0", names)), 1)

    def test_sdist_of_other_version(self) -> None:
        names = [*GOOD[:2], "aquacrop_rs-0.0.9.tar.gz"]
        self.assertEqual(len(release_check.dist_problems("0.1.0", names)), 2)

    def test_upstream_name(self) -> None:
        names = [*GOOD, "aquacrop-0.1.0-py3-none-any.whl"]
        self.assertEqual(len(release_check.dist_problems("0.1.0", names)), 1)

    def test_pre_release_and_post_release(self) -> None:
        for v in ("0.1.0rc1", "0.1.0.post1"):
            names = [*GOOD, f"aquacrop_rs-{v}-cp312-cp312-win_amd64.whl"]
            self.assertEqual(len(release_check.dist_problems("0.1.0", names)), 1, v)

    def test_no_wheel(self) -> None:
        problems = release_check.dist_problems("0.1.0", ["aquacrop_rs-0.1.0.tar.gz"])
        self.assertEqual(problems, ["no aquacrop_rs 0.1.0 wheel"])

    def test_no_sdist(self) -> None:
        problems = release_check.dist_problems("0.1.0", GOOD[:2])
        self.assertEqual(problems, ["no aquacrop_rs-0.1.0.tar.gz"])

    def test_empty(self) -> None:
        self.assertEqual(len(release_check.dist_problems("0.1.0", [])), 2)


WORKFLOW = """\
on:
  push:
jobs:
  version:
    runs-on: ubuntu-latest
  wheels:
    needs: version
  sdist:
    needs: version
  dist:
    needs: [version, wheels, sdist]
  crates-io:
    needs: [version, dist]  # comment
  pypi:
    needs: [version, crates-io]
"""


class PublishOrder(unittest.TestCase):
    def test_release_yml(self) -> None:
        text = (ROOT / ".github" / "workflows" / "release.yml").read_text("utf-8")
        self.assertEqual(release_check.publish_order_problems(text), [])

    def test_good_order(self) -> None:
        self.assertEqual(release_check.publish_order_problems(WORKFLOW), [])

    def test_crates_io_beside_the_wheels(self) -> None:
        text = WORKFLOW.replace("[version, dist]  # comment", "version")
        self.assertEqual(
            release_check.publish_order_problems(text),
            # pypi waits for crates-io only, so it inherits the gap.
            [
                "crates-io can start before dist, sdist, wheels",
                "pypi can start before dist, sdist, wheels",
            ],
        )

    def test_pypi_beside_crates_io(self) -> None:
        text = WORKFLOW.replace("[version, crates-io]", "[version, dist]")
        self.assertEqual(
            release_check.publish_order_problems(text),
            ["pypi can start before crates-io"],
        )

    def test_dist_check_skipped(self) -> None:
        text = WORKFLOW.replace("needs: [version, wheels, sdist]", "needs: version")
        self.assertEqual(
            release_check.publish_order_problems(text),
            [
                "crates-io can start before sdist, wheels",
                "pypi can start before sdist, wheels",
            ],
        )

    def test_missing_job(self) -> None:
        text = WORKFLOW.replace("  dist:\n", "  check:\n")
        self.assertIn("no job dist", release_check.publish_order_problems(text))


class Main(unittest.TestCase):
    def dist(self, names: list[str]) -> str:
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        for n in names:
            (Path(d.name) / n).write_bytes(b"")
        return d.name

    def test_dist_exit_codes(self) -> None:
        self.assertEqual(release_check.main(["dist", "0.1.0", self.dist(GOOD)]), 0)
        self.assertEqual(release_check.main(["dist", "0.2.0", self.dist(GOOD)]), 1)

    def test_version_exit_code(self) -> None:
        self.assertEqual(release_check.main(["version", "v0.0.0"]), 1)

    def test_usage(self) -> None:
        self.assertEqual(release_check.main(["publish"]), 2)


if __name__ == "__main__":
    unittest.main()
