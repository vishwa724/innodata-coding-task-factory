"""Repository profiles: everything the factory needs to know about a starter repository."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RepoProfile:
    key: str
    url: str
    license: str
    language: str
    base_ref: str  # release tag; resolved to a full 40-char hash at run time
    base_image: str  # pinned by digest
    src_dir: str
    test_dir: str
    # Shell lines run inside the image after the checkout to install the project.
    install: tuple[str, ...]
    # Command (list form) that runs pytest-style tests from the repo root.
    test_cmd: tuple[str, ...]
    # Files the generator may read to understand the public API.
    api_files: tuple[str, ...] = field(default_factory=tuple)


CLICK = RepoProfile(
    key="click",
    url="https://github.com/pallets/click.git",
    license="BSD-3-Clause",
    language="python",
    base_ref="8.5.1",
    base_image=(
        "python:3.12-slim-bookworm@sha256:"
        "44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64"
    ),
    src_dir="src/click",
    test_dir="tests",
    install=("pip install --no-cache-dir -e . pytest==9.2.0",),
    test_cmd=("python", "-m", "pytest"),
    api_files=(
        "src/click/__init__.py",
        "src/click/core.py",
        "src/click/types.py",
        "src/click/decorators.py",
        "src/click/termui.py",
        "src/click/formatting.py",
        "src/click/utils.py",
        "src/click/testing.py",
        "src/click/shell_completion.py",
        "src/click/exceptions.py",
    ),
)

PROFILES = {CLICK.key: CLICK}
