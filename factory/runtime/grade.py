"""Verifier for a factory-generated task. Runs inside the task container.

Reward rules (from the hackathon spec):
  * any regression test (pass_to_pass) not passing  -> 0.0
  * otherwise, the share of feature tests (fail_to_pass) that pass
  * all feature tests passing                        -> 1.0

Only the agent's changes whose old and new paths both lie under the source directory are
applied, and the original test tree is restored from the base commit, so edits to tests,
conftest.py files or pytest configuration cannot affect the result.

The code under test runs inside the pytest process, as in any pytest-based grader. As a
cross-check, the outcomes the plugin records must agree with pytest's own exit status and
with the FAILED/ERROR lines of its summary; if they do not, the reward is 0.0.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TESTS = Path("/tests")
LOGS = Path("/logs/verifier")
REPO = Path(os.environ.get("TASK_REPO", "/app"))
OK = {"passed", "skipped", "xfailed"}


HEADER = re.compile(r"^diff --git a/(\S+) b/(\S+)$")
MOVE = re.compile(r"^(?:rename|copy) (?:from|to) (.+)$")


def source_only(patch: str, src_dir: str) -> tuple[str, list[str]]:
    """Keep the file sections of a git patch whose every path lies under src_dir.

    `git apply --include` selects a rename by its destination only, so a rename from
    outside src_dir would slip through; this filter checks both ends (and drops quoted
    paths, which never occur in source files of the starter repositories)."""
    kept, ignored = [], set()
    for section in re.split(r"(?m)^(?=diff --git )", patch):
        if not section.startswith("diff --git "):
            continue
        lines = section.splitlines()
        head = HEADER.match(lines[0])
        if not head:
            ignored.add(lines[0][len("diff --git "):])
            continue
        paths = {head[1], head[2]} | {m[1] for ln in lines[1:6] if (m := MOVE.match(ln))}
        if all(p.startswith(src_dir + "/") for p in paths):
            kept.append(section)
        else:
            ignored.update(p for p in paths if not p.startswith(src_dir + "/"))
    return "".join(kept), sorted(ignored)


def run_pytest(args: list[str], results: Path) -> tuple[dict[str, str], list[str]]:
    """({nodeid: outcome}, problems). Problems are disagreements between the plugin's
    record and pytest's own exit status or summary lines."""
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{TESTS}{os.pathsep}{env.get('PYTHONPATH', '')}"
    env["GRADE_RESULTS"] = str(results)
    cmd = [sys.executable, "-m", "pytest", "-p", "grade_plugin", "-p", "no:cacheprovider",
           "-q", "-rA", *args]
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True)
    (LOGS / f"{results.stem}.log").write_text(proc.stdout + "\n" + proc.stderr)
    outcomes = json.loads(results.read_text()) if results.exists() else {}
    problems = []
    # "xpassed" (a non-strict xfail that passed) is not a failure for pytest either.
    any_failed = any(v in ("failed", "error") for v in outcomes.values())
    if outcomes and not any_failed and proc.returncode != 0:
        problems.append(f"plugin recorded no failure but pytest exited {proc.returncode}")
    if any_failed and proc.returncode == 0:
        problems.append("plugin recorded a failure but pytest exited 0")
    failed = [ln.split(" ", 1)[1] for ln in proc.stdout.splitlines()
              if ln.startswith(("FAILED ", "ERROR ")) and " " in ln]
    for nodeid, outcome in outcomes.items():
        if outcome in OK and any(f == nodeid or f.startswith(nodeid + " - ") for f in failed):
            problems.append(f"plugin recorded {nodeid} as {outcome}; pytest reported it failed")
    return outcomes, problems[:20]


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
    src_dir = meta.get("src_dir", "src")
    applied, ignored = None, []
    if agent_patch.exists():
        kept, ignored = source_only(agent_patch.read_text(errors="replace"), src_dir)
        if not kept.strip():
            applied = "empty" if not ignored else "nothing under " + src_dir
        else:
            filtered = LOGS / "agent.source.patch"
            filtered.write_text(kept)
            proc = subprocess.run(["git", "apply", "--whitespace=nowarn",
                                   f"--include={src_dir}/*", str(filtered)],
                                  cwd=REPO, capture_output=True, text=True)
            applied = "ok" if proc.returncode == 0 else f"failed: {proc.stderr[:500]}"

    # Restore the original test tree, then add the hidden feature tests.
    subprocess.run(["git", "checkout", meta["base_commit"], "--", test_dir], cwd=REPO,
                   check=False, capture_output=True)
    shutil.copy(TESTS / Path(feature_rel).name, REPO / feature_rel)

    regression, problems = run_pytest([test_dir, f"--deselect={feature_rel}",
                                       f"--ignore={feature_rel}"], LOGS / "regression.json")
    feature, feature_problems = run_pytest([feature_rel], LOGS / "feature.json")
    problems += feature_problems

    p2p_bad = [t for t in p2p if regression.get(t) not in OK]
    f2p_ok = [t for t in f2p if feature.get(t) == "passed"]
    if p2p_bad or problems:
        reward = 0.0
    elif not f2p:
        reward = 0.0
    else:
        reward = round(len(f2p_ok) / len(f2p), 4)

    summary = {
        "reward": reward,
        "agent_patch": applied,
        "agent_patch_ignored_paths": ignored,
        "inconsistent_results": problems,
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
