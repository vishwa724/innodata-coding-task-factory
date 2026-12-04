"""Re-derive every published task from the run's logged model replies, with no model calls.

For each task in <run>/tasks the matching draft is found in <run>/llm-log (the reply whose
instruction and tests are the ones that were accepted). Its search/replace edits are applied
to a fresh checkout of the base commit, the full local validation runs again (fail-to-pass,
pass-to-pass on the whole suite, mutation testing), the task is re-packaged into a scratch
folder and compared file by file with the published package. With --harbor the re-packaged
task also goes through the nop/oracle matrix.

Model output is the only non-deterministic step of the pipeline, so this shows that the
rest - validation, packaging and grading - is deterministic and repeatable by anyone, without
API keys.

    python -m factory reproduce output/run-submission [--harbor]
"""

from __future__ import annotations

import filecmp
import json
import shutil
import time
from pathlib import Path

from . import __version__
from .author import _strip_fence, apply_edits
from .container import baseline_in_container, check_baseline, container_safe
from .harbor_check import TAMPER_PATCH, forge_patch, matrix
from .llm import extract_tag
from .package import write_task
from .paths import work_dir
from .profiles import PROFILES
from .repo import Workspace
from .spec import TaskSpec
from .validate import base_test_ids, validate


def _find_draft(run: Path, spec: TaskSpec, ws: Workspace, src_dir: str) -> tuple[str, str] | None:
    """(response file name, edits) of the accepted draft, following the author's rules:
    a repair reply may omit <instruction> or <tests>, which then carry over."""
    slug = spec.idea.slug
    instruction = tests = None
    for resp in sorted((run / "llm-log").glob(f"*-{slug}-draft*.response.md")):
        raw = resp.read_text()
        instruction = extract_tag(raw, "instruction") or instruction
        t = extract_tag(raw, "tests")
        tests = _strip_fence(t) if t else tests
        edits = extract_tag(raw, "edits")
        if edits is None and "SEARCH" in raw and "REPLACE" in raw:
            edits = raw
        if not edits or instruction != spec.instruction or tests != spec.feature_tests:
            continue
        wt = ws.worktree(spec.base_commit)
        try:
            problems = apply_edits(wt, edits, src_dir)
            patch = ws.diff(wt) if not problems else None
        finally:
            ws.drop_worktree(wt)
        if patch == spec.solution_patch:
            return resp.name, patch
    return None


def _compare(a: Path, b: Path) -> list[str]:
    """Relative paths that differ between two package folders."""
    diffs = []
    files = {p.relative_to(a) for p in a.rglob("*") if p.is_file()} | \
            {p.relative_to(b) for p in b.rglob("*") if p.is_file()}
    for rel in sorted(files):
        pa, pb = a / rel, b / rel
        if not (pa.exists() and pb.exists() and filecmp.cmp(pa, pb, shallow=False)):
            diffs.append(str(rel))
    return diffs


def reproduce(run: Path, root: Path, repo: str = "click", run_harbor: bool = False) -> dict:
    profile = PROFILES[repo]
    ws = Workspace(profile, work_dir(root) / f"{profile.key}-reproduce")
    commit = ws.prepare()
    base_ids = base_test_ids(ws, commit)
    baseline = baseline_in_container(profile, commit, work_dir(root) / "cache")
    check_baseline(base_ids, baseline)
    # Rebuild into a fresh folder and replace the old evidence only when the run completes.
    tampers = {"tamper": TAMPER_PATCH, "tamper-src": forge_patch(ws, commit)}
    scratch = run / "reproduce.partial"
    shutil.rmtree(scratch, ignore_errors=True)
    rows = []
    # Inventory first: the run's accepted tasks, the published packages and the saved specs
    # must name the same tasks, so a missing or extra one cannot go unnoticed.
    state = json.loads((run / "state.json").read_text())
    accepted = {r["task"] for r in state.get("results", [])}
    packages = {t.parent.name for t in (run / "tasks").glob("*/task.toml")}
    specs = {}
    for spec_file in sorted((run / "specs").glob("*.json")):
        if not spec_file.name.endswith(".log.json"):
            spec = TaskSpec.load(spec_file)
            specs[f"{profile.key}-{spec.idea.slug}"] = spec
    for name in sorted((accepted | packages) - (accepted & packages & set(specs))):
        why = [w for w, ok in (("not in state.json results", name in accepted),
                               ("no package in tasks/", name in packages),
                               ("no spec in specs/", name in specs)) if not ok]
        rows.append({"task": name, "ok": False, "source_response": None,
                     "inventory": "; ".join(why)})
        print(f"[reproduce] {name}: inventory mismatch: {'; '.join(why)}", flush=True)
    for name in sorted(accepted & packages & set(specs)):
        spec = specs[name]
        published = run / "tasks" / name
        row: dict = {"task": published.name}
        found = _find_draft(run, spec, ws, profile.src_dir)
        row["source_response"] = found[0] if found else None
        if not found:
            row["ok"] = False
            row["inventory"] = "accepted draft not found in llm-log/"
            rows.append(row)
            continue
        rep = validate(ws, commit, found[1], spec.feature_tests, base_ids)
        # The saved spec holds pass_to_pass before the container filter, as the run did.
        # Every published pass-to-pass test must pass again here. A test can also pass here that
        # was skipped where the run was generated (click has Windows-only and filesystem-dependent
        # tests): such tests are reported, and left out of the rebuilt package so that the
        # comparison stays like for like.
        here, published_p2p = set(rep.pass_to_pass), set(spec.pass_to_pass)
        missing, extra = sorted(published_p2p - here), sorted(here - published_p2p)
        kept, dropped = container_safe([t for t in rep.pass_to_pass if t in published_p2p],
                                       baseline)
        row.update(validation_ok=rep.ok,
                   fail_to_pass_same=sorted(rep.fail_to_pass) == sorted(spec.fail_to_pass),
                   pass_to_pass_same=not missing,
                   pass_to_pass_missing=missing,
                   pass_to_pass_extra_here=extra,
                   mutants=f"{rep.mutants_killed}/{rep.mutants_total}",
                   mutants_published=f"{spec.validation['mutants_killed']}/{spec.validation['mutants_total']}")
        spec.pass_to_pass = kept
        spec.validation["pass_to_pass_dropped_env"] = len(dropped)
        rebuilt = write_task(spec, profile, scratch / "tasks", __version__)
        row["package_diffs"] = _compare(published, rebuilt)
        if run_harbor:
            res = matrix(rebuilt, scratch / "harbor-jobs" / rebuilt.name, tampers)
            row["harbor"] = {a: r.get("reward") for a, r in res["runs"].items()}
            row["harbor_ok"] = res["ok"]
            errors = {a: (r.get("stderr_tail") or r.get("stdout_tail") or "")[-600:]
                      for a, r in res["runs"].items() if r.get("reward") is None}
            if errors:
                row["harbor_errors"] = errors
        row["ok"] = bool(rep.ok and row["fail_to_pass_same"] and row["pass_to_pass_same"]
                         and row["mutants"] == row["mutants_published"]
                         and not row["package_diffs"]
                         and (not run_harbor or row["harbor_ok"]))
        print(f"[reproduce] {published.name}: ok={row['ok']} from {row['source_response']} "
              f"diffs={row['package_diffs']} {row.get('harbor', '')}", flush=True)
        rows.append(row)
    shutil.rmtree(scratch / "tasks", ignore_errors=True)
    shutil.rmtree(run / "reproduce", ignore_errors=True)
    if scratch.exists():
        scratch.rename(run / "reproduce")
    out = {"run": run.name, "when": time.strftime("%Y-%m-%d %H:%M"), "harbor": run_harbor,
           "tasks": rows}
    (run / "reproduce.json").write_text(json.dumps(out, indent=1))
    write_reproduce_report(run)
    return out


def write_reproduce_report(run: Path) -> None:
    """REPRODUCE.md from reproduce.json."""
    out = json.loads((run / "reproduce.json").read_text())
    where = f"output/{run.name}" if run.parent.name == "output" else str(run)
    lines = ["# Reproduction without model calls", "",
             f"`python -m factory reproduce {where}{' --harbor' if out['harbor'] else ''}` "
             f"({out['when']}). Each task's accepted draft was found in `llm-log/`, re-applied to a "
             "fresh checkout of the base commit, validated again (fail-to-pass, the full "
             "pass-to-pass suite, mutation testing), re-packaged and compared file by file with "
             "the published package.", "",
             "| Task | Draft re-applied | Validation | F2P same | Published P2P all pass | Mutants (now / published) | "
             "Package identical | Harbor (rebuilt package) |", "|---|---|---|---|---|---|---|---|"]
    for r in out["tasks"]:
        h = r.get("harbor")
        draft = f"`{r['source_response']}`" if r.get("source_response") else \
            f"none: {r.get('inventory', 'not found')}"
        lines.append(f"| `{r['task']}` | {draft} | {r.get('validation_ok')} | "
                     f"{r.get('fail_to_pass_same')} | {r.get('pass_to_pass_same')}"
                     + (f" ({len(r['pass_to_pass_missing'])} missing)" if r.get("pass_to_pass_missing") else "")
                     + " | "
                     f"{r.get('mutants')} / {r.get('mutants_published')} | "
                     + ("not compared" if "package_diffs" not in r
                        else "yes" if not r["package_diffs"] else ", ".join(r["package_diffs"]))
                     + " | "
                     + (", ".join(f"{a} {v}" for a, v in h.items()) if h else "not run") + " |")
    extra = sorted({t for r in out["tasks"] for t in r.get("pass_to_pass_extra_here", [])})
    if extra:
        lines += ["", f"{len(extra)} existing test(s) passed here that were skipped or expected to "
                  "fail where the run was generated (click has Windows-only and filesystem-dependent "
                  "tests). They are listed in `reproduce.json` and left out of the "
                  "rebuilt packages, so the comparison is like for like: "
                  + ", ".join(f"`{t}`" for t in extra[:10]) + (" ..." if len(extra) > 10 else "")]
    for r in out["tasks"]:
        for a, e in (r.get("harbor_errors") or {}).items():
            lines += ["", f"Harbor gave no reward for `{r['task']}` / {a}: `{e.strip()[-200:]}`"]
    ok = sum(1 for r in out["tasks"] if r["ok"])
    lines += ["", f"**{ok} of {len(out['tasks'])} tasks reproduced.**"]
    (run / "REPRODUCE.md").write_text("\n".join(lines) + "\n")
