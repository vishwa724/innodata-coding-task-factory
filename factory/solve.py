"""Blind-solve evaluation: can a model build each feature from instruction.md alone?

For every task in a run, a solver model gets the instruction (exactly what an evaluated agent
reads) plus the source files the instruction names and the files the reference patch touches,
but never the hidden tests or the reference patch. Its search/replace edits become a patch.
That patch is dropped into a copy of the task as solution/solution.patch and the task's own
Harbor verifier grades it with `harbor run -a oracle`, so the reward is computed exactly as
for any agent (regressions -> 0.0, otherwise share of fail_to_pass tests passing).

This is a single-shot, file-hinted solve, not a tool-using agent (the solver cannot run tests or
explore the repository). It shows (a) whether the instruction is enough to build the feature,
and (b) how models of different strength fare on each task.

    python -m factory solve output/run-submission --model opencode:anthropic/claude-haiku-5-5
"""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

from .author import apply_edits
from .context import file_bundle
from .harbor_check import run_agent
from .llm import LLM, LLMError, extract_tag
from .paths import work_dir
from .profiles import PROFILES
from .repo import Workspace

SOLVE_PROMPT = """\
You are a software engineer working on the open-source project `{repo}` (release {ref}).
Implement the feature request below. Hidden tests will check every behaviour it describes,
and the project's existing test suite must keep passing.

<feature_request>
{instruction}
</feature_request>

Relevant source files:

{files}

Reply with your change as search/replace blocks inside <edits>...</edits>, nothing else.
Use exactly this format for each change:

<<<<<<< SEARCH src/path/to/file.py
exact existing lines (copied verbatim, enough to be unique)
=======
replacement lines
>>>>>>> REPLACE

Only change files under {src_dir}/. Do not add or edit tests.
"""

RETRY_PROMPT = """\
{base}

Your previous reply was:

<previous_edits>
{edits}
</previous_edits>

Those edits could not be applied to the files above:

{problems}

Send the complete corrected <edits>...</edits> again (all blocks, not only the failing ones),
copying each SEARCH text exactly from the files above.
"""

PATH_RE = re.compile(r"\b(src/[\w/]+\.py)\b")
PATCH_FILE_RE = re.compile(r"^diff --git a/(\S+) b/", re.M)


def _slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9.-]+", "-", model.split(":", 1)[-1]).strip("-")


def _context_files(task: Path, src_dir: str, clone: Path) -> list[str]:
    instruction = (task / "instruction.md").read_text()
    patch = (task / "solution" / "solution.patch").read_text()
    named = PATH_RE.findall(instruction)
    touched = PATCH_FILE_RE.findall(patch)
    files = []
    for rel in [*named, *touched, f"{src_dir}/__init__.py"]:
        if rel.startswith(src_dir + "/") and (clone / rel).exists() and rel not in files:
            files.append(rel)
    return files


def solve_task(task: Path, llm: LLM, ws: Workspace, out: Path) -> dict:
    p = ws.profile
    commit = re.search(r'base_commit\s*=\s*"([0-9a-f]{40})"', (task / "task.toml").read_text())[1]
    files = _context_files(task, p.src_dir, ws.clone)
    base = SOLVE_PROMPT.format(repo=p.key, ref=p.base_ref, src_dir=p.src_dir,
                                 instruction=(task / "instruction.md").read_text(),
                                 files=file_bundle(ws.clone, files))
    prompt = base
    # status: graded | edits_failed (the model's fault, reward 0.0) |
    #         model_error (provider failure, no reward) | not_graded (Harbor failure, no reward)
    res = {"task": task.name, "model": llm.spec, "context_files": files, "reward": None,
           "status": "model_error", "patch_applied": False, "attempts": 0, "problems": [],
           "history": []}
    patch = ""
    for attempt in range(1, 3):  # one retry, only for edits that do not apply
        res["attempts"] = attempt
        try:
            raw = llm(prompt, purpose=f"solve-{task.name}-{attempt}")
        except LLMError as e:
            res["problems"] = [f"model call failed: {e}"]
            res["history"].append(res["problems"])
            continue
        res["status"], res["reward"] = "edits_failed", 0.0
        edits = extract_tag(raw, "edits") or (raw if "SEARCH" in raw else None)
        if not edits:
            res["problems"] = ["no <edits> block in the reply"]
            res["history"].append(res["problems"])
            prompt = RETRY_PROMPT.format(base=base, edits=raw[-4000:], problems=res["problems"][0])
            continue
        wt = ws.worktree(commit)
        try:
            problems = apply_edits(wt, edits, p.src_dir)
            patch = ws.diff(wt) if not problems else ""
        finally:
            ws.drop_worktree(wt)
        res["problems"] = problems
        res["history"].append(problems)
        if not problems and patch.strip():
            res["patch_applied"] = True
            break
        prompt = RETRY_PROMPT.format(base=base, edits=edits,
                                     problems="\n".join(problems) or "empty patch")
    (out / "patches").mkdir(parents=True, exist_ok=True)
    (out / "patches" / f"{task.name}.patch").write_text(patch)
    if not res["patch_applied"]:
        return res
    res["status"], res["reward"] = "not_graded", None

    # Grade with the task's own Harbor verifier: a copy of the task whose "reference"
    # solution is the model's patch, run through the oracle agent.
    graded = out / "graded-tasks" / task.name
    shutil.rmtree(graded, ignore_errors=True)
    shutil.copytree(task, graded)
    (graded / "solution" / "solution.patch").write_text(patch)
    try:
        run = run_agent(graded, "oracle", out / "harbor-jobs" / task.name)
    except Exception as e:  # e.g. a Harbor timeout: record it, keep going
        res["problems"] = [f"grading failed: {e}"]
        shutil.rmtree(graded, ignore_errors=True)
        return res
    g = run.get("grading") or {}
    # No reward file means Harbor did not grade (crash or timeout): keep it apart from 0.0.
    res.update(reward=run["reward"], status="graded" if run["reward"] is not None else "not_graded",
               harbor_job=run["job_dir"],
               fail_to_pass=f"{g.get('fail_to_pass_passed', '?')}/{g.get('fail_to_pass_total', '?')}",
               regressions=g.get("pass_to_pass_broken_count"))
    shutil.rmtree(graded, ignore_errors=True)
    return res


def solve_run(run_dir: Path, models: list[str], repo: str, root: Path) -> dict:
    profile = PROFILES[repo]
    # Own workspace, so a solve can run while a generation run uses work/<repo>.
    ws = Workspace(profile, work_dir(root) / f"{profile.key}-solve")
    ws.prepare()
    tasks = sorted(p for p in (run_dir / "tasks").iterdir() if (p / "task.toml").exists())
    summary: dict = {"run": run_dir.name, "started": time.time(), "models": {}}
    for model in models:
        out = run_dir / "solve" / _slug(model)
        out.mkdir(parents=True, exist_ok=True)
        llm = LLM(model, log_dir=out / "llm-log")
        rows = []
        for task in tasks:
            r = solve_task(task, llm, ws, out)
            print(f"[solve] {_slug(model)} {task.name}: {r['status']} reward={r['reward']} "
                  f"f2p={r.get('fail_to_pass')}", flush=True)
            rows.append(r)
            # Saved after every task, so an interrupted panel keeps what it has.
            (out / "results.json").write_text(json.dumps(rows, indent=1, default=str))
        summary["models"][model] = rows
    summary["finished"] = time.time()
    write_summary(run_dir, summary)
    write_solve_report(run_dir)
    return summary


def write_summary(run_dir: Path, summary: dict | None = None) -> None:
    """solve/summary.json over every model's saved results.json, so a later or interrupted panel
    adds to the earlier ones instead of replacing them."""
    summary = dict(summary or {"run": run_dir.name})
    models = {}
    for res in sorted((run_dir / "solve").glob("*/results.json")):
        rows = json.loads(res.read_text())
        if rows:
            models[rows[0]["model"]] = rows
    summary["models"] = models
    (run_dir / "solve" / "summary.json").write_text(json.dumps(summary, indent=1, default=str))


def write_solve_report(run_dir: Path) -> None:
    rows_by_model = {}
    for res in sorted((run_dir / "solve").glob("*/results.json")):
        rows_by_model[res.parent.name] = json.loads(res.read_text())
    tasks = sorted({r["task"] for rows in rows_by_model.values() for r in rows})
    lines = ["# Blind-solve evaluation", "",
             "Each model saw `instruction.md` plus the source files it names and the files the "
             "reference solution edits (a file hint; never the hidden tests or the reference patch). "
             "It wrote a patch in one shot (one retry allowed only if its edits did not apply), and "
             "the task's own Harbor verifier graded it (`harbor run -a oracle` with the model's patch "
             "as the solution).", "",
             "| Task | " + " | ".join(rows_by_model) + " |",
             "|---|" + "---|" * len(rows_by_model)]
    for t in tasks:
        cells = []
        for rows in rows_by_model.values():
            r = next((x for x in rows if x["task"] == t), None)
            if r is None:
                cells.append("-")
            elif r.get("status") == "model_error":
                cells.append("no result (model call failed)")
            elif r.get("status") == "not_graded":
                cells.append("no result (Harbor gave no reward)")
            elif not r["patch_applied"]:
                cells.append("0.00 (edits did not apply)")
            else:
                cells.append(f"{r['reward']:.2f} (F2P {r.get('fail_to_pass')}, "
                             f"regressions {r.get('regressions')})")
        lines.append(f"| `{t}` | " + " | ".join(cells) + " |")
    def mean(rows):
        graded = [r["reward"] for r in rows if r.get("reward") is not None]
        note = "" if len(graded) == len(rows) else f" ({len(graded)} of {len(rows)} with a result)"
        return f"**{sum(graded) / len(graded):.2f}**{note}" if graded else "-"
    lines.append("| **Mean** | " + " | ".join(mean(rows) for rows in rows_by_model.values()) + " |")
    state = run_dir / "state.json"
    generator = json.loads(state.read_text()).get("model") if state.exists() else None
    if generator and any(rows and rows[0].get("model") == generator
                         for rows in rows_by_model.values()):
        lines += ["", f"`{_slug(generator)}` also generated these tasks (`{generator}`), so its "
                  "column is a self-solve: it wrote the reference solutions it is now asked to "
                  "match, though it never saw them or the tests here."]
    (run_dir / "solve" / "SOLVE.md").write_text("\n".join(lines) + "\n")
