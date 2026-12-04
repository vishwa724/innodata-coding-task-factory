"""Where the factory keeps its scratch clones, venvs and caches."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def work_dir(root: Path = ROOT) -> Path:
    """`work/` under the repository, or `$FACTORY_WORK`. The Docker runner sets it, so the
    container's Linux venvs never mix with venvs built on the host."""
    return Path(os.environ.get("FACTORY_WORK") or root / "work")
