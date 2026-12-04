"""Package a hand-written seed task (used to check the Harbor format end to end).

usage: python scripts/package_seed.py seeds/<name> <worktree-with-implementation>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from factory import __version__  # noqa: E402
from factory.container import baseline_in_container, container_safe  # noqa: E402
from factory.harbor_check import lint, matrix  # noqa: E402
from factory.profiles import CLICK  # noqa: E402
from factory.repo import Workspace  # noqa: E402
from factory.spec import FeatureIdea, TaskSpec  # noqa: E402
from factory.package import write_task  # noqa: E402
from factory.validate import base_test_ids, validate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    seed, impl_wt = Path(sys.argv[1]), Path(sys.argv[2])
    ws = Workspace(CLICK, ROOT / "work" / "click")
    commit = ws.prepare()
    patch = ws.diff(impl_wt)
    base_ids = base_test_ids(ws, commit)
    tests = (seed / "test_task_feature.py").read_text()
    rep = validate(ws, commit, patch, tests, base_ids)
    print(json.dumps({k: v for k, v in rep.__dict__.items()
                      if k not in ("pass_to_pass", "feature_with_patch", "log_excerpt")},
                     indent=1))
    if not rep.ok:
        print(rep.feedback())
        sys.exit(1)
    baseline = baseline_in_container(CLICK, commit, ROOT / "work" / "cache")
    p2p, dropped = container_safe(rep.pass_to_pass, baseline)
    print(f"pass_to_pass: kept {len(p2p)}, dropped {len(dropped)} that fail inside the image")
    idea = FeatureIdea(**json.loads((seed / "idea.json").read_text()))
    spec = TaskSpec(idea=idea, base_commit=commit, instruction=(seed / "instruction.md").read_text(),
                    solution_patch=patch, feature_tests=tests, fail_to_pass=rep.fail_to_pass,
                    pass_to_pass=p2p, model="hand-written seed")
    task_dir = write_task(spec, CLICK, ROOT / "output" / "seed-tasks", __version__)
    ok, out = lint(task_dir)
    print("LINT", ok, out[-3000:])
    res = matrix(task_dir, ROOT / "output" / "harbor-jobs" / task_dir.name)
    print(json.dumps({a: {k: r[k] for k in ("reward", "expected", "ok", "exit_code", "job_dir")}
                      for a, r in res["runs"].items()}, indent=1))
    if not res["ok"]:
        for r in res["runs"].values():
            print(r["stdout_tail"], r["stderr_tail"])


if __name__ == "__main__":
    main()
