"""Git and test-running helpers for the pinned starter repository (host side)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

from .profiles import RepoProfile

RUNTIME = Path(__file__).parent / "runtime"
_GIT_LOCK = threading.Lock()


def sh(cmd: list[str], cwd: Path | None = None, check: bool = True,
       env: dict | None = None, timeout: int = 900) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env,
                          timeout=timeout)
    if check and proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed ({proc.returncode}):\n"
                           f"{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}")
    return proc


@dataclass
class Workspace:
    """A local clone of the starter repo, pinned to the base commit, plus a test venv."""

    profile: RepoProfile
    root: Path  # work directory for this run

    @property
    def clone(self) -> Path:
        return self.root / "repo"

    @property
    def venv_python(self) -> Path:
        return self.root / "venv" / "bin" / "python"

    def prepare(self) -> str:
        """Clone, check out the base ref, install into a venv. Returns the 40-char commit."""
        self.root.mkdir(parents=True, exist_ok=True)
        if not (self.clone / ".git").exists():
            sh(["git", "clone", "--quiet", self.profile.url, str(self.clone)])
        sh(["git", "fetch", "--quiet", "--tags"], cwd=self.clone)
        sh(["git", "checkout", "--quiet", "--force", self.profile.base_ref], cwd=self.clone)
        sh(["git", "clean", "-fdxq"], cwd=self.clone)
        commit = sh(["git", "rev-parse", "HEAD"], cwd=self.clone).stdout.strip()
        if not self.venv_python.exists():
            venv = self.root / "venv"
            if shutil.which("uv"):
                sh(["uv", "venv", "--quiet", "--python", "3.12", str(venv)])
                sh(["uv", "pip", "install", "--quiet", "--python", str(self.venv_python),
                    "-e", str(self.clone), "pytest==9.2.0"])
            else:  # e.g. the Docker runner image, which has Python 3.12 and pip
                sh([shutil.which("python3.12") or sys.executable, "-m", "venv", str(venv)])
                sh([str(self.venv_python), "-m", "pip", "install", "--quiet",
                    "-e", str(self.clone), "pytest==9.2.0"])
        return commit

    def upstream_head(self) -> str:
        """Latest default-branch commit, used to check a feature does not already exist."""
        sh(["git", "fetch", "--quiet", "origin"], cwd=self.clone)
        return sh(["git", "rev-parse", "origin/HEAD"], cwd=self.clone, check=False).stdout.strip() \
            or sh(["git", "rev-parse", "origin/main"], cwd=self.clone).stdout.strip()

    # --- worktrees -----------------------------------------------------------------

    def worktree(self, commit: str) -> Path:
        path = Path(tempfile.mkdtemp(prefix="wt-", dir=self.root))
        shutil.rmtree(path)
        with _GIT_LOCK:  # git worktree bookkeeping is not safe to run concurrently
            sh(["git", "worktree", "add", "--quiet", "--detach", str(path), commit],
               cwd=self.clone)
        return path

    def drop_worktree(self, path: Path) -> None:
        with _GIT_LOCK:
            sh(["git", "worktree", "remove", "--force", str(path)], cwd=self.clone, check=False)
        shutil.rmtree(path, ignore_errors=True)

    def apply_patch(self, wt: Path, patch: str) -> tuple[bool, str]:
        pf = wt / ".task.patch"
        pf.write_text(patch)
        proc = sh(["git", "apply", "--whitespace=nowarn", str(pf)], cwd=wt, check=False)
        pf.unlink()
        return proc.returncode == 0, proc.stderr

    def diff(self, wt: Path) -> str:
        sh(["git", "add", "-A"], cwd=wt)
        return sh(["git", "diff", "--cached", "--binary"], cwd=wt).stdout

    # --- running tests -------------------------------------------------------------

    def run_tests(self, wt: Path, args: list[str], timeout: int = 600) -> tuple[dict[str, str], str]:
        """Run pytest in a worktree against the workspace venv. Returns ({nodeid: outcome}, log).

        The venv has the main clone installed in editable mode, so PYTHONPATH points
        at the worktree's src dir to make the worktree's code win.
        """
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
            results = Path(tf.name)
        env = dict(os.environ)
        src = wt / Path(self.profile.src_dir).parent
        env["PYTHONPATH"] = f"{RUNTIME}{os.pathsep}{src}"
        env["GRADE_RESULTS"] = str(results)
        cmd = [str(self.venv_python), "-m", "pytest", "-p", "grade_plugin",
               "-p", "no:cacheprovider", "-q", *args]
        try:
            proc = sh(cmd, cwd=wt, check=False, env=env, timeout=timeout)
            log = proc.stdout[-6000:] + proc.stderr[-2000:]
        except subprocess.TimeoutExpired:
            return {}, "TIMEOUT"
        data = json.loads(results.read_text()) if results.stat().st_size else {}
        results.unlink(missing_ok=True)
        return data, log

    def collect_ids(self, wt: Path) -> list[str]:
        data, _ = self.run_tests(wt, [self.profile.test_dir])
        return sorted(k for k, v in data.items() if not k.startswith("COLLECT::"))
