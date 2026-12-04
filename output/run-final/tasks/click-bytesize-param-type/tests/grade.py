"""Verifier for a factory-generated task. Runs inside the task container.

Reward rules (from the hackathon spec):
  * any regression test (pass_to_pass) not passing  -> 0.0
  * otherwise, the share of feature tests (fail_to_pass) that pass
  * all feature tests passing                        -> 1.0

Before grading, the repository's original test tree is restored from the base
commit, so edits the agent made to existing tests cannot affect the result.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TESTS = Path("/tests")
LOGS = Path("/logs/verifier")
REPO = Path(os.environ.get("TASK_REPO", "/app"))
OK = {"passed", "skipped", "xfailed"}


def run_pytest(args: list[str], results: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{TESTS}{os.pathsep}{env.get('PYTHONPATH', '')}"
    env["GRADE_RESULTS"] = str(results)
    cmd = [sys.executable, "-m", "pytest", "-p", "grade_plugin", "-p", "no:cacheprovider",
           "-q", "-rA", *args]
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True)
    (LOGS / f"{results.stem}.log").write_text(proc.stdout + "\n" + proc.stderr)
    if results.exists():
        return json.loads(results.read_text())
    return {}


def main() -> int:
    LOGS.mkdir(parents=True, exist_ok=True)
    meta = json.loads((TESTS / "task_meta.json").read_text())
    f2p: list[str] = json.loads((TESTS / "fail_to_pass.json").read_text())
    p2p: list[str] = json.loads((TESTS / "pass_to_pass.json").read_text())
    test_dir = meta["test_dir"]
    feature_rel = meta["feature_test_path"]  # e.g. tests/test_task_feature.py

    # Separate-verifier mode: this container starts clean at the base commit, and the
    # agent's work arrives as a patch collected from the agent container.
    agent_patch = Path("/logs/artifacts/agent.patch")
    applied = None
    if agent_patch.exists():
        if agent_patch.stat().st_size == 0:
            applied = "empty"
        else:
            proc = subprocess.run(["git", "apply", "--whitespace=nowarn",
                                   f"--exclude={test_dir}/*", str(agent_patch)],
                                  cwd=REPO, capture_output=True, text=True)
            applied = "ok" if proc.returncode == 0 else f"failed: {proc.stderr[:500]}"

    # Restore the original test tree, then add the hidden feature tests.
    subprocess.run(["git", "checkout", meta["base_commit"], "--", test_dir], cwd=REPO,
                   check=False, capture_output=True)
    shutil.copy(TESTS / Path(feature_rel).name, REPO / feature_rel)

    regression = run_pytest([test_dir, f"--deselect={feature_rel}",
                             f"--ignore={feature_rel}"], LOGS / "regression.json")
    feature = run_pytest([feature_rel], LOGS / "feature.json")

    p2p_bad = [t for t in p2p if regression.get(t) not in OK]
    f2p_ok = [t for t in f2p if feature.get(t) == "passed"]
    if p2p_bad:
        reward = 0.0
    elif not f2p:
        reward = 0.0
    else:
        reward = round(len(f2p_ok) / len(f2p), 4)

    summary = {
        "reward": reward,
        "agent_patch": applied,
        "fail_to_pass_total": len(f2p),
        "fail_to_pass_passed": len(f2p_ok),
        "fail_to_pass_failed": sorted(set(f2p) - set(f2p_ok)),
        "pass_to_pass_total": len(p2p),
        "pass_to_pass_broken": p2p_bad[:50],
        "pass_to_pass_broken_count": len(p2p_bad),
    }
    (LOGS / "grading.json").write_text(json.dumps(summary, indent=2))
    (LOGS / "reward.txt").write_text(f"{reward}\n")
    print(json.dumps({k: v for k, v in summary.items() if "broken" not in k or v}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
