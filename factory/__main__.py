"""Command line: python -m factory run --repo click --count 5

Pipeline:
  1. prepare  - clone the starter repo, check out the base tag, record the 40-char commit,
                install it in a venv, run the existing suite (must be all green).
  2. baseline - build the task image and run the suite inside it, so pass_to_pass only
                lists tests that pass where the verifier runs.
  3. ideas    - one model call proposes ideas across the variation axes; ideas are
                filtered for upstream existence, shared API names and similarity.
  4. author   - each idea is drafted, applied, validated locally (fail-to-pass,
                pass-to-pass, mutation) and reviewed for spec/test fairness, with repair
                rounds fed by the concrete failures.
  5. package  - each accepted spec is written as a Harbor 0.25 task and linted.
  6. harbor   - the official matrix runs per task: nop must score 0.0, oracle 1.0.
  7. report   - everything is written to <out>/report.json and <out>/REPORT.md.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .author import Author
from .container import baseline_in_container, check_baseline, container_safe
from .context import api_outline
from .harbor_check import TAMPER_PATCH, forge_patch, lint, matrix
from .ideas import AXES, propose, select
from .llm import LLM
from .package import write_task
from .paths import work_dir
from .profiles import PROFILES
from .repo import Workspace
from .report import write_report
from .spec import TaskSpec
from .validate import base_test_ids

ROOT = Path(__file__).resolve().parents[1]


def run(args: argparse.Namespace) -> int:
    profile = PROFILES[args.repo]
    out = Path(args.out or ROOT / "output" / f"run-{time.strftime('%Y%m%d-%H%M%S')}").resolve()
    out.mkdir(parents=True, exist_ok=True)
    state: dict = {"factory_version": __version__, "repo": profile.key, "started": time.time(),
                   "model": args.model, "reviewer": args.reviewer, "stages": {}}

    def stage(name: str, **info) -> None:
        state["stages"][name] = {"t": round(time.time() - state["started"], 1), **info}
        (out / "state.json").write_text(json.dumps(state, indent=1, default=str))
        print(f"[{state['stages'][name]['t']:>7}s] {name}: "
              f"{json.dumps(info, default=str)[:300]}", flush=True)

    ws = Workspace(profile, work_dir(ROOT) / profile.key)
    commit = ws.prepare()
    base_ids = base_test_ids(ws, commit)
    upstream = ws.upstream_head()
    stage("prepare", base_ref=profile.base_ref, base_commit=commit, upstream_head=upstream,
          base_tests=len(base_ids))

    baseline = baseline_in_container(profile, commit, work_dir(ROOT) / "cache")
    stage("baseline", **check_baseline(base_ids, baseline))

    llm = LLM(args.model, log_dir=out / "llm-log")
    reviewer = LLM(args.reviewer or args.model, log_dir=out / "llm-log")

    axes = list(AXES)
    candidates = propose(llm, profile.key, profile.base_ref,
                         api_outline(ws.clone, profile), axes)
    ideas, rejected = select(candidates, ws.clone, upstream, profile.src_dir,
                             want=len(axes))
    (out / "ideas.json").write_text(json.dumps(
        {"candidates": candidates, "selected": [asdict(i) for i in ideas],
         "rejected": rejected}, indent=1))
    stage("ideas", candidates=len(candidates), selected=[i.slug for i in ideas],
          rejected=rejected)

    author = Author(ws, llm, reviewer, commit, base_ids, max_attempts=args.attempts)
    specs_dir = out / "specs"
    specs_dir.mkdir(exist_ok=True)
    accepted: list[TaskSpec] = []
    logs: dict[str, list] = {}

    def build(idea):
        log: list[dict] = []
        logs[idea.slug] = log
        spec = author.build(idea, log)
        (specs_dir / f"{idea.slug}.log.json").write_text(json.dumps(log, indent=1))
        if spec:
            spec.save(specs_dir / f"{idea.slug}.json")
        return idea, spec

    # Build ideas in order until enough tasks are accepted.
    queue = list(ideas)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        while queue and len(accepted) < args.count:
            batch = queue[: max(1, min(args.workers, args.count - len(accepted)))]
            queue = queue[len(batch):]
            for idea, spec in pool.map(build, batch):
                stage(f"author:{idea.slug}", accepted=bool(spec),
                      attempts=len(logs.get(idea.slug, [])),
                      last=(logs.get(idea.slug) or [{}])[-1].get("stage"))
                if spec and len(accepted) < args.count:
                    accepted.append(spec)

    tasks_dir = out / "tasks"
    tampers = {"tamper": TAMPER_PATCH, "tamper-src": forge_patch(ws, commit)}
    results = []
    for spec in accepted:
        kept, dropped = container_safe(spec.pass_to_pass, baseline)
        spec.pass_to_pass = kept
        # Count what the package's verifier checks; keep the host count alongside.
        spec.validation["pass_to_pass_host"] = spec.validation["pass_to_pass"]
        spec.validation["pass_to_pass"] = len(kept)
        spec.validation["pass_to_pass_dropped_env"] = len(dropped)
        task_dir = write_task(spec, profile, tasks_dir, __version__)
        ok_lint, lint_out = lint(task_dir)
        res = matrix(task_dir, out / "harbor-jobs" / task_dir.name, tampers) if not args.no_harbor \
            else {"ok": None, "runs": {}}
        results.append({"task": task_dir.name, "slug": spec.idea.slug,
                        "category": spec.idea.category, "title": spec.idea.title,
                        "lint_ok": ok_lint, "lint": lint_out.strip()[-1500:],
                        "harbor": res, "validation": spec.validation,
                        "attempts": spec.attempts})
        stage(f"harbor:{task_dir.name}", lint=ok_lint, ok=res.get("ok"),
              rewards={a: r.get("reward") for a, r in res.get("runs", {}).items()})

    state["results"] = results
    state["finished"] = time.time()
    (out / "state.json").write_text(json.dumps(state, indent=1, default=str))
    write_report(out, state, logs)
    print(f"\nreport: {out / 'REPORT.md'}")
    good = sum(1 for r in results if r["harbor"].get("ok"))
    return 0 if good >= args.count else 1


def main() -> None:
    ap = argparse.ArgumentParser(prog="factory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="generate, validate and package tasks")
    r.add_argument("--repo", default="click", choices=sorted(PROFILES))
    r.add_argument("--count", type=int, default=5)
    r.add_argument("--model", default="opencode:anthropic/claude-sonnet-5-5")
    r.add_argument("--reviewer", default="opencode:nvidia/nvidia/nemotron-3-ultra-550b-a55b")
    r.add_argument("--attempts", type=int, default=4)
    r.add_argument("--workers", type=int, default=2)
    r.add_argument("--out")
    r.add_argument("--no-harbor", action="store_true", help="skip the Docker nop/oracle runs")
    rp = sub.add_parser("replay", help="rebuild tasks from a run's saved model responses")
    rp.add_argument("source", help="earlier run directory (with ideas.json and llm-log/)")
    rp.add_argument("--out")
    rp.add_argument("--reviewer", default="opencode:nvidia/nvidia/nemotron-3-ultra-550b-a55b")
    rp.add_argument("--no-harbor", action="store_true")
    sv = sub.add_parser("solve", help="blind-solve a run's tasks with models, graded by Harbor")
    sv.add_argument("run_dir", help="run directory with tasks/")
    sv.add_argument("--model", action="append", required=True,
                    help="solver as <backend>:<model>; repeat for a panel")
    sv.add_argument("--repo", default="click", choices=sorted(PROFILES))
    rd = sub.add_parser("reproduce", help="re-derive a run's tasks from its logged replies, "
                                          "no model calls")
    rd.add_argument("run_dir")
    rd.add_argument("--repo", default="click", choices=sorted(PROFILES))
    rd.add_argument("--harbor", action="store_true", help="also run nop/oracle on the rebuilds")
    args = ap.parse_args()
    if args.cmd == "reproduce":
        from .reproduce import reproduce
        res = reproduce(Path(args.run_dir).resolve(), ROOT, args.repo, args.harbor)
        raise SystemExit(0 if res["tasks"] and all(r["ok"] for r in res["tasks"]) else 1)
    if args.cmd == "solve":
        from .solve import solve_run
        summary = solve_run(Path(args.run_dir).resolve(), args.model, args.repo, ROOT)
        no_result = [r["task"] for rows in summary["models"].values() for r in rows
                     if r.get("reward") is None]
        raise SystemExit(1 if no_result else 0)
    if args.cmd == "replay":
        from .replay import replay
        src = Path(args.source).resolve()
        out = Path(args.out or src.parent / f"replay-{src.name}").resolve()
        state = replay(src, out, args.reviewer, run_harbor=not args.no_harbor)
        print(f"\nreport: {out / 'REPORT.md'}")
        raise SystemExit(0 if state["results"] else 1)
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
