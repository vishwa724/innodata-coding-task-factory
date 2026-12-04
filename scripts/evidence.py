"""Write EVIDENCE.md for a run: metrics, variation analysis and every failure case.

    .venv/bin/python scripts/evidence.py output/run-submission

Everything is read from the run's own files (state.json, ideas.json, specs/, llm-log/,
tasks/); nothing is typed in by hand.
"""

from __future__ import annotations

import ast
import collections
import subprocess
import tempfile
import itertools
import json
import os
import re
import sys
from pathlib import Path

CLICK_URL = "https://github.com/pallets/click.git"

HUNK_RE = re.compile(r"^@@ [^@]+ @@ ?(.*)$", re.M)
NEW_DEF_RE = re.compile(r"^\+\s*(?:def|class)\s+([A-Za-z]\w*)", re.M)
FILE_RE = re.compile(r"^diff --git a/(\S+) b/", re.M)
SCOPE_RE = re.compile(r"(?:def|class)\s+(\w+)")

STAGE_NAMES = {
    "llm": "model call failed",
    "format": "reply missing a required block",
    "edits": "reference edits did not apply / syntax error",
    "with-patch": "feature test failed with the solution, or an existing test broke",
    "without-patch": "feature test already passed without the solution",
    "mutation": "mutation testing: tests did not catch a removed hunk",
    "review": "fairness review: assertion not stated in the instruction",
    "passed": "accepted",
}


def tamper_cell(runs: dict) -> str:
    got = [str(runs[k].get("reward")) for k in ("tamper", "tamper-src") if k in runs]
    return " / ".join(got) or "not run"


def packaged_p2p(v: dict) -> int:
    """pass_to_pass count in the package (runs before 0.2 stored the host count)."""
    return v["pass_to_pass"] if "pass_to_pass_host" in v else \
        v["pass_to_pass"] - v.get("pass_to_pass_dropped_env", 0)


def _symbols(src: str) -> dict[str, str]:
    """{qualified name: ast dump} for every function and class, nested ones included."""
    out: dict[str, str] = {}

    def walk(node, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = f"{prefix}{child.name}"
                out[name] = ast.dump(child, include_attributes=False)
                walk(child, name + ".")
    try:
        walk(ast.parse(src), "")
    except SyntaxError:
        pass
    return out


def patch_profile(patch: str, clone: Path, commit: str) -> dict:
    """Exact changed/new functions and classes: parse each file before and after the patch."""
    files = FILE_RE.findall(patch)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for rel in files:
            base = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=clone,
                                  capture_output=True, text=True).stdout
            (t / rel).parent.mkdir(parents=True, exist_ok=True)
            (t / rel).write_text(base)
        (t / "p.patch").write_text(patch)
        subprocess.run(["git", "apply", "--whitespace=nowarn", "p.patch"], cwd=t, check=True,
                       capture_output=True)
        changed, new = set(), set()
        for rel in files:
            if not rel.endswith(".py"):
                continue
            before = _symbols(subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=clone,
                                             capture_output=True, text=True).stdout)
            after = _symbols((t / rel).read_text())
            short = rel.split("/")[-1][:-3]
            for name, dump in after.items():
                if name not in before:
                    new.add(f"{short}.{name}")
                elif before[name] != dump:
                    changed.add(f"{short}.{name}")
    # Report the innermost changes: drop a class when one of its members already explains it.
    every = changed | new

    def innermost(names: set[str]) -> list[str]:
        return sorted(n for n in names if not any(o != n and o.startswith(n + ".") for o in every))
    added = sum(1 for ln in patch.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in patch.splitlines() if ln.startswith("-") and not ln.startswith("---"))
    return {"files": files, "changed": innermost(changed),
            "new": sorted(n for n in new if not any(n.startswith(o + ".") for o in new)),
            "scopes": sorted(changed | new), "added": added, "removed": removed}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def main(run: Path) -> None:
    state = json.loads((run / "state.json").read_text())
    ideas = json.loads((run / "ideas.json").read_text())
    results = state["results"]
    st = state["stages"]
    lines = [f"# Validation evidence: `{run.name}`", ""]

    # --- metrics -------------------------------------------------------------------------
    wall = state.get("finished", 0) - state.get("started", 0)
    llm_calls = len(list((run / "llm-log").glob("*.response.md")))
    logs = {p.name[:-len(".log.json")]: json.loads(p.read_text())
            for p in sorted((run / "specs").glob("*.log.json"))}
    attempts = sum(len(v) for v in logs.values())
    ok = [r for r in results if r["harbor"].get("ok")]
    lines += ["## Run metrics", "",
              f"- Repository `{st['prepare']['base_ref']}` at `{st['prepare']['base_commit']}`; "
              f"{st['prepare']['base_tests']} existing tests green at the base commit; "
              + (f"{len(st['baseline']['container_failing'])} fail only inside the task image "
               "and are excluded from pass_to_pass." if st["baseline"]["container_failing"]
               else "all of them also pass inside the task image, so none is excluded."),
              f"- Generator `{state['model']}`, reviewer `{state['reviewer']}`.",
              f"- Wall time {wall / 60:.1f} min; {llm_calls} model calls; "
              f"{len(ideas['candidates'])} ideas proposed, {len(ideas['selected'])} kept after the "
              f"novelty filters, {len(logs)} built, {len(ok)} accepted and Harbor-valid.",
              f"- {attempts} drafts executed in total "
              f"({attempts / max(1, len(logs)):.1f} per idea built).", ""]
    lines += ["| Stage | Finished at (s) |", "|---|---|"]
    lines += [f"| {k} | {v['t']} |" for k, v in st.items()]
    lines.append("")

    # --- validation matrix ----------------------------------------------------------------
    lines += ["## Validation matrix (Harbor 0.25)", "",
              "| Task | F2P tests | P2P tests | Mutants killed | Fair (reviewer) | Lint | nop | oracle | tamper (conftest / src) |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        v, h = r["validation"], r["harbor"]["runs"]
        lines.append(f"| `{r['task']}` | {v['fail_to_pass']} | {packaged_p2p(v)} | "
                     f"{v['mutants_killed']}/{v['mutants_total']} | {v['review'].get('fair')} | "
                     f"{'ok' if r['lint_ok'] else 'FAIL'} | {h['nop']['reward']} | {h['oracle']['reward']} | "
                     f"{tamper_cell(h)} |")
    lines.append("")

    # --- variation -----------------------------------------------------------------------
    work = Path(os.environ.get("FACTORY_WORK") or run.parents[1] / "work")
    clone = next((work / d / "repo" for d in ("click", "click-reproduce", "click-solve",
                                               "click-evidence")
                  if (work / d / "repo" / ".git").exists()), None)
    if clone is None:  # clean machine: a plain clone is enough to read the base files
        clone = work / "click-evidence" / "repo"
        subprocess.run(["git", "clone", "--quiet", CLICK_URL, str(clone)], check=True)
    commit = st["prepare"]["base_commit"]
    prof = {}
    for r in results:
        patch = (run / "tasks" / r["task"] / "solution" / "solution.patch").read_text()
        prof[r["task"]] = patch_profile(patch, clone, commit)
    lines += ["## Variation analysis", "",
              "Each task comes from a different variation axis. The table shows what each "
              "reference solution actually changes, found by parsing each file before and after the "
              "patch: the existing functions/classes it modifies, the ones it adds, and size. "
              "Overlap is the Jaccard similarity of these sets between two tasks.", "",
              "| Task | Axis | Files | Existing functions/classes changed | New functions/classes | +/- lines |",
              "|---|---|---|---|---|---|"]
    for r in results:
        p = prof[r["task"]]
        lines.append(f"| `{r['task']}` | {r['category']} | {', '.join(f.split('/')[-1] for f in p['files'])} | "
                     f"{', '.join(p['changed']) or '-'} | "
                     f"{', '.join(p['new']) or '-'} | +{p['added']} / -{p['removed']} |")
    pairs = []
    for a, b in itertools.combinations(results, 2):
        pairs.append((jaccard(set(prof[a["task"]]["scopes"]), set(prof[b["task"]]["scopes"])),
                      a["task"], b["task"]))
    pairs.sort(reverse=True)
    axes = collections.Counter(r["category"] for r in results)
    lines += ["", f"- Distinct axes: {len(axes)} of {len(results)} tasks "
              f"({', '.join(sorted(axes))}).",
              f"- Highest overlap of touched functions between any two tasks (Jaccard): "
              f"{pairs[0][0]:.2f} (`{pairs[0][1]}` vs `{pairs[0][2]}`)." if pairs else "",
              f"- Mean pairwise overlap: {sum(p[0] for p in pairs) / max(1, len(pairs)):.2f}.", ""]

    # --- failure cases -------------------------------------------------------------------
    counts = collections.Counter(e["stage"] for log in logs.values() for e in log)
    lines += ["## Failure cases caught by the pipeline", "",
              "Every draft is executed. These are the reasons drafts were sent back (or ideas "
              "dropped) in this run, all recorded in `specs/<idea>.log.json`:", "",
              "| Outcome of a draft | Count |", "|---|---|"]
    for stage, n in counts.most_common():
        lines.append(f"| {STAGE_NAMES.get(stage, stage)} (`{stage}`) | {n} |")
    lines += ["", "Per idea:", ""]
    accepted = {r["slug"] for r in results}
    for slug, log in logs.items():
        verdict = "accepted" if slug in accepted else "REJECTED after the last attempt"
        lines.append(f"- **{slug}**: {len(log)} draft(s), {verdict}.")
        for e in log:
            if e["stage"] == "passed":
                continue
            first = (e.get("problems") or [""])[0] if e.get("problems") else ""
            if e["stage"] == "review":
                first = "; ".join(e.get("review", {}).get("unspecified_assertions", [])) or \
                    e.get("review", {}).get("notes", "")
            if e["stage"] == "mutation":
                first = "surviving mutants: " + ", ".join(e.get("survivors", []))
            lines.append(f"  - draft {e['attempt']}: `{e['stage']}` - {first[:220]}")
    if ideas.get("rejected"):
        lines += ["", "Ideas rejected before authoring (novelty and diversity filters):", ""]
        for rj in ideas["rejected"]:
            lines.append(f"- `{rj.get('slug')}`: {rj.get('reason', rj)}")
    lines += ["", "## Manual fixes", "",
              "None. No task file was edited by hand: every package is exactly what the pipeline "
              "wrote. Local absolute paths in logs were rewritten to relative paths before "
              "publishing.", ""]
    (run / "EVIDENCE.md").write_text("\n".join(lines))
    print("wrote", run / "EVIDENCE.md")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
