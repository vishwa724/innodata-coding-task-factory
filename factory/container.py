"""Run the base test suite inside the task's own Docker image.

Some upstream tests depend on the environment (click's pager tests need `less`, which the
image now installs). The pass_to_pass list must only contain tests that pass in the image
the verifier actually uses, so the baseline is computed there, once per base commit and
image definition, and any test that fails only in the image is left out.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from .package import DOCKERFILE
from .profiles import RepoProfile
from .repo import RUNTIME

OK = {"passed", "skipped", "xfailed"}


def dockerfile(profile: RepoProfile, commit: str) -> str:
    install = "\n".join(f"RUN {line}" for line in profile.install)
    return DOCKERFILE.format(base_image=profile.base_image, url=profile.url, commit=commit,
                             install=install)


def image_key(profile: RepoProfile, commit: str) -> str:
    """Commit plus a hash of the image definition, so a changed Dockerfile is never cached."""
    digest = hashlib.sha256(dockerfile(profile, commit).encode()).hexdigest()[:10]
    return f"{commit[:12]}-{digest}"


def image_tag(profile: RepoProfile, commit: str) -> str:
    return f"innodata-factory/{profile.key}:{image_key(profile, commit)}"


def build_base_image(profile: RepoProfile, commit: str) -> str:
    tag = image_tag(profile, commit)
    have = subprocess.run(["docker", "image", "inspect", tag], capture_output=True)
    if have.returncode == 0:
        return tag
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "Dockerfile").write_text(dockerfile(profile, commit))
        proc = subprocess.run(["docker", "build", "-q", "-t", tag, d],
                              capture_output=True, text=True, timeout=1800)
        if proc.returncode != 0:
            raise RuntimeError(f"docker build failed:\n{proc.stderr[-3000:]}")
    return tag


def baseline_in_container(profile: RepoProfile, commit: str, cache_dir: Path) -> dict[str, str]:
    """{nodeid: outcome} for the unmodified repo, run inside the task image (cached)."""
    cache = cache_dir / f"container-baseline-{profile.key}-{image_key(profile, commit)}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    tag = build_base_image(profile, commit)
    cache_dir.mkdir(parents=True, exist_ok=True)
    # Bind-mount sources must live under $HOME: Colima/Docker Desktop share it by default,
    # the system temp dir is not shared.
    with tempfile.TemporaryDirectory(dir=cache_dir) as out:
        cmd = ["docker", "run", "--rm", "--network", "none",
               "-v", f"{RUNTIME}:/grade:ro", "-v", f"{out}:/out",
               "-e", "PYTHONPATH=/grade", "-e", "GRADE_RESULTS=/out/results.json",
               tag, "python", "-m", "pytest", "-p", "grade_plugin", "-p", "no:cacheprovider",
               "-q", profile.test_dir]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        res_file = Path(out) / "results.json"
        if not res_file.exists():
            raise RuntimeError(f"baseline run produced no results:\n{proc.stdout[-2000:]}"
                               f"\n{proc.stderr[-2000:]}")
        results = json.loads(res_file.read_text())
    cache.write_text(json.dumps(results, indent=1, sort_keys=True))
    return results


def container_safe(p2p: list[str], baseline: dict[str, str]) -> tuple[list[str], list[str]]:
    """Split pass_to_pass ids into (kept, dropped-because-they-fail-in-the-container)."""
    kept = [t for t in p2p if baseline.get(t) in OK]
    dropped = [t for t in p2p if baseline.get(t) not in OK]
    return kept, dropped


def check_baseline(base_ids: list[str], baseline: dict[str, str]) -> dict:
    """The task image must run and pass every existing test that passes on the host.

    Raises instead of quietly shrinking pass_to_pass, so a broken image cannot weaken the
    regression check."""
    failing = sorted(t for t in base_ids if baseline.get(t) not in OK)
    if failing:
        raise RuntimeError(f"{len(failing)} existing tests do not pass inside the task image "
                           f"(fix the profile's image): {failing[:5]}")
    return {"container_tests": len(baseline), "container_failing": failing}
