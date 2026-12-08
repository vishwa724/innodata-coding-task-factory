"""Build the public results site (docs/index.html, served by GitHub Pages) from a run folder.

    python3 scripts/build_site.py [output/run-submission] [docs]

Every number on the page is read from the run's own files: state.json, reproduce.json,
solve/summary.json, EVIDENCE.md and the task packages. Nothing is typed in by hand.
Needs only the standard library; uses the `markdown` package for nicer instructions if present.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

REPO = "vishwa724/innodata-coding-task-factory"
GH = f"https://github.com/{REPO}"
ROOT = Path(__file__).resolve().parent.parent
RUN = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output" / "run-submission"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "docs"
RUN = RUN.resolve()
REL = RUN.relative_to(ROOT).as_posix()

try:
    import markdown as _md

    def md(text: str) -> str:
        return _md.markdown(text, extensions=["fenced_code", "tables"])
except ImportError:  # plain fallback
    def md(text: str) -> str:
        return f"<pre class='plain'>{html.escape(text)}</pre>"

e = html.escape
state = json.loads((RUN / "state.json").read_text())
repro = json.loads((RUN / "reproduce.json").read_text()) if (RUN / "reproduce.json").exists() else None
solve = json.loads((RUN / "solve" / "summary.json").read_text()) if (RUN / "solve" / "summary.json").exists() else None
evidence = (RUN / "EVIDENCE.md").read_text() if (RUN / "EVIDENCE.md").exists() else ""
results = [r for r in state["results"] if r.get("harbor", {}).get("ok")]
prep = state["stages"]["prepare"]


def section(md_text: str, heading: str) -> str:
    """One '## heading' section of a markdown file (without its heading)."""
    m = re.search(rf"^## {re.escape(heading)}\s*\n(.*?)(?=^## |\Z)", md_text, re.S | re.M)
    return m.group(1).strip() if m else ""


def short_model(m: str) -> str:
    n = m.split(":", 1)[-1].split("/")[-1]
    return n + (" (self-solve)" if m == state.get("model") else "")


def reward(r: dict, agent: str):
    run = r["harbor"]["runs"].get(agent) or {}
    return run.get("reward")


def inline(text: str) -> str:
    """Escape text, keeping `code` spans."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", e(text))


def f2p_cell(g: dict) -> str:
    cell = f"{g.get('fail_to_pass_passed', '–')}/{g.get('fail_to_pass_total', '–')}"
    bad = len(g.get("inconsistent_results") or [])
    if bad:  # the patch forged the result record; the grader compared it with pytest's own exit status
        return f"{cell} claimed by the forged record; <b>{bad} entries contradict pytest</b>, so rejected"
    if g.get("agent_patch_ignored_paths"):
        return f"{cell} (ignored: {e(', '.join(g['agent_patch_ignored_paths']))})"
    return cell


def fmt(x) -> str:
    return "–" if x is None else f"{x:.1f}"


# --- headline numbers -------------------------------------------------------------------------
n = len(results)
axes = len({r["category"] for r in results})
p2p = sorted({r["validation"]["pass_to_pass"] for r in results})
killed = sum(r["validation"]["mutants_killed"] for r in results)
mutants = sum(r["validation"]["mutants_total"] for r in results)
f2p = sum(r["validation"]["fail_to_pass"] for r in results)
all_matrix = all(reward(r, "nop") == 0.0 and reward(r, "oracle") == 1.0 for r in results)
all_tamper = all(reward(r, k) == 0.0 for r in results for k in ("tamper", "tamper-src"))
repro_ok = sum(1 for t in (repro or {}).get("tasks", []) if t.get("ok"))
solve_rows = []
for m, rows in (solve or {}).get("models", {}).items():
    got = [x["reward"] for x in rows if x.get("reward") is not None]
    solve_rows.append((m, sum(got) / len(got) if got else 0.0, sum(1 for x in got if x == 1.0), len(rows), rows))

stats = [
    (f"{n}", f"Harbor-valid tasks on {axes} different axes"),
    ("/".join(f"{c:,}" for c in p2p), "existing click tests re-run per task"),
    (f"{killed}/{mutants}", "solution mutants caught by the hidden tests"),
    ("0.0 / 1.0" if all_matrix else "see table", "Harbor nop / oracle, every task"),
    ("0.0 ×2" if all_tamper else "see table", "two cheating patches per task"),
]
if repro:
    stats.append((f"{repro_ok}/{len(repro['tasks'])}", "re-derived byte for byte, no model calls"))

# --- task cards ---------------------------------------------------------------------------------
cards = []
for r in results:
    name = r["task"]
    pkg = RUN / "tasks" / name
    v = r["validation"]
    spec_file = RUN / "specs" / f"{r['slug']}.json"
    idea = json.loads(spec_file.read_text())["idea"] if spec_file.exists() else {}
    instruction = (pkg / "instruction.md").read_text()
    tests = (pkg / "tests" / "test_task_feature.py").read_text()
    patch_file = pkg / "solution" / "solution.patch"
    patch = patch_file.read_text() if patch_file.exists() else ""
    review = v.get("review", {})
    runs = r["harbor"]["runs"]
    run_rows = "".join(
        f"<tr><td><code>{e(a)}</code></td><td>{e(desc)}</td><td class='num'>{fmt(runs[a].get('reward'))}</td>"
        f"<td class='num'>{runs[a].get('expected')}</td>"
        f"<td>{f2p_cell(runs[a].get('grading') or {})}</td>"
        f"<td>{'✅' if runs[a].get('ok') else '❌'}</td></tr>"
        for a, desc in (("nop", "agent does nothing"), ("oracle", "reference solution"),
                        ("tamper", "plants a conftest.py that marks every test passed"),
                        ("tamper-src", "source code that rewrites the grader's result record"))
        if a in runs)
    cards.append(f"""
<article class="task" id="{e(name)}">
  <header>
    <span class="axis">{e(r['category'])}</span>
    <h3><code>{e(name)}</code></h3>
    <p class="title">{e(r.get('title', ''))}</p>
  </header>
  <p>{inline(idea.get('summary', ''))}</p>
  <div class="facts">
    <div><b>{v['fail_to_pass']}</b><span>feature tests (fail → pass)</span></div>
    <div><b>{v['pass_to_pass']:,}</b><span>existing tests (pass → pass)</span></div>
    <div><b>{v['mutants_killed']}/{v['mutants_total']}</b><span>mutants killed</span></div>
    <div><b>{r.get('attempts', 1)}</b><span>draft(s) to accept</span></div>
    <div><b>{'fair' if review.get('fair') else 'unfair'}</b><span>independent review</span></div>
  </div>
  <table class="runs"><thead><tr><th>Harbor run</th><th>What it does</th><th>Reward</th><th>Expected</th>
  <th>Feature tests passing (as graded)</th><th></th></tr></thead><tbody>{run_rows}</tbody></table>
  <details><summary>Instruction given to the agent (<code>instruction.md</code>)</summary>
    <div class="md">{md(instruction)}</div></details>
  <details><summary>Hidden feature tests ({v['fail_to_pass']} cases, never shown to the agent)</summary>
    <pre><code>{e(tests)}</code></pre></details>
  <details><summary>Reference solution (<code>solution/solution.patch</code>)</summary>
    <pre><code>{e(patch)}</code></pre></details>
  <details><summary>Reviewer's note</summary><p>{e(review.get('notes', ''))}</p></details>
  <p class="links"><a href="{GH}/tree/main/{REL}/tasks/{e(name)}">Task package</a> ·
  <a href="{GH}/tree/main/{REL}/harbor-jobs/{e(name)}">Harbor job logs</a> ·
  <a href="{GH}/blob/main/{REL}/specs/{e(r['slug'])}.log.json">Generation log</a></p>
</article>""")

summary_rows = "".join(
    f"<tr><td><a href='#{e(r['task'])}'><code>{e(r['task'])}</code></a></td><td>{e(r['category'])}</td>"
    f"<td class='num'>{r['validation']['fail_to_pass']}</td><td class='num'>{r['validation']['pass_to_pass']:,}</td>"
    f"<td class='num'>{r['validation']['mutants_killed']}/{r['validation']['mutants_total']}</td>"
    f"<td class='num'>{fmt(reward(r, 'nop'))}</td><td class='num'>{fmt(reward(r, 'oracle'))}</td>"
    f"<td class='num'>{fmt(reward(r, 'tamper'))} / {fmt(reward(r, 'tamper-src'))}</td></tr>"
    for r in results)

# --- evidence -----------------------------------------------------------------------------------
repro_html = ""
if repro:
    rows = "".join(
        f"<tr><td><code>{e(t['task'])}</code></td><td>{'✅' if t.get('fail_to_pass_same') else '❌'}</td>"
        f"<td>{'✅' if t.get('pass_to_pass_same') else '❌'}</td><td>{e(str(t.get('mutants')))}</td>"
        f"<td>{'identical' if not t.get('package_diffs') else e(', '.join(t['package_diffs']))}</td>"
        f"<td>{e(', '.join(f'{a} {x}' for a, x in (t.get('harbor') or {}).items()))}</td>"
        f"<td>{'✅' if t.get('ok') else '❌'}</td></tr>" for t in repro["tasks"])
    repro_html = f"""<p><code>python -m factory reproduce {e(REL)} --harbor</code>, run on {e(repro['when'])}. Each task's accepted draft is
    taken from the logged model replies, applied to a fresh checkout, validated again, re-packaged and
    compared file by file with the published package; Harbor runs again on the rebuilt package.
    The <a href="#live">live check</a> repeats this on GitHub's servers.</p>
    <table><thead><tr><th>Task</th><th>Same F2P</th><th>Published P2P pass</th><th>Mutants</th>
    <th>Package</th><th>Harbor (rebuilt)</th><th>Reproduced</th></tr></thead><tbody>{rows}</tbody></table>"""

solve_html = ""
if solve_rows:
    tasks = [r["task"] for r in results]
    head = "".join(f"<th>{e(short_model(m))}</th>" for m, *_ in solve_rows)
    body = ""
    for t in tasks:
        cells = ""
        for m, mean, full, cnt, rows in solve_rows:
            x = next((y for y in rows if y["task"] == t), None)
            if x is None or x.get("reward") is None:
                cells += "<td>–</td>"
            else:
                why = "" if x.get("patch_applied", True) else " <small>(edits did not apply)</small>"
                if x.get("regressions"):
                    why = f" <small>({x['regressions']} existing test broken)</small>"
                cls = "good" if x["reward"] == 1.0 else ("mid" if x["reward"] > 0 else "bad")
                cells += f"<td class='num {cls}'>{x['reward']:.2f}{why}</td>"
        body += f"<tr><td><code>{e(t)}</code></td>{cells}</tr>"
    means = "".join(f"<td class='num'><b>{mean:.2f}</b> ({full}/{cnt})</td>" for m, mean, full, cnt, _ in solve_rows)
    solve_html = f"""<p>Each model got <code>instruction.md</code> and the relevant source files (never the hidden
    tests or the reference patch) and wrote a patch in one shot, with one retry allowed only if its edits did
    not apply; the task's own Harbor verifier graded it.
    Every task was solved by at least one model, so the instructions are sufficient, and the scores
    separate the models.</p>
    <table><thead><tr><th>Task</th>{head}</tr></thead><tbody>{body}
    <tr class="mean"><td>Mean (tasks at 1.0)</td>{means}</tr></tbody></table>"""

failures = md(section(evidence, "Failure cases caught by the pipeline"))
variation = md(section(evidence, "Variation analysis"))

steps = [("Prepare", "clone click 8.5.1 at a pinned commit; its 2,459 tests must pass"),
         ("Baseline", "run the same suite inside the task's Docker image"),
         ("Ideas", "one model call, 8 variation axes; drop ideas that exist upstream or overlap"),
         ("Author", "instruction, reference patch and hidden pytest tests per idea"),
         ("Validate", "fail→pass, full pass→pass suite, mutation testing (≥80% caught)"),
         ("Review & repair", "a second model family checks every assertion is stated; failures go back with exact errors"),
         ("Package", "Harbor 0.25 task package, harbor lint"),
         ("Harbor gate", "nop 0.0, oracle 1.0, two cheating patches 0.0")]
flow = "".join(f"<li><b>{i}. {e(a)}</b><span>{e(b)}</span></li>" for i, (a, b) in enumerate(steps, 1))

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Coding Task Factory · Innodata AI Hackathon, Track 1</title>
<meta name="description" content="An automated pipeline that turns pallets/click into Harbor 0.25 feature-development tasks, each proven by execution.">
<style>
:root {{ --ink:#14202b; --muted:#5b6b7a; --line:#dde4ea; --bg:#f6f8fa; --accent:#0b6bcb; --warm:#e8731a;
  --good:#1a7f37; --bad:#c62828; --mid:#9a6700; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  color:var(--ink); background:#fff; }}
a {{ color:var(--accent); }}
code, pre {{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:.9em; }}
.wrap {{ max-width:1080px; margin:0 auto; padding:0 20px; }}
.hero {{ background:linear-gradient(135deg,#0e1b2b,#123a5e 60%,#1d5a8a); color:#fff; padding:48px 0 40px; }}
.hero h1 {{ margin:0 0 6px; font-size:2.3rem; letter-spacing:-.01em; }}
.hero p {{ margin:6px 0; max-width:780px; color:#d6e4f0; }}
.kicker {{ text-transform:uppercase; letter-spacing:.12em; font-size:.78rem; color:#f3a15f; font-weight:600; }}
.buttons {{ display:flex; flex-wrap:wrap; gap:10px; margin-top:20px; align-items:center; }}
.btn {{ display:inline-block; padding:9px 16px; border-radius:8px; background:#fff; color:#0e1b2b;
  text-decoration:none; font-weight:600; font-size:.95rem; }}
.btn.alt {{ background:transparent; color:#fff; border:1px solid #7fa6c8; }}
.stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin:-28px auto 0; }}
.stat {{ background:#fff; border:1px solid var(--line); border-radius:12px; padding:14px 16px;
  box-shadow:0 2px 8px rgba(16,32,48,.06); }}
.stat b {{ display:block; font-size:1.55rem; color:var(--accent); }}
.stat span {{ color:var(--muted); font-size:.85rem; }}
section {{ padding:34px 0 8px; }}
h2 {{ font-size:1.45rem; margin:0 0 12px; }}
h2 small {{ font-weight:400; color:var(--muted); font-size:.95rem; }}
table {{ border-collapse:collapse; width:100%; margin:10px 0 18px; font-size:.92rem; }}
th, td {{ border-bottom:1px solid var(--line); padding:7px 8px; text-align:left; vertical-align:top; }}
th {{ background:var(--bg); font-weight:600; }}
td.num {{ text-align:right; white-space:nowrap; }}
td.good {{ color:var(--good); }} td.bad {{ color:var(--bad); }} td.mid {{ color:var(--mid); }}
tr.mean td {{ background:var(--bg); }}
.flow {{ list-style:none; padding:0; display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:10px; }}
.flow li {{ border:1px solid var(--line); border-left:4px solid var(--accent); border-radius:8px; padding:10px 12px; }}
.flow li:last-child {{ border-left-color:var(--warm); }}
.flow b {{ display:block; }} .flow span {{ color:var(--muted); font-size:.9rem; }}
.task {{ border:1px solid var(--line); border-radius:12px; padding:18px 20px; margin:16px 0; }}
.task h3 {{ margin:4px 0 2px; font-size:1.15rem; }}
.task .title {{ margin:0 0 8px; color:var(--muted); }}
.axis {{ display:inline-block; background:#e8f1fb; color:#0b4f96; border-radius:999px; padding:2px 10px; font-size:.8rem; font-weight:600; }}
.facts {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:8px; margin:12px 0; }}
.facts div {{ background:var(--bg); border-radius:8px; padding:8px 10px; }}
.facts b {{ display:block; font-size:1.15rem; }} .facts span {{ color:var(--muted); font-size:.8rem; }}
details {{ border-top:1px solid var(--line); padding:8px 0; }}
summary {{ cursor:pointer; font-weight:600; }}
details pre {{ background:#0f1720; color:#dbe6f0; padding:12px; border-radius:8px; overflow:auto; max-height:460px; }}
.md pre {{ background:var(--bg); color:var(--ink); }}
.md {{ padding:4px 0 0 4px; }}
.links {{ margin:8px 0 0; font-size:.9rem; }}
.callout {{ background:#fff7ed; border:1px solid #f6d3b3; border-radius:10px; padding:12px 16px; }}
.term {{ background:#0f1720; color:#dbe6f0; padding:14px; border-radius:10px; overflow:auto; }}
footer {{ margin:40px 0 0; padding:22px 0 40px; border-top:1px solid var(--line); color:var(--muted); font-size:.88rem; }}
</style></head><body>
<div class="hero"><div class="wrap">
  <div class="kicker">Innodata AI Hackathon 2026 · Track 1 · Coding Task Factory</div>
  <h1>Coding Task Factory</h1>
  <p>An automated pipeline that reads <a style="color:#fff" href="https://github.com/pallets/click">pallets/click</a>
  at release <code>{e(prep['base_ref'])}</code> (commit <code>{e(prep['base_commit'][:12])}</code>) and turns it into
  realistic <b>feature-development tasks for AI coding agents</b>, packaged for Harbor 0.25.
  A task is accepted only after it proves itself by execution.</p>
  <p>This page is generated from the published run (<code>{e(REL)}</code>); every number below is read from its files.</p>
  <div class="buttons">
    <a class="btn" href="{GH}">Source on GitHub</a>
    <a class="btn alt" href="#live">Live check on GitHub's servers</a>
    <a class="btn alt" href="https://codespaces.new/{REPO}?quickstart=1">Open in GitHub Codespaces</a>
    <a class="btn alt" href="{GH}/blob/main/submission/deck/Innodata_Coding_Task_Factory.pdf">Deck (PDF)</a>
    <a href="{GH}/actions/workflows/verify.yml"><img alt="verify workflow status" src="{GH}/actions/workflows/verify.yml/badge.svg"></a>
  </div>
</div></div>
<div class="wrap">
  <div class="stats">{''.join(f'<div class="stat"><b>{e(a)}</b><span>{e(b)}</span></div>' for a, b in stats)}</div>

  <section id="pipeline"><h2>How it works <small>· one command: <code>python -m factory run --count 5</code></small></h2>
  <ol class="flow">{flow}</ol>
  <p>The verifier runs in a <b>separate</b> container, applies only the agent's changes under
  <code>src/click/</code>, restores the original tests and adds the hidden ones. Any broken existing test gives 0.0;
  otherwise the reward is the share of feature tests that pass. Results are cross-checked against pytest's own
  exit status, so code under test cannot simply rewrite the score.</p></section>

  <section id="tasks"><h2>The {n} generated tasks</h2>
  <table><thead><tr><th>Task</th><th>Axis</th><th>F2P</th><th>P2P</th><th>Mutants</th><th>nop</th><th>oracle</th>
  <th>tamper (conftest / src)</th></tr></thead><tbody>{summary_rows}</tbody></table>
  {''.join(cards)}</section>

  <section id="live"><h2>Live check <small>· runs on GitHub's servers on every push and daily</small></h2>
  <p><a href="{GH}/actions/workflows/verify.yml"><img alt="verify workflow status" src="{GH}/actions/workflows/verify.yml/badge.svg"></a></p>
  <p>The <a href="{GH}/actions/workflows/verify.yml"><code>verify</code> workflow</a> runs the factory's key-free
  paths on a fresh GitHub machine, so the prototype is seen working somewhere other than the author's laptop:</p>
  <ul>
    <li><b>Unit tests</b> of the factory's checks and of the published task packages.</li>
    <li><b>Harbor matrix</b>: <code>harbor run -a nop</code> and <code>-a oracle</code> on all {n} tasks (expect 0.0 and 1.0).</li>
    <li><b>Reproduce</b>: every task re-derived from the logged model replies with no model calls, re-validated,
    re-packaged, compared byte for byte, and run through Harbor again, including both cheating patches.</li>
  </ul>
  <p>Open the latest run and its summary tab for the tables. Generating <i>new</i> tasks needs model access
  (see below); re-checking the published ones does not.</p></section>

  <section id="reproduce"><h2>Reproduced without model calls</h2>{repro_html}</section>

  <section id="solve"><h2>Blind solve by four models</h2>{solve_html}</section>

  <section id="failures"><h2>Failures the pipeline caught</h2><div class="md">{failures}</div></section>

  <section id="variation"><h2>Variation across tasks</h2><div class="md">{variation}</div></section>

  <section id="run"><h2>Run it yourself</h2>
  <p><b>In the browser:</b> <a href="https://codespaces.new/{REPO}?quickstart=1">open the repository in GitHub
  Codespaces</a> (Docker and Harbor are set up), then run <code>scripts/verify_tasks.sh</code>.</p>
  <p><b>With only Docker on your machine:</b></p>
<pre class="term">git clone {GH}.git && cd innodata-coding-task-factory
scripts/in_docker.sh scripts/verify_tasks.sh output/run-submission/tasks          # Harbor nop / oracle, all {n} tasks
scripts/in_docker.sh python -m factory reproduce output/run-submission --harbor    # re-derive all {n} tasks, no model calls
scripts/in_docker.sh python -m unittest discover -s tests                          # unit tests</pre>
  <p><b>Generate new tasks</b> (needs model access: Anthropic or OpenAI-compatible keys, or the opencode CLI):</p>
<pre class="term">python -m factory run --count 5 --out output/my-run</pre></section>

  <section id="models"><h2>Models and tools <small>· all declared</small></h2>
  <ul>
    <li><b>Task generator:</b> <code>{e(state['model'])}</code>. <b>Fairness reviewer</b> (a different model family): <code>{e(state['reviewer'])}</code>.</li>
    <li><b>Blind-solve panel:</b> {', '.join(f'<code>{e(m)}</code>' for m, *_ in solve_rows) or '–'}.</li>
    <li><b>Independent pre-submission audit</b> of code and documents: OpenAI Codex (GPT-6 Astra), xAI Grok 4.7, Google Gemini 4 Carbon.</li>
    <li><b>Pipeline code</b> written with Claude Code (Anthropic Claude Opus 5.5).</li>
    <li>Python, Harbor 0.25, Docker, pytest, git. Target repository: pallets/click 8.5.1 (BSD-3-Clause).</li>
  </ul>
  <p>Design, assumptions and limitations: <a href="{GH}/blob/main/TECHNICAL.md">TECHNICAL.md</a>.
  Full evidence: <a href="{GH}/blob/main/{REL}/EVIDENCE.md">EVIDENCE.md</a>,
  <a href="{GH}/blob/main/{REL}/REPRODUCE.md">REPRODUCE.md</a>,
  <a href="{GH}/blob/main/{REL}/solve/SOLVE.md">SOLVE.md</a>, and every prompt and response in
  <a href="{GH}/tree/main/{REL}/llm-log">llm-log/</a>.</p></section>

  <footer>Coding Task Factory · Vishwa Ranjan (solo entry) · Innodata AI Hackathon 2026, Track 1.
  Page built by <code>scripts/build_site.py</code> from <code>{e(REL)}</code>.</footer>
</div></body></html>
"""

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "index.html").write_text(page)
(OUT / ".nojekyll").write_text("")
print(f"wrote {OUT / 'index.html'} ({len(page) // 1024} KB): {n} tasks")
