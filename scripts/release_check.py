"""Checks the release workflow (.github/workflows/release.yml) runs before
it publishes anything. crates.io and PyPI never take a version back, so a
mismatch must stop the run while nothing is uploaded yet.

    python scripts/release_check.py version v0.1.0    # prints 0.1.0
    python scripts/release_check.py dist 0.1.0 dist   # every file is 0.1.0

Exit 0 when the check passes, 1 when it fails, 2 on wrong usage.
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

PACKAGE = "aquacrop-rs"
# Python file names spell the project name with an underscore (PEP 427, 625).
DIST = "aquacrop_rs"
ROOT = Path(__file__).resolve().parents[1]


def tag_version(tag: str, cargo_toml: Path = ROOT / "Cargo.toml") -> str:
    """The package version, if `tag` is exactly v<version>."""
    package = tomllib.loads(cargo_toml.read_text(encoding="utf-8"))["package"]
    if package["name"] != PACKAGE:
        raise ValueError(f"{cargo_toml} is package {package['name']}, not {PACKAGE}")
    version = package["version"]
    if tag != f"v{version}":
        raise ValueError(
            f"tag {tag} does not match {PACKAGE} {version} in {cargo_toml}"
        )
    return version


def dist_problems(version: str, names: list[str]) -> list[str]:
    """What is wrong with a set of wheel and sdist file names; empty if nothing."""
    sdist = f"{DIST}-{version}.tar.gz"
    wheels = [
        n for n in names if n.startswith(f"{DIST}-{version}-") and n.endswith(".whl")
    ]
    problems = [
        f"{n} is not {DIST} {version}" for n in names if n != sdist and n not in wheels
    ]
    if not wheels:
        problems.append(f"no {DIST} {version} wheel")
    if sdist not in names:
        problems.append(f"no {sdist}")
    return problems


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "version":
        try:
            print(tag_version(argv[1]))
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        return 0
    if len(argv) == 3 and argv[0] == "dist":
        names = sorted(p.name for p in Path(argv[2]).iterdir())
        print("\n".join(names))
        problems = dist_problems(argv[1], names)
        for p in problems:
            print(p, file=sys.stderr)
        return 1 if problems else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
