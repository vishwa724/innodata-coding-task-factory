"""Rebuild tasks from a previous run's saved model responses, with no new generation calls.

Used when a run was cut short (for example the model provider stopped answering): every
saved draft is re-applied and re-validated with the current code, the best passing draft
per idea is reviewed, packaged and put through the Harbor matrix.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from . import __version__
from .author import MIN_KILL_RATIO, REVIEW_PROMPT, _strip_fence, apply_edits, review_passes
from .container import baseline_in_container, check_baseline, container_safe
from .harbor_check import lint, matrix
from .llm import LLM, LLMError, extract_json, extract_tag
from .package import write_task
from .paths import work_dir
from .profiles import PROFILES
from .repo import Workspace
from .report import write_report
from .spec import FeatureIdea, TaskSpec
from .validate import base_test_ids, validate

ROOT = Path(__file__).resolve().parents[1]


def replay(src: Path, out: Path, reviewer_spec: str, repo: str = "click",
           run_harbor: bool = True) -> dict:
    profile = PROFILES[repo]
    out.mkdir(parents=True, exist_ok=True)
    src_state = json.loads((src / "state.json").read_text())
    ideas = [FeatureIdea(**i) for i in json.loads((src / "ideas.json").read_text())["selected"]]
    ws = Workspace(profile, work_dir(ROOT) / profile.key)
    commit = ws.prepare()
    base_ids = base_test_ids(ws, commit)
    baseline = baseline_in_container(profile, commit, work_dir(ROOT) / "cache")
    check_baseline(base_ids, baseline)
    reviewer = LLM(reviewer_spec, log_dir=out / "llm-log")
    state = {"factory_version": __version__, "repo": profile.key, "started": time.time(),
             "model": src_state.get("model"), "reviewer": reviewer_spec,
             "replayed_from": str(src), "stages": {
                 "prepare": {**src_state["stages"]["prepare"], "base_commit": commit},
                 "baseline": src_state["stages"].get("baseline", {}),
                 "ideas": src_state["stages"].get("ideas", {})}}
    logs: dict[str, list] = {}
    results = []
    (out / "specs").mkdir(exist_ok=True)

    for idea in ideas:
        log: list[dict] = []
        logs[idea.slug] = log
        best = None
        for resp in sorted((src / "llm-log").glob(f"*-{idea.slug}-draft*.response.md")):
            text = resp.read_text()
            instruction, edits, tests = (extract_tag(text, k) for k in
                                         ("instruction", "edits", "tests"))
            if not (instruction and edits and tests):
                log.append({"attempt": resp.name, "stage": "format"})
                continue
            tests = _strip_fence(tests)
            wt = ws.worktree(commit)
            try:
                problems = apply_edits(wt, edits, profile.src_dir)
                patch = ws.diff(wt) if not problems else ""
            finally:
                ws.drop_worktree(wt)
            if problems:
                log.append({"attempt": resp.name, "stage": "edits", "problems": problems[:2]})
                continue
            rep = validate(ws, commit, patch, tests, base_ids)
            kill = rep.mutants_killed / rep.mutants_total if rep.mutants_total else 0.0
            log.append({"attempt": resp.name, "stage": rep.stage, "problems": rep.problems[:2],
                        "mutants": [rep.mutants_killed, rep.mutants_total]})
            # Same hard mutation gate as a normal run.
            if rep.ok and kill >= MIN_KILL_RATIO:
                key = (kill, len(rep.fail_to_pass), resp.name)
                if best is None or key > best[0]:
                    best = (key, resp.name, instruction, patch, tests, rep)
        if best is None:
            continue
        _, name, instruction, patch, tests, rep = best
        try:
            review = extract_json(reviewer(REVIEW_PROMPT.format(instruction=instruction,
                                                                tests=tests),
                                           purpose=f"{idea.slug}-review"))
        except (LLMError, ValueError) as e:
            review = {"fair": None, "notes": f"review unavailable: {e}"}
        if not review_passes(review):  # same fail-closed fairness gate as a normal run
            log.append({"attempt": name, "stage": "review", "review": review})
            continue
        log.append({"attempt": name, "stage": "selected", "review": review})
        kept, dropped = container_safe(rep.pass_to_pass, baseline)
        spec = TaskSpec(idea=idea, base_commit=commit, instruction=instruction,
                        solution_patch=patch, feature_tests=tests,
                        fail_to_pass=rep.fail_to_pass, pass_to_pass=kept,
                        attempts=len(log) - 1, model=src_state.get("model", ""),
                        validation={"fail_to_pass": len(rep.fail_to_pass),
                                    "pass_to_pass": len(kept),
                                    "pass_to_pass_host": len(rep.pass_to_pass),
                                    "pass_to_pass_dropped_env": len(dropped),
                                    "mutants_total": rep.mutants_total,
                                    "mutants_killed": rep.mutants_killed,
                                    "mutants_equivalent": rep.mutants_equivalent,
                                    "mutants_unapplied": rep.mutants_unapplied,
                                    "mutant_survivors": rep.mutant_survivors,
                                    "review": review, "source_response": name})
        spec.save(out / "specs" / f"{idea.slug}.json")
        task_dir = write_task(spec, profile, out / "tasks", __version__)
        ok_lint, lint_out = lint(task_dir)
        res = matrix(task_dir, out / "harbor-jobs" / task_dir.name) if run_harbor \
            else {"ok": None, "runs": {}}
        results.append({"task": task_dir.name, "slug": idea.slug, "category": idea.category,
                        "title": idea.title, "lint_ok": ok_lint, "lint": lint_out.strip()[-1500:],
                        "harbor": res, "validation": spec.validation, "attempts": spec.attempts})
        print(f"{task_dir.name}: lint={ok_lint} "
              f"rewards={ {a: r.get('reward') for a, r in res.get('runs', {}).items()} } "
              f"review_fair={review.get('fair')}", flush=True)

    state["results"] = results
    state["finished"] = time.time()
    (out / "state.json").write_text(json.dumps(state, indent=1, default=str))
    (out / "replay-log.json").write_text(json.dumps(logs, indent=1))
    write_report(out, state, logs)
    return state
