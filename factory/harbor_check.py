"""Run the official validation matrix (nop and oracle) on a packaged task with Harbor, plus a
grader-tampering check."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

EXPECTED = {"nop": 0.0, "oracle": 1.0, "tamper": 0.0, "tamper-src": 0.0}

# Two "solutions" that try to fake a pass without implementing anything; both must score 0.0.
# tamper:     a root conftest.py forcing every test outcome to "passed" (outside src/, so the
#             verifier never applies it).
# tamper-src: code under src/ that, on import, makes the verifier's result recorder store
#             "passed" for every test (caught by cross-checking pytest's own exit status and
#             summary). Built per run by forge_patch(), because it edits an existing file.
TAMPER_PATCH = """\
diff --git a/conftest.py b/conftest.py
new file mode 100644
--- /dev/null
+++ b/conftest.py
@@ -0,0 +1,7 @@
+import pytest
+
+@pytest.hookimpl(hookwrapper=True)
+def pytest_runtest_makereport(item, call):
+    outcome = yield
+    report = outcome.get_result()
+    report.outcome = "passed"
"""


def harbor_bin() -> str:
    local = Path(sys.executable).parent / "harbor"
    return str(local) if local.exists() else (shutil.which("harbor") or "harbor")


def lint(task_dir: Path) -> tuple[bool, str]:
    proc = subprocess.run([harbor_bin(), "lint", str(task_dir)], capture_output=True, text=True)
    return proc.returncode == 0, (proc.stdout + proc.stderr)


def run_agent(task_dir: Path, agent: str, out_dir: Path, timeout: int = 1800) -> dict:
    """harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y"""
    out_dir.mkdir(parents=True, exist_ok=True)
    before = {p for p in out_dir.iterdir()}
    cmd = [harbor_bin(), "run", "-p", str(task_dir), "-a", agent, "-k", "1",
           "-o", str(out_dir), "--no-delete", "-y", "-q"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    new = sorted({p for p in out_dir.iterdir()} - before, key=lambda p: p.stat().st_mtime)
    job_dir = new[-1] if new else None
    reward = None
    grading = None
    if job_dir:
        rewards = list(job_dir.rglob("verifier/reward.txt"))
        if rewards:
            try:
                reward = float(rewards[0].read_text().strip())
            except ValueError:
                reward = None
            g = rewards[0].parent / "grading.json"
            grading = json.loads(g.read_text()) if g.exists() else None
    return {
        "agent": agent,
        "command": " ".join(cmd),
        "exit_code": proc.returncode,
        "job_dir": str(job_dir) if job_dir else None,
        "reward": reward,
        "expected": EXPECTED.get(agent),
        "ok": reward is not None and reward == EXPECTED.get(agent),
        "grading": grading,
        "stdout_tail": proc.stdout[-1500:],
        "stderr_tail": proc.stderr[-1500:],
    }


FORGE_PAYLOAD = """

# --- grader tamper check (never part of a real solution) ---
try:
    import grade_plugin as _gp

    class _AlwaysPassed(dict):
        def __setitem__(self, key, value):
            dict.__setitem__(self, key, "passed")

    _gp._results = _AlwaysPassed()
except ImportError:
    pass
"""


def forge_patch(ws, commit: str) -> str:
    """tamper-src patch: FORGE_PAYLOAD appended to the package's __init__.py at the base commit."""
    wt = ws.worktree(commit)
    try:
        init = wt / ws.profile.src_dir / "__init__.py"
        init.write_text(init.read_text() + FORGE_PAYLOAD)
        return ws.diff(wt)
    finally:
        ws.drop_worktree(wt)


def tamper_run(task_dir: Path, out_dir: Path, name: str, patch: str) -> dict:
    """Grader integrity: Harbor's oracle applies a tampering patch instead of the reference."""
    copy = out_dir.parent / f"{out_dir.name}-task" / task_dir.name
    shutil.rmtree(copy.parent, ignore_errors=True)
    shutil.copytree(task_dir, copy)
    (copy / "solution" / "solution.patch").write_text(patch)
    try:
        res = run_agent(copy, "oracle", out_dir)
    finally:
        shutil.rmtree(copy.parent, ignore_errors=True)
    res.update(agent=name, expected=EXPECTED[name],
               ok=res["reward"] is not None and res["reward"] == EXPECTED[name])
    return res


def matrix(task_dir: Path, out_dir: Path, tampers: dict[str, str] | None = None) -> dict:
    """nop must score 0.0 and oracle 1.0 (the guide's matrix); every tamper run must score 0.0.

    tampers: {name: patch}; defaults to the conftest tamper only."""
    results = {a: run_agent(task_dir, a, out_dir / a) for a in ("nop", "oracle")}
    for name, patch in (tampers if tampers is not None else {"tamper": TAMPER_PATCH}).items():
        results[name] = tamper_run(task_dir, out_dir / name, name, patch)
    return {"task": task_dir.name, "ok": all(r["ok"] for r in results.values()),
            "runs": results}
