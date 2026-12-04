"""Human-readable run report (REPORT.md) next to the machine-readable state.json."""

from __future__ import annotations

from pathlib import Path


def _packaged_p2p(v: dict):
    """pass_to_pass count in the package (runs before 0.2 stored the host count)."""
    if "pass_to_pass_host" in v or v.get("pass_to_pass") is None:
        return v.get("pass_to_pass")
    return v["pass_to_pass"] - v.get("pass_to_pass_dropped_env", 0)


def _tamper(runs: dict) -> str:
    got = [str(runs[k].get("reward")) for k in ("tamper", "tamper-src") if k in runs]
    return " / ".join(got) or "not run"


def write_report(out: Path, state: dict, logs: dict[str, list]) -> None:
    st = state["stages"]
    prep = st.get("prepare", {})
    lines = [
        "# Task factory run report",
        "",
        f"- Repository: `{state['repo']}` at `{prep.get('base_ref')}` "
        f"(`{prep.get('base_commit')}`)",
        f"- Upstream head checked for existing features: `{prep.get('upstream_head')}`",
        f"- Generator model: `{state['model']}`; reviewer: `{state['reviewer']}`",
        f"- Existing tests at base: {prep.get('base_tests')}; failing inside the task image "
        f"(excluded from pass_to_pass): {len(st.get('baseline', {}).get('container_failing', []))}",
        f"- Wall time: {round(state.get('finished', 0) - state['started'])} s",
        "",
        "## Tasks",
        "",
        "| Task | Category | Attempts | fail→pass | pass→pass | Mutants killed | Lint | nop | oracle | tamper (conftest / src) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in state.get("results", []):
        v = r["validation"]
        runs = r["harbor"].get("runs", {})
        lines.append(
            f"| `{r['task']}` | {r['category']} | {r['attempts']} | {v.get('fail_to_pass')} | "
            f"{_packaged_p2p(v)} | {v.get('mutants_killed')}/{v.get('mutants_total')} | "
            f"{'ok' if r['lint_ok'] else 'FAIL'} | {runs.get('nop', {}).get('reward')} | "
            f"{runs.get('oracle', {}).get('reward')} | {_tamper(runs)} |")
    lines += ["", "## Ideas", ""]
    ideas = st.get("ideas", {})
    lines.append(f"Selected: {', '.join(ideas.get('selected', []))}")
    for rj in ideas.get("rejected", []):
        lines.append(f"- rejected `{rj['slug']}`: {rj['reason']}")
    lines += ["", "## Generation log (per idea)", ""]
    for slug, log in logs.items():
        lines.append(f"### {slug}")
        for e in log:
            probs = "; ".join(str(p)[:160] for p in e.get("problems", [])[:3])
            lines.append(f"- attempt {e.get('attempt')}: {e.get('stage')}"
                         + (f" ({probs})" if probs else "")
                         + (f" mutants {e['mutants'][0]}/{e['mutants'][1]}"
                            if e.get("mutants") else ""))
        lines.append("")
    (out / "REPORT.md").write_text("\n".join(lines) + "\n")
